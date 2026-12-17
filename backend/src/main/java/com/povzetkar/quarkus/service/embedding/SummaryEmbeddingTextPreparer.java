package com.povzetkar.quarkus.service.embedding;

import jakarta.enterprise.context.ApplicationScoped;

import java.util.regex.Pattern;

/**
 * Prepares summary text for {@code embeddinggemma} (ADR-0014): strips Markdown timestamp
 * links (including enclosing brackets/parentheses and comma-separated lists, along with
 * preceding horizontal space left before punctuation), reduces other Markdown links/images
 * (supporting one level of balanced parentheses in URLs) to their label text, normalises
 * whitespace, and applies the official document prompt template {@code title: <title> | text: <body>}.
 */
@ApplicationScoped
public class SummaryEmbeddingTextPreparer {

    private static final String TIMESTAMP_LINK = "\\[\\d{1,2}:\\d{2}(?::\\d{2})?\\]\\([^)]*\\)";

    private static final Pattern BRACKETED_TIMESTAMPS = Pattern.compile(
            "[ \\t]*\\[\\s*" + TIMESTAMP_LINK + "(?:\\s*,\\s*" + TIMESTAMP_LINK + ")*\\s*\\]");
    private static final Pattern PAREN_TIMESTAMPS = Pattern.compile(
            "[ \\t]*\\(\\s*" + TIMESTAMP_LINK + "(?:\\s*,\\s*" + TIMESTAMP_LINK + ")*\\s*\\)");
    private static final Pattern BARE_TIMESTAMP = Pattern.compile("[ \\t]*" + TIMESTAMP_LINK);
    private static final Pattern MARKDOWN_LINK = Pattern.compile("!?\\[([^\\]]*)\\]\\((?:[^()\\s]|\\([^()]*\\))*\\)");
    private static final Pattern HORIZONTAL_SPACES = Pattern.compile("[ \\t]{2,}");
    private static final Pattern TRAILING_SPACES_BEFORE_NEWLINE = Pattern.compile("[ \\t]+\\n");
    private static final Pattern EXCESS_NEWLINES = Pattern.compile("\\n{3,}");

    public String cleanSummaryText(String summaryText) {
        if (summaryText == null || summaryText.isBlank()) {
            return "";
        }
        String text = summaryText.replace("\r\n", "\n").replace("\r", "\n");
        text = BRACKETED_TIMESTAMPS.matcher(text).replaceAll("");
        text = PAREN_TIMESTAMPS.matcher(text).replaceAll("");
        text = BARE_TIMESTAMP.matcher(text).replaceAll("");
        text = MARKDOWN_LINK.matcher(text).replaceAll("$1");
        text = HORIZONTAL_SPACES.matcher(text).replaceAll(" ");
        text = TRAILING_SPACES_BEFORE_NEWLINE.matcher(text).replaceAll("\n");
        text = EXCESS_NEWLINES.matcher(text).replaceAll("\n\n");
        return text.trim();
    }

    public String formatDocument(String title, String summaryText) {
        String safeTitle = title == null ? "" : title.trim();
        return "title: " + safeTitle + " | text: " + cleanSummaryText(summaryText);
    }
}
