package com.povzetkar.quarkus.service;

import com.povzetkar.quarkus.api.exception.BusinessRuleException;
import com.povzetkar.quarkus.builder.YouTubeVideoBuilder;
import com.povzetkar.quarkus.model.ChunkMatch;
import com.povzetkar.quarkus.model.ContentItem;
import com.povzetkar.quarkus.model.ContentScope;
import com.povzetkar.quarkus.model.Summary;
import com.povzetkar.quarkus.model.SummaryMatch;
import com.povzetkar.quarkus.model.TranscriptChunk;
import com.povzetkar.quarkus.model.VideoMatch;
import com.povzetkar.quarkus.service.ContentSearchService.Hit;
import com.povzetkar.quarkus.service.ContentSearchService.Passage;
import com.povzetkar.quarkus.service.embedding.EmbeddingException;
import com.povzetkar.quarkus.service.embedding.OllamaEmbeddingClient;
import io.quarkus.panache.mock.PanacheMock;
import io.quarkus.test.InjectMock;
import io.quarkus.test.junit.QuarkusTest;
import jakarta.inject.Inject;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;

import java.util.List;
import java.util.Map;
import java.util.Set;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.anyCollection;
import static org.mockito.ArgumentMatchers.anyInt;
import static org.mockito.ArgumentMatchers.argThat;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.when;

@QuarkusTest
class ContentSearchServiceTest {

    private static final ContentScope SCOPE = ContentScope.unrestricted();
    private static final Summary.SearchFilter FILTER = new Summary.SearchFilter(null, null, null, null);
    private static final float[] VECTOR = {1f};

    @Inject
    ContentSearchService service;

    @InjectMock
    OllamaEmbeddingClient embeddingClient;

    @BeforeEach
    void setUp() {
        PanacheMock.mock(Summary.class);
        PanacheMock.mock(TranscriptChunk.class);
        PanacheMock.mock(ContentItem.class);
        when(embeddingClient.embedQuery("task: search result | query: vectors")).thenReturn(VECTOR);
        when(Summary.findMostSimilar(any(), any(), any(), anyInt())).thenReturn(List.of());
        when(TranscriptChunk.findMostSimilarVideos(any(), any(), any(), anyInt())).thenReturn(List.of());
        when(Summary.findDistances(any(), anyCollection())).thenReturn(List.of());
        when(TranscriptChunk.findTopForVideos(any(), anyCollection(), anyInt())).thenReturn(List.of());
        when(Summary.findTextsByContentItemIds(anyCollection())).thenReturn(Map.of());
    }

    @Test
    void videosRankByBothSignalsWeightedAndCarryBoth() {
        ContentItem one = item(1L);
        ContentItem two = item(2L);
        ContentItem three = item(3L);
        // A: summaries — item 1 at similarity 0.75, item 2 at 0.5
        when(Summary.findMostSimilar(VECTOR, SCOPE, FILTER, 50))
                .thenReturn(List.of(new SummaryMatch(11L, 1L, 0.25), new SummaryMatch(12L, 2L, 0.5)));
        // B: videos by their nearest chunk — item 3 at 0.875, item 2 at 0.625
        when(TranscriptChunk.findMostSimilarVideos(VECTOR, SCOPE, FILTER, 50))
                .thenReturn(List.of(new VideoMatch(3L, 0.125), new VideoMatch(2L, 0.375)));
        // fill-in: the summary of item 3, found only through B
        when(Summary.findDistances(eq(VECTOR), argThat(ids -> Set.copyOf(ids).equals(Set.of(3L)))))
                .thenReturn(List.of(new SummaryMatch(13L, 3L, 0.625)));
        when(TranscriptChunk.findTopForVideos(eq(VECTOR), argThat(ids -> Set.copyOf(ids).equals(Set.of(1L, 2L, 3L))), eq(3)))
                .thenReturn(List.of(new ChunkMatch(2L, "two a", 40, 0.375),
                        new ChunkMatch(3L, "three a", 10, 0.125), new ChunkMatch(3L, "three b", 90, 0.5)));
        when(ContentItem.listByIdsWithSource(anyCollection())).thenReturn(List.of(one, two, three));
        when(Summary.findTextsByContentItemIds(anyCollection())).thenReturn(Map.of(
                1L, "One.\n\n### Main Topics Discussed\n* Full text", 2L, "Two.", 3L, "Three."));

        List<Hit> hits = service.search("vectors", SCOPE, FILTER, 3);

        assertThat(hits).containsExactly(
                new Hit(one, "One.", 0.75, List.of(), 0.75), // no passage: the summary alone
                new Hit(three, "Three.", 0.375, List.of(new Passage("three a", 10, 0.875), new Passage("three b", 90, 0.5)),
                        0.4 * 0.375 + 0.6 * 0.875),
                new Hit(two, "Two.", 0.5, List.of(new Passage("two a", 40, 0.625)), 0.4 * 0.5 + 0.6 * 0.625));
    }

    @Test
    void aVideoThatOnlyMentionsTheTopicRanksBelowOneAboutIt() {
        ContentItem about = item(1L);
        ContentItem mention = item(2L);
        when(Summary.findMostSimilar(any(), any(), any(), anyInt()))
                .thenReturn(List.of(new SummaryMatch(11L, 1L, 0.5), new SummaryMatch(12L, 2L, 0.875)));
        when(TranscriptChunk.findMostSimilarVideos(any(), any(), any(), anyInt()))
                .thenReturn(List.of(new VideoMatch(2L, 0.375), new VideoMatch(1L, 0.4375)));
        when(ContentItem.listByIdsWithSource(anyCollection())).thenReturn(List.of(about, mention));

        // the mention has the nearest passage of all (0.625 against 0.5625) but a summary about something else
        assertThat(service.search("vectors", SCOPE, FILTER, 2)).extracting(hit -> hit.item().id).containsExactly(1L, 2L);
    }

