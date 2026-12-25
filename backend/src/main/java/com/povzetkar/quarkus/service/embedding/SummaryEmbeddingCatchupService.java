package com.povzetkar.quarkus.service.embedding;

import com.povzetkar.quarkus.model.SummaryEmbeddingCandidate;
import com.povzetkar.quarkus.util.StructuredLogger;
import io.micrometer.core.instrument.MeterRegistry;
import io.quarkus.runtime.StartupEvent;
import io.quarkus.scheduler.Scheduled;
import io.smallrye.common.annotation.Blocking;
import jakarta.enterprise.context.ApplicationScoped;
import jakarta.enterprise.event.Observes;
import jakarta.inject.Inject;
import org.eclipse.microprofile.config.inject.ConfigProperty;

import java.time.Clock;
import java.time.Duration;
import java.time.Instant;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.concurrent.atomic.AtomicLong;

import static com.povzetkar.quarkus.util.LogKeys.ACTION;
import static com.povzetkar.quarkus.util.LogKeys.DURATION_S;
import static com.povzetkar.quarkus.util.LogKeys.EMBEDDED;
import static com.povzetkar.quarkus.util.LogKeys.EMBEDDING_CATCHUP;
import static com.povzetkar.quarkus.util.LogKeys.FAILED;
import static com.povzetkar.quarkus.util.LogKeys.ITEM_ERRORS;
import static com.povzetkar.quarkus.util.LogKeys.MESSAGE;
import static com.povzetkar.quarkus.util.LogKeys.MISSING;
import static com.povzetkar.quarkus.util.LogKeys.STATUS;
import static com.povzetkar.quarkus.util.LogKeys.STOP_REASON;
import static com.povzetkar.quarkus.util.LogKeys.SUCCESS;
import static com.povzetkar.quarkus.util.LogKeys.SUMMARY_ID;

/**
 * Periodic catch-up scheduler that generates embeddings for summaries without a vector (ADR-0014).
 * Covers both initial backfill and newly saved summaries without coupling to summarisation.
 */
@ApplicationScoped
public class SummaryEmbeddingCatchupService {

    private static final StructuredLogger logger = StructuredLogger.getLogger(SummaryEmbeddingCatchupService.class);

    static final String MISSING_METRIC = "povzetkar_summaries_embedding_missing";

    record CatchupResult(int embedded, long missing, int itemErrors, String stopReason) {
    }

    private final SummaryEmbeddingStore store;
    private final SummaryEmbeddingTextPreparer textPreparer;
    private final OllamaEmbeddingClient embeddingClient;
    private final Clock clock;
    private final boolean enabled;
    private final int maxPerRun;
    private final int batchSize;
    private final AtomicLong missingSummaries = new AtomicLong(0);

    @Inject
    public SummaryEmbeddingCatchupService(
            SummaryEmbeddingStore store,
            SummaryEmbeddingTextPreparer textPreparer,
            OllamaEmbeddingClient embeddingClient,
            MeterRegistry meterRegistry,
            Clock clock,
            @ConfigProperty(name = "povzetkar.embedding.enabled", defaultValue = "false") boolean enabled,
            @ConfigProperty(name = "povzetkar.embedding.max-per-run", defaultValue = "160") int maxPerRun,
            @ConfigProperty(name = "povzetkar.embedding.batch-size", defaultValue = "8") int batchSize) {
        if (maxPerRun <= 0) {
            throw new IllegalArgumentException("povzetkar.embedding.max-per-run must be positive: " + maxPerRun);
        }
        if (batchSize <= 0) {
            throw new IllegalArgumentException("povzetkar.embedding.batch-size must be positive: " + batchSize);
        }
        this.store = store;
        this.textPreparer = textPreparer;
        this.embeddingClient = embeddingClient;
        this.clock = clock;
        this.enabled = enabled;
        this.maxPerRun = maxPerRun;
        this.batchSize = batchSize;

        if (enabled) {
            meterRegistry.gauge(MISSING_METRIC, missingSummaries);
        }
    }

