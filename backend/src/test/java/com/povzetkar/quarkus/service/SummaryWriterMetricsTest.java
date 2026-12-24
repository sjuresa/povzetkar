package com.povzetkar.quarkus.service;

import com.povzetkar.quarkus.builder.ContentSourceBuilder;
import com.povzetkar.quarkus.builder.TopicBuilder;
import com.povzetkar.quarkus.builder.UserBuilder;
import com.povzetkar.quarkus.builder.YouTubeVideoBuilder;
import com.povzetkar.quarkus.model.ContentItem;
import com.povzetkar.quarkus.model.ContentSource;
import com.povzetkar.quarkus.model.JobExecutionAudit;
import com.povzetkar.quarkus.model.ProcessingStatus;
import com.povzetkar.quarkus.model.Summary;
import com.povzetkar.quarkus.model.Topic;
import com.povzetkar.quarkus.model.User;
import com.povzetkar.quarkus.model.YouTubeVideo;
import io.micrometer.core.instrument.MeterRegistry;
import io.quarkus.narayana.jta.QuarkusTransaction;
import io.quarkus.test.junit.QuarkusTest;
import jakarta.inject.Inject;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;

import java.time.Instant;
import java.time.LocalDate;
import java.time.temporal.ChronoUnit;
import java.util.UUID;

import static org.assertj.core.api.Assertions.assertThat;

/** The waiting gauges of the summary writer (POV-255) against the real database. */
@QuarkusTest
class SummaryWriterMetricsTest {

    /** Must match %test.povzetkar.summary-writer.key-user-email. */
    private static final String WRITER_EMAIL = "writer@test.local";

    @Inject
    SummaryWriterMetrics metrics;

    @Inject
    MeterRegistry registry;

    private YouTubeVideo waiting;

    @BeforeEach
    void setUp() {
        QuarkusTransaction.requiringNew().run(() -> {
            User writer = UserBuilder.aUser().withEmail(WRITER_EMAIL).withUsername("writer-metrics").build();
            writer.persist();
            ContentSource source = ContentSourceBuilder.aContentSource().build();
            source.persist();
            Topic topic = TopicBuilder.aTopic().withName("Metrics topic").withUser(writer).build();
            topic.contentSources.add(source);
            topic.persist();
            // created_at is not updatable: set before the insert
            waiting = video(source, "waiting transcript", Instant.now().minus(2, ChronoUnit.HOURS));
            YouTubeVideo done = video(source, "done transcript", null);
            new Summary("done", done, LocalDate.of(2026, 12, 1)).persist();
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

    private static YouTubeVideo video(ContentSource source, String transcript, Instant createdAt) {
        YouTubeVideo video = YouTubeVideoBuilder.aYouTubeVideo()
                .withVideoId("swm-" + UUID.randomUUID())
                .withContentSource(source)
                .withProcessingStatus(ProcessingStatus.PENDING)
                .build();
        video.transcript = transcript;
        video.createdAt = createdAt;
        video.persist();
        return video;
    }

    @Test
    void countsWaitingVideosAndTheAgeOfTheOldest() {
        metrics.refresh();

        assertThat(metrics.awaiting()).isEqualTo(1);
        assertThat(metrics.oldestAgeSeconds()).isBetween(7_100L, 7_300L);
        assertThat(registry.get(SummaryWriterMetrics.AWAITING_METRIC).gauge().value()).isEqualTo(1.0);
        assertThat(registry.get(SummaryWriterMetrics.OLDEST_AGE_METRIC).gauge().value()).isGreaterThan(7_000.0);
    }

    @Test
    void nothingWaitingGivesZeroAndZero() {
        QuarkusTransaction.requiringNew().run(() ->
                new Summary("now done", YouTubeVideo.findById(waiting.id), LocalDate.of(2026, 12, 2)).persist());

        metrics.refresh();

        assertThat(metrics.awaiting()).isZero();
        assertThat(metrics.oldestAgeSeconds()).isZero();
    }

    @Test
    void missingKeyUserGivesZeroWithoutThrowing() {
        QuarkusTransaction.requiringNew().run(() ->
                User.update("email = ?1 where email = ?2", "renamed-writer@test.local", WRITER_EMAIL));

        metrics.refresh();

        assertThat(metrics.awaiting()).isZero();
        assertThat(metrics.oldestAgeSeconds()).isZero();
    }
}
