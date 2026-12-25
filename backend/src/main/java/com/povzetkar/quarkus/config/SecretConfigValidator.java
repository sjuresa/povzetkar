package com.povzetkar.quarkus.config;

import com.povzetkar.quarkus.security.ApiKeyConfig;
import com.povzetkar.quarkus.security.SummaryWriterConfig;
import io.quarkus.runtime.Quarkus;
import io.quarkus.runtime.StartupEvent;
import jakarta.enterprise.context.ApplicationScoped;
import jakarta.enterprise.event.Observes;
import org.eclipse.microprofile.config.Config;
import org.eclipse.microprofile.config.ConfigProvider;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

import java.util.List;

/**
 * Validates that all required secret configuration properties are present at startup.
 * Fails fast with a clear error message if any are missing, preventing partial system failures
 * at runtime when a service first attempts to use an unconfigured secret.
 * <p>
 * Also the startup check for the optional API-key secret: a half-configured key does not fail
 * startup (the feature is optional) but is logged as a warning (POV-208, rule in {@link ApiKeyConfig}); the same for
 * the summary writer key (POV-255, {@link SummaryWriterConfig}).
 */
@ApplicationScoped
public class SecretConfigValidator {

    private static final Logger logger = LoggerFactory.getLogger(SecretConfigValidator.class);

    /**
     * List of config keys that MUST be set to a non-blank value for the application to function.
     * Each entry is a property name as defined in application.properties.
     */
    static final List<String> REQUIRED_SECRETS = List.of(
            "youtube.api.key",
            "google.api.keys",
            "quarkus.datasource.password",
            "quarkus.oidc.client-id",
            "quarkus.oidc.credentials.secret"
    );

    private final ApiKeyConfig apiKeyConfig;
    private final SummaryWriterConfig summaryWriterConfig;

    public SecretConfigValidator(ApiKeyConfig apiKeyConfig, SummaryWriterConfig summaryWriterConfig) {
        this.apiKeyConfig = apiKeyConfig;
        this.summaryWriterConfig = summaryWriterConfig;
    }

    void onStart(@Observes StartupEvent ev) {
        validate(ConfigProvider.getConfig());
        // Optional feature: a half-configured API key must not fail startup, but it must be visible.
        apiKeyConfig.halfConfigurationWarning().ifPresent(logger::warn);
        summaryWriterConfig.halfConfigurationWarning().ifPresent(logger::warn);
    }

    void validate(Config config) {
        List<String> missing = REQUIRED_SECRETS.stream()
                .filter(key -> config.getOptionalValue(key, String.class).map(String::isBlank).orElse(true))
                .toList();

        if (!missing.isEmpty()) {
            logger.error("FATAL: Required secret configuration is missing or blank. "
                    + "The application cannot start without these values. "
                    + "Missing keys: {}", missing);
            Quarkus.asyncExit(1);
        } else {
            logger.info("All required secret configuration keys are present.");
        }
    }
}
