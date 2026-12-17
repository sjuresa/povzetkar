package com.povzetkar.quarkus.model;

import com.povzetkar.quarkus.builder.ContentItemBuilder;
import com.povzetkar.quarkus.builder.ContentSourceBuilder;
import com.povzetkar.quarkus.builder.SummaryBuilder;
import com.povzetkar.quarkus.service.embedding.SummaryEmbeddingStore;
import io.quarkus.narayana.jta.QuarkusTransaction;
import io.quarkus.test.TestTransaction;
import io.quarkus.test.junit.QuarkusTest;
import jakarta.inject.Inject;
import jakarta.persistence.EntityManager;
import jakarta.persistence.Persistence;
import org.junit.jupiter.api.Test;

import java.time.Instant;
import java.time.LocalDate;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.within;

/**
 * Verifies {@link Summary#embedding} mapping (V39, 768-dim pgvector), lazy loading,
 * catch-up queries, {@link SummaryEmbeddingStore} non-versioned batch updates,
 * cosine-distance ordering, and HNSW index usage against real PostgreSQL (QA rule 3).
 */
@QuarkusTest
class SummaryEmbeddingPersistenceTest {

    private static final int DIMENSION = 768;

    @Inject
    EntityManager em;

    @Inject
    SummaryEmbeddingStore store;

    @Test
    @TestTransaction
    void newSummaryHasNullEmbeddingAndVectorRoundTrips() {
        Summary emptySummary = persistSummary("No vector yet", "Summary text without vector");
        em.flush();
        em.clear();

        Summary reloadedEmpty = Summary.findById(emptySummary.id);
        assertThat(reloadedEmpty.embedding).isNull();

        float[] expected = unitVector(0, 1.0f);
        Summary withVector = persistSummary("With vector", "Summary text with vector");
        withVector.embedding = expected;
        em.flush();
        em.clear();

        Summary reloaded = Summary.findById(withVector.id);
        assertThat(reloaded.embedding).isNotNull().hasSize(DIMENSION);
        assertThat(reloaded.embedding[0]).isCloseTo(1.0f, within(1e-6f));
        assertThat(reloaded.embedding[1]).isCloseTo(0.0f, within(1e-6f));
    }

    @Test
    @TestTransaction
    void plainReadsDoNotEagerlyLoadEmbedding() {
        Summary summary = persistSummary("Lazy check", "Body for lazy check");
        summary.embedding = unitVector(3, 1.0f);
        em.flush();
        em.clear();

        Summary byId = Summary.findById(summary.id);
        assertThat(Persistence.getPersistenceUtil().isLoaded(byId, "embedding")).isFalse();
        assertThat(byId.embedding).isNotNull().hasSize(DIMENSION);
        assertThat(byId.embedding[3]).isCloseTo(1.0f, within(1e-6f));

        em.clear();

        Summary withAssociations = Summary.findByIdWithAssociations(summary.id).orElseThrow();
        assertThat(Persistence.getPersistenceUtil().isLoaded(withAssociations, "embedding")).isFalse();
        assertThat(withAssociations.embedding).isNotNull().hasSize(DIMENSION);
        assertThat(withAssociations.embedding[3]).isCloseTo(1.0f, within(1e-6f));
    }

    @Test
    @TestTransaction
    void countAndCandidatesSelectNewestMissingFirstAndRespectLimit() {
        long baselineMissing = Summary.countWithoutEmbedding();

        Summary oldestMissing = persistSummary("Oldest missing", "Oldest text");
        Summary alreadyEmbedded = persistSummary("Already embedded", "Embedded text");
        alreadyEmbedded.embedding = unitVector(5, 1.0f);
        Summary middleMissing = persistSummary("Middle missing", "Middle text");
        Summary newestMissing = persistSummary("Newest missing", "Newest text");
        em.flush();
        em.clear();

        assertThat(Summary.countWithoutEmbedding()).isEqualTo(baselineMissing + 3);

        List<SummaryEmbeddingCandidate> topTwo = Summary.findEmbeddingCandidates(2);
        assertThat(topTwo).hasSize(2);
        assertThat(topTwo.get(0)).isEqualTo(new SummaryEmbeddingCandidate(newestMissing.id, "Newest missing", "Newest text"));
        assertThat(topTwo.get(1)).isEqualTo(new SummaryEmbeddingCandidate(middleMissing.id, "Middle missing", "Middle text"));

        List<SummaryEmbeddingCandidate> all = Summary.findEmbeddingCandidates(100);
        List<Long> candidateIds = all.stream().map(SummaryEmbeddingCandidate::id).toList();
        assertThat(candidateIds)
                .containsSubsequence(newestMissing.id, middleMissing.id, oldestMissing.id)
                .doesNotContain(alreadyEmbedded.id);
    }

