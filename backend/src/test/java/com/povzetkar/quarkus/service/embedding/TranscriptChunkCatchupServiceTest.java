package com.povzetkar.quarkus.service.embedding;

import com.povzetkar.quarkus.model.TranscriptChunkDraft;
import com.povzetkar.quarkus.model.TranscriptChunkEmbeddingCandidate;
import com.povzetkar.quarkus.test.util.LogCapture;
import io.micrometer.core.instrument.simple.SimpleMeterRegistry;
import io.quarkus.runtime.StartupEvent;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.mockito.ArgumentCaptor;

import java.time.Clock;
import java.time.Instant;
import java.time.ZoneOffset;
import java.util.ArrayList;
import java.util.Collection;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.function.Function;
import java.util.logging.Level;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.anyCollection;
import static org.mockito.ArgumentMatchers.anyInt;
import static org.mockito.ArgumentMatchers.anyList;
import static org.mockito.ArgumentMatchers.anyLong;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.times;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.verifyNoInteractions;
import static org.mockito.Mockito.when;

class TranscriptChunkCatchupServiceTest {

    private static final Instant NOW = Instant.parse("2026-12-23T08:00:00Z");

    private TranscriptChunkStore store;
    private TranscriptChunker chunker;
    private OllamaEmbeddingClient embeddingClient;
    private SimpleMeterRegistry meterRegistry;

    @BeforeEach
    void setUp() {
        store = mock(TranscriptChunkStore.class);
        chunker = new TranscriptChunker();
        embeddingClient = mock(OllamaEmbeddingClient.class);
        meterRegistry = new SimpleMeterRegistry();
        when(store.findUnchunkedIds(anyInt())).thenReturn(List.of());
        when(store.findEmbeddingCandidates(anyInt())).thenReturn(List.of());
    }

    @Test
    void validatesPositiveLimits() {
        assertThatThrownBy(() -> service(true, 0, 1500, 8)).isInstanceOf(IllegalArgumentException.class);
        assertThatThrownBy(() -> service(true, 500, 0, 8)).isInstanceOf(IllegalArgumentException.class);
        assertThatThrownBy(() -> service(true, 500, 1500, 0)).isInstanceOf(IllegalArgumentException.class);
    }

    @Test
    void disabledSkipsEverythingAndRegistersNoMetric() {
        TranscriptChunkCatchupService svc = service(false, 500, 1500, 8);

        svc.onStart(new StartupEvent());
        svc.runCatchup();

        verifyNoInteractions(store, embeddingClient);
        assertThat(meterRegistry.getMeters()).isEmpty();
    }

    @Test
    void onStartSetsTheThreeGauges() {
        when(store.countUnchunked()).thenReturn(7L);
        when(store.countWithoutEmbedding()).thenReturn(70L);
        when(store.countRejected()).thenReturn(2L);

        service(true, 500, 1500, 8).onStart(new StartupEvent());

        assertThat(gauge(TranscriptChunkCatchupService.UNCHUNKED_METRIC)).isEqualTo(7.0);
        assertThat(gauge(TranscriptChunkCatchupService.MISSING_METRIC)).isEqualTo(70.0);
        assertThat(gauge(TranscriptChunkCatchupService.REJECTED_METRIC)).isEqualTo(2.0);
    }

    @Test
    @SuppressWarnings("unchecked")
    void chunksEachQueuedTranscriptInItsOwnStoreCallWithTheChunker() {
        when(store.findUnchunkedIds(500)).thenReturn(List.of(2L, 1L));
        when(store.chunkTranscript(anyLong(), any(), eq(NOW))).thenReturn(true);

        TranscriptChunkCatchupService.CatchupResult result = service(true, 500, 1500, 8).executeCatchup();

        ArgumentCaptor<Function<String, List<TranscriptChunkDraft>>> chunkerArg = ArgumentCaptor.forClass(Function.class);
        verify(store).chunkTranscript(eq(2L), chunkerArg.capture(), eq(NOW));
        verify(store).chunkTranscript(eq(1L), any(), eq(NOW));
        // the store chunks the text it reads under its row lock, with this function
        assertThat(chunkerArg.getValue().apply("(00:00) Hello.\n(00:10) World."))
                .containsExactly(new TranscriptChunkDraft(0, 0, 10, "Hello. World."));
        assertThat(result.chunked()).isEqualTo(2);
    }

    @Test
    void aTranscriptChunkedMeanwhileIsNotCounted() {
        when(store.findUnchunkedIds(500)).thenReturn(List.of(2L, 1L));
        when(store.chunkTranscript(eq(2L), any(), any())).thenReturn(false);
        when(store.chunkTranscript(eq(1L), any(), any())).thenReturn(true);

        assertThat(service(true, 500, 1500, 8).executeCatchup().chunked()).isEqualTo(1);
    }

