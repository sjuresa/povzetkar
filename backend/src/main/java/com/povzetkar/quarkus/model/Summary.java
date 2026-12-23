package com.povzetkar.quarkus.model;

import io.quarkus.panache.common.Sort;
import jakarta.persistence.Basic;
import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.FetchType;
import jakarta.persistence.GeneratedValue;
import jakarta.persistence.GenerationType;
import jakarta.persistence.Id;
import jakarta.persistence.JoinColumn;
import jakarta.persistence.OneToOne;
import jakarta.persistence.Table;
import jakarta.persistence.TypedQuery;
import org.hibernate.annotations.Array;
import org.hibernate.annotations.JdbcTypeCode;
import org.hibernate.type.SqlTypes;

import java.time.Instant;
import java.time.LocalDate;
import java.util.Collection;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Objects;
import java.util.Optional;
import java.util.Set;

@Entity
@Table(name = "summaries")
public class Summary extends BaseAuditableEntity {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    public Long id;

    @Column(name = "uuid", unique = true, length = 36)
    public String uuid;

    @Column(name = "summary_text", nullable = false)
    public String summaryText;

    @OneToOne
    @JoinColumn(name = "content_item_id", nullable = false)
    public ContentItem contentItem;

    @Column(name = "briefing_date", nullable = false)
    public LocalDate briefingDate;

    @Basic(fetch = FetchType.LAZY)
    @Column(name = "embedding")
    @JdbcTypeCode(SqlTypes.VECTOR)
    @Array(length = 768)
    public float[] embedding;

    // Default constructor for JPA
    public Summary() {
    }

    public Summary(String summaryText, ContentItem contentItem, LocalDate briefingDate) {
        this.summaryText = summaryText;
        this.contentItem = contentItem;
        this.briefingDate = briefingDate;
    }

    public void share() {
        if (this.uuid == null) {
            this.uuid = java.util.UUID.randomUUID().toString();
        }
    }

    public void unshare() {
        this.uuid = null;
    }

    public static Summary findByContentId(Long id){
        return find("contentItem.id", id).firstResult();
    }

    public static Optional<Summary> findByIdWithAssociations(Long id) {
        return find("FROM Summary s LEFT JOIN FETCH s.contentItem ci LEFT JOIN FETCH ci.contentSource WHERE s.id = ?1", id).firstResultOptional();
    }

    public static Optional<Summary> findByUuidWithAssociations(String uuid) {
        return find("FROM Summary s LEFT JOIN FETCH s.contentItem ci LEFT JOIN FETCH ci.contentSource WHERE s.uuid = ?1", uuid).firstResultOptional();
    }

    public static Optional<Summary> findByContentIdWithAssociations(Long contentId) {
        return find("FROM Summary s LEFT JOIN FETCH s.contentItem ci LEFT JOIN FETCH ci.contentSource WHERE ci.id = ?1", contentId).firstResultOptional();
    }

    /** Like {@link #findByContentIdWithAssociations}, but empty when the item is not visible in the scope (POV-219). */
    public static Optional<Summary> findVisibleByContentIdWithAssociations(Long contentId, ContentScope scope) {
        if (scope.isUnrestricted()) {
            return findByContentIdWithAssociations(contentId);
        }
        return find("FROM Summary s LEFT JOIN FETCH s.contentItem ci LEFT JOIN FETCH ci.contentSource WHERE ci.id = :id and "
                        + ContentItem.visibleToViewer("ci"),
                Map.of("id", contentId, "viewer", scope.viewer()))
                .firstResultOptional();
    }

    /** The ids among {@code contentItemIds} that have a summary. */
    public static Set<Long> findContentItemIdsWithSummary(Collection<Long> contentItemIds) {
        if (contentItemIds == null || contentItemIds.isEmpty()) {
            return Set.of();
        }
        return new HashSet<>(getEntityManager()
                .createQuery("SELECT s.contentItem.id FROM Summary s WHERE s.contentItem.id IN :ids", Long.class)
                .setParameter("ids", contentItemIds)
                .getResultList());
    }

    /**
     * Loads a page of summaries (ids already paged) with item, source and topics. Pages over ids first like
     * {@link ContentItem#listByIdsWithAssociations}, for consistency: with {@code Summary} as the root, paging
     * this collection fetch directly would work on Hibernate 7.4 (only a {@code ContentItem} root is affected).
     * The summary alias is {@code s}.
     */
    public static List<Summary> listByIdsWithAssociations(List<Long> ids, Sort sort) {
        return list("SELECT s FROM Summary s JOIN FETCH s.contentItem ci LEFT JOIN FETCH ci.contentSource cs LEFT JOIN FETCH cs.topics WHERE s.id IN ?1",
                sort, ids);
    }

    public static List<Summary> findByTopicAndDateRange(Long topicId, LocalDate date) {
        return find("from Summary s where s.contentItem.contentSource.id in " +
                        "(select cs.id from ContentSource cs join cs.topics t where t.id = ?1) and s.briefingDate = ?2 order by s.id",
                topicId, date).list();
    }

