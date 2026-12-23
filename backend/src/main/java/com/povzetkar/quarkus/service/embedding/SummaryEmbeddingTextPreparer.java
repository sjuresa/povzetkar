package com.povzetkar.quarkus.service.embedding;

import jakarta.enterprise.context.ApplicationScoped;

import java.util.regex.Matcher;
import java.util.regex.Pattern;

/**
 * Prepares summary text for {@code embeddinggemma} (ADR-0014): strips Markdown timestamp
 * links (including enclosing brackets/parentheses and comma-separated lists, along with
 * preceding horizontal space left before punctuation), reduces other Markdown links/images
 * (supporting balanced parentheses in URLs) to their label text, normalises whitespace,
 * and applies the official document prompt template {@code title: <title> | text: <body>}.
 *
 * <p>Uses iterative O(n) / O(1)-stack scanning for timestamp lists and Markdown links so
 * arbitrarily long URLs or timestamp runs cannot trigger {@link StackOverflowError} in
 * {@code java.util.regex}.
 */
@ApplicationScoped
public class SummaryEmbeddingTextPreparer {

    private static final Pattern TIMESTAMP_LINK = Pattern.compile("\\[\\d{1,2}:\\d{2}(?::\\d{2})?\\]\\([^)]*\\)");
    private static final Pattern BARE_TIMESTAMP = Pattern.compile("[ \\t]*\\[\\d{1,2}:\\d{2}(?::\\d{2})?\\]\\([^)]*\\)");
    private static final Pattern HORIZONTAL_SPACES = Pattern.compile("[ \\t]{2,}");
    private static final Pattern TRAILING_SPACES_BEFORE_NEWLINE = Pattern.compile("[ \\t]+\\n");
    private static final Pattern EXCESS_NEWLINES = Pattern.compile("\\n{3,}");

    public String cleanSummaryText(String summaryText) {
        if (summaryText == null || summaryText.isBlank()) {
            return "";
        }
        String text = summaryText.replace("\r\n", "\n").replace("\r", "\n");
        text = stripWrappedTimestampLists(text, '[', ']');
        text = stripWrappedTimestampLists(text, '(', ')');
        text = BARE_TIMESTAMP.matcher(text).replaceAll("");
        text = replaceMarkdownLinks(text);
        text = HORIZONTAL_SPACES.matcher(text).replaceAll(" ");
        text = TRAILING_SPACES_BEFORE_NEWLINE.matcher(text).replaceAll("\n");
        text = EXCESS_NEWLINES.matcher(text).replaceAll("\n\n");
        return text.trim();
    }

    public String formatDocument(String title, String summaryText) {
        String safeTitle = title == null ? "" : title.trim();
        return "title: " + safeTitle + " | text: " + cleanSummaryText(summaryText);
    }

    /** A transcript passage in the same document template; the passage text is already cleaned (POV-254). */
    public String formatPassage(String title, String passageText) {
        String safeTitle = title == null ? "" : title.trim();
        return "title: " + safeTitle + " | text: " + passageText.trim();
    }

    /** The {@code embeddinggemma} search query template (ADR-0014). */
    public String formatQuery(String query) {
        return "task: search result | query: " + query;
    }

    /**
     * Iteratively strips {@code [ \t]*<open>\s*TS(?:\s*,\s*TS)*\s*<close>} without regex group recursion.
     */
    private static String stripWrappedTimestampLists(String text, char open, char close) {
        if (text.indexOf(close) == -1) {
            return text;
        }
        int len = text.length();
        StringBuilder out = new StringBuilder(len);
        Matcher tsMatcher = TIMESTAMP_LINK.matcher(text);
        int i = 0;

        while (i < len) {
            if (text.charAt(i) == open) {
                int end = matchWrappedTimestampListEnd(text, i, open, close, tsMatcher);
                if (end != -1) {
                    trimTrailingHorizontalSpaces(out);
                    i = end;
                    continue;
                }
            }
            out.append(text.charAt(i));
            i++;
        }
        return out.toString();
    }

    private static int matchWrappedTimestampListEnd(
            String text, int openIndex, char open, char close, Matcher tsMatcher) {
        int len = text.length();
        if (openIndex >= len || text.charAt(openIndex) != open) {
            return -1;
        }
        int pos = skipWhitespace(text, openIndex + 1);
        int matchedCount = 0;

        while (pos < len) {
            tsMatcher.region(pos, len);
            if (!tsMatcher.lookingAt()) {
                return -1;
            }
            matchedCount++;
            pos = skipWhitespace(text, tsMatcher.end());
            if (pos < len && text.charAt(pos) == ',') {
                pos = skipWhitespace(text, pos + 1);
                continue;
            }
            if (pos < len && text.charAt(pos) == close && matchedCount > 0) {
                return pos + 1;
            }
            return -1;
        }
        return -1;
    }

    /**
     * Iteratively replaces {@code !?[label](url)} (with balanced parentheses in {@code url}) with {@code label}
     * in a single linear pass (no quadratic rescanning on unmatched {@code [} runs).
     */
    private static String replaceMarkdownLinks(String text) {
        int lastCloseParen = text.lastIndexOf(')');
        if (lastCloseParen == -1) {
            return text;
        }
        int len = text.length();
        StringBuilder out = new StringBuilder(len);
        int i = 0;

        while (i < len) {
            int bracketStart = i;
            if (text.charAt(i) == '!' && i + 1 < len && text.charAt(i + 1) == '[') {
                bracketStart = i + 1;
            }
            if (text.charAt(bracketStart) == '[') {
                int p = bracketStart + 1;
                while (p < len && text.charAt(p) != ']' && text.charAt(p) != '[') {
                    p++;
                }
                if (p == len) {
                    out.append(text, i, len);
                    break;
                }
                if (text.charAt(p) == '[') {
                    int nextStart = (p > bracketStart + 1 && text.charAt(p - 1) == '!') ? p - 1 : p;
                    out.append(text, i, nextStart);
                    i = nextStart;
                    continue;
                }
                // text.charAt(p) == ']'
                if (p + 1 < len && text.charAt(p + 1) == '(' && p + 2 <= lastCloseParen) {
                    int closeParen = findBalancedLinkUrlEnd(text, p + 2, lastCloseParen + 1);
                    if (closeParen != -1) {
                        out.append(text, bracketStart + 1, p);
                        i = closeParen + 1;
                        continue;
                    }
                }
                out.append(text, i, p + 1);
                i = p + 1;
                continue;
            }
            out.append(text.charAt(i));
            i++;
        }
        return out.toString();
    }

    private static int findBalancedLinkUrlEnd(String text, int urlStart, int limit) {
        int depth = 0;
        for (int pos = urlStart; pos < limit; pos++) {
            char c = text.charAt(pos);
            if (Character.isWhitespace(c)) {
                return -1;
            }
            if (c == '(') {
                depth++;
            } else if (c == ')') {
                if (depth == 0) {
                    return pos;
                }
                depth--;
            }
        }
        return -1;
    }

    private static int skipWhitespace(String text, int pos) {
        int len = text.length();
        while (pos < len && Character.isWhitespace(text.charAt(pos))) {
            pos++;
        }
        return pos;
    }

    private static void trimTrailingHorizontalSpaces(StringBuilder sb) {
        int end = sb.length();
        while (end > 0 && (sb.charAt(end - 1) == ' ' || sb.charAt(end - 1) == '\t')) {
            end--;
        }
        sb.setLength(end);
    }
}
