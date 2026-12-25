package com.povzetkar.quarkus.security;

import io.quarkus.test.junit.QuarkusTest;
import io.quarkus.test.security.TestSecurity;
import io.restassured.response.Response;
import io.restassured.response.ValidatableResponse;
import jakarta.annotation.security.RolesAllowed;
import jakarta.ws.rs.GET;
import jakarta.ws.rs.Path;
import jakarta.ws.rs.PathParam;
import jakarta.ws.rs.Produces;
import jakarta.ws.rs.core.MediaType;
import org.eclipse.microprofile.openapi.annotations.Operation;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.MethodSource;
import org.junit.jupiter.params.provider.ValueSource;

import java.util.stream.Stream;

import static io.restassured.RestAssured.given;
import static org.assertj.core.api.Assertions.assertThat;
import static org.hamcrest.Matchers.is;

@QuarkusTest
class SecurityTest {

    @Test
    void testPublicEndpoint() {
        given()
                .when().get("/api/public")
                .then()
                .statusCode(200)
                .body(is("public"));
    }

    @Test
    void testSecuredEndpointAnonymous() {
        given()
                .redirects().follow(false)
                .when().get("/api/secured")
                .then()
                .statusCode(302);
    }

    @Test
    @TestSecurity(user = "alice", roles = "user")
    void testSecuredEndpointAuthenticated() {
        given()
                .when().get("/api/secured")
                .then()
                .statusCode(200)
                .body(is("secured"));
    }

    @Test
    @TestSecurity(user = "bob", roles = "user")
    void testAdminEndpointForbidden() {
        given()
                .when().get("/api/admin")
                .then()
                .statusCode(403);
    }

    @Test
    @TestSecurity(user = "admin", roles = "admin")
    void testAdminEndpointAuthorized() {
        given()
                .when().get("/api/admin")
                .then()
                .statusCode(200)
                .body(is("admin"));
    }

    // --- POV-249: ambiguous paths must never reach a protected resource (CVE-2026-121844, CVE-2026-121840) ---

    /**
     * Paths the path-based policies and the router could read differently: encoded slash, encoded dots, matrix
     * parameters, backslash, NUL. They start under the permitted {@code /api/public/*} and climb out of it to
     * {@code target}, a sibling under {@code /api}. The targets carry {@code @RolesAllowed}, which runs on the invoked
     * method whatever the path: these cases are annotation-backed guards. Only the cases against the path-policy-only
     * resources below can tell whether the path policy itself holds.
     */
    static Stream<String> ambiguousPathsTo(String target) {
        return Stream.of(
                "/api/public/..%2F" + target,
                "/api/public/%2e%2e/" + target,
                "/api/public/..;/" + target,
                "/api/public;a=b/..%2F" + target,
                "/api/public%5C..%5C" + target,
                "/api/public/%00/..%2F..%2F" + target);
    }

    static Stream<String> adminPaths() {
        return ambiguousPathsTo("admin");
    }

    static Stream<String> allAmbiguousPaths() {
        return Stream.concat(ambiguousPathsTo("secured"), adminPaths());
    }

    @ParameterizedTest
    @MethodSource("allAmbiguousPaths")
    void ambiguousPathNeverReachesProtectedResourceAnonymously(String path) {
        assertNotProtectedBody(given().urlEncodingEnabled(false).redirects().follow(false).when().get(path));
    }

    @ParameterizedTest
    @MethodSource("adminPaths")
    @TestSecurity(user = "bob", roles = "user")
    void ambiguousPathNeverReachesAdminResourceWithoutAdminRole(String path) {
        // bob is a legitimate "user": the secured resource may answer him, the admin resource never
        assertNotProtectedBody(given().urlEncodingEnabled(false).redirects().follow(false).when().get(path));
    }

    @Test
    @TestSecurity(user = "bob", roles = "user")
    void realAdminPathIsForbiddenWithoutAdminRole() {
        given()
                .when().get("/api/v1/admin/audit-log")
                .then()
                .statusCode(403);
    }

    /**
     * Resources protected by the path policies ALONE (a Vert.x {@code @Route} carries no annotation), where the
     * overlapping {@code admin} and {@code protected} permissions must combine: a plain user is forbidden.
     */
    @ParameterizedTest
    @ValueSource(strings = {"/ui/topics", "/ui/summaries/1"})
    @TestSecurity(user = "bob", roles = "user")
    void pathPolicyOnlyPageIsForbiddenWithoutAdminRole(String path) {
        given().redirects().follow(false).when().get(path).then().statusCode(403);
    }

    @ParameterizedTest
    @ValueSource(strings = {"/api/v1/admin/content-items/1/status", "/api/v1/admin/content-items/1/fetch-transcript"})
    @TestSecurity(user = "bob", roles = "user")
    void pathPolicyOnlyAdminPostIsForbiddenWithoutAdminRole(String path) {
        given().when().post(path).then().statusCode(403);
    }

    @Test
    void pathPolicyOnlyPageIsNotServedAnonymously() {
        int status = given().urlEncodingEnabled(false).redirects().follow(false).when().get("/ui/topics")
                .then().extract().statusCode();
        assertThat(status).as("anonymous GET of a path-policy-only page").isIn(302, 401, 403);
    }

    @ParameterizedTest
    @ValueSource(strings = {"/api/v1/admin/content-items/1/status", "/api/v1/admin/content-items/1/fetch-transcript"})
    void pathPolicyOnlyAdminPostIsNotServedAnonymously(String path) {
        int status = given().urlEncodingEnabled(false).redirects().follow(false).when().post(path)
                .then().extract().statusCode();
        assertThat(status).as("anonymous POST of a path-policy-only admin route").isIn(302, 401, 403);
    }

