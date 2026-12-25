package com.povzetkar.quarkus.service;

import com.google.genai.types.Content;
import com.povzetkar.quarkus.model.ContentProcessingError;
import com.povzetkar.quarkus.model.JobExecutionAudit;
import com.povzetkar.quarkus.model.ProcessingStatus;
import com.povzetkar.quarkus.model.Summary;
import com.povzetkar.quarkus.model.YouTubeVideo;
import io.quarkus.narayana.jta.QuarkusTransaction;
import io.quarkus.narayana.jta.TransactionRunnerOptions;
import io.quarkus.panache.mock.PanacheMock;
import io.quarkus.test.InjectMock;
import io.quarkus.test.junit.QuarkusTest;
import jakarta.inject.Inject;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.mockito.MockedStatic;
import org.mockito.Mockito;

import java.time.Clock;
import java.time.Duration;
import java.time.Instant;
import java.time.LocalDate;
import java.util.concurrent.Callable;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.anyLong;
import static org.mockito.ArgumentMatchers.anyString;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.Mockito.doAnswer;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.mockStatic;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verifyNoInteractions;
import static org.mockito.Mockito.when;

/**
 * POV-255: with Gemini summaries off the strategy stores the transcript and leaves the video waiting ({@code PENDING})
 * for the local summary writer; no Gemini call is made.
 */
@QuarkusTest
class YouTubeSummarizationStrategyGeminiOffTest {

    @InjectMock
    ContentCreationService contentCreationService;

    @InjectMock
    VideoSummaryService videoSummaryService;

    @Inject
    TranscriptRetryPolicy retryPolicy;

    @Inject
    Clock clock;

    private YouTubeSummarizationStrategy strategy;
    private YouTubeVideo video;
    private YouTubeVideo row;
    /** What the row-level re-check finds after the first summary check; {@code null} = still no summary. */
    private Summary storedMeanwhile;
    private final ProcessingContext run = ProcessingContext.automatic(Instant.now(), Duration.ofMinutes(15));

    @BeforeEach
    void setUp() {
        strategy = new YouTubeSummarizationStrategy(contentCreationService, videoSummaryService, retryPolicy, clock, false);
        video = video();
        row = video();
    }

    private static YouTubeVideo video() {
        YouTubeVideo v = new YouTubeVideo();
        v.id = 7L;
        v.videoId = "gemini-off";
        v.title = "Waiting video";
        return v;
    }

    private boolean summarize(MockedStatic<QuarkusTransaction> tx, ProcessingContext context, String fetchedTranscript) {
        TransactionRunnerOptions runner = mock(TransactionRunnerOptions.class);
        tx.when(QuarkusTransaction::requiringNew).thenReturn(runner);
        when(runner.call(any(Callable.class))).thenAnswer(i -> ((Callable<?>) i.getArgument(0)).call());
        doAnswer(i -> {
            ((Runnable) i.getArgument(0)).run();
            return null;
        }).when(runner).run(any(Runnable.class));
        PanacheMock.mock(Summary.class);
        PanacheMock.mock(YouTubeVideo.class);
        Mockito.when(Summary.findByContentId(7L)).thenReturn(null, storedMeanwhile);
        Mockito.when(YouTubeVideo.findById(7L)).thenReturn(row);
        when(contentCreationService.createContentForVideo(eq(video), any(ProcessingContext.class))).thenAnswer(i -> {
            video.transcript = fetchedTranscript;
            return mock(Content.class);
        });
        return strategy.summarize(null, video, LocalDate.now(), context);
    }

