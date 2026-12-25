package com.povzetkar.quarkus.util;

import org.hibernate.exception.ConstraintViolationException;

import java.util.Collections;
import java.util.IdentityHashMap;
import java.util.Set;

/** Recognises persistence failures independent of how deeply the provider wrapped them (POV-255). */
public final class PersistenceExceptions {

    private PersistenceExceptions() {
    }

    /**
     * Whether {@code failure} or any of its causes is a Hibernate constraint violation. A violation found at commit time
     * arrives wrapped more than once, so checking only the direct cause misses it.
     */
    public static boolean isConstraintViolation(Throwable failure) {
        Set<Throwable> seen = Collections.newSetFromMap(new IdentityHashMap<>());
        for (Throwable current = failure; current != null && seen.add(current); current = current.getCause()) {
            if (current instanceof ConstraintViolationException) {
                return true;
            }
        }
        return false;
    }
}
