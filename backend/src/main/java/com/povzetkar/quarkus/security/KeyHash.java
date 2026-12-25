package com.povzetkar.quarkus.security;

import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;

/**
 * SHA-256 hashing and constant-time comparison of configured secrets, shared by the read-only API key (POV-205) and
 * the summary writer key (POV-255). Both sides are hashed so the compared arrays are always 32 bytes —
 * {@link MessageDigest#isEqual} returns early on a length mismatch, which would otherwise leak the configured key's
 * length via timing.
 */
final class KeyHash {

    private KeyHash() {
    }

    static byte[] sha256(String value) {
        try {
            return MessageDigest.getInstance("SHA-256").digest(value.getBytes(StandardCharsets.UTF_8));
        } catch (NoSuchAlgorithmException e) {
            throw new IllegalStateException("SHA-256 not available", e);
        }
    }

    /** Whether {@code presented} hashes to {@code expectedHash}; {@code false} for a missing key or hash. */
    static boolean matches(byte[] expectedHash, String presented) {
        if (expectedHash == null || presented == null) {
            return false;
        }
        return MessageDigest.isEqual(expectedHash, sha256(presented));
    }
}
