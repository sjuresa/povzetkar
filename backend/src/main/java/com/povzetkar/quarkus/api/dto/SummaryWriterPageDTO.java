package com.povzetkar.quarkus.api.dto;

import org.eclipse.microprofile.openapi.annotations.media.Schema;

import java.util.List;

/** One page of the summary writer's work list (POV-255). */
@Schema(name = "SummaryWriterPage")
public record SummaryWriterPageDTO(
        List<SummaryWriterVideoDTO> items,
        @Schema(description = "Pass as 'after' for the next page; null when this page is the last") Long nextAfter) {
}
