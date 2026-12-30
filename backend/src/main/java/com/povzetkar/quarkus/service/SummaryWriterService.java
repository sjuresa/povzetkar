package com.povzetkar.quarkus.service;

import com.povzetkar.quarkus.api.dto.SummaryWriterPageDTO;
import com.povzetkar.quarkus.api.dto.SummaryWriterVideoDTO;
import com.povzetkar.quarkus.api.exception.BusinessRuleException;
import com.povzetkar.quarkus.model.AccountStatus;
import com.povzetkar.quarkus.model.ContentProcessingError;
import com.povzetkar.quarkus.model.JobExecutionAudit;
import com.povzetkar.quarkus.model.ProcessingStatus;
import com.povzetkar.quarkus.model.Summary;
import com.povzetkar.quarkus.model.User;
import com.povzetkar.quarkus.model.YouTubeVideo;
import com.povzetkar.quarkus.security.SummaryWriterConfig;
import com.povzetkar.quarkus.util.LogKeys;
import com.povzetkar.quarkus.util.PersistenceExceptions;
import com.povzetkar.quarkus.util.StructuredLogger;
import io.quarkus.narayana.jta.QuarkusTransaction;
import jakarta.enterprise.context.ApplicationScoped;
import jakarta.persistence.EntityManager;
import jakarta.persistence.LockModeType;
import jakarta.ws.rs.core.Response;

import java.time.Clock;
import java.time.Instant;
import java.time.LocalDate;
import java.time.ZoneOffset;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.Optional;

/**
 * The summary writer's side of the pipeline (POV-255): which videos wait for a summary, storing a summary the local
 * script wrote, and recording its failure reports. The waiting rule lives here once and is used by the work list, the
 * guards of both write calls and the metric.
 */
@ApplicationScoped
public class SummaryWriterService {

    private static final StructuredLogger logger = StructuredLogger.getLogger(SummaryWriterService.class);

    /**
     * A video waits for a summary: PENDING or RETRY_LATER, a non-blank transcript, no summary, and its source is in an
     * enabled topic of the key user ({@code exists}, so a video in two of the user's topics counts once), as the
     * scheduled run selects (POV-259). Alias {@code v}.
     */
    static final String WAITING = "v.processingStatus in (:pending, :retryLater)"
            + " and v.transcript is not null and trim(v.transcript) <> ''"
            + " and not exists (select 1 from Summary s where s.contentItem = v)"
            + " and " + "exists (select 1 from Topic t join t.contentSources cs where cs = v.contentSource and t.user = :user"
            + " and t.enabled = true)";

    public static final String CODE_NOT_WAITING = "NOT_WAITING_FOR_SUMMARY";
    public static final String CODE_SUMMARY_EXISTS = "SUMMARY_EXISTS";

    private final SummaryWriterConfig config;
    private final ContentCreationService contentCreationService;
    private final EntityManager em;
    private final Clock clock;

    public SummaryWriterService(SummaryWriterConfig config, ContentCreationService contentCreationService,
                                EntityManager em, Clock clock) {
        this.config = config;
        this.contentCreationService = contentCreationService;
        this.em = em;
        this.clock = clock;
    }

    /**
     * The briefing date a scheduled run would give the summary: a video published today (UTC day, as the run selects
     * it) is dated today, any earlier one yesterday — the day whose briefing the run still builds and updates. Dated on
     * an older publish day, the summary would never reach a briefing.
     */
    static LocalDate briefingDate(Instant publishedAt, LocalDate today) {
        LocalDate published = LocalDate.ofInstant(publishedAt, ZoneOffset.UTC);
        LocalDate yesterday = today.minusDays(1);
        if (published.isBefore(yesterday)) {
            return yesterday;
        }
        return published.isAfter(today) ? today : published;
    }

    /** The configured key user if it exists and is ENABLED (looked up by email, as the identity provider does). */
    public Optional<User> keyUser() {
        return config.configuredUserEmail()
                .flatMap(email -> User.find("email", email).<User>firstResultOptional())
                .filter(user -> user.accountStatus == AccountStatus.ENABLED);
    }

    private static Map<String, Object> waitingParams(User user) {
        Map<String, Object> params = new HashMap<>();
        params.put("pending", ProcessingStatus.PENDING);
        params.put("retryLater", ProcessingStatus.RETRY_LATER);
        params.put("user", user);
        return params;
    }

    /** Waiting videos with an id above {@code after}, oldest first (order of discovery), at most {@code limit}. */
    public SummaryWriterPageDTO listWaiting(long after, int limit) {
        return QuarkusTransaction.requiringNew().call(() -> {
            Optional<User> user = keyUser();
            if (user.isEmpty()) {
                return new SummaryWriterPageDTO(List.of(), null);
            }
            Map<String, Object> params = waitingParams(user.get());
            params.put("after", after);
            List<YouTubeVideo> videos = YouTubeVideo.<YouTubeVideo>find(
                            "from YouTubeVideo v where v.id > :after and " + WAITING + " order by v.id", params)
                    .page(0, limit).list();
            List<SummaryWriterVideoDTO> items = videos.stream()
                    .map(v -> new SummaryWriterVideoDTO(v.id, v.videoId, v.title, v.publishedAt,
                            contentCreationService.buildVideoSummaryPrompt(v, v.transcript)))
                    .toList();
            Long nextAfter = items.size() == limit ? items.getLast().id() : null;
            return new SummaryWriterPageDTO(items, nextAfter);
        });
    }

