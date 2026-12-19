package com.povzetkar.quarkus.service.embedding;

import jakarta.ws.rs.Consumes;
import jakarta.ws.rs.POST;
import jakarta.ws.rs.Path;
import jakarta.ws.rs.Produces;
import jakarta.ws.rs.core.MediaType;
import org.eclipse.microprofile.rest.client.inject.RegisterRestClient;

/**
 * The same endpoint as {@link OllamaEmbeddingRestClient} with its own, short timeouts: a search request waits
 * for this call, while the batch client is sized for catch-up on a CPU.
 */
@RegisterRestClient(configKey = "ollama-query")
@Path("/api")
public interface OllamaQueryEmbeddingRestClient {

    @POST
    @Path("/embed")
    @Consumes(MediaType.APPLICATION_JSON)
    @Produces(MediaType.APPLICATION_JSON)
    OllamaEmbedResponse embed(OllamaEmbedRequest request);
}
