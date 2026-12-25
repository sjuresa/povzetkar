package com.povzetkar.quarkus.service.embedding;

import com.povzetkar.quarkus.model.TranscriptChunkEmbeddingCandidate;
import com.povzetkar.quarkus.util.StructuredLogger;
import io.micrometer.core.instrument.Counter;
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
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Set;
import java.util.concurrent.atomic.AtomicLong;

import static com.povzetkar.quarkus.util.LogKeys.ACTION;
import static com.povzetkar.quarkus.util.LogKeys.CHUNKED;
import static com.povzetkar.quarkus.util.LogKeys.CHUNK_ID;
import static com.povzetkar.quarkus.util.LogKeys.CONTENT_ITEM_ID;
import static com.povzetkar.quarkus.util.LogKeys.DURATION_S;
import static com.povzetkar.quarkus.util.LogKeys.EMBEDDED;
import static com.povzetkar.quarkus.util.LogKeys.FAILED;
import static com.povzetkar.quarkus.util.LogKeys.ITEM_ERRORS;
import static com.povzetkar.quarkus.util.LogKeys.MESSAGE;
import static com.povzetkar.quarkus.util.LogKeys.MISSING;
import static com.povzetkar.quarkus.util.LogKeys.REJECTED;
import static com.povzetkar.quarkus.util.LogKeys.STATUS;
import static com.povzetkar.quarkus.util.LogKeys.STOP_REASON;
import static com.povzetkar.quarkus.util.LogKeys.SUCCESS;
import static com.povzetkar.quarkus.util.LogKeys.TRANSCRIPT_EMBEDDING_CATCHUP;
import static com.povzetkar.quarkus.util.LogKeys.UNCHUNKED;

/**
 * Periodic catch-up for transcript passages (POV-254, ADR-0015), decoupled from summarisation like the summary
 * catch-up (ADR-0014): (a) splits stored transcripts that are not chunked yet, (b) embeds chunks without a vector.
 * <p>
 * Failure handling: an availability error ends the run and counts no attempt. When a sub-batch fails otherwise, its
 * chunks are retried one by one; a failed chunk gets one attempt when another chunk of the sub-batch succeeded. When
 * none succeeded, one probe call with a fixed text decides: the probe works → the chunks are at fault (one attempt
 * each, the run goes on); the probe fails → the runner is at fault (no attempt, the run ends). A chunk whose text cannot
 * be prepared counts as failed; a sub-batch with only such chunks makes no call and no probe. After
 * {@code TranscriptChunk.MAX_EMBEDDING_ATTEMPTS} attempts a chunk leaves the queue, so rejected chunks cannot hold the
 * head of the queue. No transcript text is logged.
 */
@ApplicationScoped
public class TranscriptChunkCatchupService {

    private static final StructuredLogger logger = StructuredLogger.getLogger(TranscriptChunkCatchupService.class);

    static final String UNCHUNKED_METRIC = "povzetkar_transcripts_chunking_missing";
    static final String MISSING_METRIC = "povzetkar_transcript_chunks_embedding_missing";
    static final String REJECTED_METRIC = "povzetkar_transcript_chunks_embedding_rejected";
    static final String EMBEDDED_METRIC = "povzetkar_transcript_chunks_embedded_total";
    static final String PROBE_TEXT = "title: probe | text: embedding service check";

    record CatchupResult(int chunked, int embedded, long missing, int itemErrors, String stopReason) {
    }

    private record SubBatchOutcome(int saved, int itemErrors, boolean aborted) {
    }

    private final TranscriptChunkStore store;
    private final TranscriptChunker chunker;
    private final SummaryEmbeddingTextPreparer textPreparer;
    private final OllamaEmbeddingClient embeddingClient;
    private final Clock clock;
    private final boolean enabled;
    private final int transcriptsPerRun;
    private final int chunksPerRun;
    private final int batchSize;
    private final AtomicLong unchunked = new AtomicLong();
    private final AtomicLong missing = new AtomicLong();
    private final AtomicLong rejected = new AtomicLong();
    private final Counter embeddedCounter;

