package com.povzetkar.quarkus.model;

import java.util.List;
import java.util.regex.Pattern;
import java.util.stream.Collectors;

/**
 * The overview of a summary or briefing, the one rule both entities share. Current AI output opens with the
 * overview without a heading; text stored before POV-170 has it under an {@code Executive Summary} heading.
 */
public final class SummaryOverview {

    /** An ATX heading line: {@code #AI} or {@code #1} at the start of a prose line is not one. */
    private static final Pattern HEADING = Pattern.compile(" {0,3}#{1,6}(?:[ \t].*)?");
    private static final Pattern LEGACY_HEADING =
            Pattern.compile(" {0,3}### (?:Executive Summary|1\\. Overall Executive Summary)[ \t]*");

    private SummaryOverview() {
    }

    /**
     * The overview of {@code markdown}, trimmed: the first block of text that follows no more than headings, so a text
     * without an opening overview yields its first section. {@code ""} when there is no text.
     */
    public static String from(String markdown) {
        if (markdown == null) {
            return "";
        }
        List<String> lines = markdown.lines().toList();

        int start = afterLegacyHeading(lines);
        if (start < 0) {
            start = 0;
            while (start < lines.size() && (lines.get(start).isBlank() || isHeading(lines.get(start)))) {
                start++;
            }
        }
        return lines.stream()
                .skip(start)
                .takeWhile(line -> !isHeading(line))
                .collect(Collectors.joining("\n"))
                .strip();
    }

    private static int afterLegacyHeading(List<String> lines) {
        for (int i = 0; i < lines.size(); i++) {
            if (LEGACY_HEADING.matcher(lines.get(i)).matches()) {
                return i + 1;
            }
        }
        return -1;
    }

    private static boolean isHeading(String line) {
        return HEADING.matcher(line).matches();
    }
}
