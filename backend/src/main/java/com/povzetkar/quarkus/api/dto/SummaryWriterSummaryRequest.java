package com.povzetkar.quarkus.api.dto;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Size;
import org.eclipse.microprofile.openapi.annotations.media.Schema;

/** A summary written by the local summary writer (POV-255). */
@Schema(name = "SummaryWriterSummaryRequest")
public record SummaryWriterSummaryRequest(
        @NotBlank @Size(max = 64_000) String summary,
        @Schema(description = "Who wrote it, e.g. claude-cli") @NotBlank @Size(max = 100) String provider,
        @Schema(description = "Model the provider reported") @NotBlank @Size(max = 100) String model) {
}
