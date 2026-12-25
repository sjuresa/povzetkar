package com.povzetkar.quarkus.security;

import org.junit.jupiter.api.Test;

import java.util.Optional;

import static org.assertj.core.api.Assertions.assertThat;

/** {@link SummaryWriterConfig} decides whether the summary writer key is configured (POV-255). */
class SummaryWriterConfigTest {

    private static final String KEY = "writer-secret-9b1c";
    private static final String EMAIL = "writer@example.com";

    private record Values(Optional<String> key, Optional<String> keyUserEmail) implements SummaryWriterConfig {
        @Override
        public int maxBatch() {
            return 20;
        }
    }

    private static SummaryWriterConfig config(String key, String email) {
        return new Values(Optional.ofNullable(key), Optional.ofNullable(email));
    }

    @Test
    void keyWithoutEmailIsDisabledAndNamesTheMissingPropertyWithoutTheKey() {
        SummaryWriterConfig config = config(KEY, " ");

        assertThat(config.enabled()).isFalse();
        assertThat(config.halfConfigurationWarning()).hasValueSatisfying(warning -> assertThat(warning)
                .startsWith("povzetkar.summary-writer.key-user-email is not set")
                .doesNotContain(KEY));
    }

    @Test
    void emailWithoutKeyNamesTheKeyProperty() {
        assertThat(config(null, EMAIL).halfConfigurationWarning()).hasValueSatisfying(warning -> assertThat(warning)
                .startsWith("povzetkar.summary-writer.key is not set"));
    }

    @Test
    void bothOrNoneSetGiveNoWarning() {
        assertThat(config(KEY, EMAIL).enabled()).isTrue();
        assertThat(config(KEY, EMAIL).halfConfigurationWarning()).isEmpty();
        assertThat(config("", null).enabled()).isFalse();
        assertThat(config("", null).halfConfigurationWarning()).isEmpty();
    }
}
