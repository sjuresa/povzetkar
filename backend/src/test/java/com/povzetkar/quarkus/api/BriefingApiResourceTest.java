package com.povzetkar.quarkus.api;

import com.povzetkar.quarkus.builder.BriefingBuilder;
import com.povzetkar.quarkus.builder.ContentSourceBuilder;
import com.povzetkar.quarkus.builder.SummaryBuilder;
import com.povzetkar.quarkus.builder.TopicBuilder;
import com.povzetkar.quarkus.builder.UserBuilder;
import com.povzetkar.quarkus.builder.YouTubeVideoBuilder;
import com.povzetkar.quarkus.model.Briefing;
import com.povzetkar.quarkus.model.ContentItem;
import com.povzetkar.quarkus.model.ContentSource;
import com.povzetkar.quarkus.model.Summary;
import com.povzetkar.quarkus.model.Topic;
import com.povzetkar.quarkus.model.User;
import com.povzetkar.quarkus.model.YouTubeVideo;
import com.povzetkar.quarkus.test.util.QueryCountAssert;
import io.quarkus.test.junit.QuarkusTest;
import io.quarkus.test.security.TestSecurity;
import jakarta.inject.Inject;
import jakarta.transaction.Transactional;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;

import java.util.Set;

import static org.hamcrest.Matchers.*;
import static io.restassured.RestAssured.given;

@QuarkusTest
class BriefingApiResourceTest {

    @Inject
    QueryCountAssert queryCountAssert;

    User testUser;
    Topic testTopic;
    Briefing testBriefing;

    @BeforeEach
    @Transactional
    void setup() {
        testUser = UserBuilder.aUser()
                .withEmail("test@example.com")
                .withUsername("testuser")
                .build();
        testUser.persistAndFlush();

        testTopic = TopicBuilder.aTopic()
                .withName("AI News")
                .withUser(testUser)
                .build();
        testTopic.persistAndFlush();

        ContentSource source = ContentSourceBuilder.aContentSource()
                .withName("AI Channel")
                .withTopics(Set.of(testTopic))
                .build();
        source.persistAndFlush();

        YouTubeVideo video = YouTubeVideoBuilder.aYouTubeVideo()
                .withTitle("AI Breakthrough")
                .withContentSource(source)
                .build();
        video.persistAndFlush();

        Summary summary = SummaryBuilder.aSummary()
                .withContentItem(video)
                .withSummaryText("AI is great\n\n### Main Topics Discussed\n* Full markdown text here.")
                .build();
        summary.persistAndFlush();

        testBriefing = BriefingBuilder.aBriefing()
                .withTopic(testTopic)
                .withTitle("Weekly AI Update")
                .withMetaSummary("Summary of everything\n\n### 1. Major Themes and Developments\n* Theme")
                .withSummaries(Set.of(summary))
                .build();
        testBriefing.persistAndFlush();
    }

    @AfterEach
    @Transactional
    void teardown() {
        Briefing.deleteAll();
        Summary.deleteAll();
        ContentItem.deleteAll();
        ContentSource.deleteAll();
        Topic.deleteAll();
        User.deleteAll();
    }

    @Test
    @TestSecurity(user = "testuser", roles = { "user", "BRIEFING_VIEW" })
    void testGetBriefings() {
        given()
                .queryParam("topicId", testTopic.id)
                .when().get("/api/v1/briefings")
                .then()
                .statusCode(200)
                .body("meta.pagination.totalElements", equalTo(1))
                .body("data[0].title", equalTo("Weekly AI Update"))
                .body("data[0].topicName", equalTo("AI News"));
    }

    @Test
    @TestSecurity(user = "testuser", roles = { "user", "BRIEFING_VIEW" })
    void testNPlusOneOptimization() {
        // 0. Warm-up calls to initialize caches (Flyway, Auth, Hibernate) and stabilize metrics
        for (int i = 0; i < 3; i++) {
            given()
                    .queryParam("startDate", java.time.LocalDate.now().toString())
                    .when().get("/api/v1/briefings")
                    .then().statusCode(200);
        }

        // 1. Measure baseline with 1 briefing (created in setup)
        queryCountAssert.reset();
        given()
                .queryParam("startDate", java.time.LocalDate.now().toString())
                .when().get("/api/v1/briefings")
                .then()
                .statusCode(200)
                .body("data", hasSize(1));
        
        long baseline = queryCountAssert.getActualCount();

        // 2. Seed 5 additional briefings
        io.quarkus.narayana.jta.QuarkusTransaction.requiringNew().run(() -> {
            for (int i = 0; i < 5; i++) {
                BriefingBuilder.aBriefing()
                        .withTopic(testTopic)
                        .withTitle("Optimization Test " + i)
                        .withMetaSummary("Summary " + i)
                        .withBriefingDate(java.time.LocalDate.now().minusDays(i + 1))
                        .build()
                        .persistAndFlush();
            }
        });

        // 3. Measure again with 6 briefings
        queryCountAssert.reset();
        given()
                .queryParam("startDate", java.time.LocalDate.now().minusDays(10).toString())
                .when().get("/api/v1/briefings")
                .then()
                .statusCode(200)
                .body("data", hasSize(6));

        // Assert the count remains identical to the baseline (Delta = 0)
        // Mathematically proving O(1) complexity regardless of record count.
        queryCountAssert.assertCount((int) baseline);
    }