    @Test
    void aVideoFoundOnlyThroughItsSummaryIsRankedWithItsPassageToo() {
        ContentItem nine = item(9L);
        when(Summary.findMostSimilar(any(), any(), any(), anyInt())).thenReturn(List.of(new SummaryMatch(19L, 9L, 0.5)));
        when(TranscriptChunk.findTopForVideos(any(), anyCollection(), anyInt()))
                .thenReturn(List.of(new ChunkMatch(9L, "nine", 30, 0.25)));
        when(ContentItem.listByIdsWithSource(anyCollection())).thenReturn(List.of(nine));

        assertThat(service.search("vectors", SCOPE, FILTER, 5)).containsExactly(
                new Hit(nine, null, 0.5, List.of(new Passage("nine", 30, 0.75)), 0.4 * 0.5 + 0.6 * 0.75));
    }

    @Test
    void aVideoWithoutASummaryHasNullSummaryAndScore() {
        ContentItem four = item(4L);
        when(TranscriptChunk.findMostSimilarVideos(any(), any(), any(), anyInt())).thenReturn(List.of(new VideoMatch(4L, 0.25)));
        when(TranscriptChunk.findTopForVideos(any(), anyCollection(), anyInt())).thenReturn(List.of(new ChunkMatch(4L, "four", 5, 0.25)));
        when(ContentItem.listByIdsWithSource(anyCollection())).thenReturn(List.of(four));

        assertThat(service.search("vectors", SCOPE, FILTER, 5))
                .containsExactly(new Hit(four, null, null, List.of(new Passage("four", 5, 0.75)), 0.75));
    }

    @Test
    void aSummaryNotEmbeddedYetGivesItsOverviewButNoScore() {
        ContentItem five = item(5L);
        when(TranscriptChunk.findMostSimilarVideos(any(), any(), any(), anyInt())).thenReturn(List.of(new VideoMatch(5L, 0.5)));
        when(TranscriptChunk.findTopForVideos(any(), anyCollection(), anyInt())).thenReturn(List.of(new ChunkMatch(5L, "five", 0, 0.5)));
        when(ContentItem.listByIdsWithSource(anyCollection())).thenReturn(List.of(five));
        when(Summary.findTextsByContentItemIds(anyCollection())).thenReturn(Map.of(5L, "Not embedded."));

        assertThat(service.search("vectors", SCOPE, FILTER, 5))
                .containsExactly(new Hit(five, "Not embedded.", null, List.of(new Passage("five", 0, 0.5)), 0.5));
    }

    @Test
    void equalScoresAreOrderedByContentItemIdAndTheLimitApplies() {
        ContentItem six = item(6L);
        ContentItem seven = item(7L);
        when(Summary.findMostSimilar(any(), any(), any(), anyInt()))
                .thenReturn(List.of(new SummaryMatch(17L, 7L, 0.5), new SummaryMatch(18L, 8L, 0.75)));
        when(TranscriptChunk.findMostSimilarVideos(any(), any(), any(), anyInt())).thenReturn(List.of(new VideoMatch(6L, 0.5)));
        when(ContentItem.listByIdsWithSource(argThat(ids -> Set.copyOf(ids).equals(Set.of(6L, 7L))))).thenReturn(List.of(six, seven));

        List<Hit> hits = service.search("vectors", SCOPE, FILTER, 2);

        assertThat(hits).extracting(hit -> hit.item().id).containsExactly(6L, 7L);
    }

    @Test
    void anItemDeletedBetweenTheQueriesIsSkipped() {
        ContentItem one = item(1L);
        when(Summary.findMostSimilar(any(), any(), any(), anyInt()))
                .thenReturn(List.of(new SummaryMatch(11L, 1L, 0.25), new SummaryMatch(12L, 2L, 0.5)));
        when(ContentItem.listByIdsWithSource(anyCollection())).thenReturn(List.of(one));

        assertThat(service.search("vectors", SCOPE, FILTER, 5)).extracting(hit -> hit.item().id).containsExactly(1L);
    }

    @Test
    void noMatchesMeansNoFurtherQuery() {
        assertThat(service.search("vectors", SCOPE, FILTER, 5)).isEmpty();

        PanacheMock.verify(ContentItem.class, never()).listByIdsWithSource(anyCollection());
        PanacheMock.verify(TranscriptChunk.class, never()).findTopForVideos(any(), anyCollection(), anyInt());
    }

    @Test
    void anEmbeddingFailureIsReportedAsSearchUnavailable() {
        when(embeddingClient.embedQuery(any())).thenThrow(EmbeddingException.availability("down", null));

        assertThatThrownBy(() -> service.search("vectors", SCOPE, FILTER, 5))
                .isInstanceOfSatisfying(BusinessRuleException.class, e -> {
                    assertThat(e.status.getStatusCode()).isEqualTo(503);
                    assertThat(e.code).isEqualTo("SEARCH_UNAVAILABLE");
                });
    }

    private static ContentItem item(long id) {
        return YouTubeVideoBuilder.aYouTubeVideo().withId(id).withVideoId("v" + id).withTitle("Video " + id).build();
    }
}