    void onStart(@Observes StartupEvent event) {
        if (!enabled) {
            return;
        }
        try {
            missingSummaries.set(store.countWithoutEmbedding());
        } catch (RuntimeException e) {
            logger.warn(e,
                    ACTION, EMBEDDING_CATCHUP,
                    MESSAGE, "Failed to initialise missing embedding count at startup");
        }
    }

    @Scheduled(every = "${povzetkar.embedding.interval}", concurrentExecution = Scheduled.ConcurrentExecution.SKIP)
    @Blocking
    public void runCatchup() {
        executeCatchup();
    }

    CatchupResult executeCatchup() {
        if (!enabled) {
            return new CatchupResult(0, missingSummaries.get(), 0, "disabled");
        }

        Instant startedAt = clock.instant();
        int embedded = 0;
        int itemErrors = 0;
        boolean abortedOnAvailability = false;
        List<SummaryEmbeddingCandidate> candidates = List.of();

        try {
            candidates = store.findCandidates(maxPerRun);
        } catch (RuntimeException e) {
            logger.warn(e,
                    ACTION, EMBEDDING_CATCHUP,
                    MESSAGE, "Failed to load summary embedding candidates");
            abortedOnAvailability = true;
        }

        if (!abortedOnAvailability) {
            for (int offset = 0; offset < candidates.size(); offset += batchSize) {
                int end = Math.min(offset + batchSize, candidates.size());
                List<SummaryEmbeddingCandidate> rawBatch = candidates.subList(offset, end);
                List<SummaryEmbeddingCandidate> batch = new ArrayList<>(rawBatch.size());
                List<String> texts = new ArrayList<>(rawBatch.size());
                for (SummaryEmbeddingCandidate candidate : rawBatch) {
                    try {
                        texts.add(textPreparer.formatDocument(candidate.title(), candidate.summaryText()));
                        batch.add(candidate);
                    } catch (RuntimeException | StackOverflowError prepEx) {
                        logger.warn(prepEx,
                                ACTION, EMBEDDING_CATCHUP,
                                SUMMARY_ID, candidate.id(),
                                MESSAGE, "Failed to prepare summary text; skipping for this run");
                        itemErrors++;
                    }
                }
                if (batch.isEmpty()) {
                    continue;
                }

                try {
                    List<float[]> vectors = embeddingClient.embed(texts);
                    Map<Long, float[]> batchMap = new LinkedHashMap<>(batch.size());
                    for (int i = 0; i < batch.size(); i++) {
                        batchMap.put(batch.get(i).id(), vectors.get(i));
                    }
                    int saved = store.saveBatch(batchMap);
                    embedded += saved;
                    decrementMissing(saved);
                } catch (EmbeddingException e) {
                    if (e.isAvailabilityError()) {
                        logger.warn(e,
                                ACTION, EMBEDDING_CATCHUP,
                                MESSAGE, "Aborting catch-up run due to Ollama availability error");
                        abortedOnAvailability = true;
                        break;
                    }
                    if (batch.size() == 1) {
                        logger.warn(e,
                                ACTION, EMBEDDING_CATCHUP,
                                SUMMARY_ID, batch.getFirst().id(),
                                MESSAGE, "Failed to embed summary; skipping for this run");
                        itemErrors++;
                        continue;
                    }

                    FallbackOutcome outcome = retrySubBatchItemByItem(batch, texts);
                    embedded += outcome.saved();
                    itemErrors += outcome.itemErrors();
                    if (outcome.aborted()) {
                        abortedOnAvailability = true;
                        break;
                    }
                } catch (RuntimeException e) {
                    logger.warn(e,
                            ACTION, EMBEDDING_CATCHUP,
                            MESSAGE, "Aborting catch-up run due to unexpected persistence error");
                    abortedOnAvailability = true;
                    break;
                }
            }
        }

        long missing = refreshMissingCount();
        String stopReason = determineStopReason(abortedOnAvailability, itemErrors, candidates.size(), missing);
        String durationSeconds = formatDurationSeconds(startedAt);
        boolean hasError = abortedOnAvailability || itemErrors > 0;

        if (hasError) {
            logger.warn(
                    ACTION, EMBEDDING_CATCHUP,
                    STATUS, FAILED,
                    EMBEDDED, embedded,
                    MISSING, missing,
                    ITEM_ERRORS, itemErrors,
                    STOP_REASON, stopReason,
                    DURATION_S, durationSeconds);
        } else {
            logger.info(
                    ACTION, EMBEDDING_CATCHUP,
                    STATUS, SUCCESS,
                    EMBEDDED, embedded,
                    MISSING, missing,
                    ITEM_ERRORS, itemErrors,
                    STOP_REASON, stopReason,
                    DURATION_S, durationSeconds);
        }

        return new CatchupResult(embedded, missing, itemErrors, stopReason);
    }

