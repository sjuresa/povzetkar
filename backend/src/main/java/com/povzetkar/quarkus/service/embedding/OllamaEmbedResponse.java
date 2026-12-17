package com.povzetkar.quarkus.service.embedding;

import java.util.List;

public record OllamaEmbedResponse(String model, List<float[]> embeddings) {
}
