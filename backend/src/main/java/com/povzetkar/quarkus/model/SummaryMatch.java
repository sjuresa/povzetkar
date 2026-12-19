package com.povzetkar.quarkus.model;

/** A summary found by semantic search and its cosine distance to the query. */
public record SummaryMatch(Long id, Double distance) {
}
