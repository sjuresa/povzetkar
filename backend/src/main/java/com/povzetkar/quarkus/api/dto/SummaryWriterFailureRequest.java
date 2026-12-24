package com.povzetkar.quarkus.api.dto;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Size;
import org.eclipse.microprofile.openapi.annotations.media.Schema;

/** The writer could not summarise one video (POV-255). */
@Schema(name = "SummaryWriterFailureRequest")
public record SummaryWriterFailureRequest(@NotBlank @Size(max = 1_000) String reason) {
}