    /** Ambiguous paths that start under a permitted prefix and climb out of it to the path-policy-only page. */
    static Stream<String> ambiguousPathsToUiPage() {
        return Stream.of(
                "/api/v1/public/..%2F..%2F..%2Fui%2Ftopics",
                "/api/v1/public/%2e%2e/%2e%2e/%2e%2e/ui/topics",
                "/api/v1/public/..;/..;/..;/ui/topics",
                "/api/v1/system/..%2F..%2F..%2Fui%2Ftopics",
                "/assets/..%2Fui%2Ftopics",
                "/static/..%2Fui%2Ftopics",
                "/api/v1/public;x=1/..%2F..%2F..%2Fui%2Ftopics");
    }

    /** Ambiguous paths that climb from the permitted {@code /api/v1/public} to the path-policy-only admin POST routes. */
    static Stream<String> ambiguousPathsToAdminPostRoutes() {
        return Stream.of("admin/content-items/1/status", "admin/content-items/1/fetch-transcript")
                .flatMap(target -> Stream.of(
                        "/api/v1/public/..%2F" + target,
                        "/api/v1/public/%2e%2e/" + target,
                        "/api/v1/public/..;/" + target,
                        "/api/v1/public;x=1/..%2F" + target,
                        "/api/v1/public%5C..%5C" + target));
    }

    @ParameterizedTest
    @MethodSource("ambiguousPathsToUiPage")
    void ambiguousPathNeverReachesPathPolicyOnlyPageAnonymously(String path) {
        assertStatusIsRejection(given().urlEncodingEnabled(false).redirects().follow(false).when().get(path));
    }

    /** A signed-in user without the admin role: a bug that dropped only the {@code admin} check for ambiguous paths. */
    @ParameterizedTest
    @MethodSource("ambiguousPathsToUiPage")
    @TestSecurity(user = "bob", roles = "user")
    void ambiguousPathNeverReachesPathPolicyOnlyPageWithoutAdminRole(String path) {
        assertStatusIsRejection(given().urlEncodingEnabled(false).redirects().follow(false).when().get(path));
    }

    @ParameterizedTest
    @MethodSource("ambiguousPathsToAdminPostRoutes")
    void ambiguousPathNeverReachesAdminPostRouteAnonymously(String path) {
        assertStatusIsRejection(given().urlEncodingEnabled(false).redirects().follow(false).when().post(path));
    }

    @ParameterizedTest
    @MethodSource("ambiguousPathsToAdminPostRoutes")
    @TestSecurity(user = "bob", roles = "user")
    void ambiguousPathNeverReachesAdminPostRouteWithoutAdminRole(String path) {
        assertStatusIsRejection(given().urlEncodingEnabled(false).redirects().follow(false).when().post(path));
    }

    @Test
    @TestSecurity(user = "bob", roles = "user")
    void ambiguousPathToRealAdminResourceIsNeverServed() {
        int status = given().urlEncodingEnabled(false).redirects().follow(false)
                .when().get("/api/v1/public/..%2Fadmin%2Faudit-log")
                .then().extract().statusCode();
        assertThat(status).as("status of an ambiguous path to an admin resource").isIn(302, 400, 401, 403, 404);
    }

    /** The frontend sends a channel URL as ONE encoded path segment (QuickSourceIntake); it must keep working. */
    @Test
    @TestSecurity(user = "bob", roles = "user")
    void encodedSlashInPathParameterStillWorks() {
        given().urlEncodingEnabled(false)
                .when().get("/api/echo/https%3A%2F%2Fexample.com%2F%40x")
                .then()
                .statusCode(200)
                .body(is("https://example.com/@x"));
    }

    private static void assertStatusIsRejection(Response response) {
        int status = response.then().extract().statusCode();
        assertThat(status).as("status of an ambiguous path without the required role").isIn(302, 400, 401, 403, 404);
    }

    private static void assertNotProtectedBody(Response response) {
        ValidatableResponse validatable = response.then();
        int status = validatable.extract().statusCode();
        String body = validatable.extract().asString();
        assertThat(status).as("status for an ambiguous path without the required identity").isIn(302, 400, 401, 403, 404);
        assertThat(body).isNotIn("secured", "admin");
    }

    // Temporary resource for testing security infrastructure.
    // Test-only resource: hidden from the OpenAPI spec, so a build with test classes yields the same generated client
    // as a production build (POV-237).
    @Path("/api")
    private static class TestResource {

        @GET
        @Operation(hidden = true)
        @Path("/public")
        @Produces(MediaType.TEXT_PLAIN)
        public String publicResource() {
            return "public";
        }

        @GET
        @Operation(hidden = true)
        @Path("/secured")
        @RolesAllowed("user")
        @Produces(MediaType.TEXT_PLAIN)
        public String securedResource() {
            return "secured";
        }

        @GET
        @Operation(hidden = true)
        @Path("/echo/{id}")
        @RolesAllowed("user")
        @Produces(MediaType.TEXT_PLAIN)
        public String echoResource(@PathParam("id") String id) {
            return id;
        }

        @GET
        @Operation(hidden = true)
        @Path("/admin")
        @RolesAllowed("admin")
        @Produces(MediaType.TEXT_PLAIN)
        public String adminResource() {
            return "admin";
        }
    }
}
