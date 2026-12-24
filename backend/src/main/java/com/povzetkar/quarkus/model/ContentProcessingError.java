package com.povzetkar.quarkus.model;

public enum ContentProcessingError {
    TRANSCRIPT_UNAVAILABLE(true),
    RATE_LIMIT_EXCEEDED(true),
    UPSTREAM_SERVICE_ERROR(true),
    CONTENT_PARSING_ERROR(false),
    UNKNOWN_ERROR(false),
    /** POV-255: the local summary writer could not summarise the video. */
    SUMMARY_WRITER_FAILED(false);

    private final boolean retriable;

    ContentProcessingError(boolean retriable) {
        this.retriable = retriable;
    }

    public boolean isRetriable() {
        return retriable;
    }
}
