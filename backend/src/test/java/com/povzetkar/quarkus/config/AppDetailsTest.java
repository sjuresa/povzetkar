package com.povzetkar.quarkus.config;

import com.povzetkar.quarkus.test.util.LogCapture;
import io.smallrye.config.EnvConfigSource;
import io.smallrye.config.SmallRyeConfig;
import io.smallrye.config.SmallRyeConfigBuilder;
import org.junit.jupiter.api.Test;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.util.Map;
import java.util.logging.Level;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

import static com.povzetkar.quarkus.test.util.RepositoryFiles.findInRepository;
import static org.assertj.core.api.Assertions.assertThat;

/**
 * The startup line names the build, so a past log says which build wrote it (POV-232). The image sets the commit from
 * the {@code GIT_COMMIT} build arg; a build without the arg, dev mode and tests say {@code local}.
 */
class AppDetailsTest {

    private static final String SHA = "0123456789abcdef0123456789abcdef01234567";
    private static final Pattern COMMIT_ENV = Pattern.compile("(?m)^ENV\\s+(\\w+)=\\$\\{GIT_COMMIT}\\s*$");

    @Test
    void startupLogsVersionAndCommit() {
        try (LogCapture log = LogCapture.of(AppDetails.class)) {
            new AppDetails("0.21.0-SNAPSHOT", SHA).logBuild(null);

            assertThat(log.at(Level.INFO)).extracting(LogCapture.Entry::message)
                    .containsExactly("Build: version 0.21.0-SNAPSHOT, commit " + SHA);
        }
    }

    @Test
    void buildWithoutCommitLogsLocal() {
        try (LogCapture log = LogCapture.of(AppDetails.class)) {
            new AppDetails("0.21.0-SNAPSHOT", "local").logBuild(null);

            assertThat(log.at(Level.INFO)).extracting(LogCapture.Entry::message)
                    .containsExactly("Build: version 0.21.0-SNAPSHOT, commit local");
        }
    }

    @Test
    void dockerfileCommitVariableMapsToTheConfigKey() throws IOException {
        String dockerfile = Files.readString(findInRepository("Dockerfile"), StandardCharsets.UTF_8);
        Matcher env = COMMIT_ENV.matcher(dockerfile);
        assertThat(env.find()).as("Dockerfile sets an ENV from ${GIT_COMMIT}").isTrue();

        SmallRyeConfig config = new SmallRyeConfigBuilder()
                .withSources(new EnvConfigSource(Map.of(env.group(1), "abc"), EnvConfigSource.ORDINAL))
                .build();

        assertThat(config.getOptionalValue(AppDetails.COMMIT_KEY, String.class))
                .as("ENV %s resolves to %s", env.group(1), AppDetails.COMMIT_KEY)
                .contains("abc");
    }
}
