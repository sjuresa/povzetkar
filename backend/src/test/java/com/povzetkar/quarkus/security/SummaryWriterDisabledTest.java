package com.povzetkar.quarkus.security;

import io.quarkus.test.junit.QuarkusTest;
import io.quarkus.test.junit.QuarkusTestProfile;
import io.quarkus.test.junit.TestProfile;
import org.junit.jupiter.api.Test;

import java.util.Map;

import static io.restassured.RestAssured.given;

/** With the writer key unset, writer paths still answer 401 (never the login redirect) and no key works (POV-255). */
@QuarkusTest
@TestProfile(SummaryWriterDisabledTest.DisabledProfile.class)
class SummaryWriterDisabledTest {

    public static class DisabledProfile implements QuarkusTestProfile {
        @Override
        public Map<String, String> getConfigOverrides() {
            return Map.of(
                    "povzetkar.summary-writer.key", "",
                    "povzetkar.summary-writer.key-user-email", "");
        }
    }

    @Test
    void writerPathIs401WithOrWithoutAHeader() {
        given().redirects().follow(false).when().get("/api/v1/summary-writer/videos").then().statusCode(401);
        given().redirects().follow(false).header("X-Summary-Writer-Key", "test-writer-key-7d1e9a40c3b25f68")
                .when().get("/api/v1/summary-writer/videos").then().statusCode(401);
    }

    @Test
    void otherPathsKeepTheLoginRedirect() {
        given().redirects().follow(false).header("X-Summary-Writer-Key", "anything")
                .when().get("/api/v1/briefings").then().statusCode(302);
    }
}
