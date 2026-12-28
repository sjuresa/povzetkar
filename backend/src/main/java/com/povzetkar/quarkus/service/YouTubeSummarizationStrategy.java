package com.povzetkar.quarkus.service;

import com.google.genai.errors.ApiException;
import com.google.genai.types.Content;
import com.povzetkar.quarkus.ai.GenAiClient;
import com.povzetkar.quarkus.model.ContentItem;
import com.povzetkar.quarkus.model.ContentProcessingError;
import com.povzetkar.quarkus.model.JobExecutionAudit;
import com.povzetkar.quarkus.model.ProcessingStatus;
import com.povzetkar.quarkus.model.Summary;
import com.povzetkar.quarkus.model.YouTubeVideo;
import com.povzetkar.quarkus.service.transcript.TranscriptSkippedException;
import com.povzetkar.quarkus.util.LogKeys;
import com.povzetkar.quarkus.util.PersistenceExceptions;
import com.povzetkar.quarkus.util.StructuredLogger;
import io.quarkus.narayana.jta.QuarkusTransaction;
import jakarta.annotation.Priority;
import jakarta.enterprise.context.ApplicationScoped;
import jakarta.inject.Inject;
import jakarta.persistence.PersistenceException;
import org.eclipse.microprofile.config.inject.ConfigProperty;

import java.time.Clock;
import java.time.Instant;
import java.time.LocalDate;

@ApplicationScoped
@Priority(10)
public class YouTubeSummarizationStrategy implements SummarizationStrategy {

    private static final StructuredLogger logger = StructuredLogger.getLogger(YouTubeSummarizationStrategy.class);

    private final ContentCreationService contentCreationService;
    private final VideoSummaryService videoSummaryService;
    private final TranscriptRetryPolicy retryPolicy;
    private final Clock clock;
    private final boolean geminiSummariesEnabled;

    @Inject
    public YouTubeSummarizationStrategy(ContentCreationService contentCreationService, VideoSummaryService videoSummaryService,
                                        TranscriptRetryPolicy retryPolicy, Clock clock,
                                        @ConfigProperty(name = "povzetkar.gemini.summaries.enabled")
                                        boolean geminiSummariesEnabled) {
        this.contentCreationService = contentCreationService;
        this.videoSummaryService = videoSummaryService;
        this.retryPolicy = retryPolicy;
        this.clock = clock;
        this.geminiSummariesEnabled = geminiSummariesEnabled;
    }

    @Override
    public boolean supports(ContentItem item) {
        return item instanceof YouTubeVideo;
    }

    @Override
    public boolean summarize(GenAiClient client, ContentItem item, LocalDate orchestrationDate, ProcessingContext context) {
        YouTubeVideo video = (YouTubeVideo) item;

        if (isAlreadySummarized(video.id)) {
            return true;
        }

        Content content;
        try {
            content = contentCreationService.createContentForVideo(video, context);
        } catch (TranscriptSkippedException e) {
            // POV-222: not a failed attempt — the item stays as it is and a later run picks it up
            context.recordSkippedItem();
            logger.info(
                LogKeys.ACTION, LogKeys.GET_TRANSCRIPT,
                LogKeys.STATUS, LogKeys.SKIPPED,
                LogKeys.VIDEO_ID, video.videoId,
                LogKeys.REASON, e.getMessage()
            );
            return false;
        }
        if (content == null) {
            if (context.isAutomatic()) {
                recordAutomaticTranscriptFailure(video);
            } else {
                recordManualTranscriptFailure(video);
            }
            return false;
        }

        boolean transcriptNewlyStored = persistTranscript(video);

        if (!geminiSummariesEnabled) {
            return leaveForSummaryWriter(video, context, transcriptNewlyStored);
        }

        // POV-259: the row version of a writer failure the run started from; a failure reported since then stands
        Integer earlierFailure = isWriterFailed(video) ? video.version : null;
        try {
            String summaryText = generateSummary(client, video, content);
            persistSummary(video, summaryText, orchestrationDate);
            logger.info(
                LogKeys.ACTION, LogKeys.PERSIST_SUMMARY,
                LogKeys.STATUS, LogKeys.SUCCESS,
                LogKeys.VIDEO_ID, video.videoId,
                LogKeys.VIDEO_TITLE, video.title
            );
            return true;
        } catch (PersistenceException e) {
            return handlePersistenceException(video, e, earlierFailure);
        } catch (ApiException e) {
            return handleApiException(video, e, earlierFailure);
        }
    }