    @Inject
    public TranscriptChunkCatchupService(
            TranscriptChunkStore store,
            TranscriptChunker chunker,
            SummaryEmbeddingTextPreparer textPreparer,
            OllamaEmbeddingClient embeddingClient,
            MeterRegistry meterRegistry,
            Clock clock,
            @ConfigProperty(name = "povzetkar.transcript-embedding.enabled", defaultValue = "false") boolean enabled,
            @ConfigProperty(name = "povzetkar.transcript-embedding.chunk-transcripts-per-run", defaultValue = "500")
            int transcriptsPerRun,
            @ConfigProperty(name = "povzetkar.transcript-embedding.max-chunks-per-run", defaultValue = "1500")
            int chunksPerRun,
            @ConfigProperty(name = "povzetkar.transcript-embedding.batch-size", defaultValue = "8") int batchSize) {
        requirePositive("chunk-transcripts-per-run", transcriptsPerRun);
        requirePositive("max-chunks-per-run", chunksPerRun);
        requirePositive("batch-size", batchSize);
        this.store = store;
        this.chunker = chunker;
        this.textPreparer = textPreparer;
        this.embeddingClient = embeddingClient;
        this.clock = clock;
        this.enabled = enabled;
        this.transcriptsPerRun = transcriptsPerRun;
        this.chunksPerRun = chunksPerRun;
        this.batchSize = batchSize;
        if (enabled) {
            meterRegistry.gauge(UNCHUNKED_METRIC, unchunked);
            meterRegistry.gauge(MISSING_METRIC, missing);
            meterRegistry.gauge(REJECTED_METRIC, rejected);
            this.embeddedCounter = meterRegistry.counter(EMBEDDED_METRIC);
        } else {
            this.embeddedCounter = null;
        }
    }

    private static void requirePositive(String key, int value) {
        if (value <= 0) {
            throw new IllegalArgumentException("povzetkar.transcript-embedding." + key + " must be positive: " + value);
        }
    }

    void onStart(@Observes StartupEvent event) {
        if (enabled) {
            refreshGauges();
        }
    }

    @Scheduled(every = "${povzetkar.transcript-embedding.interval}",
            concurrentExecution = Scheduled.ConcurrentExecution.SKIP)
    @Blocking
    public void runCatchup() {
        executeCatchup();
    }

    CatchupResult executeCatchup() {
        if (!enabled) {
            return new CatchupResult(0, 0, missing.get(), 0, "disabled");
        }
        Instant startedAt = clock.instant();
        int itemErrors = 0;
        boolean aborted = false;

        int chunked = 0;
        List<Long> transcriptIds = List.of();
        try {
            transcriptIds = store.findUnchunkedIds(transcriptsPerRun);
        } catch (RuntimeException e) {
            logger.warn(e, ACTION, TRANSCRIPT_EMBEDDING_CATCHUP, MESSAGE, "Failed to load transcripts to chunk");
            aborted = true;
        }
        for (Long contentItemId : transcriptIds) {
            try {
                // one transcript in memory at a time, read under its row lock (a concurrent re-fetch waits)
                if (store.chunkTranscript(contentItemId, chunker::chunk, clock.instant())) {
                    chunked++;
                }
            } catch (RuntimeException e) {
                logger.warn(e, ACTION, TRANSCRIPT_EMBEDDING_CATCHUP, CONTENT_ITEM_ID, contentItemId,
                        MESSAGE, "Failed to chunk transcript; left in the queue");
                itemErrors++;
            }
        }

        int embedded = 0;
        List<TranscriptChunkEmbeddingCandidate> candidates = List.of();
        if (!aborted) {
            try {
                candidates = store.findEmbeddingCandidates(chunksPerRun);
            } catch (RuntimeException e) {
                logger.warn(e, ACTION, TRANSCRIPT_EMBEDDING_CATCHUP, MESSAGE, "Failed to load chunks to embed");
                aborted = true;
            }
        }
        for (int offset = 0; !aborted && offset < candidates.size(); offset += batchSize) {
            SubBatchOutcome outcome = embedSubBatch(candidates.subList(offset, Math.min(offset + batchSize, candidates.size())));
            embedded += outcome.saved();
            itemErrors += outcome.itemErrors();
            aborted = outcome.aborted();
        }
        if (embedded > 0) {
            embeddedCounter.increment(embedded);
        }

        refreshGauges();
        boolean limitReached = (candidates.size() >= chunksPerRun && missing.get() > 0)
                || (transcriptIds.size() >= transcriptsPerRun && unchunked.get() > 0);
        String stopReason = aborted ? "error"
                : limitReached ? "batch_limit"
                : itemErrors > 0 ? "partial_error"
                : "complete";
        Object[] fields = {ACTION, TRANSCRIPT_EMBEDDING_CATCHUP, STATUS, aborted || itemErrors > 0 ? FAILED : SUCCESS,
                CHUNKED, chunked, EMBEDDED, embedded, UNCHUNKED, unchunked.get(), MISSING, missing.get(),
                REJECTED, rejected.get(), ITEM_ERRORS, itemErrors, STOP_REASON, stopReason,
                DURATION_S, formatDurationSeconds(startedAt)};
        if (aborted || itemErrors > 0) {
            logger.warn(fields);
        } else {
            logger.info(fields);
        }
        return new CatchupResult(chunked, embedded, missing.get(), itemErrors, stopReason);
    }

