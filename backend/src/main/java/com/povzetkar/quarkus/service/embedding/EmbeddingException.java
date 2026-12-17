package com.povzetkar.quarkus.service.embedding;

public class EmbeddingException extends RuntimeException {

    private final boolean availabilityError;

    private EmbeddingException(String message, Throwable cause, boolean availabilityError) {
        super(message, cause);
        this.availabilityError = availabilityError;
    }

    public static EmbeddingException availability(String message, Throwable cause) {
        return new EmbeddingException(message, cause, true);
    }

    public static EmbeddingException itemOrResponse(String message) {
        return new EmbeddingException(message, null, false);
    }

    public static EmbeddingException itemOrResponse(String message, Throwable cause) {
        return new EmbeddingException(message, cause, false);
    }

    public boolean isAvailabilityError() {
        return availabilityError;
    }
}