    /**
     * POV-222: counts the failed automatic attempt and applies the retry policy — {@code RETRY_LATER} with the
     * next due time, or {@code FAILED} after the last interval.
     */
    private void recordAutomaticTranscriptFailure(YouTubeVideo video) {
        QuarkusTransaction.requiringNew().run(() -> {
            YouTubeVideo managed = YouTubeVideo.findById(video.id);
            if (managed == null) {
                return;
            }
            if (!isStillAwaitingTranscript(managed)) {
                // an overlapping run stored the transcript or finished the video meanwhile — its outcome stands
                logger.info(
                    LogKeys.ACTION, LogKeys.GET_TRANSCRIPT,
                    LogKeys.STATUS, LogKeys.FAILED,
                    LogKeys.VIDEO_ID, managed.videoId,
                    LogKeys.REASON, "already_processed_by_overlapping_run"
                );
                return;
            }
            Instant now = clock.instant();
            if (managed.nextTranscriptAttemptAt != null && managed.nextTranscriptAttemptAt.isAfter(now)) {
                // an overlapping run (e.g. a per-topic job during the hourly run) already counted this window
                logger.info(
                    LogKeys.ACTION, LogKeys.GET_TRANSCRIPT,
                    LogKeys.STATUS, LogKeys.FAILED,
                    LogKeys.VIDEO_ID, managed.videoId,
                    LogKeys.REASON, "already_counted_by_overlapping_run"
                );
                return;
            }
            int attempts = (managed.transcriptAttempts == null ? 0 : managed.transcriptAttempts) + 1;
            TranscriptRetryPolicy.Decision decision = retryPolicy.afterFailedAttempt(attempts, now);
            String message = decision.status() == ProcessingStatus.FAILED
                    ? "Transcript could not be retrieved after " + attempts + " automatic attempts."
                    : "Transcript could not be retrieved (automatic attempt " + attempts + " of " + retryPolicy.maxAttempts() + ").";
            managed.transcriptAttempts = attempts;
            managed.nextTranscriptAttemptAt = decision.nextAttemptAt();
            managed.processingStatus = decision.status();
            managed.errorCode = ContentProcessingError.TRANSCRIPT_UNAVAILABLE.name();
            managed.errorMessage = message;
            JobExecutionAudit.logItem(managed.id, managed.title, decision.status(), message);
            Object[] fields = {
                LogKeys.ACTION, LogKeys.GET_TRANSCRIPT,
                LogKeys.STATUS, LogKeys.FAILED,
                LogKeys.VIDEO_ID, managed.videoId,
                "attempt", attempts,
                "nextAttemptAt", decision.nextAttemptAt(),
                LogKeys.MESSAGE, message
            };
            // a scheduled retry is expected (INFO); giving up on the video is worth a warning (POV-235)
            if (decision.status() == ProcessingStatus.FAILED) {
                logger.warn(fields);
            } else {
                logger.info(fields);
            }
        });
    }

    private static boolean isStillAwaitingTranscript(YouTubeVideo video) {
        return (video.processingStatus == ProcessingStatus.PENDING || video.processingStatus == ProcessingStatus.RETRY_LATER)
                && (video.transcript == null || video.transcript.isBlank());
    }

