package com.povzetkar.quarkus.mcp;

import com.povzetkar.quarkus.model.ProcessingStatus;

import java.time.Instant;
import java.util.List;

/** A video in the result of {@code list_recent_videos} (POV-252); {@code topicNames} are only the caller's topics. */
public record RecentVideo(
        Long contentItemId,
        String title,
        String url,
        String channel,
        Instant publishedAt,
        Long durationSeconds,
        ProcessingStatus status,
        boolean hasSummary,
        boolean hasTranscript,
        List<String> topicNames
) {
}