    @Test
    void aTranscriptThatFailsToBeStoredStaysUnmarkedAndTheOthersContinue() {
        when(store.findUnchunkedIds(500)).thenReturn(List.of(2L, 1L));
        when(store.chunkTranscript(eq(2L), any(), any())).thenThrow(new RuntimeException("constraint"));
        when(store.chunkTranscript(eq(1L), any(), any())).thenReturn(true);

        TranscriptChunkCatchupService.CatchupResult result = service(true, 500, 1500, 8).executeCatchup();

        verify(store).chunkTranscript(eq(1L), any(), eq(NOW));
        assertThat(result.chunked()).isEqualTo(1);
        assertThat(result.itemErrors()).isEqualTo(1);
    }

    @Test
    @SuppressWarnings("unchecked")
    void embedsInSubBatchesWithTheDocumentTemplateAndCountsEmbedded() {
        when(store.findEmbeddingCandidates(1500)).thenReturn(candidates(5));
        when(embeddingClient.embed(any())).thenAnswer(inv -> vectors(((List<String>) inv.getArgument(0)).size()));
        when(store.saveBatch(any())).thenAnswer(inv -> ((Map<Long, float[]>) inv.getArgument(0)).size());

        TranscriptChunkCatchupService.CatchupResult result = service(true, 500, 1500, 2).executeCatchup();

        ArgumentCaptor<List<String>> texts = ArgumentCaptor.forClass(List.class);
        verify(embeddingClient, times(3)).embed(texts.capture());
        assertThat(texts.getAllValues()).extracting(List::size).containsExactly(2, 2, 1);
        assertThat(texts.getAllValues().getFirst().getFirst()).isEqualTo("title: Video 1 | text: chunk 1");
        assertThat(result.embedded()).isEqualTo(5);
        assertThat(result.stopReason()).isEqualTo("complete");
        assertThat(meterRegistry.counter(TranscriptChunkCatchupService.EMBEDDED_METRIC).count()).isEqualTo(5.0);
        verify(store, never()).incrementAttempts(anyCollection());
    }

    @Test
    void availabilityErrorAbortsTheRunWithoutCountingAttempts() {
        when(store.findEmbeddingCandidates(1500)).thenReturn(candidates(4));
        when(embeddingClient.embed(any())).thenThrow(EmbeddingException.availability("503", new RuntimeException()));

        TranscriptChunkCatchupService.CatchupResult result = service(true, 500, 1500, 2).executeCatchup();

        verify(embeddingClient, times(1)).embed(any());
        verify(store, never()).incrementAttempts(anyCollection());
        assertThat(result.stopReason()).isEqualTo("error");
    }

    @Test
    @SuppressWarnings("unchecked")
    void partialFailureSavesTheGoodChunksAndCountsAnAttemptForTheBadOne() {
        when(store.findEmbeddingCandidates(1500)).thenReturn(candidates(3));
        when(embeddingClient.embed(any())).thenAnswer(inv -> {
            List<String> in = inv.getArgument(0);
            if (in.size() > 1 || in.getFirst().endsWith("chunk 2")) {
                throw EmbeddingException.itemOrResponse("bad item");
            }
            return vectors(1);
        });
        when(store.saveBatch(any())).thenAnswer(inv -> ((Map<Long, float[]>) inv.getArgument(0)).size());

        TranscriptChunkCatchupService.CatchupResult result = service(true, 500, 1500, 3).executeCatchup();

        verify(store).incrementAttempts(Set.of(2L));
        assertThat(result.embedded()).isEqualTo(2);
        assertThat(result.itemErrors()).isEqualTo(1);
        assertThat(result.stopReason()).isEqualTo("partial_error");
    }

    @Test
    @SuppressWarnings("unchecked")
    void whenNoChunkOfASubBatchSucceedsAWorkingProbeBlamesTheChunksAndTheRunContinues() {
        when(store.findEmbeddingCandidates(1500)).thenReturn(candidates(4));
        when(embeddingClient.embed(any())).thenAnswer(inv -> {
            List<String> in = inv.getArgument(0);
            if (in.getFirst().equals(TranscriptChunkCatchupService.PROBE_TEXT)) {
                return vectors(1);
            }
            if (in.stream().anyMatch(t -> t.endsWith("chunk 1") || t.endsWith("chunk 2"))) {
                throw EmbeddingException.itemOrResponse("rejected");
            }
            return vectors(in.size());
        });
        when(store.saveBatch(any())).thenAnswer(inv -> ((Map<Long, float[]>) inv.getArgument(0)).size());

        TranscriptChunkCatchupService.CatchupResult result = service(true, 500, 1500, 2).executeCatchup();

        ArgumentCaptor<Collection<Long>> failed = ArgumentCaptor.forClass(Collection.class);
        verify(store).incrementAttempts(failed.capture());
        assertThat(failed.getValue()).containsExactlyInAnyOrder(1L, 2L);
        assertThat(result.embedded()).isEqualTo(2);
        assertThat(result.stopReason()).isEqualTo("partial_error");
    }

