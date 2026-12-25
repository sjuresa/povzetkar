package com.povzetkar.quarkus.service.embedding;

import com.povzetkar.quarkus.model.TranscriptChunkDraft;
import jakarta.enterprise.context.ApplicationScoped;

import java.util.ArrayList;
import java.util.List;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/**
 * Splits a stored transcript ({@code TimeTextFormatter} format: {@code (M:SS) text} or {@code (H:MM:SS) text})
 * into passages for embedding (POV-254, ADR-0015; the configuration measured in the POV-251 spike).
 * <p>
 * A line is the text from one time marker to the next; a marker counts only at the start of a text line, as the
 * formatter writes it, so a time in the caption text, e.g. {@code (12:30)}, stays text; text without a marker belongs to the preceding line (manual
 * captions carry line breaks inside one marked line). Markers and caption tags such as {@code [Music]} are removed and
 * whitespace is normalised. Consecutive lines are grouped up to {@value #MAX_CHARS} characters, never splitting a
 * line; each chunk after the first starts with the last ~{@value #OVERLAP_CHARS} characters of the previous chunk,
 * cut at a word boundary. A chunk's start and end are the times of its first and last own line.
 */
@ApplicationScoped
public class TranscriptChunker {

    static final int MAX_CHARS = 2000;
    static final int OVERLAP_CHARS = 200;
    private static final int MIN_WORD_SNAP_KEEP = 20;

    private static final Pattern MARKER = Pattern.compile("^\\((?:(\\d+):)?(\\d{1,2}):(\\d{2})\\)", Pattern.MULTILINE);
    private static final Pattern TAG = Pattern.compile("\\[[A-Za-z][A-Za-z ]{0,30}]");
    private static final Pattern WHITESPACE = Pattern.compile("[\\s\\u00a0]+");

    private record Line(int seconds, String text) {
    }

    public List<TranscriptChunkDraft> chunk(String transcript) {
        List<Line> lines = parse(transcript);
        List<TranscriptChunkDraft> chunks = new ArrayList<>();
        String previousBody = null;
        int i = 0;
        while (i < lines.size()) {
            int start = i;
            StringBuilder body = new StringBuilder();
            while (i < lines.size()) {
                String text = lines.get(i).text();
                int added = text.length() + (body.isEmpty() ? 0 : 1);
                if (!body.isEmpty() && body.length() + added > MAX_CHARS) {
                    break;
                }
                if (!body.isEmpty()) {
                    body.append(' ');
                }
                body.append(text);
                i++;
            }
            String ownBody = body.toString();
            String text = previousBody == null ? ownBody : overlapTail(previousBody) + " " + ownBody;
            chunks.add(new TranscriptChunkDraft(chunks.size(), lines.get(start).seconds(), lines.get(i - 1).seconds(), text));
            previousBody = ownBody;
        }
        return chunks;
    }

    private static String overlapTail(String previousBody) {
        String tail = previousBody.length() <= OVERLAP_CHARS
                ? previousBody
                : previousBody.substring(previousBody.length() - OVERLAP_CHARS);
        int space = tail.indexOf(' ');
        if (space != -1 && space < tail.length() - MIN_WORD_SNAP_KEEP) {
            tail = tail.substring(space + 1);
        }
        return tail;
    }

    private static List<Line> parse(String transcript) {
        List<Line> lines = new ArrayList<>();
        if (transcript == null || transcript.isBlank()) {
            return lines;
        }
        Matcher marker = MARKER.matcher(transcript);
        int seconds = 0;
        int textStart = 0;
        while (marker.find()) {
            addLine(lines, seconds, transcript.substring(textStart, marker.start()));
            seconds = toSeconds(marker);
            textStart = marker.end();
        }
        addLine(lines, seconds, transcript.substring(textStart));
        return lines;
    }

    private static void addLine(List<Line> lines, int seconds, String raw) {
        String text = WHITESPACE.matcher(TAG.matcher(raw).replaceAll(" ")).replaceAll(" ").trim();
        if (!text.isEmpty()) {
            lines.add(new Line(seconds, text));
        }
    }

    private static int toSeconds(Matcher marker) {
        int hours = marker.group(1) == null ? 0 : Integer.parseInt(marker.group(1));
        return hours * 3600 + Integer.parseInt(marker.group(2)) * 60 + Integer.parseInt(marker.group(3));
    }
}
