package com.povzetkar.quarkus.service.embedding;

import com.povzetkar.quarkus.model.SummaryEmbeddingCandidate;
import io.micrometer.core.instrument.simple.SimpleMeterRegistry;
import io.quarkus.runtime.StartupEvent;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.mockito.ArgumentCaptor;

import java.time.Clock;
import java.time.Instant;
import java.time.ZoneOffset;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.anyInt;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.times;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.verifyNoInteractions;
import static org.mockito.Mockito.when;

class SummaryEmbeddingCatchupServiceTest {

    private SummaryEmbeddingStore store;
    private SummaryEmbeddingTextPreparer textPreparer;
    private OllamaEmbeddingClient embeddingClient;
    private SimpleMeterRegistry meterRegistry;
    private Clock clock;

    @BeforeEach
    void setUp() {
        store = mock(SummaryEmbeddingStore.class);
        textPreparer = new SummaryEmbeddingTextPreparer();
        embeddingClient = mock(OllamaEmbeddingClient.class);
        meterRegistry = new SimpleMeterRegistry();
        clock = Clock.fixed(Instant.parse("2026-12-17T18:00:00Z"), ZoneOffset.UTC);
    }

    @Test
    void validatesPositiveMaxPerRunAndBatchSize() {
        assertThatThrownBy(() -> service(true, 0, 8)).isInstanceOf(IllegalArgumentException.class);
        assertThatThrownBy(() -> service(true, 160, 0)).isInstanceOf(IllegalArgumentException.class);
    }

    @Test
    void disabledFlagSkipsDbAndOllamaCallsAndDoesNotRegisterGauge() {
        SummaryEmbeddingCatchupService svc = service(false, 160, 8);

        svc.onStart(new StartupEvent());
        svc.runCatchup();

        verifyNoInteractions(store, embeddingClient);
        assertThat(meterRegistry.find("povzetkar_summaries_embedding_missing").gauge()).isNull();
    }

    @Test
    void onStartRefreshesGaugeWhenEnabledAndSwallowsDbFailure() {
        when(store.countWithoutEmbedding()).thenReturn(42L);
        SummaryEmbeddingCatchupService svc = service(true, 160, 8);

        svc.onStart(new StartupEvent());
        assertThat(missingGauge()).isEqualTo(42.0);

        when(store.countWithoutEmbedding()).thenThrow(new RuntimeException("DB down"));
        svc.onStart(new StartupEvent());
        assertThat(missingGauge()).isEqualTo(42.0);
    }

    @Test
    void emptyCandidatesLeavesGaugeZeroWithNoOllamaCalls() {
        when(store.findCandidates(160)).thenReturn(List.of());
        when(store.countWithoutEmbedding()).thenReturn(0L);
        SummaryEmbeddingCatchupService svc = service(true, 160, 8);

        SummaryEmbeddingCatchupService.CatchupResult result = svc.executeCatchup();

        assertThat(result).isEqualTo(new SummaryEmbeddingCatchupService.CatchupResult(0, 0L, 0, "complete"));
        verifyNoInteractions(embeddingClient);
        assertThat(missingGauge()).isZero();
    }

    @Test
    @SuppressWarnings("unchecked")
    void multiBatchRunSplitsIntoSubBatchesAndUpdatesGauge() {
        List<SummaryEmbeddingCandidate> candidates = candidates(10);
        when(store.findCandidates(160)).thenReturn(candidates);
        when(embeddingClient.embed(any())).thenAnswer(inv -> vectors(((List<String>) inv.getArgument(0)).size()));
        when(store.saveBatch(any())).thenAnswer(inv -> ((Map<Long, float[]>) inv.getArgument(0)).size());
        when(store.countWithoutEmbedding()).thenReturn(0L);

        SummaryEmbeddingCatchupService svc = service(true, 160, 4);
        SummaryEmbeddingCatchupService.CatchupResult result = svc.executeCatchup();

        assertThat(result).isEqualTo(new SummaryEmbeddingCatchupService.CatchupResult(10, 0L, 0, "complete"));

        ArgumentCaptor<List<String>> embedCaptor = ArgumentCaptor.forClass(List.class);
        verify(embeddingClient, times(3)).embed(embedCaptor.capture());
        assertThat(embedCaptor.getAllValues()).extracting(List::size).containsExactly(4, 4, 2);

        verify(store, times(3)).saveBatch(any());
        assertThat(missingGauge()).isZero();
    }