    @Test
    void whenNoChunkSucceedsAndTheProbeFailsTheRunAbortsWithoutAttempts() {
        when(store.findEmbeddingCandidates(1500)).thenReturn(candidates(4));
        when(embeddingClient.embed(any())).thenThrow(EmbeddingException.itemOrResponse("HTTP 500 runner crashed"));

        TranscriptChunkCatchupService.CatchupResult result = service(true, 500, 1500, 2).executeCatchup();

        verify(store, never()).incrementAttempts(anyCollection());
        assertThat(result.stopReason()).isEqualTo("error");
        // batch, item 1, item 2, probe — the second sub-batch is not tried
        verify(embeddingClient, times(4)).embed(any());
    }

    @Test
    void aSingleChunkSubBatchIsJudgedByTheProbeToo() {
        when(store.findEmbeddingCandidates(1500)).thenReturn(candidates(1));
        when(embeddingClient.embed(any())).thenAnswer(inv -> {
            List<String> in = inv.getArgument(0);
            if (in.getFirst().equals(TranscriptChunkCatchupService.PROBE_TEXT)) {
                return vectors(1);
            }
            throw EmbeddingException.itemOrResponse("rejected");
        });

        try (LogCapture log = LogCapture.of(TranscriptChunkCatchupService.class)) {
            service(true, 500, 1500, 8).executeCatchup();

            assertThat(log.at(Level.WARNING)).filteredOn(e -> e.message().contains("Failed to embed chunk"))
                    .singleElement().satisfies(e -> assertThat(e.message()).contains("chunkId=1"));
        }
        verify(store).incrementAttempts(Set.of(1L));
    }

    @Test
    void chunksWhoseTextCannotBePreparedGetAnAttemptWithoutAskingOllama() {
        when(store.findEmbeddingCandidates(1500)).thenReturn(candidates(2));
        SummaryEmbeddingTextPreparer failingPreparer = mock(SummaryEmbeddingTextPreparer.class);
        when(failingPreparer.formatPassage(any(), any())).thenThrow(new IllegalStateException("bad text"));
        when(embeddingClient.embed(any())).thenThrow(EmbeddingException.availability("down", new RuntimeException()));

        TranscriptChunkCatchupService.CatchupResult result = service(failingPreparer, true, 500, 1500, 8).executeCatchup();

        verify(embeddingClient, never()).embed(any());
        verify(store).incrementAttempts(Set.of(1L, 2L));
        assertThat(result.itemErrors()).isEqualTo(2);
        assertThat(result.stopReason()).isEqualTo("partial_error");
    }

    @Test
    void aPersistenceErrorWhileSavingAfterAnAvailabilityErrorStillFinishesTheRun() {
        when(store.findEmbeddingCandidates(1500)).thenReturn(candidates(2));
        failBatchAndSecondItemWith(EmbeddingException.availability("503", new RuntimeException()));
        when(store.saveBatch(any())).thenThrow(new RuntimeException("db down"));

        TranscriptChunkCatchupService.CatchupResult result = service(true, 500, 1500, 2).executeCatchup();

        assertThat(result.stopReason()).isEqualTo("error");
        assertThat(result.embedded()).isZero();
        verify(store).countWithoutEmbedding();
    }

    @Test
    @SuppressWarnings("unchecked")
    void anUnexpectedErrorDuringTheItemRetryKeepsTheEmbeddedChunksAndEndsTheRun() {
        when(store.findEmbeddingCandidates(1500)).thenReturn(candidates(2));
        failBatchAndSecondItemWith(new IllegalStateException("unexpected"));
        when(store.saveBatch(any())).thenAnswer(inv -> ((Map<Long, float[]>) inv.getArgument(0)).size());

        TranscriptChunkCatchupService.CatchupResult result = service(true, 500, 1500, 2).executeCatchup();

        assertThat(result.stopReason()).isEqualTo("error");
        assertThat(result.embedded()).isEqualTo(1);
        verify(store, never()).incrementAttempts(anyCollection());
        assertThat(meterRegistry.counter(TranscriptChunkCatchupService.EMBEDDED_METRIC).count()).isEqualTo(1.0);
    }

