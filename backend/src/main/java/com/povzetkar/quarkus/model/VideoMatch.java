package com.povzetkar.quarkus.model;

/** A video found through its transcript: content item id and the cosine distance of its nearest chunk (POV-254). */
public record VideoMatch(Long contentItemId, Double distance) {
}
