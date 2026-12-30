package com.povzetkar.quarkus.api;

import com.povzetkar.quarkus.config.ReleaseDates;
import org.junit.jupiter.api.Test;

import static org.assertj.core.api.Assertions.assertThat;

/** Both cases with a fixed version, because the version of the build loses its -SNAPSHOT at a release (POV-264). */
class SystemApiResourceReleaseDateTest {

    @Test
    void releasedVersionHasItsReleaseDate() {
        assertThat(releaseDateOf("0.22.0")).isEqualTo("2026-12-25");
    }

    @Test
    void versionNotReleasedYetHasNone() {
        assertThat(releaseDateOf("0.23.0-SNAPSHOT")).isNull();
    }

    private static String releaseDateOf(String version) {
        return new SystemApiResource(null, version, "test", new ReleaseDates()).getMetadata().releaseDate();
    }
}
