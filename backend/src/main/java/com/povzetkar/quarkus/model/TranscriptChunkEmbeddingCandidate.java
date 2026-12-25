package com.povzetkar.quarkus.model;

/** A transcript chunk without a vector, with the title of its video for the document template. */
public record TranscriptChunkEmbeddingCandidate(Long id, String title, String text) {
}
