package com.povzetkar.quarkus.api;

import jakarta.ws.rs.core.Application;
import org.eclipse.microprofile.openapi.annotations.enums.SecuritySchemeIn;
import org.eclipse.microprofile.openapi.annotations.enums.SecuritySchemeType;
import org.eclipse.microprofile.openapi.annotations.security.SecurityScheme;
import org.eclipse.microprofile.openapi.annotations.security.SecuritySchemes;

/**
 * JAX-RS application descriptor carrying API-wide OpenAPI metadata.
 */
@SecuritySchemes({
        @SecurityScheme(
                securitySchemeName = "apiKey",
                type = SecuritySchemeType.APIKEY,
                apiKeyName = ApiApplication.API_KEY_HEADER,
                in = SecuritySchemeIn.HEADER,
                description = "Read-only API key for automation agents (POV-205). Grants the four VIEW permissions of the mapped user; non-GET requests are rejected."),
        @SecurityScheme(
                securitySchemeName = "summaryWriterKey",
                type = SecuritySchemeType.APIKEY,
                apiKeyName = "X-Summary-Writer-Key",
                in = SecuritySchemeIn.HEADER,
                description = "Key of the local summary writer (POV-255). Valid only on /api/v1/summary-writer; acts as the configured user.")
})
public class ApiApplication extends Application {

    static final String API_KEY_HEADER = "X-API-Key";
}
