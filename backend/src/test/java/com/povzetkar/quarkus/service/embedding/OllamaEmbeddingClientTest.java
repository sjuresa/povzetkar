package com.povzetkar.quarkus.service.embedding;

import io.micrometer.core.instrument.simple.SimpleMeterRegistry;
import jakarta.ws.rs.ProcessingException;
import jakarta.ws.rs.WebApplicationException;
import jakarta.ws.rs.core.Response;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.ValueSource;
import org.mockito.ArgumentCaptor;

import java.util.Arrays;
import java.util.List;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.verifyNoInteractions;
import static org.mockito.Mockito.when;

class OllamaEmbeddingClientTest {

    private static final int DIM = 4;
    private static final String MODEL = "embeddinggemma";

    private OllamaEmbeddingRestClient restClient;
    private OllamaQueryEmbeddingRestClient queryRestClient;
    private SimpleMeterRegistry meterRegistry;
    private OllamaEmbeddingClient client;

    @BeforeEach
    void setUp() {
        restClient = mock(OllamaEmbeddingRestClient.class);
        queryRestClient = mock(OllamaQueryEmbeddingRestClient.class);
        meterRegistry = new SimpleMeterRegistry();
        client = new OllamaEmbeddingClient(restClient, queryRestClient, meterRegistry, MODEL, DIM);
    }

    @Test
    void validatesConstructorArguments() {
        assertThatThrownBy(() -> new OllamaEmbeddingClient(restClient, queryRestClient, meterRegistry, "  ", DIM))
                .isInstanceOf(IllegalArgumentException.class);
        assertThatThrownBy(() -> new OllamaEmbeddingClient(restClient, queryRestClient, meterRegistry, MODEL, 0))
                .isInstanceOf(IllegalArgumentException.class);
    }

    @Test
    void emptyInputIsNoOpWithoutHttpOrMetrics() {
        assertThat(client.embed(List.of())).isEmpty();
        assertThat(client.embed(null)).isEmpty();
        verifyNoInteractions(restClient);
        assertThat(counter("success")).isZero();
        assertThat(counter("error")).isZero();
    }

    @Test
    void embedHappyPathSendsTruncateTrueAndIncrementsSuccessCounter() {
        float[] v1 = {0.5f, 0.5f, 0.5f, 0.5f};
        float[] v2 = {1.0f, 0.0f, 0.0f, 0.0f};
        when(restClient.embed(any())).thenReturn(new OllamaEmbedResponse(MODEL, List.of(v1, v2)));

        List<float[]> result = client.embed(List.of("doc 1", "doc 2"));

        ArgumentCaptor<OllamaEmbedRequest> captor = ArgumentCaptor.forClass(OllamaEmbedRequest.class);
        verify(restClient).embed(captor.capture());
        assertThat(captor.getValue()).isEqualTo(new OllamaEmbedRequest(MODEL, List.of("doc 1", "doc 2"), true));
        assertThat(result).containsExactly(v1, v2);
        assertThat(counter("success")).isEqualTo(1.0);
        assertThat(counter("error")).isZero();
    }

    @Test
    void rejectsWrongCountWrongDimensionNullAndNonFiniteValuesAsNonAvailabilityError() {
        when(restClient.embed(any())).thenReturn(new OllamaEmbedResponse(MODEL, List.of(new float[]{1, 0, 0, 0})));
        assertNonAvailabilityError(() -> client.embed(List.of("a", "b")));

        when(restClient.embed(any())).thenReturn(new OllamaEmbedResponse(MODEL, List.of(new float[]{1, 0, 0})));
        assertNonAvailabilityError(() -> client.embed(List.of("a")));

        when(restClient.embed(any())).thenReturn(new OllamaEmbedResponse(MODEL, Arrays.asList((float[]) null)));
        assertNonAvailabilityError(() -> client.embed(List.of("a")));

        when(restClient.embed(any())).thenReturn(new OllamaEmbedResponse(MODEL, List.of(new float[]{1, Float.NaN, 0, 0})));
        assertNonAvailabilityError(() -> client.embed(List.of("a")));

        when(restClient.embed(any())).thenReturn(new OllamaEmbedResponse(MODEL, List.of(new float[]{Float.POSITIVE_INFINITY, 0, 0, 0})));
        assertNonAvailabilityError(() -> client.embed(List.of("a")));

        when(restClient.embed(any())).thenReturn(null);
        assertNonAvailabilityError(() -> client.embed(List.of("a")));

        assertThat(counter("success")).isZero();
        assertThat(counter("error")).isEqualTo(6.0);
    }

    @ParameterizedTest
    @ValueSource(ints = {400, 422, 500})
    void http400And422And500AreClassifiedAsNonAvailabilityErrors(int status) {
        when(restClient.embed(any())).thenThrow(new WebApplicationException(Response.status(status).build()));

        assertNonAvailabilityError(() -> client.embed(List.of("doc")));
        assertThat(counter("error")).isEqualTo(1.0);
        assertThat(counter("success")).isZero();
    }

    @ParameterizedTest
    @ValueSource(ints = {401, 403, 404, 502, 503, 504})
    void httpAuthMissingModelAnd502To504AreClassifiedAsAvailabilityErrors(int status) {
        when(restClient.embed(any())).thenThrow(new WebApplicationException(Response.status(status).build()));

        assertThatThrownBy(() -> client.embed(List.of("doc")))
                .isInstanceOf(EmbeddingException.class)
                .satisfies(ex -> assertThat(((EmbeddingException) ex).isAvailabilityError()).isTrue());
        assertThat(counter("error")).isEqualTo(1.0);
        assertThat(counter("success")).isZero();
    }

