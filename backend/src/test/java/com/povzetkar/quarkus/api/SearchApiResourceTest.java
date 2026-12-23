package com.povzetkar.quarkus.api;

import com.povzetkar.quarkus.api.exception.BusinessRuleException;
import com.povzetkar.quarkus.builder.ContentSourceBuilder;
import com.povzetkar.quarkus.builder.TopicBuilder;
import com.povzetkar.quarkus.builder.UserBuilder;
import com.povzetkar.quarkus.builder.YouTubeVideoBuilder;
import com.povzetkar.quarkus.model.ContentScope;
import com.povzetkar.quarkus.model.ContentSource;
import com.povzetkar.quarkus.model.Summary;
import com.povzetkar.quarkus.model.User;
import com.povzetkar.quarkus.model.YouTubeVideo;
import com.povzetkar.quarkus.service.ContentSearchService;
import com.povzetkar.quarkus.service.UserContextService;
import io.quarkus.panache.mock.PanacheMock;
import io.quarkus.test.InjectMock;
import io.quarkus.test.junit.QuarkusTest;
import io.quarkus.test.security.TestSecurity;
import jakarta.ws.rs.core.Response;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.ValueSource;

import java.time.Duration;
import java.time.Instant;
import java.util.List;
import java.util.Optional;

import static io.restassured.RestAssured.given;
import static org.hamcrest.Matchers.equalTo;
import static org.hamcrest.Matchers.hasKey;
import static org.hamcrest.Matchers.hasSize;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.anyInt;
import static org.mockito.ArgumentMatchers.anyLong;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.verifyNoInteractions;
import static org.mockito.Mockito.when;

/** HTTP contract of {@code GET /api/v1/search} with the service mocked (QA rule 3). */
@QuarkusTest
class SearchApiResourceTest {

    private static final String PATH = "/api/v1/search";
    private static final User VIEWER = UserBuilder.aUser().withId(7L).build();
    private static final ContentScope SCOPE = ContentScope.of(VIEWER);

    @InjectMock
    ContentSearchService searchService;

    @InjectMock
    UserContextService userContextService;

    @BeforeEach
    void setUp() {
        PanacheMock.mock(ContentSource.class);
        when(userContextService.getContentScope()).thenReturn(Optional.of(SCOPE));
    }

    @Test
    @TestSecurity(user = "someone", roles = { "user", "CONTENT_ITEM_VIEW" })
    void returnsTheHitsInTheEnvelope() {
        ContentSource source = ContentSourceBuilder.aContentSource().build();
        YouTubeVideo video = YouTubeVideoBuilder.aYouTubeVideo()
                .withContentSource(source)
                .withTitle("Vectors")
                .withPublishedAt(Instant.parse("2026-05-10T12:00:00Z"))
                .withDuration(Duration.ofSeconds(90))
                .build();
        video.id = 11L;
        when(searchService.search(any(), any(), any(), anyInt()))
                .thenReturn(List.of(new ContentSearchService.Hit(video, "The overview.", 0.5,
                        List.of(new ContentSearchService.Passage("Said at one minute.", 61, 0.75)), 0.75)));

        given().queryParam("q", "vectors").when().get(PATH)
                .then().statusCode(200)
                .body("data", hasSize(1))
                .body("data[0].contentItemId", equalTo(11))
                .body("data[0].title", equalTo("Vectors"))
                .body("data[0].url", equalTo(video.sourceUrl))
                .body("data[0].authorName", equalTo("Default Author"))
                .body("data[0].platform", equalTo("YOUTUBE"))
                .body("data[0].publishedAt", equalTo("2026-05-10T12:00:00Z"))
                .body("data[0].durationSeconds", equalTo(90))
                .body("data[0].summaryOverview", equalTo("The overview."))
                .body("data[0].summaryScore", equalTo(0.5f))
                .body("data[0].passages", hasSize(1))
                .body("data[0].passages[0].text", equalTo("Said at one minute."))
                .body("data[0].passages[0].startSeconds", equalTo(61))
                .body("data[0].passages[0].url", equalTo(video.sourceUrl + "&t=61s"))
                .body("data[0].passages[0].score", equalTo(0.75f))
                .body("data[0].score", equalTo(0.75f));

        verify(searchService).search("vectors", SCOPE, new Summary.SearchFilter(null, null, null, null), 10);
    }

    @Test
    @TestSecurity(user = "someone", roles = { "user", "CONTENT_ITEM_VIEW" })
    void aVideoWithoutSummaryHasNullOverviewAndScoreAndOneWithoutPassagesAnEmptyList() {
        ContentSource source = ContentSourceBuilder.aContentSource().build();
        YouTubeVideo noSummary = YouTubeVideoBuilder.aYouTubeVideo().withContentSource(source).withVideoId("a1").build();
        noSummary.id = 12L;
        YouTubeVideo noPassages = YouTubeVideoBuilder.aYouTubeVideo().withContentSource(source).withVideoId("b2").build();
        noPassages.id = 13L;
        when(searchService.search(any(), any(), any(), anyInt())).thenReturn(List.of(
                new ContentSearchService.Hit(noSummary, null, null,
                        List.of(new ContentSearchService.Passage("Words.", 0, 0.5)), 0.5),
                new ContentSearchService.Hit(noPassages, "Overview.", 0.25, List.of(), 0.25)));

        given().queryParam("q", "vectors").when().get(PATH)
                .then().statusCode(200)
                .body("data[0]", hasKey("summaryOverview"))
                .body("data[0].summaryOverview", equalTo(null))
                .body("data[0]", hasKey("summaryScore"))
                .body("data[0].summaryScore", equalTo(null))
                .body("data[0].passages[0].url", equalTo(noSummary.sourceUrl + "&t=0s"))
                .body("data[1].summaryOverview", equalTo("Overview."))
                .body("data[1].passages", hasSize(0));
    }

