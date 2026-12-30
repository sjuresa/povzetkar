package com.povzetkar.quarkus.config;

import jakarta.enterprise.context.ApplicationScoped;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

import java.io.IOException;
import java.io.InputStream;
import java.nio.charset.StandardCharsets;
import java.time.LocalDate;
import java.time.format.DateTimeParseException;
import java.util.HashMap;
import java.util.Map;
import java.util.Optional;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/**
 * Release dates of the versions, read once from the headings of {@code CHANGELOG.md} on the classpath, the only place
 * that holds them. A version without a dated heading is not released and has no date (POV-264).
 */
@ApplicationScoped
public class ReleaseDates {

    private static final Logger logger = LoggerFactory.getLogger(ReleaseDates.class);

    private static final String CHANGELOG = "CHANGELOG.md";

    /** {@code ## [0.22.0] - 2026-12-25}; older headings have a "v" before the number or no hyphen before the date. */
    private static final Pattern HEADING =
            Pattern.compile("^## \\[v?([^\\]]+)]\\s*(?:-\\s*)?(\\d{4}-\\d{2}-\\d{2})\\b", Pattern.MULTILINE);

    private final Map<String, LocalDate> dates;

    public ReleaseDates() {
        this(CHANGELOG);
    }

    ReleaseDates(String resource) {
        this.dates = read(resource);
    }

    public Optional<LocalDate> of(String version) {
        return Optional.ofNullable(dates.get(version));
    }

    private static Map<String, LocalDate> read(String resource) {
        Map<String, LocalDate> dates = new HashMap<>();
        try (InputStream in = ReleaseDates.class.getClassLoader().getResourceAsStream(resource)) {
            if (in == null) {
                logger.warn("{} is not on the classpath: release dates are unknown", resource);
                return dates;
            }
            Matcher heading = HEADING.matcher(new String(in.readAllBytes(), StandardCharsets.UTF_8));
            while (heading.find()) {
                try {
                    dates.put(heading.group(1), LocalDate.parse(heading.group(2)));
                } catch (DateTimeParseException e) {
                    logger.warn("Release date of {} in {} is not a date: {}", heading.group(1), resource, heading.group(2));
                }
            }
        } catch (IOException e) {
            logger.warn("{} cannot be read: release dates are unknown", resource, e);
        }
        return dates;
    }
}
