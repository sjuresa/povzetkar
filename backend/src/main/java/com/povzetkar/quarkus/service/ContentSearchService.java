package com.povzetkar.quarkus.service;

import com.povzetkar.quarkus.api.exception.BusinessRuleException;
import com.povzetkar.quarkus.model.ChunkMatch;
import com.povzetkar.quarkus.model.ContentItem;
import com.povzetkar.quarkus.model.ContentScope;
import com.povzetkar.quarkus.model.Summary;
import com.povzetkar.quarkus.model.SummaryMatch;
import com.povzetkar.quarkus.model.SummaryOverview;
import com.povzetkar.quarkus.model.TranscriptChunk;
import com.povzetkar.quarkus.model.VideoMatch;
import com.povzetkar.quarkus.service.embedding.EmbeddingException;
import com.povzetkar.quarkus.service.embedding.OllamaEmbeddingClient;
import com.povzetkar.quarkus.service.embedding.SummaryEmbeddingTextPreparer;
import io.micrometer.core.instrument.MeterRegistry;
import io.micrometer.core.instrument.Timer;
import jakarta.enterprise.context.ApplicationScoped;
import jakarta.inject.Inject;
import jakarta.ws.rs.core.Response;
import org.jboss.logging.Logger;

import java.util.ArrayList;
import java.util.Comparator;
import java.util.HashMap;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.function.Function;
import java.util.stream.Collectors;

/**
 * Semantic search over summaries and transcript passages (POV-243, POV-254): embeds the query once, finds the nearest
 * summaries (A) and the videos with the nearest transcript chunks (B) in the caller's scope, and ranks the union of
 * both by the weighted mean of the two signals. Every hit carries its summary similarity and up to {@value #PASSAGES} passages.
 */
@ApplicationScoped
public class ContentSearchService {

    private static final Logger LOG = Logger.getLogger(ContentSearchService.class);
    static final int PASSAGES = 3;
    /** Candidates per query: the weighted mean can lift a video that is not among the first hits of either query. */
    static final int CANDIDATES = 50;
    /** Weight of the summary; the rest is the nearest passage. Chosen by the POV-254 quality report (ADR-0015). */
    private static final double SUMMARY_WEIGHT = 0.4;

    /** A transcript passage of a hit with its cosine similarity to the query. */
    public record Passage(String text, int startSeconds, double score) {
    }

    /**
     * A found video. {@code summaryOverview} is {@code null} without a summary; {@code summaryScore} is {@code null}
     * without an embedded summary; {@code passages} is empty without an embedded chunk; {@code score} ranks the hits.
     */
    public record Hit(ContentItem item, String summaryOverview, Double summaryScore, List<Passage> passages,
                      double score) {
    }

    private final OllamaEmbeddingClient embeddingClient;
    private final SummaryEmbeddingTextPreparer textPreparer;
    private final Timer summaryQueryTimer;
    private final Timer chunkQueryTimer;

    @Inject
    public ContentSearchService(OllamaEmbeddingClient embeddingClient, SummaryEmbeddingTextPreparer textPreparer,
                                MeterRegistry meterRegistry) {
        this.embeddingClient = embeddingClient;
        this.textPreparer = textPreparer;
        // the summary query keeps the POV-243 timer, the signal of the ADR-0014 switch rule
        this.summaryQueryTimer = meterRegistry.timer("povzetkar_search_query_seconds");
        // the chunk query is the signal of the ADR-0015 switch rule
        this.chunkQueryTimer = meterRegistry.timer("povzetkar_search_chunk_query_seconds");
    }

    /**
     * Deliberately not transactional: no database connection is held while the query is embedded.
     *
     * @return at most {@code limit} hits, highest score first, equal scores by content item id
     * @throws BusinessRuleException 503 {@code SEARCH_UNAVAILABLE} when the query cannot be embedded
     */
    public List<Hit> search(String query, ContentScope scope, Summary.SearchFilter filter, int limit) {
        float[] vector = embed(query);
        int candidateLimit = Math.max(limit, CANDIDATES);
        List<SummaryMatch> summaryMatches = summaryQueryTimer.record(
                () -> Summary.findMostSimilar(vector, scope, filter, candidateLimit));
        List<VideoMatch> videoMatches = chunkQueryTimer.record(
                () -> TranscriptChunk.findMostSimilarVideos(vector, scope, filter, candidateLimit));
        if (summaryMatches.isEmpty() && videoMatches.isEmpty()) {
            return List.of();
        }

        Map<Long, Double> summaryScores = new HashMap<>();
        summaryMatches.forEach(m -> summaryScores.put(m.contentItemId(), 1 - m.distance()));
        Set<Long> candidates = new LinkedHashSet<>(summaryScores.keySet());
        List<Long> chunkOnly = new ArrayList<>();
        for (VideoMatch match : videoMatches) {
            if (candidates.add(match.contentItemId())) {
                chunkOnly.add(match.contentItemId());
            }
        }
        Summary.findDistances(vector, chunkOnly).forEach(m -> summaryScores.put(m.contentItemId(), 1 - m.distance()));
        // a video's chunk signal: its nearest chunk from query B, or the best passage loaded for it
        Map<Long, Double> chunkScores = new HashMap<>();
        videoMatches.forEach(m -> chunkScores.put(m.contentItemId(), 1 - m.distance()));
        Map<Long, List<Passage>> passages = new HashMap<>();
        for (ChunkMatch chunk : TranscriptChunk.findTopForVideos(vector, candidates, PASSAGES)) {
            Passage passage = new Passage(chunk.text(), chunk.startSeconds(), 1 - chunk.distance());
            passages.computeIfAbsent(chunk.contentItemId(), id -> new ArrayList<>()).add(passage);
            chunkScores.merge(chunk.contentItemId(), passage.score(), Math::max);
        }

        record Ranked(long id, double score) {
        }
        List<Ranked> winners = candidates.stream()
                .map(id -> new Ranked(id, rankingScore(summaryScores.get(id), chunkScores.get(id))))
                .sorted(Comparator.comparingDouble(Ranked::score).reversed().thenComparingLong(Ranked::id))
                .limit(limit)
                .toList();
        List<Long> winnerIds = winners.stream().map(Ranked::id).toList();
        Map<Long, ContentItem> items = ContentItem.listByIdsWithSource(winnerIds).stream()
                .collect(Collectors.toMap(item -> item.id, Function.identity()));
        Map<Long, String> summaryTexts = Summary.findTextsByContentItemIds(winnerIds);

        List<Hit> hits = new ArrayList<>(winners.size());
        for (Ranked winner : winners) {
            ContentItem item = items.get(winner.id());
            if (item == null) {
                continue; // deleted between the queries
            }
            String summaryText = summaryTexts.get(winner.id());
            hits.add(new Hit(item, summaryText == null ? null : SummaryOverview.from(summaryText),
                    summaryScores.get(winner.id()), List.copyOf(passages.getOrDefault(winner.id(), List.of())), winner.score()));
        }
        return hits;
    }

    /** Weighted mean, or the only signal; every candidate has at least one (it was found through it). */
    private static double rankingScore(Double summaryScore, Double chunkScore) {
        if (summaryScore == null) {
            return chunkScore;
        }
        return chunkScore == null ? summaryScore : SUMMARY_WEIGHT * summaryScore + (1 - SUMMARY_WEIGHT) * chunkScore;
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
