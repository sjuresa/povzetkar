package com.povzetkar.quarkus.service;

import com.povzetkar.quarkus.api.exception.BusinessRuleException;
import jakarta.enterprise.context.ApplicationScoped;
import jakarta.ws.rs.core.Response;
import org.eclipse.microprofile.config.inject.ConfigProperty;

/**
 * POV-255: briefings on or off ({@code povzetkar.briefings.enabled}). While off no briefing is generated, and every
 * trigger that would only create one is refused with 409 BRIEFINGS_DISABLED before a job is created.
 */
@ApplicationScoped
public class BriefingSwitch {

    public static final String CODE_DISABLED = "BRIEFINGS_DISABLED";

    private final boolean enabled;

    public BriefingSwitch(@ConfigProperty(name = "povzetkar.briefings.enabled") boolean enabled) {
        this.enabled = enabled;
    }

    public boolean enabled() {
        return enabled;
    }

    /** Refuses the call with 409 BRIEFINGS_DISABLED while briefings are off. */
    public void requireEnabled() {
        if (!enabled()) {
            throw new BusinessRuleException(Response.Status.CONFLICT, CODE_DISABLED, "Briefings are switched off.");
        }
    }
}
