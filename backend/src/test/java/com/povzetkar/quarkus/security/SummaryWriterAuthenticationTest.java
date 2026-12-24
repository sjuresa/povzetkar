package com.povzetkar.quarkus.security;

import com.povzetkar.quarkus.builder.UserBuilder;
import com.povzetkar.quarkus.model.AccountStatus;
import com.povzetkar.quarkus.model.User;
import com.povzetkar.quarkus.service.embedding.OllamaEmbeddingClient;
import io.quarkus.narayana.jta.QuarkusTransaction;
import io.quarkus.test.InjectMock;
import io.quarkus.test.junit.QuarkusTest;
import io.quarkus.test.security.TestSecurity;
import io.restassured.http.ContentType;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;

import java.util.Map;

import static io.restassured.RestAssured.given;
import static org.hamcrest.Matchers.is;

/**
 * The summary writer key (POV-255): it reaches only /api/v1/summary-writer, nothing else does, and writer paths are
 * always answered with 401 instead of the login redirect.
 */
@QuarkusTest
class SummaryWriterAuthenticationTest {

    private static final String WRITER_HEADER = "X-Summary-Writer-Key";
    /** Must match %test.povzetkar.summary-writer.key. */
    private static final String WRITER_KEY = "test-writer-key-7d1e9a40c3b25f68";
    private static final String WRITER_EMAIL = "writer@test.local";
    /** Must match %test.povzetkar.api.key / key-user-email. */
    private static final String API_KEY = "test-api-key-2c4c07700e1f4b3f";
    private static final String API_KEY_EMAIL = "apikey@test.local";
    private static final String LIST = "/api/v1/summary-writer/videos";

    @InjectMock
    OllamaEmbeddingClient embeddingClient;

    @BeforeEach
    void setUp() {
        QuarkusTransaction.requiringNew().run(() -> {
            UserBuilder.aUser().withEmail(WRITER_EMAIL).withUsername("writer-auth").build().persist();
            UserBuilder.aUser().withEmail(API_KEY_EMAIL).withUsername("apikey-auth").build().persist();
            UserBuilder.aUser().withEmail("admin@test.local").withUsername("admin").build().persist();
        });
    }

    @AfterEach
    void tearDown() {
        QuarkusTransaction.requiringNew().run(() -> User.deleteAll());
    }

    @Test
    void writerKeyReadsTheWorkList() {
        given().redirects().follow(false).header(WRITER_HEADER, WRITER_KEY)
                .when().get(LIST).then().statusCode(200);
    }

    @Test
    void noKeyIsAPlain401WithoutRedirect() {
        given().redirects().follow(false).when().get(LIST).then().statusCode(401);
        given().redirects().follow(false).contentType(ContentType.JSON).body(Map.of("reason", "x"))
                .when().post("/api/v1/summary-writer/videos/1/failure").then().statusCode(401);
    }

    @Test
    void wrongKeyIs401() {
        given().redirects().follow(false).header(WRITER_HEADER, "wrong")
                .when().get(LIST).then().statusCode(401);
    }

    @Test
    void bothHeadersAre401() {
        given().redirects().follow(false).header(WRITER_HEADER, WRITER_KEY).header("X-API-Key", API_KEY)
                .when().get(LIST).then().statusCode(401);
    }

    @Test
    void readOnlyApiKeyIsForbiddenOnWriterPaths() {
        given().redirects().follow(false).header("X-API-Key", API_KEY)
                .when().get(LIST).then().statusCode(403);
    }

    @Test
    @TestSecurity(user = "someone@test.local", roles = {"user"})
    void userSessionIsForbiddenOnWriterPaths() {
        given().redirects().follow(false).when().get(LIST).then().statusCode(403);
    }

    @Test
    @TestSecurity(user = "admin", roles = {"admin", "SUMMARY_WRITE"})
    void adminSessionIsForbiddenEvenWithThePermission() {
        given().redirects().follow(false).when().get(LIST).then().statusCode(403);
    }

    @Test
    void writerKeyIsForbiddenEverywhereElse() {
        given().redirects().follow(false).header(WRITER_HEADER, WRITER_KEY)
                .when().get("/api/v1/content-items").then().statusCode(403);
        given().redirects().follow(false).header(WRITER_HEADER, WRITER_KEY)
                .contentType(ContentType.JSON).body(Map.of())
                .when().patch("/api/v1/users/me/onboarding").then().statusCode(403);
    }

    @Test
    void writerKeyIsRejectedWhenItsUserIsDisabled() {
        QuarkusTransaction.requiringNew().run(() ->
                User.update("accountStatus = ?1 where email = ?2", AccountStatus.DISABLED, WRITER_EMAIL));

        given().redirects().follow(false).header(WRITER_HEADER, WRITER_KEY)
                .when().get(LIST).then().statusCode(401);
    }

    @Test
    void writerKeyIsRejectedWhenItsUserIsMissing() {
        QuarkusTransaction.requiringNew().run(() ->
                User.update("email = ?1 where email = ?2", "renamed@test.local", WRITER_EMAIL));

        given().redirects().follow(false).header(WRITER_HEADER, WRITER_KEY)
                .when().get(LIST).then().statusCode(401);
    }

    @Test
    void nonWriterPathWithoutHeadersKeepsTheLoginRedirect() {
        given().redirects().follow(false).when().get("/api/v1/briefings").then().statusCode(is(302));
    }
}