    @Test
    @SuppressWarnings("unchecked")
    void savedChunksAreCountedWhenTheAttemptUpdateFails() {
        when(store.findEmbeddingCandidates(1500)).thenReturn(candidates(2));
        failBatchAndSecondItemWith(EmbeddingException.itemOrResponse("rejected"));
        when(store.saveBatch(any())).thenAnswer(inv -> ((Map<Long, float[]>) inv.getArgument(0)).size());
        when(store.incrementAttempts(anyCollection())).thenThrow(new RuntimeException("db down"));

        TranscriptChunkCatchupService.CatchupResult result = service(true, 500, 1500, 2).executeCatchup();

        assertThat(result.stopReason()).isEqualTo("error");
        assertThat(result.embedded()).isEqualTo(1);
    }

    @Test
    void reachingTheTranscriptLimitIsABatchLimitOnlyWhenTranscriptsAreLeft() {
        when(store.findUnchunkedIds(1)).thenReturn(List.of(1L));
        when(store.chunkTranscript(anyLong(), any(), any())).thenReturn(true);
        when(store.countUnchunked()).thenReturn(5L, 0L);
        TranscriptChunkCatchupService svc = service(true, 1, 1500, 8);

        assertThat(svc.executeCatchup().stopReason()).isEqualTo("batch_limit");
        assertThat(svc.executeCatchup().stopReason()).isEqualTo("complete");
    }

    @Test
    void gaugesAreRefreshedAfterTheRun() {
        when(store.countUnchunked()).thenReturn(3L);
        when(store.countWithoutEmbedding()).thenReturn(30L);
        when(store.countRejected()).thenReturn(1L);

        TranscriptChunkCatchupService.CatchupResult result = service(true, 500, 1500, 8).executeCatchup();

        assertThat(gauge(TranscriptChunkCatchupService.UNCHUNKED_METRIC)).isEqualTo(3.0);
        assertThat(gauge(TranscriptChunkCatchupService.MISSING_METRIC)).isEqualTo(30.0);
        assertThat(gauge(TranscriptChunkCatchupService.REJECTED_METRIC)).isEqualTo(1.0);
        assertThat(result.missing()).isEqualTo(30L);
        verify(store, never()).incrementAttempts(anyCollection());
        verify(store, never()).saveBatch(any());
        verify(embeddingClient, never()).embed(any());
        verify(store, times(1)).countWithoutEmbedding();
        verify(store, never()).chunkTranscript(anyLong(), any(), any());
    }

    private TranscriptChunkCatchupService service(boolean enabled, int transcriptsPerRun, int chunksPerRun, int batchSize) {
        return service(new SummaryEmbeddingTextPreparer(), enabled, transcriptsPerRun, chunksPerRun, batchSize);
    }

    private TranscriptChunkCatchupService service(SummaryEmbeddingTextPreparer textPreparer, boolean enabled,
                                                  int transcriptsPerRun, int chunksPerRun, int batchSize) {
        return new TranscriptChunkCatchupService(store, chunker, textPreparer, embeddingClient,
                meterRegistry, Clock.fixed(NOW, ZoneOffset.UTC), enabled, transcriptsPerRun, chunksPerRun, batchSize);
    }

    /** The batch call is rejected; on the item retry chunk 1 is embedded and chunk 2 fails with {@code itemError}. */
    private void failBatchAndSecondItemWith(RuntimeException itemError) {
        when(embeddingClient.embed(any())).thenAnswer(inv -> {
            List<String> in = inv.getArgument(0);
            if (in.size() > 1) {
                throw EmbeddingException.itemOrResponse("batch rejected");
            }
            if (in.getFirst().endsWith("chunk 2")) {
                throw itemError;
            }
            return vectors(1);
        });
    }

    private double gauge(String name) {
        return meterRegistry.find(name).gauge().value();
    }

    private static List<TranscriptChunkEmbeddingCandidate> candidates(int count) {
        List<TranscriptChunkEmbeddingCandidate> list = new ArrayList<>();
        for (long i = 1; i <= count; i++) {
            list.add(new TranscriptChunkEmbeddingCandidate(i, "Video " + i, "chunk " + i));
        }
        return list;
    }

    private static List<float[]> vectors(int count) {
        List<float[]> list = new ArrayList<>();
        for (int i = 0; i < count; i++) {
            list.add(new float[768]);
        }
        return list;
    }
}