    @Test
    @SuppressWarnings("unchecked")
    void batchLimitReachedReportsBatchLimitStopReason() {
        when(store.findCandidates(4)).thenReturn(candidates(4));
        when(embeddingClient.embed(any())).thenAnswer(inv -> vectors(((List<String>) inv.getArgument(0)).size()));
        when(store.saveBatch(any())).thenAnswer(inv -> ((Map<Long, float[]>) inv.getArgument(0)).size());
        when(store.countWithoutEmbedding()).thenReturn(25L);

        SummaryEmbeddingCatchupService svc = service(true, 4, 2);
        SummaryEmbeddingCatchupService.CatchupResult result = svc.executeCatchup();

        assertThat(result).isEqualTo(new SummaryEmbeddingCatchupService.CatchupResult(4, 25L, 0, "batch_limit"));
        assertThat(missingGauge()).isEqualTo(25.0);
    }

    @Test
    @SuppressWarnings("unchecked")
    void cappedRunWithItemErrorsReportsBatchLimitAndPreservesItemErrors() {
        when(store.findCandidates(4)).thenReturn(candidates(4));
        when(embeddingClient.embed(any())).thenAnswer(inv -> {
            List<String> texts = inv.getArgument(0);
            if (texts.size() == 2 && texts.getFirst().contains("Title 1")) {
                throw EmbeddingException.itemOrResponse("Bad item in first batch");
            }
            if (texts.size() == 1 && texts.getFirst().contains("Title 2")) {
                throw EmbeddingException.itemOrResponse("Poison item");
            }
            return vectors(texts.size());
        });
        when(store.saveBatch(any())).thenAnswer(inv -> ((Map<Long, float[]>) inv.getArgument(0)).size());
        when(store.countWithoutEmbedding()).thenReturn(26L);

        SummaryEmbeddingCatchupService svc = service(true, 4, 2);
        SummaryEmbeddingCatchupService.CatchupResult result = svc.executeCatchup();

        assertThat(result).isEqualTo(new SummaryEmbeddingCatchupService.CatchupResult(3, 26L, 1, "batch_limit"));
        assertThat(missingGauge()).isEqualTo(26.0);
    }

    @Test
    @SuppressWarnings("unchecked")
    void nonAvailabilitySubBatchErrorFallsBackItemByItemAndContinuesToNextBatch() {
        List<SummaryEmbeddingCandidate> candidates = candidates(6);
        when(store.findCandidates(160)).thenReturn(candidates);
        when(embeddingClient.embed(any())).thenAnswer(inv -> {
            List<String> texts = inv.getArgument(0);
            if (texts.size() == 4) {
                throw EmbeddingException.itemOrResponse("HTTP 400 bad item in batch");
            }
            if (texts.size() == 1 && texts.getFirst().contains("Title 2")) {
                throw EmbeddingException.itemOrResponse("Poison summary");
            }
            return vectors(texts.size());
        });
        when(store.saveBatch(any())).thenAnswer(inv -> ((Map<Long, float[]>) inv.getArgument(0)).size());
        when(store.countWithoutEmbedding()).thenReturn(1L);

        SummaryEmbeddingCatchupService svc = service(true, 160, 4);
        SummaryEmbeddingCatchupService.CatchupResult result = svc.executeCatchup();

        assertThat(result).isEqualTo(new SummaryEmbeddingCatchupService.CatchupResult(5, 1L, 1, "partial_error"));

        ArgumentCaptor<Map<Long, float[]>> saveCaptor = ArgumentCaptor.forClass(Map.class);
        verify(store, times(2)).saveBatch(saveCaptor.capture());
        assertThat(saveCaptor.getAllValues().get(0).keySet()).containsExactly(1L, 3L, 4L);
        assertThat(saveCaptor.getAllValues().get(1).keySet()).containsExactly(5L, 6L);
        assertThat(missingGauge()).isEqualTo(1.0);
    }

