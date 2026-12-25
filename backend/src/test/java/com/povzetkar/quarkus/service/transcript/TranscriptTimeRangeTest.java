package com.povzetkar.quarkus.service.transcript;

import jakarta.ws.rs.BadRequestException;
import jakarta.ws.rs.NotFoundException;
import org.junit.jupiter.api.Test;

import java.time.Duration;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

/** Cutting a stored transcript by time (POV-252). */
class TranscriptTimeRangeTest {

    private static final Duration DURATION = Duration.ofSeconds(100);
    private static final String TRANSCRIPT = "(00:00) zero\n(00:30) thirty at (0:45)\nstill thirty\n(01:00) sixty";

    private static String cut(Integer from, Integer to) {
        return TranscriptTimeRange.of(from, to).cut(TRANSCRIPT, DURATION);
    }

    @Test
    void openRangeReturnsEverythingUnchanged() {
        assertThat(cut(null, null)).isEqualTo(TRANSCRIPT);
    }

    @Test
    void textWithoutAMarkerAndATimeInsideTheTextBelongToTheLine() {
        assertThat(cut(30, 59)).isEqualTo("(00:30) thirty at (0:45)\nstill thirty");
    }

    @Test
    void aRangeStartingInTheMiddleOfALineIncludesIt() {
        assertThat(cut(20, 40)).isEqualTo("(00:00) zero\n(00:30) thirty at (0:45)\nstill thirty");
    }

    @Test
    void aRangeStartingAtAMarkerLeavesOutTheLineBefore() {
        assertThat(cut(60, null)).isEqualTo("(01:00) sixty");
        assertThat(cut(30, 30)).startsWith("(00:30)").doesNotContain("sixty");
    }

    @Test
    void theEndIsInclusive() {
        assertThat(cut(null, 30)).contains("(00:30)").doesNotContain("(01:00)");
        assertThat(cut(null, 29)).isEqualTo("(00:00) zero");
    }

    @Test
    void theLastLineRunsToTheEndOfTheVideo() {
        assertThat(cut(100, 200)).isEqualTo("(01:00) sixty");
        assertThatThrownBy(() -> cut(101, null)).isInstanceOf(NotFoundException.class)
                .hasMessageEndingWith("the transcript covers seconds 0 to 100");
    }

    @Test
    void withoutAUsableDurationTheLastLineCoversOnlyItsOwnSecond() {
        for (Duration duration : new Duration[] {null, Duration.ofSeconds(10)}) {
            assertThat(TranscriptTimeRange.of(60, null).cut(TRANSCRIPT, duration)).isEqualTo("(01:00) sixty");
            assertThatThrownBy(() -> TranscriptTimeRange.of(61, null).cut(TRANSCRIPT, duration))
                    .isInstanceOf(NotFoundException.class).hasMessageEndingWith("0 to 60");
        }
    }

    @Test
    void linesWithTheSameMarkerAreReturnedTogether() {
        String transcript = "(00:10) a\n(00:10) b\n(00:20) c";
        assertThat(TranscriptTimeRange.of(15, 15).cut(transcript, DURATION)).isEqualTo("(00:10) a\n(00:10) b");
        assertThat(TranscriptTimeRange.of(20, 20).cut(transcript, DURATION)).isEqualTo("(00:20) c");
    }

    @Test
    void aRangeBeforeTheFirstMarkerIsNotFound() {
        assertThatThrownBy(() -> TranscriptTimeRange.of(0, 9).cut("(00:10) a", DURATION))
                .isInstanceOf(NotFoundException.class).hasMessageEndingWith("10 to 100");
    }

    @Test
    void hoursAreRead() {
        String transcript = "(59:59) a\n(1:00:00) b\n(1:00:10) c";
        assertThat(TranscriptTimeRange.of(3600, 3609).cut(transcript, null)).isEqualTo("(1:00:00) b");
    }

    @Test
    void negativeAndInvertedBoundsAreRefusedWithoutTheValue() {
        assertThatThrownBy(() -> TranscriptTimeRange.of(-7, null)).isInstanceOf(BadRequestException.class)
                .hasMessage("fromSeconds and toSeconds must not be negative");
        assertThatThrownBy(() -> TranscriptTimeRange.of(null, -7)).isInstanceOf(BadRequestException.class);
        assertThatThrownBy(() -> TranscriptTimeRange.of(8, 7)).isInstanceOf(BadRequestException.class)
                .hasMessage("fromSeconds must not be greater than toSeconds");
    }
}
