package com.povzetkar.quarkus.security;

import com.povzetkar.quarkus.builder.UserBuilder;
import com.povzetkar.quarkus.model.User;
import io.quarkus.narayana.jta.QuarkusTransaction;
import io.quarkus.test.junit.QuarkusTest;
import io.quarkus.test.security.TestSecurity;
import io.restassured.http.ContentType;
import io.restassured.specification.RequestSpecification;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.ValueSource;

import static io.restassured.RestAssured.given;
import static org.hamcrest.Matchers.equalTo;
import static org.hamcrest.Matchers.notNullValue;

/**
 * Who reaches the MCP endpoint (POV-252): only the read-only API key, only on the exact path. Keys are real headers;
 * browser sessions are simulated with {@link TestSecurity}.
 */
@QuarkusTest
class McpAccessTest {

    static final String MCP = "/api/v1/mcp";
    static final String INITIALIZE = """
            {"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-06-18",
             "capabilities":{},"clientInfo":{"name":"test","version":"1"}}}""";
    /** Must match %test.povzetkar.api.key / key-user-email. */
    private static final String API_KEY = "test-api-key-2c4c07700e1f4b3f";
    private static final String API_KEY_EMAIL = "apikey@test.local";
    /** Must match %test.povzetkar.summary-writer.key / key-user-email. */
    private static final String WRITER_KEY = "test-writer-key-7d1e9a40c3b25f68";
    private static final String WRITER_EMAIL = "writer@test.local";

    @BeforeEach
    void setUp() {
        QuarkusTransaction.requiringNew().run(() -> {
            UserBuilder.aUser().withEmail(API_KEY_EMAIL).withUsername("apikey-mcp").build().persist();
            UserBuilder.aUser().withEmail(WRITER_EMAIL).withUsername("writer-mcp").build().persist();
        });
    }

    @AfterEach
    void tearDown() {
        QuarkusTransaction.requiringNew().run(() -> User.deleteAll());
    }

    static RequestSpecification mcpRequest() {
        return given().redirects().follow(false).urlEncodingEnabled(false)
                .contentType(ContentType.JSON).accept("application/json, text/event-stream");
    }

    private static RequestSpecification withApiKey() {
        return mcpRequest().header("X-API-Key", API_KEY);
    }

    @Test
    void apiKeyInitializesASession() {
        withApiKey().body(INITIALIZE).when().post(MCP).then()
                .statusCode(200)
                .header("Mcp-Session-Id", notNullValue())
                .body("result.serverInfo.name", equalTo("povzetkar"));
    }

    @Test
    void deleteEndsTheSession() {
        String session = withApiKey().body(INITIALIZE).when().post(MCP).then()
                .statusCode(200).extract().header("Mcp-Session-Id");

        withApiKey().header("Mcp-Session-Id", session).when().delete(MCP).then().statusCode(200);
        // a later POST would prove nothing: auto-init accepts it with a new session
        withApiKey().header("Mcp-Session-Id", session).when().delete(MCP).then().statusCode(404);
    }

    @ParameterizedTest
    @ValueSource(strings = {"/api/v1/mcpx", "/api/v1/mcp/", "/api/v1/mcp/x", "/api/v1/mcp/sse", "/api/v1/mcp/messages/1",
            "/api/v1/mcp%2Fsse", "/api/v1/mcp/%73se", "/api/v1/mcp/../content-items", "/api/v1/content-items"})
    void apiKeyStaysReadOnlyNextToAndBelowTheEndpoint(String path) {
        withApiKey().body(INITIALIZE).when().post(path).then().statusCode(403);
        withApiKey().when().delete(path).then().statusCode(403);
    }

    @ParameterizedTest
    @ValueSource(strings = {"/api/v1/mcp/", "/api/v1/mcp/sse", "/api/v1/mcp/messages/1", "/api/v1/mcp/%73se"})
    void legacyEndpointsAreRefusedByGet(String path) {
        withApiKey().when().get(path).then().statusCode(403);
    }

    @ParameterizedTest
    @ValueSource(strings = {"/api/v1/mc%70", "/api//v1/mcp", "/api/v1/x/../mcp"})
    void otherSpellingsOfTheEndpointAreTheEndpoint(String path) {
        withApiKey().body(INITIALIZE).when().post(path).then().statusCode(200);
        mcpRequest().header("X-Summary-Writer-Key", WRITER_KEY).body(INITIALIZE).when().post(path)
                .then().statusCode(403);
        mcpRequest().body(INITIALIZE).when().post(path).then().statusCode(401);
    }

    @Test
    void otherMethodsStayForbiddenToTheApiKey() {
        withApiKey().body(INITIALIZE).when().put(MCP).then().statusCode(403);
        withApiKey().body(INITIALIZE).when().patch(MCP).then().statusCode(403);
    }

    @ParameterizedTest
    @ValueSource(strings = {MCP, MCP + "/", MCP + "/sse", MCP + "/messages/1"})
    void noKeyAndWrongKeyAre401WithoutRedirect(String path) {
        mcpRequest().body(INITIALIZE).when().post(path).then().statusCode(401);
        mcpRequest().when().get(path).then().statusCode(401);
        mcpRequest().when().delete(path).then().statusCode(401);
        mcpRequest().header("X-API-Key", "wrong").body(INITIALIZE).when().post(path).then().statusCode(401);
    }

    @Test
    void summaryWriterKeyIsForbidden() {
        mcpRequest().header("X-Summary-Writer-Key", WRITER_KEY).body(INITIALIZE)
                .when().post(MCP).then().statusCode(403);
        mcpRequest().header("X-Summary-Writer-Key", WRITER_KEY).when().get(MCP).then().statusCode(403);
    }

    @Test
    @TestSecurity(user = "admin", roles = {"admin", "CONTENT_ITEM_VIEW"})
    void adminSessionIsForbidden() {
        assertSessionIsForbidden();
    }

    @Test
    @TestSecurity(user = "someone@test.local", roles = {"user", "CONTENT_ITEM_VIEW"})
    void userSessionIsForbidden() {
        assertSessionIsForbidden();
    }

    @Test
    @TestSecurity(user = "demo", roles = {"demo", "CONTENT_ITEM_VIEW"})
    void demoSessionIsForbidden() {
        assertSessionIsForbidden();
    }

    private static void assertSessionIsForbidden() {
        for (String path : new String[] {MCP, MCP + "/sse"}) {
            mcpRequest().body(INITIALIZE).when().post(path).then().statusCode(403);
            mcpRequest().when().get(path).then().statusCode(403);
            mcpRequest().when().delete(path).then().statusCode(403);
        }
    }
}
