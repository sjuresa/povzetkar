package com.povzetkar.quarkus.service;

import com.povzetkar.quarkus.api.exception.BusinessRuleException;
import com.povzetkar.quarkus.builder.SummaryBuilder;
import com.povzetkar.quarkus.model.ContentScope;
import com.povzetkar.quarkus.model.Summary;
import com.povzetkar.quarkus.model.SummaryMatch;
import com.povzetkar.quarkus.service.embedding.EmbeddingException;
import com.povzetkar.quarkus.service.embedding.OllamaEmbeddingClient;
import io.quarkus.panache.mock.PanacheMock;
import io.quarkus.test.InjectMock;
import io.quarkus.test.junit.QuarkusTest;
import jakarta.inject.Inject;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;

import java.util.List;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.anyInt;
import static org.mockito.ArgumentMatchers.anyList;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.when;

@QuarkusTest
class SummarySearchServiceTest {

    private static final ContentScope SCOPE = ContentScope.unrestricted();
    private static final Summary.SearchFilter FILTER = new Summary.SearchFilter(null, null, null, null);
    private static final float[] VECTOR = {1f};

    @Inject
    SummarySearchService service;

    @InjectMock
    OllamaEmbeddingClient embeddingClient;

    @BeforeEach
    void setUp() {
        PanacheMock.mock(Summary.class);
        when(embeddingClient.embedQuery("task: search result | query: vectors")).thenReturn(VECTOR);
    }

    @Test
    void hitsKeepTheRankOrderAndCarrySimilarity() {
        Summary first = SummaryBuilder.aSummary().withId(1L).build();
        Summary second = SummaryBuilder.aSummary().withId(2L).build();
        when(Summary.findMostSimilar(VECTOR, SCOPE, FILTER, 5))
                .thenReturn(List.of(new SummaryMatch(2L, 0.25), new SummaryMatch(1L, 0.75)));
        when(Summary.listByIdsWithItemAndSource(List.of(2L, 1L))).thenReturn(List.of(first, second));

        List<SummarySearchService.Hit> hits = service.search("vectors", SCOPE, FILTER, 5);

        assertThat(hits).containsExactly(new SummarySearchService.Hit(second, 0.75), new SummarySearchService.Hit(first, 0.25));
    }

    @Test
    void aSummaryDeletedBeforeLoadingIsSkipped() {
        Summary remaining = SummaryBuilder.aSummary().withId(1L).build();
        when(Summary.findMostSimilar(any(), any(), any(), anyInt()))
                .thenReturn(List.of(new SummaryMatch(2L, 0.1), new SummaryMatch(1L, 0.5)));
        when(Summary.listByIdsWithItemAndSource(anyList())).thenReturn(List.of(remaining));

        assertThat(service.search("vectors", SCOPE, FILTER, 5))
                .containsExactly(new SummarySearchService.Hit(remaining, 0.5));
    }

    @Test
    void noMatchesMeansNoLoadQuery() {
        when(Summary.findMostSimilar(any(), any(), any(), anyInt())).thenReturn(List.of());

        assertThat(service.search("vectors", SCOPE, FILTER, 5)).isEmpty();

        PanacheMock.verify(Summary.class, never()).listByIdsWithItemAndSource(anyList());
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
}