    /** POV-222 (Q8): a failed manual per-item attempt changes neither status nor retry state — audit only. */
    private void recordManualTranscriptFailure(YouTubeVideo video) {
        String message = "Manual attempt: transcript could not be retrieved; status and retry counter unchanged.";
        QuarkusTransaction.requiringNew().run(() -> {
            YouTubeVideo managed = YouTubeVideo.findById(video.id);
            if (managed != null) {
                JobExecutionAudit.logItem(managed.id, managed.title, managed.processingStatus, message);
            }
        });
        logger.warn(
            LogKeys.ACTION, LogKeys.GET_TRANSCRIPT,
            LogKeys.STATUS, LogKeys.FAILED,
            LogKeys.VIDEO_ID, video.videoId,
            LogKeys.MESSAGE, message
        );
    }

    /**
     * POV-255: Gemini summaries are off. A video with a transcript waits ({@code PENDING}) for the local summary writer;
     * one without (the URL path for short videos) stays as it is. Returns {@code false}: no summary was made.
     */
    private boolean leaveForSummaryWriter(YouTubeVideo video, ProcessingContext context, boolean transcriptNewlyStored) {
        if (video.transcript == null || video.transcript.isBlank()) {
            // not counted as a skipped item: that counter means "left over by the time budget" (POV-222)
            logger.info(
                LogKeys.ACTION, LogKeys.GENERATE_SUMMARY,
                LogKeys.STATUS, LogKeys.SKIPPED,
                LogKeys.VIDEO_ID, video.videoId,
                LogKeys.REASON, "gemini_disabled"
            );
            return false;
        }
        if (markAwaitingSummary(video, context, transcriptNewlyStored)) {
            context.recordAwaitingSummary();
        }
        return false;
    }

    /**
     * Stores the transcript if the row has none yet (persistTranscript swallows its own failure, and with Gemini off
     * persistSummary's fallback never runs), then sets {@code PENDING} with the errors and the transcript retry time
     * cleared. An automatic run does not rewrite a video that already waited with its transcript stored before this
     * run (no audit line on every re-pick); a transcript stored in this run is always audited, also on a fresh
     * {@code PENDING} video. The row is re-read: a video that got a summary meanwhile, or that an automatic run finds
     * no longer {@code PENDING}/{@code RETRY_LATER} (e.g. the writer reported it {@code FAILED} while the run was
     * working through its list), is left as it is. A failed write escapes: the video stays as it was. Returns whether
     * the video waits for the writer.
     */
    private boolean markAwaitingSummary(YouTubeVideo video, ProcessingContext context, boolean transcriptNewlyStored) {
        boolean waits = QuarkusTransaction.requiringNew().call(() -> {
            YouTubeVideo managed = YouTubeVideo.findById(video.id);
            if (managed == null || Summary.findByContentId(managed.id) != null) {
                return false;
            }
            if (context.isAutomatic() && managed.processingStatus != ProcessingStatus.PENDING
                    && managed.processingStatus != ProcessingStatus.RETRY_LATER) {
                return false;
            }
            boolean storedNow = transcriptNewlyStored;
            if (managed.transcript == null || managed.transcript.isBlank()) {
                managed.transcript = video.transcript;
                storedNow = true;
            }
            boolean alreadyWaiting = !storedNow && managed.processingStatus == ProcessingStatus.PENDING
                    && managed.errorCode == null && managed.nextTranscriptAttemptAt == null;
            if (context.isAutomatic() && alreadyWaiting) {
                return true;
            }
            managed.processingStatus = ProcessingStatus.PENDING;
            managed.errorCode = null;
            managed.errorMessage = null;
            managed.nextTranscriptAttemptAt = null;
            JobExecutionAudit.logItem(managed.id, managed.title, ProcessingStatus.PENDING,
                    "Transcript stored; waiting for a summary");
            return true;
        });
        logger.info(
            LogKeys.ACTION, LogKeys.GENERATE_SUMMARY,
            LogKeys.STATUS, LogKeys.SKIPPED,
            LogKeys.VIDEO_ID, video.videoId,
            LogKeys.REASON, waits ? "awaiting_summary_writer" : "already_processed_meanwhile"
        );
        return waits;
    }

