package com.povzetkar.quarkus.config;

import io.quarkus.runtime.StartupEvent;
import io.quarkus.test.junit.QuarkusTest;
import jakarta.enterprise.event.Observes;
import jakarta.inject.Inject;
import org.junit.jupiter.api.Test;

import java.lang.reflect.Method;
import java.lang.reflect.Parameter;

import static org.assertj.core.api.Assertions.assertThat;

/**
 * The startup line as the running application produces it (POV-232, PR review): the commit resolved through the real
 * configuration — without the image's variable it falls back to {@code local} — and {@code logBuild} wired as a
 * {@code StartupEvent} observer. The event is not fired here: it would also run the other startup observers
 * ({@code SecretConfigValidator}).
 */
@QuarkusTest
class AppDetailsStartupTest {

    @Inject
    AppDetails appDetails;

    @Test
    void commitFallsBackToLocalWithoutTheImageVariable() {
        assertThat(appDetails.getCommit()).isEqualTo("local");
    }

    @Test
    void logBuildObservesStartup() throws NoSuchMethodException {
        Method logBuild = AppDetails.class.getDeclaredMethod("logBuild", StartupEvent.class);
        Parameter event = logBuild.getParameters()[0];

        assertThat(event.isAnnotationPresent(Observes.class)).as("logBuild(@Observes StartupEvent)").isTrue();
    }
}