    @Test
    void singleItemSubBatchNonAvailabilityErrorDoesNotRetryItemTwice() {
        when(store.findCandidates(160)).thenReturn(candidates(1));
        when(embeddingClient.embed(any())).thenThrow(EmbeddingException.itemOrResponse("Bad single item"));
        when(store.countWithoutEmbedding()).thenReturn(1L);

        SummaryEmbeddingCatchupService svc = service(true, 160, 4);
        SummaryEmbeddingCatchupService.CatchupResult result = svc.executeCatchup();

        assertThat(result).isEqualTo(new SummaryEmbeddingCatchupService.CatchupResult(0, 1L, 1, "partial_error"));
        verify(embeddingClient, times(1)).embed(any());
        verify(store, times(0)).saveBatch(any());
    }

    @Test
    @SuppressWarnings("unchecked")
    void availabilityErrorAbortsImmediatelyWithZeroFallbackRetries() {
        when(store.findCandidates(160)).thenReturn(candidates(6));
        when(embeddingClient.embed(any()))
                .thenReturn(vectors(2))
                .thenThrow(EmbeddingException.availability("Ollama 503", new RuntimeException("503")));
        when(store.saveBatch(any())).thenAnswer(inv -> ((Map<Long, float[]>) inv.getArgument(0)).size());
        when(store.countWithoutEmbedding()).thenReturn(4L);

        SummaryEmbeddingCatchupService svc = service(true, 160, 2);
        SummaryEmbeddingCatchupService.CatchupResult result = svc.executeCatchup();

        assertThat(result).isEqualTo(new SummaryEmbeddingCatchupService.CatchupResult(2, 4L, 0, "error"));
        verify(embeddingClient, times(2)).embed(any());
        verify(store, times(1)).saveBatch(any());
        assertThat(missingGauge()).isEqualTo(4.0);
    }

    @Test
    @SuppressWarnings("unchecked")
    void availabilityErrorDuringItemFallbackSavesAlreadySucceededItemsAndAborts() {
        when(store.findCandidates(160)).thenReturn(candidates(6));
        when(embeddingClient.embed(any())).thenAnswer(inv -> {
            List<String> texts = inv.getArgument(0);
            if (texts.size() == 4) {
                throw EmbeddingException.itemOrResponse("HTTP 500 batch error");
            }
            if (texts.size() == 1 && texts.getFirst().contains("Title 1")) {
                return vectors(1);
            }
            if (texts.size() == 1 && texts.getFirst().contains("Title 2")) {
                throw EmbeddingException.availability("Ollama connection reset", new RuntimeException("reset"));
            }
            throw new AssertionError("Should have aborted immediately on availability error");
        });
        when(store.saveBatch(any())).thenAnswer(inv -> ((Map<Long, float[]>) inv.getArgument(0)).size());
        when(store.countWithoutEmbedding()).thenReturn(5L);

        SummaryEmbeddingCatchupService svc = service(true, 160, 4);
        SummaryEmbeddingCatchupService.CatchupResult result = svc.executeCatchup();

        assertThat(result).isEqualTo(new SummaryEmbeddingCatchupService.CatchupResult(1, 5L, 0, "error"));

        ArgumentCaptor<Map<Long, float[]>> saveCaptor = ArgumentCaptor.forClass(Map.class);
        verify(store, times(1)).saveBatch(saveCaptor.capture());
        assertThat(saveCaptor.getValue().keySet()).containsExactly(1L);
        assertThat(missingGauge()).isEqualTo(5.0);
    }

