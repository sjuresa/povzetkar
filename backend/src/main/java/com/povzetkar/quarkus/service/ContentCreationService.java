package com.povzetkar.quarkus.service;

import com.google.genai.types.Content;
import com.google.genai.types.Part;
import com.povzetkar.quarkus.ai.Prompts;
import com.povzetkar.quarkus.model.YouTubeVideo;
import com.povzetkar.quarkus.util.LogKeys;
import com.povzetkar.quarkus.util.StructuredLogger;
import jakarta.enterprise.context.ApplicationScoped;
import org.eclipse.microprofile.config.inject.ConfigProperty;

import com.povzetkar.quarkus.service.transcript.TranscriptOrchestrator;

import java.util.Map;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

@ApplicationScoped
public class ContentCreationService {

    private static final StructuredLogger logger = StructuredLogger.getLogger(ContentCreationService.class);
    private static final Pattern VARIABLE_PATTERN = Pattern.compile("\\{\\{(.+?)}}");
    private final int transcriptThresholdMinutes;

    private final TranscriptOrchestrator transcriptOrchestrator;

    public ContentCreationService(TranscriptOrchestrator transcriptOrchestrator,
                                  @ConfigProperty(name = "transcript.threshold.minutes") int threshold) {
        this.transcriptOrchestrator = transcriptOrchestrator;
        this.transcriptThresholdMinutes = threshold;
    }

    /**
     * @throws com.povzetkar.quarkus.service.transcript.TranscriptSkippedException the transcript fetch was not
     *         attempted (time budget used up) — the caller leaves the item unchanged (POV-222)
     */
    public Content createContentForVideo(YouTubeVideo video, ProcessingContext context) {
        if (video.transcript != null && !video.transcript.isBlank()) {
            logger.info(
                    LogKeys.ACTION, LogKeys.CREATE_CONTENT,
                    LogKeys.ENTITY_TYPE, LogKeys.VIDEO,
                    LogKeys.VIDEO_ID, video.videoId,
                    LogKeys.VIDEO_TITLE, video.title,
                    LogKeys.SOURCE, "existing_transcript",
                    LogKeys.MESSAGE, "Using existing transcript"
            );
            Part textPart = createVideoSummaryTextPart(video, video.transcript);
            return Content.fromParts(textPart);
        }

        if (video.duration.toMinutes() < transcriptThresholdMinutes) {
            logger.info(
                    LogKeys.ACTION, LogKeys.CREATE_CONTENT,
                    LogKeys.ENTITY_TYPE, LogKeys.VIDEO,
                    LogKeys.VIDEO_ID, video.videoId,
                    LogKeys.VIDEO_TITLE, video.title,
                    LogKeys.SOURCE, "video_url",
                    LogKeys.MESSAGE, "Video is shorter than threshold, using URL"
            );
            Part textPart = createVideoSummaryTextPart(video, "");
            return Content.fromParts(textPart, Part.fromUri(video.sourceUrl, "video/mp4"));
        }

        logger.info(
                LogKeys.ACTION, LogKeys.GET_TRANSCRIPT,
                LogKeys.ENTITY_TYPE, LogKeys.VIDEO,
                LogKeys.VIDEO_ID, video.videoId,
                LogKeys.VIDEO_TITLE, video.title,
                LogKeys.MESSAGE, "Video is longer than threshold, getting transcript"
        );
        String transcript = transcriptOrchestrator.fetch(video.videoId, context);

        if (transcript.isBlank()) {
            // the orchestrator logged the WARN with the reason; the caller logs the retry decision (POV-235)
            logger.debug(
                    LogKeys.ACTION, LogKeys.GET_TRANSCRIPT,
                    LogKeys.ENTITY_TYPE, LogKeys.VIDEO,
                    LogKeys.VIDEO_ID, video.videoId,
                    LogKeys.VIDEO_TITLE, video.title,
                    LogKeys.STATUS, "failure",
                    LogKeys.MESSAGE, "Could not retrieve transcript"
            );
            return null;
        }

        logger.info(
                LogKeys.ACTION, LogKeys.GET_TRANSCRIPT,
                LogKeys.ENTITY_TYPE, LogKeys.VIDEO,
                LogKeys.VIDEO_ID, video.videoId,
                LogKeys.VIDEO_TITLE, video.title,
                LogKeys.STATUS, "success",
                LogKeys.MESSAGE, "Got transcript successfully"
        );
        video.transcript = transcript;
        Part textPart = createVideoSummaryTextPart(video, transcript);
        return Content.fromParts(textPart);
    }

    private Part createVideoSummaryTextPart(YouTubeVideo video, String transcript) {
        return Part.fromText(buildVideoSummaryPrompt(video, transcript));
    }

    /**
     * The video summary prompt of the deployed template filled for {@code video} — the one template path for the
     * Gemini pipeline and the local summary writer (POV-255). A blank transcript gives the URL form.
     */
    public String buildVideoSummaryPrompt(YouTubeVideo video, String transcript) {
        String safeTranscript = transcript != null ? transcript : "";
        String sourceType = safeTranscript.isBlank() ? "video url" : "video transcript";
        String template = Prompts.VIDEO_SUMMARY_PROMPT;

        String finalPrompt;
        if (template.contains("{{")) {
            Map<String, String> plainValues = Map.of(
                    "sourceType", sourceType,
                    "sourceUrl", video.sourceUrl != null ? video.sourceUrl : "",
                    "title", video.title != null ? video.title : "",
                    "author", video.authorName != null ? video.authorName : "",
                    "publishedAt", video.formattedPublishedAt(),
                    "duration", video.formattedDuration(),
                    "transcript", safeTranscript
            );

            Matcher matcher = VARIABLE_PATTERN.matcher(template);
            StringBuilder sb = new StringBuilder();

            while (matcher.find()) {
                String key = matcher.group(1);
                // Fallback to original placeholder if key not found in map
                String value = plainValues.getOrDefault(key, matcher.group(0));
                matcher.appendReplacement(sb, Matcher.quoteReplacement(value));
            }
            matcher.appendTail(sb);
            finalPrompt = sb.toString();
        } else {
            // Fallback to legacy index-based formatting if template isn't migrated
            finalPrompt = template.formatted(
                    sourceType,
                    video.sourceUrl,
                    video.title,
                    video.sourceUrl,
                    video.authorName,
                    video.formattedPublishedAt(),
                    video.formattedDuration(),
                    safeTranscript
            );
        }
        return finalPrompt;
    }
}
