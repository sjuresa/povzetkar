package com.povzetkar.quarkus.security;

import io.quarkus.security.identity.SecurityIdentity;
import io.quarkus.vertx.http.runtime.security.HttpSecurityPolicy;
import io.smallrye.mutiny.Uni;
import io.vertx.ext.web.RoutingContext;
import jakarta.enterprise.context.ApplicationScoped;

/**
 * Global policy for the MCP server (POV-252): only the read-only API key reaches {@code /api/v1/mcp}; every other
 * signed-in identity (browser session, admin, summary writer) gets 403. Everything below that path is refused to every
 * identity, because the extension always registers its legacy HTTP/SSE endpoints there ({@code /sse},
 * {@code /messages/:id}) and has no setting that removes only those.
 *
 * <p>This class owns the path and both comparisons; other classes call these, always with the normalised path, so
 * that the exception in {@link ApiKeyReadOnlyPolicy} cannot differ from what routing sees.
 */
@ApplicationScoped
public class McpPathPolicy implements HttpSecurityPolicy {

    /** Must match {@code quarkus.mcp.server.http.root-path}. */
    public static final String PATH = "/api/v1/mcp";

    @Override
    public Uni<CheckResult> checkPermission(RoutingContext request, Uni<SecurityIdentity> identity,
            AuthorizationRequestContext requestContext) {
        String path = request.normalizedPath();
        boolean exact = isMcpPath(path);
        if (!exact && !isBelowMcpPath(path)) {
            return Uni.createFrom().item(CheckResult.PERMIT);
        }
        return identity.map(id -> {
            if (id == null || id.isAnonymous()) {
                return CheckResult.PERMIT; // the "protected" permission answers 401 through the challenge
            }
            return exact && ApiKeyReadOnlyPolicy.isApiKeyIdentity(id) ? CheckResult.PERMIT : CheckResult.DENY;
        });
    }

    /** Exactly the MCP endpoint, on the normalised path. */
    static boolean isMcpPath(String normalizedPath) {
        return PATH.equals(normalizedPath);
    }

    /** Anything below the MCP endpoint, a trailing slash included, on the normalised path. */
    static boolean isBelowMcpPath(String normalizedPath) {
        return normalizedPath != null && normalizedPath.startsWith(PATH + "/");
    }
}
