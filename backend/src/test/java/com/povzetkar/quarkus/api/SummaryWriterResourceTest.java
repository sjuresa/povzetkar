package com.povzetkar.quarkus.api;

import com.povzetkar.quarkus.builder.ContentSourceBuilder;
import com.povzetkar.quarkus.builder.TopicBuilder;
import com.povzetkar.quarkus.builder.UserBuilder;
import com.povzetkar.quarkus.builder.YouTubeVideoBuilder;
import com.povzetkar.quarkus.model.ContentItem;
import com.povzetkar.quarkus.model.ContentProcessingError;
import com.povzetkar.quarkus.model.ContentSource;
import com.povzetkar.quarkus.model.JobExecutionAudit;
import com.povzetkar.quarkus.model.ProcessingStatus;
import com.povzetkar.quarkus.model.Summary;
import com.povzetkar.quarkus.model.Topic;
import com.povzetkar.quarkus.model.User;
import com.povzetkar.quarkus.model.YouTubeVideo;
import com.povzetkar.quarkus.service.SummaryWriterService;
import com.povzetkar.quarkus.service.embedding.OllamaEmbeddingClient;
import io.quarkus.narayana.jta.QuarkusTransaction;
import io.quarkus.test.InjectMock;
import io.quarkus.test.junit.QuarkusTest;
import io.restassured.http.ContentType;
import io.restassured.response.ValidatableResponse;
import jakarta.inject.Inject;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;

import java.time.Instant;
import java.time.LocalDate;
import java.util.List;
import java.util.Map;
import java.util.UUID;

import static io.restassured.RestAssured.given;
import static org.assertj.core.api.Assertions.assertThat;
import static org.hamcrest.Matchers.containsString;
import static org.hamcrest.Matchers.equalTo;
import static org.hamcrest.Matchers.hasSize;
import static org.hamcrest.Matchers.nullValue;

/** The summary writer API (POV-255) against the real database, with the %test writer key. */
@QuarkusTest
class SummaryWriterResourceTest {

    static final String HEADER = "X-Summary-Writer-Key";
    /** Must match %test.povzetkar.summary-writer.key in application.properties. */
    static final String KEY = "test-writer-key-7d1e9a40c3b25f68";
    /** Must match %test.povzetkar.summary-writer.key-user-email; the username differs on purpose. */
    static final String WRITER_EMAIL = "writer@test.local";

    private static final Instant PUBLISHED = Instant.parse("2026-12-23T22:30:00Z");

    @InjectMock
    OllamaEmbeddingClient embeddingClient;

    @Inject
    SummaryWriterService service;

    YouTubeVideo waitingPending;
    YouTubeVideo waitingRetry;
    YouTubeVideo noTranscript;
    YouTubeVideo blankTranscript;
    YouTubeVideo completed;
    YouTubeVideo failed;
    YouTubeVideo foreign;

    @BeforeEach
    void setUp() {
        QuarkusTransaction.requiringNew().run(() -> {
            User writer = UserBuilder.aUser().withEmail(WRITER_EMAIL).withUsername("writer-login").build();
            writer.persist();
            User other = UserBuilder.aUser().build();
            other.persist();
            ContentSource mine = ContentSourceBuilder.aContentSource().withName("Writer channel").build();
            mine.persist();
            ContentSource theirs = ContentSourceBuilder.aContentSource().withName("Other channel").build();
            theirs.persist();
            topic(writer, "Writer topic A", mine);
            topic(writer, "Writer topic B", mine); // the same source in two topics: listed once
            topic(other, "Other topic", theirs);

            waitingPending = video(mine, ProcessingStatus.PENDING, "transcript one");
            waitingRetry = video(mine, ProcessingStatus.RETRY_LATER, "transcript two");
            waitingRetry.errorCode = ContentProcessingError.RATE_LIMIT_EXCEEDED.name();
            noTranscript = video(mine, ProcessingStatus.PENDING, null);
            blankTranscript = video(mine, ProcessingStatus.PENDING, "   ");
            completed = video(mine, ProcessingStatus.COMPLETED, "transcript done");
            new Summary("done", completed, LocalDate.of(2026, 12, 1)).persist();
            failed = video(mine, ProcessingStatus.FAILED, "transcript failed");
            foreign = video(theirs, ProcessingStatus.PENDING, "foreign transcript");
        });
    }

    @AfterEach
    void tearDown() {
        QuarkusTransaction.requiringNew().run(() -> {
            JobExecutionAudit.deleteAll();
            Summary.deleteAll();
            ContentItem.deleteAll();
            Topic.<Topic>listAll().forEach(t -> t.contentSources.clear());
            Topic.deleteAll();
            ContentSource.deleteAll();
            User.deleteAll();
        });
    }

