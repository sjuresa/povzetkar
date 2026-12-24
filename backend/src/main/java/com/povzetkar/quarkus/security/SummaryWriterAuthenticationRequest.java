package com.povzetkar.quarkus.security;

import io.quarkus.security.identity.request.BaseAuthenticationRequest;

/** Authentication request carrying the key presented in the X-Summary-Writer-Key header (POV-255). */
public class SummaryWriterAuthenticationRequest extends BaseAuthenticationRequest {

    private final String presentedKey;
    private final boolean ambiguous;

    public SummaryWriterAuthenticationRequest(String presentedKey, boolean ambiguous) {
        this.presentedKey = presentedKey;
        this.ambiguous = ambiguous;
    }

    public String getPresentedKey() {
        return presentedKey;
    }

    /** The request also carried an X-API-Key header: refused, one request acts with one credential. */
    public boolean isAmbiguous() {
        return ambiguous;
    }
}
