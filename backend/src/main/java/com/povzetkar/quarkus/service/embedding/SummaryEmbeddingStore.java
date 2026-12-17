package com.povzetkar.quarkus.service.embedding;

import com.povzetkar.quarkus.model.Summary;
import com.povzetkar.quarkus.model.SummaryEmbeddingCandidate;
import jakarta.enterprise.context.ApplicationScoped;
import jakarta.transaction.Transactional;

import java.util.List;
import java.util.Map;

/**
 * Thin transactional boundary for summary embedding catch-up so database transactions
 * are never held open across HTTP calls to Ollama.
 */
@ApplicationScoped
public class SummaryEmbeddingStore {

    @Transactional
    public long countWithoutEmbedding() {
        return Summary.countWithoutEmbedding();
    }

    @Transactional
    public List<SummaryEmbeddingCandidate> findCandidates(int limit) {
        return Summary.findEmbeddingCandidates(limit);
    }

    @Transactional(Transactional.TxType.REQUIRES_NEW)
    public int saveBatch(Map<Long, float[]> embeddingsById) {
        if (embeddingsById == null || embeddingsById.isEmpty()) {
            return 0;
        }
        int updated = 0;
        for (Map.Entry<Long, float[]> entry : embeddingsById.entrySet()) {
            updated += Summary.updateEmbedding(entry.getKey(), entry.getValue());
        }
        return updated;
    }
}
