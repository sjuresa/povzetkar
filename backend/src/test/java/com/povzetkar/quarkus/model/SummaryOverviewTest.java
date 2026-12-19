package com.povzetkar.quarkus.model;

import org.junit.jupiter.api.Test;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.NullSource;
import org.junit.jupiter.params.provider.ValueSource;

import java.io.IOException;
import java.io.InputStream;
import java.nio.charset.StandardCharsets;
import java.util.Objects;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;

class SummaryOverviewTest {

    @Test
    void currentFormatYieldsTheTextBeforeTheFirstHeading() {
        String text = "The overview.\nIts second line.\n\n### Main Topics Discussed\n* Point.";

        assertEquals("The overview.\nIts second line.", SummaryOverview.from(text));
    }

    @Test
    void realModelOutputYieldsItsOpeningParagraph() throws IOException {
        String output;
        try (InputStream stream = getClass().getResourceAsStream("/summary/current-format-video-summary.md")) {
            output = new String(Objects.requireNonNull(stream).readAllBytes(), StandardCharsets.UTF_8);
        }

        String overview = SummaryOverview.from(output);

        assertTrue(overview.startsWith("The Year 2038 problem stems from"), overview);
        assertTrue(overview.endsWith("remain vulnerable to catastrophic failure."), overview);
    }

    @Test
    void legacySummaryFormatYieldsItsExecutiveSummarySection() {
        String text = "### Executive Summary\nThe legacy overview.\n\n### Main Topics\n* Point.";

        assertEquals("The legacy overview.", SummaryOverview.from(text));
    }

    @Test
    void legacyBriefingFormatIsFoundBelowATitle() {
        String text = "## Daily briefing\n\n### 1. Overall Executive Summary  \nThe legacy overview.\n\n### 2. Themes\n* Point.";

        assertEquals("The legacy overview.", SummaryOverview.from(text));
    }

    @Test
    void legacySectionMayEndTheText() {
        assertEquals("The legacy overview.", SummaryOverview.from("### Executive Summary\nThe legacy overview."));
    }

    @ParameterizedTest
    @ValueSource(strings = {
            "The overview.\r\nIts second line.\r\n\r\n### Main Topics\r\n* Point.",
            "The overview.\rIts second line.\r\r### Main Topics\r* Point."})
    void carriageReturnLineEndingsAreNormalised(String text) {
        assertEquals("The overview.\nIts second line.", SummaryOverview.from(text));
    }

    @Test
    void hashAtTheStartOfAProseLineIsNotAHeading() {
        String text = "The channel ranks\n#1 in its field and tags\n#AI in every video.\n\n### Main Topics";

        assertEquals("The channel ranks\n#1 in its field and tags\n#AI in every video.", SummaryOverview.from(text));
    }

    @Test
    void bareHashLineEndsTheOverview() {
        assertEquals("The overview.", SummaryOverview.from("The overview.\n###\nFull text."));
    }

    @Test
    void leadingBlankAndHeadingLinesAreSkipped() {
        assertEquals("The overview.", SummaryOverview.from("\n## A title\n\nThe overview.\n\n### Main Topics\n* Point."));
    }

    @Test
    void markdownInsideTheOverviewStays() {
        String text = "A **bold** [link](https://example.org) claim.\n\n* and a bullet\n\n### Main Topics";

        assertEquals("A **bold** [link](https://example.org) claim.\n\n* and a bullet", SummaryOverview.from(text));
    }

    @ParameterizedTest
    @NullSource
    @ValueSource(strings = {"", "  \n ", "### Main Topics\n## Another heading"})
    void textWithoutAnOverviewYieldsAnEmptyString(String text) {
        assertEquals("", SummaryOverview.from(text));
    }
}
