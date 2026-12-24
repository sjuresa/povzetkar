package com.povzetkar.quarkus.security;

import io.quarkus.security.identity.SecurityIdentity;
import io.quarkus.vertx.http.runtime.security.HttpSecurityPolicy;
import io.smallrye.mutiny.Uni;
import io.vertx.ext.web.RoutingContext;
import jakarta.enterprise.context.ApplicationScoped;

/**
 * Global policy keeping the summary writer and the rest of the API apart (POV-255), in both directions and
 * independent of roles: a summary-writer identity is refused (403) everywhere outside {@code /api/v1/summary-writer},
 * and any other authenticated identity (session, read-only API key, admin) is refused on it. The path is the
 * normalised one, as routing sees it.
 */
@ApplicationScoped
public class SummaryWriterPathPolicy implements HttpSecurityPolicy {

    @Override
    public Uni<CheckResult> checkPermission(RoutingContext request, Uni<SecurityIdentity> identity,
            AuthorizationRequestContext requestContext) {
        boolean writerPath = SummaryWriterAuthenticationMechanism.isWriterPath(request.normalizedPath());
        return identity.map(id -> {
            if (id == null || id.isAnonymous()) {
                return CheckResult.PERMIT; // endpoint security answers 401 through the challenge
            }
            boolean writer = SummaryWriterAuthenticationMechanism.AUTH_METHOD_SUMMARY_WRITER
                    .equals(id.getAttribute(ApiKeyAuthenticationMechanism.AUTH_METHOD_ATTRIBUTE));
            return writer == writerPath ? CheckResult.PERMIT : CheckResult.DENY;
        });
    }
}