    public static Optional<Summary> findByUuid(String uuid) {
        return find("uuid", uuid).firstResultOptional();
    }

    public static long countWithoutEmbedding() {
        return count("embedding IS NULL");
    }

    public static List<SummaryEmbeddingCandidate> findEmbeddingCandidates(int limit) {
        if (limit <= 0) {
            return List.of();
        }
        return getEntityManager()
                .createQuery(
                        "SELECT new com.povzetkar.quarkus.model.SummaryEmbeddingCandidate("
                                + "s.id, s.contentItem.title, s.summaryText) "
                                + "FROM Summary s WHERE s.embedding IS NULL ORDER BY s.id DESC",
                        SummaryEmbeddingCandidate.class)
                .setMaxResults(limit)
                .getResultList();
    }

    /**
     * Non-versioned bulk update for catch-up persistence: avoids loading {@code summaryText}/{@code ContentItem},
     * does not fire {@code @PreUpdate}, and does not bump {@code version} or {@code updatedAt}.
     */
    public static int updateEmbedding(Long id, float[] embedding) {
        return getEntityManager()
                .createQuery("UPDATE Summary s SET s.embedding = :embedding WHERE s.id = :id")
                .setParameter("embedding", embedding)
                .setParameter("id", id)
                .executeUpdate();
    }

    /** Filters of a semantic search; every part is optional. {@code publishedBefore} is exclusive. */
    public record SearchFilter(Long sourceId, Long topicId, Instant publishedFrom, Instant publishedBefore) {
    }

    /**
     * The summaries visible in the scope and matching the filter, nearest to {@code query} first (cosine distance).
     * {@code + 0} in the ordering keeps the database off the HNSW index: the scan is exact and complete (ADR-0014).
     * The item alias is {@code c}.
     */
    public static List<SummaryMatch> findMostSimilar(float[] query, ContentScope scope, SearchFilter filter, int limit) {
        StringBuilder hql = new StringBuilder(
                "SELECT new com.povzetkar.quarkus.model.SummaryMatch(s.id, c.id, cosine_distance(s.embedding, :query)) "
                        + "FROM Summary s JOIN s.contentItem c WHERE s.embedding IS NOT NULL");
        Map<String, Object> params = new HashMap<>();
        params.put("query", query);
        ContentItem.appendSearchConditions(hql, params, scope, filter);
        // ties by content item id, as the fused ranking orders them (POV-254): the limit must not cut the other one
        hql.append(" ORDER BY cosine_distance(s.embedding, :query) + 0, c.id");

        TypedQuery<SummaryMatch> typed = getEntityManager().createQuery(hql.toString(), SummaryMatch.class);
        params.forEach(typed::setParameter);
        return typed.setMaxResults(limit).getResultList();
    }

    /**
     * Distances of the embedded summaries of the given items (POV-254: fills the summary signal of videos found
     * through their transcript). No scope or filter: the ids come from an already scoped query.
     */
    public static List<SummaryMatch> findDistances(float[] query, Collection<Long> contentItemIds) {
        if (contentItemIds.isEmpty()) {
            return List.of();
        }
        return getEntityManager()
                .createQuery("SELECT new com.povzetkar.quarkus.model.SummaryMatch("
                                + "s.id, s.contentItem.id, cosine_distance(s.embedding, :query)) "
                                + "FROM Summary s WHERE s.contentItem.id IN :ids AND s.embedding IS NOT NULL",
                        SummaryMatch.class)
                .setParameter("query", query)
                .setParameter("ids", contentItemIds)
                .getResultList();
    }

    /**
     * The summary texts of the given items by content item id, embedded or not; items without a summary are absent.
     * A projection, so neither the eager {@code contentItem} (with its transcript) nor the vector is loaded.
     */
    public static Map<Long, String> findTextsByContentItemIds(Collection<Long> contentItemIds) {
        if (contentItemIds.isEmpty()) {
            return Map.of();
        }
        List<Object[]> rows = getEntityManager()
                .createQuery("SELECT s.contentItem.id, s.summaryText FROM Summary s WHERE s.contentItem.id IN :ids",
                        Object[].class)
                .setParameter("ids", contentItemIds)
                .getResultList();
        Map<Long, String> texts = new HashMap<>(rows.size() * 2);
        for (Object[] row : rows) {
            texts.put((Long) row[0], (String) row[1]);
        }
        return texts;
    }

    public String getExecutiveSummary() {
        return SummaryOverview.from(summaryText);
    }

    @Override
    public boolean equals(Object o) {
        if (this == o) return true;
        if (o == null || getClass() != o.getClass()) return false;
        Summary summary = (Summary) o;
        if (id == null || summary.id == null) {
            return false;
        }
        return id.equals(summary.id);
    }
    @Override
    public int hashCode() {
        return Objects.hashCode(id);
    }
}
