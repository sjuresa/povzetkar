package com.povzetkar.quarkus.model;

import org.junit.jupiter.api.Test;

import java.io.IOException;
import java.io.InputStream;
import java.io.UncheckedIOException;
import java.nio.charset.StandardCharsets;
import java.util.Objects;

import static org.junit.jupiter.api.Assertions.assertTrue;

/**
 * The video summary prompt keeps the attribution rule (POV-254): summaries presented a claim the speaker only quotes
 * as the speaker's own. The test proves the rule is in the prompt, not that the model follows it — that is shown by
 * the before/after comparison of POV-254.
 */
class VideoSummaryPromptContractTest {

    private static final String ATTRIBUTION_RULE = "- Attribute every claim, prediction and opinion to the person who "
            + "holds it. When the speaker quotes, reads or reacts to someone else (a guest, an analyst, a post, an "
            + "article), name that person or source in the bullet; if the video does not name them, say that the "
            + "speaker is quoting someone. Present a view as the speaker's own only when the speaker presents it as "
            + "their own. In an interview, keep the host's and the guest's statements apart.";

    @Test
    void videoSummaryPromptCarriesTheAttributionRuleAmongItsRules() {
        String prompt = readPrompt("video_summary_prompt.txt");
        int rules = prompt.indexOf("Rules:");
        int structure = prompt.indexOf("Structure:");
        int rule = prompt.indexOf(ATTRIBUTION_RULE);

        assertTrue(rule > rules && rule < structure, "attribution rule missing or outside the Rules section");
    }

    private static String readPrompt(String name) {
        try (InputStream stream = VideoSummaryPromptContractTest.class.getResourceAsStream("/" + name)) {
            return new String(Objects.requireNonNull(stream, name).readAllBytes(), StandardCharsets.UTF_8)
                    .replace("\r\n", "\n");
        } catch (IOException e) {
            throw new UncheckedIOException(e);
        }
    }
}