    private FallbackOutcome retrySubBatchItemByItem(List<SummaryEmbeddingCandidate> batch, List<String> texts) {
        Map<Long, float[]> validVectors = new LinkedHashMap<>();
        int itemErrors = 0;
        boolean aborted = false;

        for (int i = 0; i < batch.size(); i++) {
            SummaryEmbeddingCandidate candidate = batch.get(i);
            try {
                List<float[]> single = embeddingClient.embed(List.of(texts.get(i)));
                validVectors.put(candidate.id(), single.getFirst());
            } catch (EmbeddingException itemEx) {
                if (itemEx.isAvailabilityError()) {
                    logger.warn(itemEx,
                            ACTION, EMBEDDING_CATCHUP,
                            SUMMARY_ID, candidate.id(),
                            MESSAGE, "Aborting item-by-item fallback due to Ollama availability error");
                    aborted = true;
                    break;
                }
                logger.warn(itemEx,
                        ACTION, EMBEDDING_CATCHUP,
                        SUMMARY_ID, candidate.id(),
                        MESSAGE, "Failed to embed summary during item-by-item fallback; skipping for this run");
                itemErrors++;
            } catch (RuntimeException itemEx) {
                logger.warn(itemEx,
                        ACTION, EMBEDDING_CATCHUP,
                        SUMMARY_ID, candidate.id(),
                        MESSAGE, "Unexpected error during item-by-item fallback; skipping summary for this run");
                itemErrors++;
            }
        }

        int saved = 0;
        if (!validVectors.isEmpty()) {
            try {
                saved = store.saveBatch(validVectors);
                decrementMissing(saved);
            } catch (RuntimeException dbEx) {
                logger.warn(dbEx,
                        ACTION, EMBEDDING_CATCHUP,
                        MESSAGE, "Failed to persist item-by-item fallback embeddings; aborting run");
                aborted = true;
            }
        } else if (!aborted) {
            logger.warn(
                    ACTION, EMBEDDING_CATCHUP,
                    MESSAGE, "Every item in failed sub-batch failed during fallback; aborting run to avoid systemic retry storm");
            aborted = true;
        }

        return new FallbackOutcome(saved, itemErrors, aborted);
    }

    private void decrementMissing(int saved) {
        if (saved > 0) {
            missingSummaries.updateAndGet(current -> Math.max(0L, current - saved));
        }
    }

    private long refreshMissingCount() {
        try {
            long missing = store.countWithoutEmbedding();
            missingSummaries.set(missing);
            return missing;
        } catch (RuntimeException e) {
            logger.warn(e,
                    ACTION, EMBEDDING_CATCHUP,
                    MESSAGE, "Failed to refresh missing embedding count");
            return missingSummaries.get();
        }
    }

    private String determineStopReason(boolean abortedOnAvailability, int itemErrors, int fetchedCount, long missing) {
        if (abortedOnAvailability) {
            return "error";
        }
        if (fetchedCount >= maxPerRun && missing > 0) {
            return "batch_limit";
        }
        if (itemErrors > 0) {
            return "partial_error";
        }
        return "complete";
    }

    private String formatDurationSeconds(Instant startedAt) {
        double seconds = Math.max(0L, Duration.between(startedAt, clock.instant()).toMillis()) / 1000.0;
        return String.format(Locale.ROOT, "%.2f", seconds);
    }

    private record FallbackOutcome(int saved, int itemErrors, boolean aborted) {
    }
}