    private static void topic(User user, String name, ContentSource source) {
        Topic topic = TopicBuilder.aTopic().withName(name).withUser(user).build();
        topic.contentSources.add(source);
        topic.persist();
    }

    private static void disabledTopic(User user, String name, Long sourceId) {
        disabledTopic(user, name, ContentSource.<ContentSource>findById(sourceId));
    }

    private static void disabledTopic(User user, String name, ContentSource source) {
        Topic topic = TopicBuilder.aTopic().withName(name).withUser(user).disabled().build();
        topic.contentSources.add(source);
        topic.persist();
    }

    private static YouTubeVideo video(ContentSource source, ProcessingStatus status, String transcript) {
        YouTubeVideo video = YouTubeVideoBuilder.aYouTubeVideo()
                .withVideoId("sw-" + UUID.randomUUID())
                .withTitle("Video " + status)
                .withContentSource(source)
                .withProcessingStatus(status)
                .withPublishedAt(PUBLISHED)
                .build();
        video.transcript = transcript;
        video.persist();
        return video;
    }

    private static ValidatableResponse list(String query) {
        return given().redirects().follow(false).header(HEADER, KEY)
                .when().get("/api/v1/summary-writer/videos" + query).then();
    }

    private static ValidatableResponse store(Long id, Map<String, Object> body) {
        return given().redirects().follow(false).header(HEADER, KEY).contentType(ContentType.JSON).body(body)
                .when().put("/api/v1/summary-writer/videos/" + id + "/summary").then();
    }

    private static Map<String, Object> summaryBody(String text) {
        return Map.of("summary", text, "provider", "claude-cli", "model", "test-model");
    }

    private static ValidatableResponse fail(Long id, String reason) {
        return given().redirects().follow(false).header(HEADER, KEY).contentType(ContentType.JSON)
                .body(Map.of("reason", reason))
                .when().post("/api/v1/summary-writer/videos/" + id + "/failure").then();
    }

    private static YouTubeVideo reload(YouTubeVideo video) {
        return QuarkusTransaction.requiringNew().call(() -> YouTubeVideo.findById(video.id));
    }

    // --- work list ---

    @Test
    void listsOnlyWaitingVideosOfTheKeyUserOnceEachOldestFirst() {
        list("").statusCode(200)
                .body("data.items.id", equalTo(List.of(waitingPending.id.intValue(), waitingRetry.id.intValue())))
                .body("data.items[0].videoId", equalTo(waitingPending.videoId))
                .body("data.items[0].prompt", containsString("transcript one"))
                .body("data.nextAfter", nullValue());
    }

    @Test
    void pagesWithTheCursor() {
        list("?limit=1").statusCode(200)
                .body("data.items", hasSize(1))
                .body("data.items[0].id", equalTo(waitingPending.id.intValue()))
                .body("data.nextAfter", equalTo(waitingPending.id.intValue()));
        list("?limit=1&after=" + waitingPending.id).statusCode(200)
                .body("data.items[0].id", equalTo(waitingRetry.id.intValue()));
        list("?limit=2&after=" + waitingRetry.id).statusCode(200).body("data.items", hasSize(0));
    }

    @Test
    void refusesALimitAboveTheBatchCapOrInvalidValues() {
        list("?limit=21").statusCode(400);
        list("?limit=0").statusCode(400);
        list("?limit=x").statusCode(400);
        list("?after=-1").statusCode(400);
    }

    // --- disabled topics (POV-259) ---

    @Test
    void videosOfOnlyDisabledTopicsDoNotWaitForTheWriter() {
        YouTubeVideo off = QuarkusTransaction.requiringNew().call(() -> {
            ContentSource source = ContentSourceBuilder.aContentSource().withName("Switched off channel").build();
            source.persist();
            disabledTopic(User.find("email", WRITER_EMAIL).firstResult(), "Writer topic off", source);
            return video(source, ProcessingStatus.PENDING, "transcript off");
        });

        list("").body("data.items.id", equalTo(List.of(waitingPending.id.intValue(), waitingRetry.id.intValue())));
        assertThat(service.waitingStats().count()).isEqualTo(2);
        store(off.id, summaryBody("x")).statusCode(409)
                .body("error.errorCode", equalTo(SummaryWriterService.CODE_NOT_WAITING));
        fail(off.id, "x").statusCode(409);
        assertThat(reload(off).processingStatus).isEqualTo(ProcessingStatus.PENDING);
    }