    @Test
    @TestSecurity(user = "testuser", roles = { "user", "BRIEFING_VIEW" })
    void testGetBriefingById() {
        given()
                .when().get("/api/v1/briefings/" + testBriefing.id)
                .then()
                .statusCode(200)
                .body("data.title", equalTo("Weekly AI Update"))
                .body("data.metaSummary", containsString("Summary of everything"))
                .body("data.summaries", hasSize(1))
                .body("data.summaries[0].summaryText", containsString("Full markdown text here."))
                .body("data.summaries[0].contentItem.title", equalTo("AI Breakthrough"))
                .body("data.summaries[0].contentItem.durationSeconds", is(600)); // Default 10 mins in builder
    }

    @Test
    @TestSecurity(user = "testuser", roles = { "user" })
    void testGetBriefingsForbidden() {
        given()
                .when().get("/api/v1/briefings")
                .then()
                .statusCode(403);
    }

    @Test
    @TestSecurity(user = "testuser", roles = { "user", "BRIEFING_VIEW" })
    void testGetBriefingsWithSearchFilter() {
        given()
                .queryParam("search", "Weekly")
                .when().get("/api/v1/briefings")
                .then()
                .statusCode(200)
                .body("meta.pagination.totalElements", equalTo(1))
                .body("data[0].title", equalTo("Weekly AI Update"));
    }

    @Test
    @TestSecurity(user = "testuser", roles = { "user", "BRIEFING_VIEW" })
    void testGetBriefingsWithSearchNoResults() {
        given()
                .queryParam("search", "nonexistent-keyword-xyz")
                .when().get("/api/v1/briefings")
                .then()
                .statusCode(200)
                .body("meta.pagination.totalElements", equalTo(0))
                .body("data", hasSize(0));
    }

    @Test
    @TestSecurity(user = "testuser", roles = { "user", "BRIEFING_VIEW" })
    void testGetBriefingsWithSourceIdFilter() {
        // Get the source ID from the test setup (first source persisted)
        ContentSource source = ContentSource.<ContentSource>findAll().firstResult();

        given()
                .queryParam("sourceId", source.id)
                .when().get("/api/v1/briefings")
                .then()
                .statusCode(200)
                .body("meta.pagination.totalElements", equalTo(1))
                .body("data[0].title", equalTo("Weekly AI Update"));
    }

    @Test
    @TestSecurity(user = "testuser", roles = { "user", "BRIEFING_VIEW" })
    void testGetBriefingsWithSourceIdNoResults() {
        given()
                .queryParam("sourceId", 999999)
                .when().get("/api/v1/briefings")
                .then()
                .statusCode(200)
                .body("meta.pagination.totalElements", equalTo(0))
                .body("data", hasSize(0));
    }

    @Test
    @TestSecurity(user = "testuser", roles = { "user", "BRIEFING_VIEW" })
    void testShareBriefing() {
        // Reset UUID
        given()
                .contentType(io.restassured.http.ContentType.JSON)
                .when().post("/api/v1/briefings/" + testBriefing.id + "/unshare")
                .then()
                .statusCode(204);

        // Share it
        String uuid = given()
                .contentType(io.restassured.http.ContentType.JSON)
                .when().post("/api/v1/briefings/" + testBriefing.id + "/share")
                .then()
                .statusCode(200)
                .extract().path("data");

        given()
                .when().get("/api/v1/public/resolve/" + uuid)
                .then()
                .statusCode(200)
                .body("data.type", equalTo("BRIEFING"))
                .body("data.data.title", equalTo("Weekly AI Update"));
    }

    @Test
    @TestSecurity(user = "testuser", roles = { "user", "BRIEFING_VIEW" })
    void testUnshareBriefing() {
        // Share it first
        String uuid = given()
                .contentType(io.restassured.http.ContentType.JSON)
                .when().post("/api/v1/briefings/" + testBriefing.id + "/share")
                .then()
                .statusCode(200)
                .extract().path("data");

        // Unshare it
        given()
                .contentType(io.restassured.http.ContentType.JSON)
                .when().post("/api/v1/briefings/" + testBriefing.id + "/unshare")
                .then()
                .statusCode(204);

        // Verify public API returns 404
        given()
                .when().get("/api/v1/public/resolve/" + uuid)
                .then()
                .statusCode(404);
    }
}
