package com.povzetkar.quarkus.model;

/** A transcript passage before it is stored: position in the transcript, time span of its own lines, text. */
public record TranscriptChunkDraft(int index, int startSeconds, int endSeconds, String text) {
}