    private boolean isAlreadySummarized(Long videoId) {
        return QuarkusTransaction.requiringNew().call(() -> Summary.findByContentId(videoId) != null);
    }

    private String generateSummary(GenAiClient client, YouTubeVideo video, Content content) {
        logger.info(
            LogKeys.ACTION, LogKeys.GENERATE_SUMMARY,
            LogKeys.VIDEO_ID, video.videoId,
            LogKeys.VIDEO_TITLE, video.title,
            LogKeys.DURATION, video.formattedDuration(),
            LogKeys.URL, video.sourceUrl
        );
        String description = String.format("video summary for '%s' (ID: %s)", video.title, video.videoId);
        return videoSummaryService.generateContent(client, content, description, video.title, video.videoId);
    }

    private void persistSummary(YouTubeVideo video, String summaryText, LocalDate orchestrationDate) {
        QuarkusTransaction.requiringNew().run(() -> {
            YouTubeVideo attachedVideo = YouTubeVideo.findById(video.id);
            if (attachedVideo != null) {
                // Fallback when persistTranscript failed: copy only into an empty row. A transcript stored meanwhile
                // (manual re-fetch) may already be chunked and marked; overwriting it would leave its chunks
                // standing for a transcript the row no longer holds (POV-254).
                if (attachedVideo.transcript == null || attachedVideo.transcript.isBlank()) {
                    attachedVideo.transcript = video.transcript;
                }

                Summary summary = new Summary(summaryText, attachedVideo, orchestrationDate);
                summary.persist();
                attachedVideo.processingStatus = ProcessingStatus.COMPLETED;
                // Clear any previous errors on success
                attachedVideo.errorCode = null;
                attachedVideo.errorMessage = null;

                // POV-150: Audit item completion
                JobExecutionAudit.logItem(attachedVideo.id, attachedVideo.title, ProcessingStatus.COMPLETED, "Summary generated successfully.");
            } else {
                logger.warn(
                    LogKeys.ACTION, LogKeys.PERSIST_SUMMARY,
                    LogKeys.STATUS, LogKeys.FAILED,
                    LogKeys.VIDEO_ID, video.videoId,
                    LogKeys.REASON, "video_not_found"
                );
            }
        });
    }

    private boolean handlePersistenceException(YouTubeVideo video, PersistenceException e, Integer earlierFailure) {
        if (PersistenceExceptions.isConstraintViolation(e)) {
            logger.info(
                LogKeys.ACTION, LogKeys.PERSIST_SUMMARY,
                LogKeys.STATUS, LogKeys.SKIPPED,
                LogKeys.VIDEO_ID, video.videoId,
                LogKeys.REASON, "race_condition"
            );
            return true; // Treat as success as the summary likely exists now.
        } else {
            logger.error(e,
                LogKeys.ACTION, LogKeys.PERSIST_SUMMARY,
                LogKeys.STATUS, LogKeys.FAILED,
                LogKeys.VIDEO_ID, video.videoId,
                LogKeys.ERROR_MESSAGE, e.getMessage()
            );
            updateStatusInNewTransaction(video.id, video.title, ProcessingStatus.FAILED, ContentProcessingError.UNKNOWN_ERROR, e.getMessage(),
                    earlierFailure);
            return false;
        }
    }

