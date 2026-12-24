package com.povzetkar.quarkus.security;

import io.quarkus.security.identity.IdentityProviderManager;
import io.quarkus.security.identity.SecurityIdentity;
import io.quarkus.security.identity.request.AuthenticationRequest;
import io.quarkus.vertx.http.runtime.security.ChallengeData;
import io.quarkus.vertx.http.runtime.security.HttpAuthenticationMechanism;
import io.quarkus.vertx.http.runtime.security.HttpCredentialTransport;
import io.smallrye.mutiny.Uni;
import io.vertx.ext.web.RoutingContext;
import jakarta.enterprise.context.ApplicationScoped;

import java.util.Set;

/**
 * Authenticates requests carrying an X-Summary-Writer-Key header as the summary writer (POV-255). Requests without the
 * header are left to the other mechanisms (an X-API-Key or a browser session on a writer path then authenticates and
 * is refused by {@link SummaryWriterPathPolicy}). Writer paths are always challenged with a plain 401, never with the
 * OIDC login redirect — also while the writer is off — because the only client is a script.
 */
@ApplicationScoped
public class SummaryWriterAuthenticationMechanism implements HttpAuthenticationMechanism {

    public static final String HEADER = "X-Summary-Writer-Key";
    public static final String AUTH_METHOD_SUMMARY_WRITER = "summary-writer";
    public static final String PATH_PREFIX = "/api/v1/summary-writer";

    private final boolean enabled;

    public SummaryWriterAuthenticationMechanism(SummaryWriterConfig config) {
        this.enabled = config.enabled();
    }

    @Override
    public Uni<SecurityIdentity> authenticate(RoutingContext context, IdentityProviderManager identityProviderManager) {
        if (!handles(context)) {
            return Uni.createFrom().nullItem();
        }
        String apiKey = context.request().getHeader(ApiKeyAuthenticationMechanism.X_API_KEY_HEADER);
        boolean ambiguous = apiKey != null && !apiKey.isBlank();
        return identityProviderManager.authenticate(
                new SummaryWriterAuthenticationRequest(context.request().getHeader(HEADER), ambiguous));
    }

    @Override
    public Uni<ChallengeData> getChallenge(RoutingContext context) {
        if (handles(context) || isWriterPath(context.normalizedPath())) {
            return Uni.createFrom().item(new ChallengeData(401, null, null));
        }
        return Uni.createFrom().nullItem();
    }

    private boolean handles(RoutingContext context) {
        if (!enabled) {
            return false;
        }
        String presentedKey = context.request().getHeader(HEADER);
        return presentedKey != null && !presentedKey.isBlank();
    }

    /** {@code /api/v1/summary-writer} itself or a path below it, on the normalised path (as routing sees it). */
    static boolean isWriterPath(String normalizedPath) {
        return normalizedPath != null
                && (normalizedPath.equals(PATH_PREFIX) || normalizedPath.startsWith(PATH_PREFIX + "/"));
    }

    @Override
    public Set<Class<? extends AuthenticationRequest>> getCredentialTypes() {
        return Set.of(SummaryWriterAuthenticationRequest.class);
    }

    @Override
    public int getPriority() {
        // Above the read-only API-key mechanism (3000) and OIDC (2000): its 401 wins on writer paths.
        return 3100;
    }

    @Override
    public Uni<HttpCredentialTransport> getCredentialTransport(RoutingContext context) {
        return Uni.createFrom().item(new HttpCredentialTransport(HttpCredentialTransport.Type.OTHER_HEADER, HEADER));
    }
}
