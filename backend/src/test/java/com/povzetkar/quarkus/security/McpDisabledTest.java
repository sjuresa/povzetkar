package com.povzetkar.quarkus.security;

import io.quarkus.test.junit.QuarkusTest;
import io.quarkus.test.junit.TestProfile;
import org.junit.jupiter.api.Test;

/** With no API key configured nobody reaches the MCP endpoint, and the answer is 401, not the login redirect (POV-252). */
@QuarkusTest
@TestProfile(ApiKeyDisabledTest.DisabledProfile.class)
class McpDisabledTest {

    @Test
    void anyKeyAndNoKeyAre401() {
        McpAccessTest.mcpRequest().header("X-API-Key", "any-key").body(McpAccessTest.INITIALIZE)
                .when().post(McpAccessTest.MCP).then().statusCode(401);
        McpAccessTest.mcpRequest().body(McpAccessTest.INITIALIZE)
                .when().post(McpAccessTest.MCP).then().statusCode(401);
        McpAccessTest.mcpRequest().header("X-API-Key", "any-key")
                .when().get(McpAccessTest.MCP + "/sse").then().statusCode(401);
    }
}
