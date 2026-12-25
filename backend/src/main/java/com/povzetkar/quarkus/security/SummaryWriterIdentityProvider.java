package com.povzetkar.quarkus.security;

import com.povzetkar.quarkus.model.AccountStatus;
import com.povzetkar.quarkus.model.User;
import io.quarkus.narayana.jta.QuarkusTransaction;
import io.quarkus.security.AuthenticationFailedException;
import io.quarkus.security.identity.AuthenticationRequestContext;
import io.quarkus.security.identity.IdentityProvider;
import io.quarkus.security.identity.SecurityIdentity;
import io.quarkus.security.runtime.QuarkusPrincipal;
import io.quarkus.security.runtime.QuarkusSecurityIdentity;
import io.smallrye.mutiny.Uni;
import jakarta.enterprise.context.ApplicationScoped;

/**
 * Validates the summary writer key and establishes the writer identity (POV-255): role
 * {@link Permission#ROLE_SUMMARY_WRITER} with the single permission {@link Permission#SUMMARY_WRITE}. Access is granted
 * only while the configured user exists and is ENABLED. The key never appears in a message or a log line.
 */
@ApplicationScoped
public class SummaryWriterIdentityProvider implements IdentityProvider<SummaryWriterAuthenticationRequest> {

    private final String configuredUserEmail;
    /** SHA-256 of the configured key; null unless {@link SummaryWriterConfig#enabled()} (fail closed). */
    private final byte[] expectedKeyHash;

    public SummaryWriterIdentityProvider(SummaryWriterConfig config) {
        boolean enabled = config.enabled();
        this.configuredUserEmail = enabled ? config.configuredUserEmail().orElseThrow() : null;
        this.expectedKeyHash = enabled ? KeyHash.sha256(config.configuredKey().orElseThrow()) : null;
    }

    @Override
    public Class<SummaryWriterAuthenticationRequest> getRequestType() {
        return SummaryWriterAuthenticationRequest.class;
    }

    @Override
    public Uni<SecurityIdentity> authenticate(SummaryWriterAuthenticationRequest request,
                                              AuthenticationRequestContext context) {
        if (request.isAmbiguous()) {
            return Uni.createFrom().failure(new AuthenticationFailedException("Ambiguous credentials"));
        }
        if (!KeyHash.matches(expectedKeyHash, request.getPresentedKey())) {
            return Uni.createFrom().failure(new AuthenticationFailedException("Invalid summary writer key"));
        }
        return context.runBlocking(() -> {
            boolean active = QuarkusTransaction.requiringNew().call(() ->
                    User.find("email", configuredUserEmail).<User>firstResultOptional()
                            .map(user -> user.accountStatus == AccountStatus.ENABLED)
                            .orElse(false));
            if (!active) {
                throw new AuthenticationFailedException("Summary writer user is missing or not enabled");
            }
            QuarkusSecurityIdentity.Builder builder = QuarkusSecurityIdentity.builder()
                    .setPrincipal(new QuarkusPrincipal(configuredUserEmail))
                    .setAnonymous(false)
                    .addAttribute(ApiKeyAuthenticationMechanism.AUTH_METHOD_ATTRIBUTE,
                            SummaryWriterAuthenticationMechanism.AUTH_METHOD_SUMMARY_WRITER);
            RolePermissionsMap.grantRole(Permission.ROLE_SUMMARY_WRITER, builder::addRole);
            return builder.build();
        });
    }
}
