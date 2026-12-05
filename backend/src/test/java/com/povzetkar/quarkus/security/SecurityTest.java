package com.povzetkar.quarkus.security;

import io.quarkus.test.junit.QuarkusTest;
import io.quarkus.test.security.TestSecurity;
import jakarta.annotation.security.RolesAllowed;
import jakarta.ws.rs.GET;
import jakarta.ws.rs.Path;
import jakarta.ws.rs.Produces;
import jakarta.ws.rs.core.MediaType;
import org.eclipse.microprofile.openapi.annotations.Operation;
import org.junit.jupiter.api.Test;

import static io.restassured.RestAssured.given;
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
        @Path("/admin")
        @RolesAllowed("admin")
        @Produces(MediaType.TEXT_PLAIN)
        public String adminResource() {
            return "admin";
        }
    }
}