    @Test
    void processingExceptionIsClassifiedAsAvailabilityError() {
        when(restClient.embed(any())).thenThrow(new ProcessingException("Connection refused"));

        assertThatThrownBy(() -> client.embed(List.of("doc")))
                .isInstanceOf(EmbeddingException.class)
                .satisfies(ex -> assertThat(((EmbeddingException) ex).isAvailabilityError()).isTrue());
        assertThat(counter("error")).isEqualTo(1.0);
    }

    @Test
    void unexpectedRuntimeExceptionIsClassifiedAsNonAvailabilityError() {
        when(restClient.embed(any())).thenThrow(new IllegalStateException("Unexpected JSON error"));

        assertNonAvailabilityError(() -> client.embed(List.of("doc")));
        assertThat(counter("error")).isEqualTo(1.0);
    }

    @Test
    void queryIsEmbeddedThroughTheQueryClientOnly() {
        float[] vector = {0.5f, 0.5f, 0.5f, 0.5f};
        when(queryRestClient.embed(any())).thenReturn(new OllamaEmbedResponse(MODEL, List.of(vector)));

        assertThat(client.embedQuery("a query")).isSameAs(vector);

        verify(queryRestClient).embed(new OllamaEmbedRequest(MODEL, List.of("a query"), true));
        verifyNoInteractions(restClient);
        assertThat(counter("success")).isEqualTo(1.0);
    }

    @Test
    void blankQueryIsRejectedWithoutHttp() {
        assertThatThrownBy(() -> client.embedQuery("  ")).isInstanceOf(IllegalArgumentException.class);
        assertThatThrownBy(() -> client.embedQuery(null)).isInstanceOf(IllegalArgumentException.class);
        verifyNoInteractions(queryRestClient);
    }

    @Test
    void queryFailuresAreClassifiedLikeBatchFailures() {
        when(queryRestClient.embed(any())).thenThrow(new ProcessingException("Read timed out"));
        assertThatThrownBy(() -> client.embedQuery("q"))
                .isInstanceOfSatisfying(EmbeddingException.class, e -> assertThat(e.isAvailabilityError()).isTrue());

        org.mockito.Mockito.reset(queryRestClient);
        when(queryRestClient.embed(any())).thenReturn(new OllamaEmbedResponse(MODEL, List.of(new float[]{1, 0})));
        assertNonAvailabilityError(() -> client.embedQuery("q"));
        assertThat(counter("error")).isEqualTo(2.0);
    }

    private void assertNonAvailabilityError(Runnable call) {
        assertThatThrownBy(call::run)
                .isInstanceOf(EmbeddingException.class)
                .satisfies(ex -> assertThat(((EmbeddingException) ex).isAvailabilityError()).isFalse());
    }

    private double counter(String outcome) {
        var found = meterRegistry.find("povzetkar_embedding_calls_total").tag("outcome", outcome).counter();
        return found == null ? 0.0 : found.count();
    }

    @Test
    void batchCallsRunOneAtATimeWhileAQueryIsNotHeldBack() throws Exception {
        java.util.concurrent.CountDownLatch firstEntered = new java.util.concurrent.CountDownLatch(1);
        java.util.concurrent.CountDownLatch release = new java.util.concurrent.CountDownLatch(1);
        java.util.concurrent.atomic.AtomicInteger inside = new java.util.concurrent.atomic.AtomicInteger();
        java.util.concurrent.atomic.AtomicInteger maxInside = new java.util.concurrent.atomic.AtomicInteger();
        when(restClient.embed(any())).thenAnswer(inv -> {
            maxInside.accumulateAndGet(inside.incrementAndGet(), Math::max);
            firstEntered.countDown();
            release.await(5, java.util.concurrent.TimeUnit.SECONDS);
            inside.decrementAndGet();
            return new OllamaEmbedResponse(MODEL, List.of(new float[]{1, 0, 0, 0}));
        });
        when(queryRestClient.embed(any())).thenReturn(new OllamaEmbedResponse(MODEL, List.of(new float[]{0, 1, 0, 0})));

        java.util.concurrent.ExecutorService pool = java.util.concurrent.Executors.newFixedThreadPool(2);
        try {
            java.util.concurrent.Future<?> first = pool.submit(() -> client.embed(List.of("a")));
            assertThat(firstEntered.await(5, java.util.concurrent.TimeUnit.SECONDS)).isTrue();
            java.util.concurrent.Future<?> second = pool.submit(() -> client.embed(List.of("b")));

            // the query uses its own client and is answered while a batch call is in flight
            assertThat(client.embedQuery("q")).hasSize(DIM);
            Thread.sleep(200);
            assertThat(inside.get()).as("the second batch call waits for the first").isEqualTo(1);

            release.countDown();
            first.get(5, java.util.concurrent.TimeUnit.SECONDS);
            second.get(5, java.util.concurrent.TimeUnit.SECONDS);
            assertThat(maxInside.get()).isEqualTo(1);
        } finally {
            release.countDown();
            pool.shutdownNow();
        }
    }
}
