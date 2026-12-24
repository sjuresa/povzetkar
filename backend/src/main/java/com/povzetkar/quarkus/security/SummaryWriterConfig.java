package com.povzetkar.quarkus.security;

import io.smallrye.config.ConfigMapping;
import io.smallrye.config.WithDefault;

import java.util.Optional;

/**
 * Configuration of the summary writer key (POV-255): the local script that writes video summaries through
 * {@code /api/v1/summary-writer}. The single place that decides whether the writer is configured; blank values count
 * as unset.
 */
@ConfigMapping(prefix = "povzetkar.summary-writer")
public interface SummaryWriterConfig {

    String KEY_PROPERTY = "povzetkar.summary-writer.key";
    String USER_EMAIL_PROPERTY = "povzetkar.summary-writer.key-user-email";

    /** The shared secret presented in the X-Summary-Writer-Key header. */
    Optional<String> key();

    /** Email of the existing user the key acts as; only videos of this user's topics are offered. */
    Optional<String> keyUserEmail();

    /** Largest page of the work list. */
    @WithDefault("20")
    int maxBatch();

    default Optional<String> configuredKey() {
        return key().filter(value -> !value.isBlank());
    }

    default Optional<String> configuredUserEmail() {
        return keyUserEmail().filter(value -> !value.isBlank());
    }

    /** The writer authenticates anyone only when both values are set. */
    default boolean enabled() {
        return configuredKey().isPresent() && configuredUserEmail().isPresent();
    }

    /** With only one of the two values set the writer silently stays off; names the missing property, never the key. */
    default Optional<String> halfConfigurationWarning() {
        if (configuredKey().isPresent() == configuredUserEmail().isPresent()) {
            return Optional.empty();
        }
        String missing = configuredKey().isPresent() ? USER_EMAIL_PROPERTY : KEY_PROPERTY;
        return Optional.of(missing + " is not set - the summary writer stays disabled until both "
                + KEY_PROPERTY + " and " + USER_EMAIL_PROPERTY + " are configured");
    }
}
