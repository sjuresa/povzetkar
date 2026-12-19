package com.povzetkar.quarkus.service;

import com.povzetkar.quarkus.api.exception.BusinessRuleException;
import com.povzetkar.quarkus.model.ContentScope;
import com.povzetkar.quarkus.model.Summary;
import com.povzetkar.quarkus.model.SummaryMatch;
import com.povzetkar.quarkus.service.embedding.EmbeddingException;
import com.povzetkar.quarkus.service.embedding.OllamaEmbeddingClient;
import com.povzetkar.quarkus.service.embedding.SummaryEmbeddingTextPreparer;
import io.micrometer.core.instrument.MeterRegistry;
import io.micrometer.core.instrument.Timer;
import jakarta.enterprise.context.ApplicationScoped;
import jakarta.inject.Inject;
import jakarta.ws.rs.core.Response;
import org.jboss.logging.Logger;

import java.util.List;
import java.util.Map;
import java.util.Objects;
import java.util.function.Function;
import java.util.stream.Collectors;

/** Semantic search over summaries: embeds the query and returns the nearest summaries visible to the caller. */
@ApplicationScoped
public class SummarySearchService {

    private static final Logger LOG = Logger.getLogger(SummarySearchService.class);

    /** A found summary (item and source loaded) with its cosine similarity to the query. */
    public record Hit(Summary summary, double score) {
    }

    private final OllamaEmbeddingClient embeddingClient;
    private final SummaryEmbeddingTextPreparer textPreparer;
    private final Timer queryTimer;

    @Inject
    public SummarySearchService(OllamaEmbeddingClient embeddingClient, SummaryEmbeddingTextPreparer textPreparer,
                                MeterRegistry meterRegistry) {
        this.embeddingClient = embeddingClient;
        this.textPreparer = textPreparer;
        this.queryTimer = meterRegistry.timer("povzetkar_search_query_seconds");
    }

    /**
     * Deliberately not transactional: no database connection is held while the query is embedded.
     *
     * @return at most {@code limit} hits, most similar first
     * @throws BusinessRuleException 503 {@code SEARCH_UNAVAILABLE} when the query cannot be embedded
     */
    public List<Hit> search(String query, ContentScope scope, Summary.SearchFilter filter, int limit) {
        float[] vector = embed(query);
        List<SummaryMatch> matches = queryTimer.record(() -> Summary.findMostSimilar(vector, scope, filter, limit));
        if (matches.isEmpty()) {
            return List.of();
        }
        Map<Long, Summary> summaries = Summary.listByIdsWithItemAndSource(matches.stream().map(SummaryMatch::id).toList())
                .stream()
                .collect(Collectors.toMap(summary -> summary.id, Function.identity()));
        return matches.stream()
                .map(match -> {
                    // null when the summary was deleted between the two queries
                    Summary summary = summaries.get(match.id());
                    return summary == null ? null : new Hit(summary, 1 - match.distance());
                })
                .filter(Objects::nonNull)
                .toList();
    }

    private float[] embed(String query) {
        try {
            return embeddingClient.embedQuery(textPreparer.formatQuery(query));
        } catch (EmbeddingException e) {
            // never log the query text
            LOG.warnf("Search query embedding failed (availability error: %s): %s",
                    e.isAvailabilityError(), e.getMessage());
            throw new BusinessRuleException(Response.Status.SERVICE_UNAVAILABLE, "SEARCH_UNAVAILABLE",
                    "Semantic search is temporarily unavailable.");
        }
    }
}