    private boolean handleApiException(YouTubeVideo video, ApiException e, Integer earlierFailure) {
        ContentProcessingError error;

        if (e.code() == 429) {
            error = ContentProcessingError.RATE_LIMIT_EXCEEDED;
        } else if (e.code() >= 500) {
            error = ContentProcessingError.UPSTREAM_SERVICE_ERROR;
        } else {
            error = ContentProcessingError.UNKNOWN_ERROR;
        }

        ProcessingStatus status = error.isRetriable() ? ProcessingStatus.RETRY_LATER : ProcessingStatus.FAILED;

        if (error.isRetriable()) {
            logger.warn(
                LogKeys.ACTION, LogKeys.GENERATE_SUMMARY,
                LogKeys.STATUS, LogKeys.FAILED,
                LogKeys.VIDEO_ID, video.videoId,
                LogKeys.VIDEO_TITLE, video.title,
                LogKeys.ERROR_CODE, e.code(),
                LogKeys.REASON, "retriable_error"
            );
        } else {
            logger.error(e,
                LogKeys.ACTION, LogKeys.GENERATE_SUMMARY,
                LogKeys.STATUS, LogKeys.FAILED,
                LogKeys.VIDEO_ID, video.videoId,
                LogKeys.VIDEO_TITLE, video.title,
                LogKeys.ERROR_CODE, e.code(),
                LogKeys.ERROR_MESSAGE, e.getMessage()
            );
        }
        
        updateStatusInNewTransaction(video.id, video.title, status, error, e.getMessage(), earlierFailure);
        return false;
    }

    /** Returns {@code true} when this call stored the transcript into an empty row (POV-255: drives the audit line). */
    private boolean persistTranscript(YouTubeVideo video) {
        if (video.transcript == null || video.transcript.isBlank()) {
            return false;
        }
        boolean[] stored = {false};
        try {
            QuarkusTransaction.requiringNew().run(() -> {
                YouTubeVideo attachedVideo = YouTubeVideo.findById(video.id);
                if (attachedVideo != null
                        && (attachedVideo.transcript == null || attachedVideo.transcript.isBlank())) {
                    attachedVideo.transcript = video.transcript;
                    // POV-222: with the transcript stored no fetch is needed — due at the next run (counter kept)
                    attachedVideo.nextTranscriptAttemptAt = null;
                    stored[0] = true;
                }
            });
            return stored[0];
        } catch (Exception e) {
            logger.warn(
                LogKeys.ACTION, LogKeys.PERSIST_TRANSCRIPT,
                LogKeys.STATUS, LogKeys.FAILED,
                LogKeys.VIDEO_ID, video.videoId,
                LogKeys.ERROR_MESSAGE, e.getMessage()
            );
            return false;
        }
    }

    private static boolean isWriterFailed(ContentItem item) {
        return item != null && item.processingStatus == ProcessingStatus.FAILED
                && ContentProcessingError.SUMMARY_WRITER_FAILED.name().equals(item.errorCode);
    }

    private void updateStatusInNewTransaction(Long videoId, String title, ProcessingStatus status, ContentProcessingError errorCode,
                                              String errorMessage, Integer earlierFailure) {
        QuarkusTransaction.requiringNew().run(() -> {
            ContentItem item = ContentItem.findById(videoId);
            boolean writerFailed = isWriterFailed(item) && !item.version.equals(earlierFailure);
            if (item != null && (writerFailed || Summary.findByContentId(videoId) != null)) {
                // POV-255: the summary writer stored a summary or reported the video while this call was in flight —
                // its COMPLETED or FAILED stands (a FAILED video is no longer due; only the admin puts it back)
                logger.info(
                    LogKeys.ACTION, LogKeys.GENERATE_SUMMARY,
                    LogKeys.STATUS, LogKeys.SKIPPED,
                    LogKeys.VIDEO_ID, videoId,
                    LogKeys.REASON, writerFailed ? "writer_failed_meanwhile" : "summary_stored_meanwhile"
                );
                return;
            }
            if (item != null) {
                item.processingStatus = status;
                if (errorCode != null) {
                    item.errorCode = errorCode.name();
                    item.errorMessage = errorMessage;
                }
                // POV-150: Audit item failure or retry
                JobExecutionAudit.logItem(videoId, title, status, errorMessage);
            }
        });
    }
}