    @Test
    void findCandidatesDbErrorIsHandledGracefullyWithErrorStopReason() {
        when(store.findCandidates(anyInt())).thenThrow(new RuntimeException("DB connection lost"));
        when(store.countWithoutEmbedding()).thenThrow(new RuntimeException("DB still down"));

        SummaryEmbeddingCatchupService svc = service(true, 160, 4);
        SummaryEmbeddingCatchupService.CatchupResult result = svc.executeCatchup();

        assertThat(result.stopReason()).isEqualTo("error");
        assertThat(result.embedded()).isZero();
        verifyNoInteractions(embeddingClient);
    }

    @Test
    void allItemsFailingInMultiItemFallbackAbortsRunAsSystemicError() {
        when(store.findCandidates(160)).thenReturn(candidates(6));
        when(embeddingClient.embed(any())).thenThrow(EmbeddingException.itemOrResponse("HTTP 500 runner crashed"));
        when(store.countWithoutEmbedding()).thenReturn(6L);

        SummaryEmbeddingCatchupService svc = service(true, 160, 2);
        SummaryEmbeddingCatchupService.CatchupResult result = svc.executeCatchup();

        assertThat(result).isEqualTo(new SummaryEmbeddingCatchupService.CatchupResult(0, 6L, 2, "error"));
        // 1 failed batch call + 2 failed single-item fallback calls; remaining 2 sub-batches never called
        verify(embeddingClient, times(3)).embed(any());
        verify(store, times(0)).saveBatch(any());
        assertThat(missingGauge()).isEqualTo(6.0);
    }

    @Test
    @SuppressWarnings("unchecked")
    void textPreparationFailureSkipsBadItemAndContinuesRun() {
        SummaryEmbeddingTextPreparer flakyPreparer = mock(SummaryEmbeddingTextPreparer.class);
        when(flakyPreparer.formatDocument(any(), any())).thenAnswer(inv -> {
            String title = inv.getArgument(0);
            if ("Title 2".equals(title)) {
                throw new IllegalStateException("Preparation failed");
            }
            return "title: " + title + " | text: body";
        });
        when(store.findCandidates(160)).thenReturn(candidates(4));
        when(embeddingClient.embed(any())).thenAnswer(inv -> vectors(((List<String>) inv.getArgument(0)).size()));
        when(store.saveBatch(any())).thenAnswer(inv -> ((Map<Long, float[]>) inv.getArgument(0)).size());
        when(store.countWithoutEmbedding()).thenReturn(1L);

        SummaryEmbeddingCatchupService svc = new SummaryEmbeddingCatchupService(
                store, flakyPreparer, embeddingClient, meterRegistry, clock, true, 160, 2);
        SummaryEmbeddingCatchupService.CatchupResult result = svc.executeCatchup();

        assertThat(result).isEqualTo(new SummaryEmbeddingCatchupService.CatchupResult(3, 1L, 1, "partial_error"));
        verify(store, times(2)).saveBatch(any());
    }

    private SummaryEmbeddingCatchupService service(boolean enabled, int maxPerRun, int batchSize) {
        return new SummaryEmbeddingCatchupService(
                store, textPreparer, embeddingClient, meterRegistry, clock, enabled, maxPerRun, batchSize);
    }

    private double missingGauge() {
        var gauge = meterRegistry.find("povzetkar_summaries_embedding_missing").gauge();
        assertThat(gauge).isNotNull();
        return gauge.value();
    }

    private static List<SummaryEmbeddingCandidate> candidates(int count) {
        List<SummaryEmbeddingCandidate> list = new ArrayList<>(count);
        for (int i = 1; i <= count; i++) {
            list.add(new SummaryEmbeddingCandidate((long) i, "Title " + i, "Summary body " + i));
        }
        return list;
    }

    private static List<float[]> vectors(int count) {
        List<float[]> list = new ArrayList<>(count);
        for (int i = 0; i < count; i++) {
            list.add(new float[]{1.0f, 0.0f, 0.0f, 0.0f});
        }
        return list;
    }
}
