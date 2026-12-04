package com.povzetkar.quarkus.config;

import io.quarkus.runtime.StartupEvent;
import jakarta.enterprise.context.ApplicationScoped;
import jakarta.enterprise.event.Observes;
import org.eclipse.microprofile.config.inject.ConfigProperty;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

/**
 * The build identity of the running application: its version and the commit it was built from. The commit comes from
 * the image ({@code POVZETKAR_BUILD_COMMIT}, set from the {@code GIT_COMMIT} build arg); outside an image, and in a build
 * without the arg, it is {@code local}. Logged once at startup, so a past log names the build that wrote it (POV-232).
 */
@ApplicationScoped
public class AppDetails {

    static final String COMMIT_KEY = "povzetkar.build.commit";

    private static final Logger logger = LoggerFactory.getLogger(AppDetails.class);

    private final String version;
    private final String commit;

    public AppDetails(@ConfigProperty(name = "quarkus.application.version") String version,
                      @ConfigProperty(name = COMMIT_KEY, defaultValue = "local") String commit) {
        this.version = version;
        this.commit = commit;
    }

    void logBuild(@Observes StartupEvent ev) {
        logger.info("Build: version {}, commit {}", version, commit);
    }

    public String getVersion() {
        return version;
    }

    public String getCommit() {
        return commit;
    }
}
