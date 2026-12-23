package com.povzetkar.quarkus.service.embedding;

import com.povzetkar.quarkus.model.TranscriptChunk;
import com.povzetkar.quarkus.model.TranscriptChunkDraft;
import com.povzetkar.quarkus.model.TranscriptChunkEmbeddingCandidate;
import jakarta.enterprise.context.ApplicationScoped;
import jakarta.transaction.Transactional;

import java.time.Instant;
import java.util.Collection;
import java.util.List;
import java.util.Map;
import java.util.function.Function;

/**
 * Transactional boundary of the transcript chunk catch-up: no transaction is held open across a call to Ollama,
 * and every write commits on its own (POV-254).
 */
@ApplicationScoped
public class TranscriptChunkStore {

    @Transactional
    public long countUnchunked() {
        return TranscriptChunk.countUnchunked();
    }

    @Transactional
    public List<Long> findUnchunkedIds(int limit) {
        return TranscriptChunk.findUnchunkedIds(limit);
    }

    /** Reads, chunks and replaces one transcript in one transaction under a row lock; {@code false} = skipped. */
    @Transactional(Transactional.TxType.REQUIRES_NEW)
    public boolean chunkTranscript(long contentItemId, Function<String, List<TranscriptChunkDraft>> chunker,
                                   Instant chunkedAt) {
        return TranscriptChunk.chunkIfUnmarked(contentItemId, chunker, chunkedAt);
    }

    @Transactional
    public long countWithoutEmbedding() {
        return TranscriptChunk.countWithoutEmbedding();
    }

    @Transactional
    public long countRejected() {
        return TranscriptChunk.countRejected();
    }

    @Transactional
    public List<TranscriptChunkEmbeddingCandidate> findEmbeddingCandidates(int limit) {
        return TranscriptChunk.findEmbeddingCandidates(limit);
    }

    @Transactional(Transactional.TxType.REQUIRES_NEW)
    public int saveBatch(Map<Long, float[]> embeddingsById) {
        int updated = 0;
        for (Map.Entry<Long, float[]> entry : embeddingsById.entrySet()) {
            updated += TranscriptChunk.updateEmbedding(entry.getKey(), entry.getValue());
        }
        return updated;
    }

    @Transactional(Transactional.TxType.REQUIRES_NEW)
    public int incrementAttempts(Collection<Long> chunkIds) {
        return TranscriptChunk.incrementAttempts(chunkIds);
    }
}