    @Test
    void transcriptFetched_videoWaitsForTheWriter_noGeminiCall() {
        try (MockedStatic<QuarkusTransaction> tx = mockStatic(QuarkusTransaction.class);
             MockedStatic<JobExecutionAudit> audit = mockStatic(JobExecutionAudit.class)) {
            row.processingStatus = ProcessingStatus.RETRY_LATER;
            row.errorCode = ContentProcessingError.TRANSCRIPT_UNAVAILABLE.name();
            row.errorMessage = "attempt 2 of 7";
            row.nextTranscriptAttemptAt = Instant.now();
            row.transcriptAttempts = 2;

            assertFalse(summarize(tx, run, "the transcript"));

            assertEquals(ProcessingStatus.PENDING, row.processingStatus);
            assertEquals("the transcript", row.transcript);
            assertNull(row.errorCode);
            assertNull(row.errorMessage);
            assertNull(row.nextTranscriptAttemptAt);
            assertEquals(2, row.transcriptAttempts, "transcript attempt counter is kept");
            assertEquals(1, run.awaitingSummary());
            assertEquals(0, run.skippedItems());
            verifyNoInteractions(videoSummaryService);
            audit.verify(() -> JobExecutionAudit.logItem(eq(7L), anyString(), eq(ProcessingStatus.PENDING),
                    eq("Transcript stored; waiting for a summary")));
        }
    }

    /** A fresh video starts PENDING with no errors: storing its first transcript is still audited once. */
    @Test
    void freshPendingVideo_firstTranscriptStored_auditedOnce() {
        try (MockedStatic<QuarkusTransaction> tx = mockStatic(QuarkusTransaction.class);
             MockedStatic<JobExecutionAudit> audit = mockStatic(JobExecutionAudit.class)) {
            row.processingStatus = ProcessingStatus.PENDING;

            assertFalse(summarize(tx, run, "the transcript"));

            assertEquals(ProcessingStatus.PENDING, row.processingStatus);
            assertEquals("the transcript", row.transcript);
            assertEquals(1, run.awaitingSummary());
            verifyNoInteractions(videoSummaryService);
            audit.verify(() -> JobExecutionAudit.logItem(eq(7L), anyString(), eq(ProcessingStatus.PENDING),
                    eq("Transcript stored; waiting for a summary")), Mockito.times(1));
        }
    }

    @Test
    void storedTranscript_alreadyWaiting_automaticRunWritesNothing() {
        try (MockedStatic<QuarkusTransaction> tx = mockStatic(QuarkusTransaction.class);
             MockedStatic<JobExecutionAudit> audit = mockStatic(JobExecutionAudit.class)) {
            row.processingStatus = ProcessingStatus.PENDING;
            row.transcript = "stored";

            assertFalse(summarize(tx, run, "stored"));

            assertEquals(ProcessingStatus.PENDING, row.processingStatus);
            assertEquals(1, run.awaitingSummary());
            verifyNoInteractions(videoSummaryService);
            audit.verify(() -> JobExecutionAudit.logItem(anyLong(), anyString(), any(), anyString()), never());
        }
    }

    @Test
    void manualTriggerOnFailedVideo_putsItBack() {
        try (MockedStatic<QuarkusTransaction> tx = mockStatic(QuarkusTransaction.class);
             MockedStatic<JobExecutionAudit> audit = mockStatic(JobExecutionAudit.class)) {
            row.processingStatus = ProcessingStatus.FAILED;
            row.errorCode = "SUMMARY_WRITER_FAILED";
            row.errorMessage = "timeout";
            row.transcript = "stored";
            ProcessingContext manual = ProcessingContext.manualItem();

            assertFalse(summarize(tx, manual, "stored"));

            assertEquals(ProcessingStatus.PENDING, row.processingStatus);
            assertNull(row.errorCode);
            assertEquals(1, manual.awaitingSummary());
            audit.verify(() -> JobExecutionAudit.logItem(eq(7L), anyString(), eq(ProcessingStatus.PENDING), anyString()));
        }
    }

    /** The writer reported the video while an automatic run was working through its list: the report stands. */
    @Test
    void automaticRun_videoReportedFailedMeanwhile_leftAsIs() {
        try (MockedStatic<QuarkusTransaction> tx = mockStatic(QuarkusTransaction.class);
             MockedStatic<JobExecutionAudit> audit = mockStatic(JobExecutionAudit.class)) {
            row.processingStatus = ProcessingStatus.FAILED;
            row.errorCode = ContentProcessingError.SUMMARY_WRITER_FAILED.name();
            row.transcript = "stored";

            assertFalse(summarize(tx, run, "stored"));

            assertEquals(ProcessingStatus.FAILED, row.processingStatus);
            assertEquals(ContentProcessingError.SUMMARY_WRITER_FAILED.name(), row.errorCode);
            assertEquals(0, run.awaitingSummary());
            audit.verify(() -> JobExecutionAudit.logItem(anyLong(), anyString(), any(), anyString()), never());
        }
    }