    /** Count of waiting videos and the waiting time of the oldest (from the item's creation), for the metric. */
    public record WaitingStats(boolean keyUserFound, long count, Instant oldestCreatedAt) {
    }

    public WaitingStats waitingStats() {
        return QuarkusTransaction.requiringNew().call(() -> {
            Optional<User> user = keyUser();
            if (user.isEmpty()) {
                return new WaitingStats(false, 0, null);
            }
            Object[] row = em.createQuery("select count(v), min(v.createdAt) from YouTubeVideo v where " + WAITING,
                            Object[].class)
                    .setParameter("pending", ProcessingStatus.PENDING)
                    .setParameter("retryLater", ProcessingStatus.RETRY_LATER)
                    .setParameter("user", user.get())
                    .getSingleResult();
            return new WaitingStats(true, ((Number) row[0]).longValue(), (Instant) row[1]);
        });
    }

    /**
     * Stores the summary the writer produced: the video becomes COMPLETED with the summary dated as a scheduled run
     * would date it ({@link #briefingDate}). 404 when the video is in no topic of the key user, 409 when it already
     * has a summary or does not wait.
     */
    public void storeSummary(long id, String text, String provider, String model) {
        try {
            QuarkusTransaction.requiringNew().run(() -> {
                YouTubeVideo video = lockWaitingVideo(id);
                Summary summary = new Summary(text, video, briefingDate(video.publishedAt, LocalDate.now(clock)));
                summary.persist();
                video.processingStatus = ProcessingStatus.COMPLETED;
                video.errorCode = null;
                video.errorMessage = null;
                em.flush();
                JobExecutionAudit.logItem(video.id, video.title, ProcessingStatus.COMPLETED,
                        "Summary written by " + provider + " (" + model + ").");
                logger.info(
                    LogKeys.ACTION, LogKeys.PERSIST_SUMMARY,
                    LogKeys.STATUS, LogKeys.SUCCESS,
                    LogKeys.VIDEO_ID, video.videoId,
                    "provider", provider,
                    "model", model
                );
            });
        } catch (BusinessRuleException e) {
            throw e;
        } catch (RuntimeException e) {
            if (PersistenceExceptions.isConstraintViolation(e)) {
                // a concurrent store won the unique constraint on the item: nothing changed here
                throw new BusinessRuleException(Response.Status.CONFLICT, CODE_SUMMARY_EXISTS,
                        "The video already has a summary.");
            }
            throw e;
        }
    }

    /**
     * Records the writer's failure report: the video becomes FAILED (SUMMARY_WRITER_FAILED) with the reason and leaves
     * the work list; the admin's Generate summary puts it back. Same 404/409 guards as {@link #storeSummary}.
     */
    public void recordFailure(long id, String reason) {
        QuarkusTransaction.requiringNew().run(() -> {
            YouTubeVideo video = lockWaitingVideo(id);
            video.processingStatus = ProcessingStatus.FAILED;
            video.errorCode = ContentProcessingError.SUMMARY_WRITER_FAILED.name();
            video.errorMessage = reason;
            JobExecutionAudit.logItem(video.id, video.title, ProcessingStatus.FAILED,
                    "Summary writer failed: " + reason);
            logger.warn(
                LogKeys.ACTION, LogKeys.GENERATE_SUMMARY,
                LogKeys.STATUS, LogKeys.FAILED,
                LogKeys.VIDEO_ID, video.videoId,
                LogKeys.REASON, "summary_writer_failure"
            );
        });
    }

    /** Locks the video row and checks the guards: visible to the key user (404), no summary and waiting (409). */
    private YouTubeVideo lockWaitingVideo(long id) {
        User user = keyUser().orElseThrow(SummaryWriterService::notFound);
        YouTubeVideo video = em.find(YouTubeVideo.class, id, LockModeType.PESSIMISTIC_WRITE);
        if (video == null || !inTopicOf(video, user)) {
            throw notFound();
        }
        if (Summary.findByContentId(id) != null) {
            throw new BusinessRuleException(Response.Status.CONFLICT, CODE_SUMMARY_EXISTS,
                    "The video already has a summary.");
        }
        Map<String, Object> params = waitingParams(user);
        params.put("id", id);
        if (YouTubeVideo.count("from YouTubeVideo v where v.id = :id and " + WAITING, params) == 0) {
            throw new BusinessRuleException(Response.Status.CONFLICT, CODE_NOT_WAITING,
                    "The video does not wait for a summary.");
        }
        return video;
    }

    private boolean inTopicOf(YouTubeVideo video, User user) {
        return em.createQuery("select count(t) from Topic t join t.contentSources cs"
                        + " where cs = :source and t.user = :user", Long.class)
                .setParameter("source", video.contentSource)
                .setParameter("user", user)
                .getSingleResult() > 0;
    }

    private static BusinessRuleException notFound() {
        return new BusinessRuleException(Response.Status.NOT_FOUND, "VIDEO_NOT_FOUND", "Video not found.");
    }
}
