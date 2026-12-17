package com.povzetkar.quarkus.service.embedding;

import java.util.List;

public record OllamaEmbedRequest(String model, List<String> input, boolean truncate) {
}