    /** The writer stored a summary between the first check and the marking: the video stays COMPLETED. */
    @Test
    void summaryStoredMeanwhile_videoStaysCompleted() {
        try (MockedStatic<QuarkusTransaction> tx = mockStatic(QuarkusTransaction.class);
             MockedStatic<JobExecutionAudit> audit = mockStatic(JobExecutionAudit.class)) {
            row.processingStatus = ProcessingStatus.COMPLETED;
            row.transcript = "stored";
            storedMeanwhile = new Summary();
            ProcessingContext manual = ProcessingContext.manualItem();

            assertFalse(summarize(tx, manual, "stored"));

            assertEquals(ProcessingStatus.COMPLETED, row.processingStatus);
            assertEquals(0, manual.awaitingSummary());
            audit.verify(() -> JobExecutionAudit.logItem(anyLong(), anyString(), any(), anyString()), never());
        }
    }

    @Test
    void transcriptStoreFailedEarlier_markingStoresIt() {
        try (MockedStatic<QuarkusTransaction> tx = mockStatic(QuarkusTransaction.class);
             MockedStatic<JobExecutionAudit> audit = mockStatic(JobExecutionAudit.class)) {
            row.processingStatus = ProcessingStatus.PENDING;
            // persistTranscript's own write is lost (it swallows its failure); the row stays blank until marking
            YouTubeVideo detached = video();
            PanacheMock.mock(YouTubeVideo.class);
            Mockito.when(YouTubeVideo.findById(7L)).thenReturn(detached, row);

            assertFalse(summarizeKeepingFindById(tx));

            assertEquals("fresh", row.transcript);
            assertEquals(ProcessingStatus.PENDING, row.processingStatus);
            audit.verify(() -> JobExecutionAudit.logItem(eq(7L), anyString(), eq(ProcessingStatus.PENDING),
                    eq("Transcript stored; waiting for a summary")), Mockito.times(1));
        }
    }

    private boolean summarizeKeepingFindById(MockedStatic<QuarkusTransaction> tx) {
        TransactionRunnerOptions runner = mock(TransactionRunnerOptions.class);
        tx.when(QuarkusTransaction::requiringNew).thenReturn(runner);
        when(runner.call(any(Callable.class))).thenAnswer(i -> ((Callable<?>) i.getArgument(0)).call());
        doAnswer(i -> {
            ((Runnable) i.getArgument(0)).run();
            return null;
        }).when(runner).run(any(Runnable.class));
        PanacheMock.mock(Summary.class);
        Mockito.when(Summary.findByContentId(7L)).thenReturn(null);
        when(contentCreationService.createContentForVideo(eq(video), any(ProcessingContext.class))).thenAnswer(i -> {
            video.transcript = "fresh";
            return mock(Content.class);
        });
        return strategy.summarize(null, video, LocalDate.now(), run);
    }

    @Test
    void shortVideoWithoutTranscript_unchanged_notCountedAsSkipped() {
        try (MockedStatic<QuarkusTransaction> tx = mockStatic(QuarkusTransaction.class);
             MockedStatic<JobExecutionAudit> audit = mockStatic(JobExecutionAudit.class)) {
            row.processingStatus = ProcessingStatus.PENDING;

            assertFalse(summarize(tx, run, null));

            assertEquals(ProcessingStatus.PENDING, row.processingStatus);
            assertNull(row.transcript);
            assertEquals(0, run.skippedItems(), "skippedItems drives budgetExhausted and must keep that meaning");
            assertEquals(0, run.awaitingSummary());
            verifyNoInteractions(videoSummaryService);
            audit.verify(() -> JobExecutionAudit.logItem(anyLong(), anyString(), any(), anyString()), never());
        }
    }
}