    @Test
    void saveBatchPersistsWithoutMutatingVersionOrUpdatedAtAndToleratesMissingIds() {
        Long[] createdIds = new Long[3];
        Integer[] originalVersion = new Integer[1];
        Instant[] originalUpdatedAt = new Instant[1];

        try {
            QuarkusTransaction.requiringNew().run(() -> {
                ContentSource source = ContentSourceBuilder.aContentSource().build();
                em.persist(source);
                ContentItem item = ContentItemBuilder.aContentItem()
                        .withContentSource(source)
                        .withTitle("Batch update title")
                        .build();
                em.persist(item);
                Summary summary = SummaryBuilder.aSummary()
                        .withContentItem(item)
                        .withSummaryText("Batch update body")
                        .withBriefingDate(LocalDate.of(2026, 12, 17))
                        .build();
                em.persist(summary);
                em.flush();
                em.clear();

                Summary persisted = Summary.findById(summary.id);
                createdIds[0] = summary.id;
                createdIds[1] = item.id;
                createdIds[2] = source.id;
                originalVersion[0] = persisted.version;
                originalUpdatedAt[0] = persisted.updatedAt;
            });

            float[] vector = unitVector(7, 1.0f);
            Map<Long, float[]> batch = new LinkedHashMap<>();
            batch.put(createdIds[0], vector);
            batch.put(-999_999L, unitVector(8, 1.0f));

            int updated = store.saveBatch(batch);
            assertThat(updated).isEqualTo(1);
            assertThat(store.saveBatch(Map.of())).isZero();

            QuarkusTransaction.requiringNew().run(() -> {
                Summary reloaded = Summary.findById(createdIds[0]);
                assertThat(reloaded).isNotNull();
                assertThat(reloaded.embedding).isNotNull().hasSize(DIMENSION);
                assertThat(reloaded.embedding[7]).isCloseTo(1.0f, within(1e-6f));
                assertThat(reloaded.version).isEqualTo(originalVersion[0]);
                assertThat(reloaded.updatedAt).isEqualTo(originalUpdatedAt[0]);
            });
        } finally {
            QuarkusTransaction.requiringNew().run(() -> {
                if (createdIds[0] != null) {
                    em.createQuery("DELETE FROM Summary s WHERE s.id = :id").setParameter("id", createdIds[0]).executeUpdate();
                }
                if (createdIds[1] != null) {
                    em.createQuery("DELETE FROM ContentItem ci WHERE ci.id = :id").setParameter("id", createdIds[1]).executeUpdate();
                }
                if (createdIds[2] != null) {
                    em.createQuery("DELETE FROM ContentSource cs WHERE cs.id = :id").setParameter("id", createdIds[2]).executeUpdate();
                }
            });
        }
    }

    @Test
    @TestTransaction
    void findNearestByEmbeddingOrdersByAscendingCosineDistance() {
        Summary exact = persistSummary("Exact match", "Exact body");
        exact.embedding = normalizedVector(1.0f, 0.0f);

        Summary diagonal = persistSummary("Diagonal match", "Diagonal body");
        diagonal.embedding = normalizedVector(0.7f, 0.7f);

        Summary orthogonal = persistSummary("Orthogonal match", "Orthogonal body");
        orthogonal.embedding = normalizedVector(0.0f, 1.0f);

        Summary withoutVector = persistSummary("No vector", "Null vector body");
        em.flush();
        em.clear();

        float[] query = normalizedVector(0.99f, 0.1f);
        List<Summary> nearest = Summary.findNearestByEmbedding(query, 2);

        assertThat(nearest).extracting(s -> s.id).containsExactly(exact.id, diagonal.id);
        assertThat(nearest).extracting(s -> s.id).doesNotContain(orthogonal.id, withoutVector.id);
    }

    @Test
    @TestTransaction
    void hnswIndexExistsAndIsUsedForCosineNearestNeighbourQuery() {
        for (int i = 0; i < 5; i++) {
            Summary s = persistSummary("HNSW seed " + i, "HNSW body " + i);
            s.embedding = unitVector(i, 1.0f);
        }
        em.flush();

        em.createNativeQuery("SET LOCAL enable_seqscan = off").executeUpdate();
        String queryLiteral = toVectorLiteral(unitVector(0, 1.0f));

        @SuppressWarnings("unchecked")
        List<String> planLines = em.createNativeQuery(
                        "EXPLAIN (FORMAT TEXT) SELECT id FROM summaries ORDER BY embedding <=> CAST(:q AS vector) LIMIT 2")
                .setParameter("q", queryLiteral)
                .getResultList();

        String plan = String.join("\n", planLines);
        assertThat(plan).contains("idx_summaries_embedding_hnsw");
    }

    private Summary persistSummary(String title, String summaryText) {
        ContentSource source = ContentSourceBuilder.aContentSource().build();
        em.persist(source);
        ContentItem item = ContentItemBuilder.aContentItem()
                .withContentSource(source)
                .withTitle(title)
                .build();
        em.persist(item);
        Summary summary = SummaryBuilder.aSummary()
                .withContentItem(item)
                .withSummaryText(summaryText)
                .withBriefingDate(LocalDate.of(2026, 12, 17))
                .build();
        em.persist(summary);
        return summary;
    }

    private static float[] unitVector(int index, float value) {
        float[] v = new float[DIMENSION];
        v[index] = value;
        return v;
    }

    private static float[] normalizedVector(float x, float y) {
        float[] v = new float[DIMENSION];
        float norm = (float) Math.sqrt(x * x + y * y);
        v[0] = x / norm;
        v[1] = y / norm;
        return v;
    }

    private static String toVectorLiteral(float[] vector) {
        StringBuilder sb = new StringBuilder(vector.length * 4 + 2);
        sb.append('[');
        for (int i = 0; i < vector.length; i++) {
            if (i > 0) {
                sb.append(',');
            }
            sb.append(vector[i]);
        }
        sb.append(']');
        return sb.toString();
    }
}
