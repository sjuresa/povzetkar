package com.povzetkar.quarkus.service.transcript;

import jakarta.ws.rs.BadRequestException;
import jakarta.ws.rs.NotFoundException;

import java.time.Duration;
import java.util.ArrayList;
import java.util.List;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/**
 * A time range in seconds, both ends included, that cuts a stored transcript ({@code TimeTextFormatter} format) at its
 * time markers and returns the lines unchanged (POV-252).
 *
 * <p>A line runs from its marker up to, without it, the next later marker; the last one up to and including the end of
 * the video, or only its own second when the duration is unknown. A line is returned when any part of it is in the
 * range. A marker counts only at the start of a text line; text without one belongs to the line before it.
 */
public record TranscriptTimeRange(int from, int to) {

    private static final Pattern MARKER =
            Pattern.compile("^\\((?:(\\d{1,3}):)?(\\d{1,2}):(\\d{2})\\)", Pattern.MULTILINE);

    private record Line(int start, String text) {
    }

    /**
     * @param fromSeconds {@code null} for the beginning
     * @param toSeconds   {@code null} for the end
     * @throws BadRequestException when a bound is negative or the range is inverted
     */
    public static TranscriptTimeRange of(Integer fromSeconds, Integer toSeconds) {
        int from = fromSeconds == null ? 0 : fromSeconds;
        int to = toSeconds == null ? Integer.MAX_VALUE : toSeconds;
        if (from < 0 || to < 0) {
            throw new BadRequestException("fromSeconds and toSeconds must not be negative");
        }
        if (from > to) {
            throw new BadRequestException("fromSeconds must not be greater than toSeconds");
        }
        return new TranscriptTimeRange(from, to);
    }

    /**
     * @param duration of the video, or {@code null} when unknown
     * @throws NotFoundException when no line is in the range; names the time the transcript covers
     */
    public String cut(String transcript, Duration duration) {
        List<Line> lines = parse(transcript);
        StringBuilder result = new StringBuilder();
        int covered = 0;
        for (int i = 0; i < lines.size(); i++) {
            Line line = lines.get(i);
            int next = nextLaterStart(lines, i);
            boolean last = next < 0;
            int end = last ? endOfLastLine(line, duration) : next;
            covered = Math.max(covered, end);
            if (line.start() <= to && (last ? end >= from : end > from)) {
                result.append(line.text());
            }
        }
        if (result.isEmpty()) {
            int first = lines.stream().mapToInt(Line::start).min().orElse(0);
            throw new NotFoundException("No transcript text in this time range; the transcript covers seconds "
                    + first + " to " + covered);
        }
        return result.toString().stripTrailing();
    }

    private static int endOfLastLine(Line line, Duration duration) {
        long end = duration == null ? 0 : Math.min(duration.toSeconds(), Integer.MAX_VALUE);
        return (int) Math.max(line.start(), end);
    }

    /** The start of the first following line with a later time, or -1. */
    private static int nextLaterStart(List<Line> lines, int index) {
        for (int i = index + 1; i < lines.size(); i++) {
            if (lines.get(i).start() > lines.get(index).start()) {
                return lines.get(i).start();
            }
        }
        return -1;
    }

    private static List<Line> parse(String transcript) {
        List<Line> lines = new ArrayList<>();
        Matcher marker = MARKER.matcher(transcript);
        int start = 0;
        int textStart = 0;
        while (marker.find()) {
            addLine(lines, start, transcript.substring(textStart, marker.start()));
            start = toSeconds(marker);
            textStart = marker.start();
        }
        addLine(lines, start, transcript.substring(textStart));
        return lines;
    }

    private static void addLine(List<Line> lines, int start, String text) {
        if (!text.isBlank()) {
            lines.add(new Line(start, text));
        }
    }

    private static int toSeconds(Matcher marker) {
        int hours = marker.group(1) == null ? 0 : Integer.parseInt(marker.group(1));
        return hours * 3600 + Integer.parseInt(marker.group(2)) * 60 + Integer.parseInt(marker.group(3));
    }
}