    @Test
    void aSourceThatIsAlsoInAnEnabledTopicStillWaits() {
        QuarkusTransaction.requiringNew().run(() -> disabledTopic(User.find("email", WRITER_EMAIL).firstResult(),
                "Writer topic off", waitingPending.contentSource.id));

        list("").body("data.items.id", equalTo(List.of(waitingPending.id.intValue(), waitingRetry.id.intValue())));
    }

    // --- store ---

    @Test
    void storeCompletesTheVideoDatedAsTheScheduledRunWould() {
        store(waitingRetry.id, summaryBody("the summary")).statusCode(201);

        YouTubeVideo loaded = reload(waitingRetry);
        assertThat(loaded.processingStatus).isEqualTo(ProcessingStatus.COMPLETED);
        assertThat(loaded.errorCode).isNull();
        Summary summary = QuarkusTransaction.requiringNew().call(() -> Summary.findByContentId(waitingRetry.id));
        assertThat(summary.summaryText).isEqualTo("the summary");
        // published 2026-12-23 (UTC): yesterday or earlier, so dated yesterday — the briefing the run still builds
        assertThat(summary.briefingDate).isEqualTo(LocalDate.now().minusDays(1));
        list("").body("data.items.id", equalTo(List.of(waitingPending.id.intValue())));
    }

    @Test
    void secondStoreIsAConflictAndChangesNothing() {
        store(waitingPending.id, summaryBody("first")).statusCode(201);

        store(waitingPending.id, summaryBody("second")).statusCode(409)
                .body("error.errorCode", equalTo(SummaryWriterService.CODE_SUMMARY_EXISTS));

        assertThat(QuarkusTransaction.requiringNew().call(() -> Summary.findByContentId(waitingPending.id)).summaryText)
                .isEqualTo("first");
    }

    @Test
    void storeIsRefusedForVideosThatDoNotWaitOrAreNotTheKeyUsers() {
        store(failed.id, summaryBody("x")).statusCode(409)
                .body("error.errorCode", equalTo(SummaryWriterService.CODE_NOT_WAITING));
        store(noTranscript.id, summaryBody("x")).statusCode(409);
        store(blankTranscript.id, summaryBody("x")).statusCode(409);
        store(completed.id, summaryBody("x")).statusCode(409);
        store(foreign.id, summaryBody("x")).statusCode(404);
        store(999_999_999L, summaryBody("x")).statusCode(404);

        assertThat(reload(failed).processingStatus).isEqualTo(ProcessingStatus.FAILED);
        assertThat(reload(foreign).processingStatus).isEqualTo(ProcessingStatus.PENDING);
        assertThat(QuarkusTransaction.requiringNew().call(() -> Summary.findByContentId(foreign.id))).isNull();
    }

    @Test
    void storeValidatesTheBody() {
        store(waitingPending.id, summaryBody(" ")).statusCode(400);
        store(waitingPending.id, summaryBody("x".repeat(64_001))).statusCode(400);
        store(waitingPending.id, Map.of("summary", "x", "provider", "", "model", "m")).statusCode(400);
        store(waitingPending.id, Map.of("summary", "x", "provider", "p", "model", "m".repeat(101))).statusCode(400);

        assertThat(reload(waitingPending).processingStatus).isEqualTo(ProcessingStatus.PENDING);
    }

    @Test
    void storeAcceptsTheLongestAllowedSummary() {
        store(waitingPending.id, summaryBody("x".repeat(64_000))).statusCode(201);
    }

    // --- failures ---

    @Test
    void failureMarksTheVideoFailedAtOnceAndTakesItOffTheList() {
        fail(waitingPending.id, "empty answer").statusCode(204);

        YouTubeVideo loaded = reload(waitingPending);
        assertThat(loaded.processingStatus).isEqualTo(ProcessingStatus.FAILED);
        assertThat(loaded.errorCode).isEqualTo(ContentProcessingError.SUMMARY_WRITER_FAILED.name());
        assertThat(loaded.errorMessage).isEqualTo("empty answer");
        list("").body("data.items.id", equalTo(List.of(waitingRetry.id.intValue())));
        fail(waitingPending.id, "again").statusCode(409);
    }

    @Test
    void failureIsRefusedForCompletedForeignOrBlankReason() {
        fail(completed.id, "x").statusCode(409);
        fail(foreign.id, "x").statusCode(404);
        fail(waitingPending.id, " ").statusCode(400);
        fail(waitingPending.id, "r".repeat(1_001)).statusCode(400);

        assertThat(reload(waitingPending).processingStatus).isEqualTo(ProcessingStatus.PENDING);
    }

    @Test
    void waitingStatsMatchTheList() {
        assertThat(service.waitingStats().count()).isEqualTo(2);
        assertThat(service.listWaiting(0, 20).items()).hasSize(2);
    }
}
