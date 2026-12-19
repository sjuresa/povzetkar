package com.povzetkar.quarkus.model;

import com.povzetkar.quarkus.builder.BriefingBuilder;
import com.povzetkar.quarkus.builder.SummaryBuilder;
import org.junit.jupiter.api.Test;

import java.io.IOException;
import java.io.InputStream;
import java.io.UncheckedIOException;
import java.nio.charset.StandardCharsets;
import java.util.List;
import java.util.Objects;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

/**
 * Binds each generation prompt to the overview extractor: a prompt change that moves or renames the opening
 * overview must change the extractor in the same commit (POV-243; the two drifted apart in POV-170).
 */
class SummaryOverviewPromptContractTest {

    private static final String OVERVIEW = "The speaker argues that small tools win.\nThe conclusion is to start small.";

    @Test
    void videoSummaryPromptProducesAnOverviewTheSummaryExtracts() {
        String prompt = readPrompt("video_summary_prompt.txt");
        assertTrue(prompt.contains("overview of the core message and conclusion, without a header."),
                "the prompt no longer asks for a header-less opening overview");

        String output = outputFollowing(prompt);

        assertEquals(OVERVIEW, SummaryBuilder.aSummary().withSummaryText(output).build().getExecutiveSummary());
    }

    @Test
    void briefingPromptProducesAnOverviewTheBriefingExtracts() {
        String prompt = readPrompt("summaries_summary_prompt.txt");
        assertTrue(prompt.contains("**Do not include a header for this first section.**"),
                "the prompt no longer asks for a header-less opening section");

        String output = outputFollowing(prompt);

        assertEquals(OVERVIEW, BriefingBuilder.aBriefing().withMetaSummary(output).build().getExecutiveSummary());
    }

    /** A model output as the prompt asks for it: the overview, then the prompt's own {@code ###} headings. */
    private static String outputFollowing(String prompt) {
        List<String> headings = prompt.lines().filter(line -> line.startsWith("### ")).toList();
        assertFalse(headings.isEmpty(), "the prompt no longer defines ### sections");
        assertFalse(headings.stream().anyMatch(line -> line.contains("Executive Summary")),
                "an Executive Summary heading would select the legacy extraction");

        StringBuilder output = new StringBuilder(OVERVIEW).append("\n\n");
        headings.forEach(heading -> output.append(heading).append("\n* Point.\n\n"));
        return output.toString();
    }

    private static String readPrompt(String name) {
        try (InputStream stream = SummaryOverviewPromptContractTest.class.getResourceAsStream("/" + name)) {
            return new String(Objects.requireNonNull(stream, name).readAllBytes(), StandardCharsets.UTF_8)
                    .replace("\r\n", "\n");
        } catch (IOException e) {
            throw new UncheckedIOException(e);
        }
    }
}