    private SubBatchOutcome embedSubBatch(List<TranscriptChunkEmbeddingCandidate> batch) {
        List<String> texts = new ArrayList<>(batch.size());
        List<TranscriptChunkEmbeddingCandidate> prepared = new ArrayList<>(batch.size());
        Set<Long> failed = new LinkedHashSet<>();
        for (TranscriptChunkEmbeddingCandidate chunk : batch) {
            try {
                texts.add(textPreparer.formatPassage(chunk.title(), chunk.text()));
                prepared.add(chunk);
            } catch (RuntimeException e) {
                logger.warn(e, ACTION, TRANSCRIPT_EMBEDDING_CATCHUP, CHUNK_ID, chunk.id(),
                        MESSAGE, "Failed to prepare chunk text");
                failed.add(chunk.id());
            }
        }

        Map<Long, float[]> vectors = new LinkedHashMap<>();
        if (!prepared.isEmpty()) {
            try {
                List<float[]> result = embeddingClient.embed(texts);
                for (int i = 0; i < prepared.size(); i++) {
                    vectors.put(prepared.get(i).id(), result.get(i));
                }
            } catch (EmbeddingException e) {
                if (e.isAvailabilityError()) {
                    logAbort(e, "Ollama availability error; run ended");
                    return new SubBatchOutcome(0, 0, true);
                }
                if (prepared.size() == 1) {
                    logItemFailure(e, prepared.getFirst().id());
                    failed.add(prepared.getFirst().id());
                } else {
                    for (int i = 0; i < prepared.size(); i++) {
                        long chunkId = prepared.get(i).id();
                        try {
                            vectors.put(chunkId, embeddingClient.embed(List.of(texts.get(i))).getFirst());
                        } catch (EmbeddingException itemEx) {
                            if (itemEx.isAvailabilityError()) {
                                logAbort(itemEx, "Ollama availability error during item-by-item retry; run ended");
                                return saveAndAbort(vectors);
                            }
                            logItemFailure(itemEx, chunkId);
                            failed.add(chunkId);
                        } catch (RuntimeException itemEx) {
                            logAbort(itemEx, "Unexpected embedding error during item-by-item retry; run ended");
                            return saveAndAbort(vectors);
                        }
                    }
                }
            } catch (RuntimeException e) {
                logAbort(e, "Unexpected embedding error; run ended");
                return new SubBatchOutcome(0, 0, true);
            }
        }

        // the probe judges failed embedding calls only; a text that cannot be prepared is the chunk's own fault
        if (vectors.isEmpty() && !prepared.isEmpty() && !probeSucceeds()) {
            logAbort(null, "No chunk of the sub-batch embedded and the probe failed; run ended without attempts");
            return new SubBatchOutcome(0, 0, true);
        }
        int saved = 0;
        try {
            saved = save(vectors);
            if (!failed.isEmpty()) {
                store.incrementAttempts(failed);
            }
            return new SubBatchOutcome(saved, failed.size(), false);
        } catch (RuntimeException e) {
            logAbort(e, "Failed to persist chunk embeddings or attempts; run ended");
            return new SubBatchOutcome(saved, failed.size(), true);
        }
    }

    /** Ends the run but keeps the vectors the item-by-item retry already produced. */
    private SubBatchOutcome saveAndAbort(Map<Long, float[]> vectors) {
        try {
            return new SubBatchOutcome(save(vectors), 0, true);
        } catch (RuntimeException e) {
            logAbort(e, "Failed to persist chunk embeddings of the ended run");
            return new SubBatchOutcome(0, 0, true);
        }
    }

    private boolean probeSucceeds() {
        try {
            embeddingClient.embed(List.of(PROBE_TEXT));
            return true;
        } catch (RuntimeException e) {
            return false;
        }
    }

    private int save(Map<Long, float[]> vectors) {
        return vectors.isEmpty() ? 0 : store.saveBatch(vectors);
    }

    private void logItemFailure(EmbeddingException e, long chunkId) {
        logger.warn(e, ACTION, TRANSCRIPT_EMBEDDING_CATCHUP, CHUNK_ID, chunkId, MESSAGE, "Failed to embed chunk");
    }

    private void logAbort(Throwable e, String message) {
        if (e == null) {
            logger.warn(ACTION, TRANSCRIPT_EMBEDDING_CATCHUP, MESSAGE, message);
        } else {
            logger.warn(e, ACTION, TRANSCRIPT_EMBEDDING_CATCHUP, MESSAGE, message);
        }
    }

    private void refreshGauges() {
        try {
            unchunked.set(store.countUnchunked());
            missing.set(store.countWithoutEmbedding());
            rejected.set(store.countRejected());
        } catch (RuntimeException e) {
            logger.warn(e, ACTION, TRANSCRIPT_EMBEDDING_CATCHUP, MESSAGE, "Failed to refresh transcript chunk counts");
        }
    }

    private String formatDurationSeconds(Instant startedAt) {
        double seconds = Math.max(0L, Duration.between(startedAt, clock.instant()).toMillis()) / 1000.0;
        return String.format(Locale.ROOT, "%.2f", seconds);
    }
}
