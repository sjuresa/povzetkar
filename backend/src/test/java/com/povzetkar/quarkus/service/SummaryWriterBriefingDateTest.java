package com.povzetkar.quarkus.service;

import org.junit.jupiter.api.Test;

import java.time.Instant;
import java.time.LocalDate;

import static org.assertj.core.api.Assertions.assertThat;

/** A summary from the writer is dated as a scheduled run would date it, so it reaches a briefing (POV-255). */
class SummaryWriterBriefingDateTest {

    private static final LocalDate TODAY = LocalDate.of(2026, 12, 24);

    @Test
    void publishedToday_datedToday() {
        assertThat(SummaryWriterService.briefingDate(Instant.parse("2026-12-24T00:10:00Z"), TODAY)).isEqualTo(TODAY);
    }

    @Test
    void publishedYesterday_datedYesterday() {
        assertThat(SummaryWriterService.briefingDate(Instant.parse("2026-12-23T23:59:00Z"), TODAY))
                .isEqualTo(TODAY.minusDays(1));
    }

    @Test
    void publishedEarlier_datedYesterday() {
        assertThat(SummaryWriterService.briefingDate(Instant.parse("2026-12-19T08:00:00Z"), TODAY))
                .isEqualTo(TODAY.minusDays(1));
    }

    @Test
    void publishDayAheadOfTheServerDay_datedToday() {
        assertThat(SummaryWriterService.briefingDate(Instant.parse("2026-12-25T00:30:00Z"), TODAY)).isEqualTo(TODAY);
    }
}
