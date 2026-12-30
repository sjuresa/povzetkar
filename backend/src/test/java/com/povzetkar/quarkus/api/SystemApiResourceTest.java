package com.povzetkar.quarkus.api;

import com.povzetkar.quarkus.config.ReleaseDates;
import io.quarkus.test.junit.QuarkusTest;
import jakarta.inject.Inject;
import org.eclipse.microprofile.config.inject.ConfigProperty;
import org.junit.jupiter.api.Test;

import java.time.LocalDate;

import static io.restassured.RestAssured.given;
import static org.hamcrest.Matchers.equalTo;
import static org.hamcrest.Matchers.notNullValue;

@QuarkusTest
class SystemApiResourceTest {

    @Inject
    ReleaseDates releaseDates;

    @ConfigProperty(name = "quarkus.application.version")
    String version;

    @Test
    void testGetMetadata_PermitAll_Success() {
        // Verify @PermitAll works (no auth required)
        given()
                .accept("application/json")
                .when().get("/api/v1/system/metadata")
                .then()
                .statusCode(200)
                .contentType("application/json")
                .body("data", notNullValue())
                .body("data.version", notNullValue())
                .body("data.environment", notNullValue())
                .body("data.status", equalTo("ACTIVE_EVOLUTION"))
                .body("meta", notNullValue());
    }

    @Test
    void releaseDateIsTheOneOfTheRunningVersion() {
        String expected = releaseDates.of(version).map(LocalDate::toString).orElse(null);

        given()
                .accept("application/json")
                .when().get("/api/v1/system/metadata")
                .then()
                .statusCode(200)
                .body("data.releaseDate", equalTo(expected));
    }
}