    @Test
    @TestSecurity(user = "someone", roles = { "user", "CONTENT_ITEM_VIEW" })
    void passesLimitAndInclusiveUtcDatesToTheService() {
        given().queryParam("q", "vectors").queryParam("limit", "50")
                .queryParam("publishedFrom", "2026-05-01").queryParam("publishedTo", "2026-05-01")
                .when().get(PATH)
                .then().statusCode(200);

        verify(searchService).search("vectors", SCOPE, new Summary.SearchFilter(null, null,
                Instant.parse("2026-05-01T00:00:00Z"), Instant.parse("2026-05-02T00:00:00Z")), 50);
    }

    @ParameterizedTest
    @ValueSource(strings = {
            "q=", "q=%20%20", "q=a&limit=0", "q=a&limit=51", "q=a&limit=ten",
            "q=a&publishedFrom=yesterday", "q=a&publishedTo=2026-02-30", "q=a&publishedTo=%2B999999999-12-31",
            "q=a&publishedFrom=2026-05-02&publishedTo=2026-05-01"})
    @TestSecurity(user = "someone", roles = { "user", "CONTENT_ITEM_VIEW" })
    void invalidInputIsABadRequest(String query) {
        given().urlEncodingEnabled(false).when().get(PATH + "?" + query)
                .then().statusCode(400);

        verifyNoInteractions(searchService);
    }

    @Test
    @TestSecurity(user = "someone", roles = { "user", "CONTENT_ITEM_VIEW" })
    void aMissingQueryIsABadRequest() {
        given().when().get(PATH).then().statusCode(400);

        verifyNoInteractions(searchService);
    }

    @Test
    @TestSecurity(user = "someone", roles = { "user", "CONTENT_ITEM_VIEW" })
    void aTooLongQueryIsABadRequest() {
        given().queryParam("q", "a".repeat(501)).when().get(PATH).then().statusCode(400);
        given().queryParam("q", "a".repeat(500)).when().get(PATH).then().statusCode(200);
    }

    @Test
    @TestSecurity(user = "someone", roles = { "user", "CONTENT_ITEM_VIEW" })
    void aSourceOutsideTheScopeIsNotFound() {
        when(ContentSource.findVisibleById(anyLong(), any())).thenReturn(Optional.empty());

        given().queryParam("q", "a").queryParam("sourceId", 5).when().get(PATH).then().statusCode(404);

        PanacheMock.verify(ContentSource.class).findVisibleById(5L, SCOPE);
        verifyNoInteractions(searchService);
    }

    @Test
    @TestSecurity(user = "someone", roles = { "user", "CONTENT_ITEM_VIEW" })
    void aTopicOutsideTheScopeIsNotFound() {
        when(userContextService.findOwnedTopic(8L)).thenReturn(Optional.empty());

        given().queryParam("q", "a").queryParam("topicId", 8).when().get(PATH).then().statusCode(404);

        verify(userContextService).findOwnedTopic(8L);
        verifyNoInteractions(searchService);
    }

    @Test
    @TestSecurity(user = "someone", roles = { "user", "CONTENT_ITEM_VIEW" })
    void anOwnedTopicIsPassedToTheService() {
        when(userContextService.findOwnedTopic(8L))
                .thenReturn(Optional.of(TopicBuilder.aTopic().withId(8L).withUser(VIEWER).build()));

        given().queryParam("q", "a").queryParam("topicId", 8).when().get(PATH).then().statusCode(200);

        verify(searchService).search("a", SCOPE, new Summary.SearchFilter(null, 8L, null, null), 10);
    }

    @Test
    @TestSecurity(user = "someone", roles = { "user", "CONTENT_ITEM_VIEW" })
    void anUnavailableSearchAnswers503WithItsCode() {
        when(searchService.search(any(), any(), any(), anyInt())).thenThrow(new BusinessRuleException(
                Response.Status.SERVICE_UNAVAILABLE, "SEARCH_UNAVAILABLE", "Semantic search is temporarily unavailable."));

        given().queryParam("q", "a").when().get(PATH)
                .then().statusCode(503)
                .body("error.errorCode", equalTo("SEARCH_UNAVAILABLE"));
    }

    @Test
    @TestSecurity(user = "someone", roles = { "user" })
    void aCallerWithoutTheViewPermissionIsForbidden() {
        given().queryParam("q", "a").when().get(PATH).then().statusCode(403);
    }

    @Test
    void anUnauthenticatedXhrIsUnauthorized() {
        given().redirects().follow(false).header("X-Requested-With", "XMLHttpRequest")
                .queryParam("q", "a").when().get(PATH).then().statusCode(401);
    }

    @Test
    void aWrongApiKeyIsUnauthorized() {
        given().redirects().follow(false).header("X-API-Key", "wrong-key")
                .queryParam("q", "a").when().get(PATH).then().statusCode(401);
    }
}
