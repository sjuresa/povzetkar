package com.povzetkar.quarkus.config;

import org.junit.jupiter.api.Test;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.CsvSource;
import org.junit.jupiter.params.provider.ValueSource;

import java.time.LocalDate;

import static org.assertj.core.api.Assertions.assertThat;

class ReleaseDatesTest {

    private final ReleaseDates releaseDates = new ReleaseDates();

    /** Three ways a heading is written in CHANGELOG.md: plain, with a "v", without the hyphen. */
    @ParameterizedTest
    @CsvSource({ "0.22.0, 2026-12-25", "0.13.0, 2026-03-24", "0.4.4, 2025-09-01" })
    void releasedVersionHasTheDateOfItsHeading(String version, LocalDate date) {
        assertThat(releaseDates.of(version)).contains(date);
    }

    @ParameterizedTest
    @ValueSource(strings = { "0.22.0-SNAPSHOT", "99.0.0", "Unreleased", "" })
    void versionWithoutAHeadingHasNoDate(String version) {
        assertThat(releaseDates.of(version)).isEmpty();
    }

    /** The app shell needs the metadata endpoint, so a typing error in the file must not break it. */
    @Test
    void mistypedDateLeavesOutOnlyItsVersion() {
        ReleaseDates dates = new ReleaseDates("changelog-invalid-date.md");

        assertThat(dates.of("0.2.0")).isEmpty();
        assertThat(dates.of("0.1.0")).contains(LocalDate.of(2026, 1, 2));
    }

    @Test
    void missingChangelogGivesNoDates() {
        assertThat(new ReleaseDates("no-such-file.md").of("0.22.0")).isEmpty();
    }
}
