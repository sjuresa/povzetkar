package com.povzetkar.quarkus.security;

import com.povzetkar.quarkus.model.AccountStatus;
import com.povzetkar.quarkus.model.User;
import io.quarkus.security.AuthenticationFailedException;
import io.quarkus.security.identity.AuthenticationRequestContext;
import io.quarkus.security.identity.IdentityProvider;
import io.quarkus.security.identity.SecurityIdentity;
import io.quarkus.security.runtime.QuarkusPrincipal;
import io.quarkus.security.runtime.QuarkusSecurityIdentity;
import io.smallrye.mutiny.Uni;
import jakarta.enterprise.context.ApplicationScoped;

/**
 * Validates a presented API key against the configured secret and, on success,
 * establishes a read-only identity for the configured user (POV-205).
 *
 * The identity carries the synthetic {@link Permission#ROLE_API_READONLY} role and its
 * VIEW permissions only; ApiKeyReadOnlyPolicy additionally rejects all non-GET requests,
 * except POST and DELETE on the MCP endpoint (McpPathPolicy).
 */
@ApplicationScoped
public class ApiKeyIdentityProvider implements IdentityProvider<ApiKeyAuthenticationRequest> {

    /** The mapped user's email; meaningful only while {@link #expectedKeyHash} is non-null. */
    private final String configuredUserEmail;
    /**
     * SHA-256 of the configured key, precomputed once; null unless {@link ApiKeyConfig#enabled()}
     * — the single rule for "configured".
     */
    private final byte[] expectedKeyHash;

    public ApiKeyIdentityProvider(ApiKeyConfig config) {
        boolean enabled = config.enabled();
        this.configuredUserEmail = enabled ? config.configuredUserEmail().orElseThrow() : null;
        this.expectedKeyHash = enabled ? KeyHash.sha256(config.configuredKey().orElseThrow()) : null;
    }

    @Override
    public Class<ApiKeyAuthenticationRequest> getRequestType() {
        return ApiKeyAuthenticationRequest.class;
    }

    @Override
    public Uni<SecurityIdentity> authenticate(ApiKeyAuthenticationRequest request, AuthenticationRequestContext context) {
        // Guards against the provider being reached while unconfigured; the mechanism's
        // enabled gate normally prevents this, but the provider must fail closed regardless.
        if (expectedKeyHash == null || !KeyHash.matches(expectedKeyHash, request.getPresentedKey())) {
            // Never include the presented key in the exception message or any log output.
            return Uni.createFrom().failure(new AuthenticationFailedException("Invalid API key"));
        }

        // The key is valid, but access is only granted while the mapped user still exists
        // and is ENABLED — for OIDC users this is enforced via role assignment
        // (disable()/reject() strip roles), which the API-key path would otherwise bypass.
        return context.runBlocking(() -> {
            boolean active = io.quarkus.narayana.jta.QuarkusTransaction.requiringNew().call(() ->
                    User.find("email", configuredUserEmail).<User>firstResultOptional()
                            .map(user -> user.accountStatus == AccountStatus.ENABLED)
                            .orElse(false));
            if (!active) {
                throw new AuthenticationFailedException("API key user is missing or not enabled");
            }

            QuarkusSecurityIdentity.Builder builder = QuarkusSecurityIdentity.builder()
                    .setPrincipal(new QuarkusPrincipal(configuredUserEmail))
                    .setAnonymous(false)
                    .addAttribute(ApiKeyAuthenticationMechanism.AUTH_METHOD_ATTRIBUTE,
                            ApiKeyAuthenticationMechanism.AUTH_METHOD_API_KEY);
            RolePermissionsMap.grantRole(Permission.ROLE_API_READONLY, builder::addRole);

            return builder.build();
        });
    }
}
