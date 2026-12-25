package com.povzetkar.quarkus.model;

/** A summary found by vector search: summary id, its content item and the cosine distance to the query. */
public record SummaryMatch(Long id, Long contentItemId, Double distance) {
}
