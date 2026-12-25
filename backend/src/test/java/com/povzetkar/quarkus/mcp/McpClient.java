package com.povzetkar.quarkus.mcp;

import io.restassured.http.ContentType;
import io.restassured.path.json.JsonPath;
import io.restassured.response.ValidatableResponse;

import java.util.Map;

import static io.restassured.RestAssured.given;
import static org.assertj.core.api.Assertions.assertThat;

/** Calls the MCP endpoint over HTTP with the real test API key (POV-252). */
final class McpClient {

    static final String PATH = "/api/v1/mcp";
    /** Must match %test.povzetkar.api.key / key-user-email. */
    static final String API_KEY = "test-api-key-2c4c07700e1f4b3f";
    static final String API_KEY_EMAIL = "apikey@test.local";

    private McpClient() {
    }

    static ValidatableResponse post(Object body) {
        return given().header("X-API-Key", API_KEY).contentType(ContentType.JSON)
                .accept("application/json, text/event-stream").body(body)
                .when().post(PATH).then();
    }

    /** One JSON-RPC request in its own session; the parsed response. */
    static JsonPath request(String method, Map<String, Object> params) {
        String session = post(Map.of("jsonrpc", "2.0", "id", 1, "method", "initialize", "params",
                Map.of("protocolVersion", "2025-06-18", "capabilities", Map.of(),
                        "clientInfo", Map.of("name", "test", "version", "1"))))
                .statusCode(200).extract().header("Mcp-Session-Id");
        given().header("X-API-Key", API_KEY).header("Mcp-Session-Id", session).contentType(ContentType.JSON)
                .accept("application/json, text/event-stream")
                .body(Map.of("jsonrpc", "2.0", "method", "notifications/initialized"))
                .when().post(PATH).then().statusCode(202);
        return given().header("X-API-Key", API_KEY).header("Mcp-Session-Id", session).contentType(ContentType.JSON)
                .accept("application/json, text/event-stream")
                .body(Map.of("jsonrpc", "2.0", "id", 2, "method", method, "params", params))
                .when().post(PATH).then().statusCode(200).extract().jsonPath();
    }

    static JsonPath call(String tool, Map<String, Object> arguments) {
        return request("tools/call", Map.of("name", tool, "arguments", arguments));
    }

    /** The text of a successful call. */
    static String text(String tool, Map<String, Object> arguments) {
        JsonPath response = call(tool, arguments);
        assertThat(response.getBoolean("result.isError")).as(response.prettify()).isFalse();
        return response.getString("result.content[0].text");
    }

    /** All content blocks of a successful call as one JSON list. */
    static JsonPath json(String tool, Map<String, Object> arguments) {
        JsonPath response = call(tool, arguments);
        assertThat(response.getBoolean("result.isError")).as(response.prettify()).isFalse();
        return JsonPath.from("[" + String.join(",", response.getList("result.content.text", String.class)) + "]");
    }

    /** The message of a call that must end in a tool error. */
    static String error(String tool, Map<String, Object> arguments) {
        JsonPath response = call(tool, arguments);
        assertThat(response.getBoolean("result.isError")).as(response.prettify()).isTrue();
        return response.getString("result.content[0].text");
    }
}
