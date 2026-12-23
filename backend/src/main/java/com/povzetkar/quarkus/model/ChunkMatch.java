package com.povzetkar.quarkus.model;

/** A transcript passage near the query: its video, text, start time and cosine distance (POV-254). */
public record ChunkMatch(Long contentItemId, String text, int startSeconds, double distance) {
}
