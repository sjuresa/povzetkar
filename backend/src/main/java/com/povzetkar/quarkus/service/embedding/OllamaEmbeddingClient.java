package com.povzetkar.quarkus.service.embedding;

import io.micrometer.core.instrument.MeterRegistry;
import jakarta.enterprise.context.ApplicationScoped;
import jakarta.inject.Inject;
import jakarta.ws.rs.ProcessingException;
import jakarta.ws.rs.WebApplicationException;
import org.eclipse.microprofile.config.inject.ConfigProperty;
import org.eclipse.microprofile.rest.client.inject.RestClient;

import java.util.List;
import java.util.concurrent.locks.ReentrantLock;
import java.util.function.Function;

/**
 * Calls local Ollama {@code /api/embed}, validates returned vectors (count, dimension, finiteness),
 * records Micrometer call counters, and classifies failures into availability vs. item/response errors.
 */
@ApplicationScoped
public class OllamaEmbeddingClient {

    private static final String CALLS_METRIC = "povzetkar_embedding_calls_total";

    private final OllamaEmbeddingRestClient restClient;
    private final OllamaQueryEmbeddingRestClient queryRestClient;
    private final MeterRegistry meterRegistry;
    private final String model;
    private final int expectedDimension;
    /**
     * One batch call at a time (POV-254): the summary and the transcript catch-up can overlap; their batches would add
     * up in Ollama's memory, and a search query would queue behind both. Query calls do not take the lock.
     */
    private final ReentrantLock batchLock = new ReentrantLock(true);

    @Inject
    public OllamaEmbeddingClient(
            @RestClient OllamaEmbeddingRestClient restClient,
            @RestClient OllamaQueryEmbeddingRestClient queryRestClient,
            MeterRegistry meterRegistry,
            @ConfigProperty(name = "povzetkar.embedding.model", defaultValue = "embeddinggemma") String model,
            @ConfigProperty(name = "povzetkar.embedding.dimension", defaultValue = "768") int expectedDimension) {
        if (model == null || model.isBlank()) {
            throw new IllegalArgumentException("povzetkar.embedding.model must not be blank");
        }
        if (expectedDimension <= 0) {
            throw new IllegalArgumentException("povzetkar.embedding.dimension must be positive: " + expectedDimension);
        }
        this.restClient = restClient;
        this.queryRestClient = queryRestClient;
        this.meterRegistry = meterRegistry;
        this.model = model;
        this.expectedDimension = expectedDimension;
    }

    public List<float[]> embed(List<String> inputs) {
        if (inputs == null || inputs.isEmpty()) {
            return List.of();
        }
        batchLock.lock();
        try {
            return call(restClient::embed, inputs);
        } finally {
            batchLock.unlock();
        }
    }

    /** Embeds one already formatted search query, with the query client's short timeouts. */
    public float[] embedQuery(String input) {
        if (input == null || input.isBlank()) {
            throw new IllegalArgumentException("The query input must not be blank");
        }
        return call(queryRestClient::embed, List.of(input)).getFirst();
    }

    private List<float[]> call(Function<OllamaEmbedRequest, OllamaEmbedResponse> endpoint, List<String> inputs) {
        OllamaEmbedResponse response;
        try {
            response = endpoint.apply(new OllamaEmbedRequest(model, inputs, true));
        } catch (ProcessingException e) {
            incrementCalls("error");
            throw EmbeddingException.availability("Ollama transport error: " + e.getMessage(), e);
        } catch (WebApplicationException e) {
            incrementCalls("error");
            int status = e.getResponse() != null ? e.getResponse().getStatus() : -1;
            if (isAvailabilityStatus(status)) {
                throw EmbeddingException.availability("Ollama unavailable (HTTP " + status + ")", e);
            }
            throw EmbeddingException.itemOrResponse("Ollama returned HTTP " + status, e);
        } catch (RuntimeException e) {
            incrementCalls("error");
            throw EmbeddingException.itemOrResponse("Unexpected Ollama client error: " + e.getMessage(), e);
        }

        List<float[]> embeddings = validateResponse(response, inputs.size());
        incrementCalls("success");
        return embeddings;
    }

    private List<float[]> validateResponse(OllamaEmbedResponse response, int expectedCount) {
        if (response == null || response.embeddings() == null) {
            incrementCalls("error");
            throw EmbeddingException.itemOrResponse("Ollama response or embeddings list was null");
        }
        List<float[]> embeddings = response.embeddings();
        if (embeddings.size() != expectedCount) {
            incrementCalls("error");
            throw EmbeddingException.itemOrResponse(
                    "Ollama returned " + embeddings.size() + " embeddings for " + expectedCount + " inputs");
        }
        for (int i = 0; i < embeddings.size(); i++) {
            float[] vector = embeddings.get(i);
            if (vector == null || vector.length != expectedDimension) {
                incrementCalls("error");
                int actualDim = vector == null ? -1 : vector.length;
                throw EmbeddingException.itemOrResponse(
                        "Embedding at index " + i + " had dimension " + actualDim + ", expected " + expectedDimension);
            }
            for (int j = 0; j < vector.length; j++) {
                if (!Float.isFinite(vector[j])) {
                    incrementCalls("error");
                    throw EmbeddingException.itemOrResponse(
                            "Embedding at index " + i + " contained non-finite float at position " + j);
                }
            }
        }
        return embeddings;
    }

    private static boolean isAvailabilityStatus(int status) {
        return status == 401 || status == 403 || status == 404
                || status == 502 || status == 503 || status == 504;
    }

    private void incrementCalls(String outcome) {
        meterRegistry.counter(CALLS_METRIC, "outcome", outcome).increment();
    }
}
