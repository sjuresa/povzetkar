package com.povzetkar.quarkus.api;

import com.povzetkar.quarkus.api.dto.SummaryWriterFailureRequest;
import com.povzetkar.quarkus.api.dto.SummaryWriterPageDTO;
import com.povzetkar.quarkus.api.dto.SummaryWriterSummaryRequest;
import com.povzetkar.quarkus.api.filter.Enveloped;
import com.povzetkar.quarkus.security.Permission;
import com.povzetkar.quarkus.security.SummaryWriterConfig;
import com.povzetkar.quarkus.service.SummaryWriterService;
import jakarta.annotation.security.RolesAllowed;
import jakarta.enterprise.context.ApplicationScoped;
import jakarta.validation.Valid;
import jakarta.validation.constraints.NotNull;
import jakarta.ws.rs.BadRequestException;
import jakarta.ws.rs.Consumes;
import jakarta.ws.rs.GET;
import jakarta.ws.rs.POST;
import jakarta.ws.rs.PUT;
import jakarta.ws.rs.Path;
import jakarta.ws.rs.PathParam;
import jakarta.ws.rs.Produces;
import jakarta.ws.rs.QueryParam;
import jakarta.ws.rs.core.MediaType;
import jakarta.ws.rs.core.Response;
import org.eclipse.microprofile.openapi.annotations.Operation;
import org.eclipse.microprofile.openapi.annotations.enums.SchemaType;
import org.eclipse.microprofile.openapi.annotations.media.Content;
import org.eclipse.microprofile.openapi.annotations.media.Schema;
import org.eclipse.microprofile.openapi.annotations.parameters.Parameter;
import org.eclipse.microprofile.openapi.annotations.responses.APIResponse;
import org.eclipse.microprofile.openapi.annotations.security.SecurityRequirement;
import org.eclipse.microprofile.openapi.annotations.tags.Tag;

/**
 * The local summary writer's API (POV-255): the script pulls videos that wait for a summary, runs the prompt on the
 * host and stores the result or reports a failure. Reachable only with the X-Summary-Writer-Key header; every other
 * identity is refused here, and the writer identity is refused everywhere else.
 */
@Path("/api/v1/summary-writer")
@ApplicationScoped
@Produces(MediaType.APPLICATION_JSON)
@Enveloped
@RolesAllowed(Permission.V_SUMMARY_WRITE)
@SecurityRequirement(name = "summaryWriterKey")
@Tag(name = "Summary writer", description = "Video summaries written by a local script instead of the Gemini API")
public class SummaryWriterResource {

    private static final int DEFAULT_LIMIT = 10;

    private final SummaryWriterService service;
    private final SummaryWriterConfig config;

    public SummaryWriterResource(SummaryWriterService service, SummaryWriterConfig config) {
        this.service = service;
        this.config = config;
    }

    // after and limit are read as strings: a failed JAX-RS conversion of a query parameter answers 404, not 400
    @GET
    @Path("/videos")
    @Operation(summary = "Videos waiting for a summary",
            description = "Videos of the key user's enabled topics that have a transcript and no summary (PENDING or RETRY_LATER), oldest first, with the filled summary prompt. Page with 'after' = the previous page's nextAfter.")
    @APIResponse(responseCode = "200", description = "One page of waiting videos",
            content = @Content(mediaType = "application/json", schema = @Schema(implementation = SummaryWriterPageDTO.class)))
    @APIResponse(responseCode = "400", description = "Invalid after or limit")
    public SummaryWriterPageDTO list(
            @Parameter(description = "Return videos with an id above this one",
                    schema = @Schema(type = SchemaType.INTEGER, minimum = "0", defaultValue = "0"))
            @QueryParam("after") String after,
            @Parameter(description = "Page size, at most povzetkar.summary-writer.max-batch",
                    schema = @Schema(type = SchemaType.INTEGER, minimum = "1", defaultValue = "10"))
            @QueryParam("limit") String limit) {
        long afterId = parse("after", after, 0);
        long size = parse("limit", limit, DEFAULT_LIMIT);
        if (afterId < 0) {
            throw new BadRequestException("after must not be negative");
        }
        if (size < 1 || size > config.maxBatch()) {
            throw new BadRequestException("limit must be between 1 and " + config.maxBatch());
        }
        return service.listWaiting(afterId, (int) size);
    }

    @PUT
    @Path("/videos/{id}/summary")
    @Consumes(MediaType.APPLICATION_JSON)
    @Operation(summary = "Store the summary of a waiting video", description = "The video becomes COMPLETED; the summary is dated as a scheduled run would date it: today for a video published today (UTC), otherwise yesterday.")
    @APIResponse(responseCode = "201", description = "Stored")
    @APIResponse(responseCode = "400", description = "Invalid body")
    @APIResponse(responseCode = "404", description = "Not a video of the key user's topics")
    @APIResponse(responseCode = "409", description = "The video already has a summary (SUMMARY_EXISTS) or does not wait for one (NOT_WAITING_FOR_SUMMARY); nothing changed")
    public Response store(@PathParam("id") long id, @Valid @NotNull SummaryWriterSummaryRequest request) {
        service.storeSummary(id, request.summary(), request.provider(), request.model());
        return Response.status(Response.Status.CREATED).build();
    }

    @POST
    @Path("/videos/{id}/failure")
    @Consumes(MediaType.APPLICATION_JSON)
    @Operation(summary = "Report that a waiting video could not be summarised",
            description = "The video becomes FAILED (SUMMARY_WRITER_FAILED) with the reason and leaves the list. The admin's Generate summary puts it back.")
    @APIResponse(responseCode = "204", description = "Failure recorded; the video is FAILED")
    @APIResponse(responseCode = "400", description = "Invalid body")
    @APIResponse(responseCode = "404", description = "Not a video of the key user's topics")
    @APIResponse(responseCode = "409", description = "The video already has a summary or does not wait for one; nothing changed")
    public Response failure(@PathParam("id") long id, @Valid @NotNull SummaryWriterFailureRequest request) {
        service.recordFailure(id, request.reason());
        return Response.noContent().build();
    }

    private static long parse(String name, String value, long fallback) {
        if (value == null || value.isBlank()) {
            return fallback;
        }
        try {
            return Long.parseLong(value.strip());
        } catch (NumberFormatException _) {
            throw new BadRequestException(name + " must be an integer");
        }
    }
}
