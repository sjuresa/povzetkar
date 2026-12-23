package com.povzetkar.quarkus.model;

import io.quarkus.hibernate.orm.panache.PanacheEntityBase;
import jakarta.persistence.Basic;
import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.FetchType;
import jakarta.persistence.GeneratedValue;
import jakarta.persistence.GenerationType;
import jakarta.persistence.Id;
import jakarta.persistence.JoinColumn;
import jakarta.persistence.LockModeType;
import jakarta.persistence.ManyToOne;
import jakarta.persistence.Table;
import jakarta.persistence.TypedQuery;
import org.hibernate.annotations.Array;
import org.hibernate.annotations.JdbcTypeCode;
import org.hibernate.type.SqlTypes;

import java.time.Instant;
import java.util.Collection;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.Objects;
import java.util.function.Function;

/**
 * A passage of a video's transcript with its time span and embedding (V40, POV-254, ADR-0015).
 * The chunks of a video are replaced as a whole; they are deleted with their content item.
 */
@Entity
@Table(name = "transcript_chunks")
public class TranscriptChunk extends PanacheEntityBase {

    /** Failed attempts after which a chunk leaves the embedding queue; also in the V40 partial index predicate. */
    public static final int MAX_EMBEDDING_ATTEMPTS = 3;

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    public Long id;

    @ManyToOne(fetch = FetchType.LAZY)
    @JoinColumn(name = "content_item_id", nullable = false)
    public ContentItem contentItem;

    @Column(name = "chunk_index", nullable = false)
    public int chunkIndex;

    @Column(name = "start_seconds", nullable = false)
    public int startSeconds;

    @Column(name = "end_seconds", nullable = false)
    public int endSeconds;

    @Column(name = "text", nullable = false, columnDefinition = "TEXT")
    public String text;

    @Basic(fetch = FetchType.LAZY)
    @Column(name = "embedding")
    @JdbcTypeCode(SqlTypes.VECTOR)
    @Array(length = 768)
    public float[] embedding;

    @Column(name = "embedding_attempts", nullable = false)
    public int embeddingAttempts;

    public TranscriptChunk() {
    }

    /** Replaces the video's chunks with {@code drafts} (none: the transcript is only marked) and marks the transcript. */
    public static void replaceChunks(Long contentItemId, List<TranscriptChunkDraft> drafts, Instant chunkedAt) {
        delete("contentItem.id", contentItemId);
        ContentItem item = getEntityManager().getReference(ContentItem.class, contentItemId);
        for (TranscriptChunkDraft draft : drafts) {
            TranscriptChunk chunk = new TranscriptChunk();
            chunk.contentItem = item;
            chunk.chunkIndex = draft.index();
            chunk.startSeconds = draft.startSeconds();
            chunk.endSeconds = draft.endSeconds();
            chunk.text = draft.text();
            chunk.persist();
        }
        getEntityManager()
                .createQuery("UPDATE YouTubeVideo v SET v.transcriptChunkedAt = :chunkedAt WHERE v.id = :id")
                .setParameter("chunkedAt", chunkedAt)
                .setParameter("id", contentItemId)
                .executeUpdate();
    }

    /** Drops the video's chunks and puts its transcript back into the chunking queue (manual re-fetch). */
    public static void clearChunks(YouTubeVideo video) {
        // the row first, by a bulk statement (the entity never writes the mark, see YouTubeVideo.transcriptChunkedAt):
        // it waits for a running chunkIfUnmarked, so the delete below also sees the chunks that run has committed
        getEntityManager()
                .createQuery("UPDATE YouTubeVideo v SET v.transcriptChunkedAt = NULL WHERE v.id = :id")
                .setParameter("id", video.id)
                .executeUpdate();
        delete("contentItem.id", video.id);
    }

    /**
     * Chunks the video's stored transcript and replaces its chunks, unless it is gone, has no transcript or is
     * already marked. The row is locked first, so a concurrent re-fetch waits and then re-queues the new transcript
     * instead of being overwritten by chunks of the old one.
     *
     * @return {@code true} when the transcript was chunked and marked
     */
    public static boolean chunkIfUnmarked(Long contentItemId, Function<String, List<TranscriptChunkDraft>> chunker,
                                          Instant chunkedAt) {
        YouTubeVideo video = getEntityManager().find(YouTubeVideo.class, contentItemId, LockModeType.PESSIMISTIC_WRITE);
        if (video == null || video.transcript == null || video.transcriptChunkedAt != null) {
            return false;
        }
        replaceChunks(contentItemId, chunker.apply(video.transcript), chunkedAt);
        return true;
    }

    public static long countUnchunked() {
        return getEntityManager()
                .createQuery("SELECT count(v) FROM YouTubeVideo v "
                        + "WHERE v.transcript IS NOT NULL AND v.transcriptChunkedAt IS NULL", Long.class)
                .getSingleResult();
    }

    /** Ids of stored transcripts not chunked yet, newest first; each is read and chunked in its own transaction. */
    public static List<Long> findUnchunkedIds(int limit) {
        if (limit <= 0) {
            return List.of();
        }
        return getEntityManager()
                .createQuery("SELECT v.id FROM YouTubeVideo v WHERE v.transcript IS NOT NULL "
                        + "AND v.transcriptChunkedAt IS NULL ORDER BY v.id DESC", Long.class)
                .setMaxResults(limit)
                .getResultList();
    }

    /** Chunks still to be embedded: without a vector and below the attempt limit. */
    public static long countWithoutEmbedding() {
        return count("embedding IS NULL AND embeddingAttempts < ?1", MAX_EMBEDDING_ATTEMPTS);
    }

    /** Chunks that left the queue: without a vector after {@link #MAX_EMBEDDING_ATTEMPTS} failed attempts. */
    public static long countRejected() {
        return count("embedding IS NULL AND embeddingAttempts >= ?1", MAX_EMBEDDING_ATTEMPTS);
    }

    public static List<TranscriptChunkEmbeddingCandidate> findEmbeddingCandidates(int limit) {
        if (limit <= 0) {
            return List.of();
        }
        return getEntityManager()
                .createQuery("SELECT new com.povzetkar.quarkus.model.TranscriptChunkEmbeddingCandidate("
                                + "c.id, c.contentItem.title, c.text) "
                                + "FROM TranscriptChunk c "
                                + "WHERE c.embedding IS NULL AND c.embeddingAttempts < :maxAttempts "
                                + "ORDER BY c.contentItem.id DESC, c.chunkIndex",
                        TranscriptChunkEmbeddingCandidate.class)
                .setParameter("maxAttempts", MAX_EMBEDDING_ATTEMPTS)
                .setMaxResults(limit)
                .getResultList();
    }

    public static int updateEmbedding(Long id, float[] embedding) {
        return getEntityManager()
                .createQuery("UPDATE TranscriptChunk c SET c.embedding = :embedding WHERE c.id = :id")
                .setParameter("embedding", embedding)
                .setParameter("id", id)
                .executeUpdate();
    }

    public static int incrementAttempts(Collection<Long> ids) {
        if (ids.isEmpty()) {
            return 0;
        }
        return getEntityManager()
                .createQuery("UPDATE TranscriptChunk c SET c.embeddingAttempts = c.embeddingAttempts + 1 "
                        + "WHERE c.id IN :ids")
                .setParameter("ids", ids)
                .executeUpdate();
    }

    /**
     * The videos visible in the scope and matching the filter, nearest first by their nearest embedded chunk. Exact
     * scan without a vector index (ADR-0015); {@code + 0} keeps it so if an index is added without the switch.
     */
    public static List<VideoMatch> findMostSimilarVideos(float[] query, ContentScope scope, Summary.SearchFilter filter,
                                                         int limit) {
        StringBuilder hql = new StringBuilder(
                "SELECT new com.povzetkar.quarkus.model.VideoMatch(c.id, min(cosine_distance(t.embedding, :query))) "
                        + "FROM TranscriptChunk t JOIN t.contentItem c WHERE t.embedding IS NOT NULL");
        Map<String, Object> params = new HashMap<>();
        params.put("query", query);
        ContentItem.appendSearchConditions(hql, params, scope, filter);
        hql.append(" GROUP BY c.id ORDER BY min(cosine_distance(t.embedding, :query)) + 0, c.id");

        TypedQuery<VideoMatch> typed = getEntityManager().createQuery(hql.toString(), VideoMatch.class);
        params.forEach(typed::setParameter);
        return typed.setMaxResults(limit).getResultList();
    }

    /**
     * Up to {@code perVideo} nearest embedded chunks of each given video, per video nearest first. No scope or filter:
     * the ids come from already scoped queries. Native SQL for the window function over the vector distance.
     */
    public static List<ChunkMatch> findTopForVideos(float[] query, Collection<Long> contentItemIds, int perVideo) {
        if (contentItemIds.isEmpty() || perVideo <= 0) {
            return List.of();
        }
        @SuppressWarnings("unchecked")
        List<Object[]> rows = getEntityManager()
                .createNativeQuery("SELECT content_item_id, text, start_seconds, distance FROM ("
                        + "SELECT t.content_item_id, t.text, t.start_seconds, t.chunk_index, "
                        + "t.embedding <=> CAST(:query AS vector) AS distance, "
                        + "row_number() OVER (PARTITION BY t.content_item_id "
                        + "ORDER BY t.embedding <=> CAST(:query AS vector), t.chunk_index) AS position "
                        + "FROM transcript_chunks t "
                        + "WHERE t.content_item_id IN (:ids) AND t.embedding IS NOT NULL) ranked "
                        + "WHERE position <= :perVideo ORDER BY content_item_id, distance, chunk_index")
                .setParameter("query", toVectorLiteral(query))
                .setParameter("ids", contentItemIds)
                .setParameter("perVideo", perVideo)
                .getResultList();
        return rows.stream()
                .map(r -> new ChunkMatch(((Number) r[0]).longValue(), (String) r[1], ((Number) r[2]).intValue(),
                        ((Number) r[3]).doubleValue()))
                .toList();
    }

    private static String toVectorLiteral(float[] vector) {
        StringBuilder sb = new StringBuilder(vector.length * 8 + 2).append('[');
        for (int i = 0; i < vector.length; i++) {
            if (i > 0) {
                sb.append(',');
            }
            sb.append(vector[i]);
        }
        return sb.append(']').toString();
    }

    @Override
    public boolean equals(Object o) {
        if (this == o) return true;
        if (o == null || getClass() != o.getClass()) return false;
        TranscriptChunk that = (TranscriptChunk) o;
        return id != null && id.equals(that.id);
    }

    @Override
    public int hashCode() {
        return Objects.hashCode(id);
    }
}
