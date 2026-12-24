package com.povzetkar.quarkus.service;

import com.povzetkar.quarkus.security.SummaryWriterConfig;
import com.povzetkar.quarkus.util.StructuredLogger;
import io.micrometer.core.instrument.MeterRegistry;
import io.quarkus.runtime.StartupEvent;
import io.quarkus.scheduler.Scheduled;
import io.smallrye.common.annotation.Blocking;
import jakarta.enterprise.context.ApplicationScoped;
import jakarta.enterprise.event.Observes;

import java.time.Clock;
import java.time.Duration;
import java.util.concurrent.atomic.AtomicBoolean;
import java.util.concurrent.atomic.AtomicLong;

import static com.povzetkar.quarkus.util.LogKeys.ACTION;
import static com.povzetkar.quarkus.util.LogKeys.MESSAGE;

/**
 * POV-255: how many videos wait for the local summary writer and how long the oldest has waited (from the time it
 * entered the app), so a stalled script is visible. Registered only while the writer is configured.
 */
@ApplicationScoped
public class SummaryWriterMetrics {

    static final String AWAITING_METRIC = "povzetkar_summaries_awaiting";
    static final String OLDEST_AGE_METRIC = "povzetkar_summaries_awaiting_oldest_age_seconds";

    private static final StructuredLogger logger = StructuredLogger.getLogger(SummaryWriterMetrics.class);

    private final SummaryWriterService service;
    private final Clock clock;
    private final boolean enabled;
    private final AtomicLong awaiting = new AtomicLong(0);
    private final AtomicLong oldestAgeSeconds = new AtomicLong(0);
    private final AtomicBoolean keyUserWarned = new AtomicBoolean(false);

    public SummaryWriterMetrics(SummaryWriterService service, SummaryWriterConfig config, MeterRegistry meterRegistry,
                                Clock clock) {
        this.service = service;
        this.clock = clock;
        this.enabled = config.enabled();
        if (enabled) {
            meterRegistry.gauge(AWAITING_METRIC, awaiting);
            meterRegistry.gauge(OLDEST_AGE_METRIC, oldestAgeSeconds);
        }
    }

    void onStart(@Observes StartupEvent event) {
        refresh();
    }

    @Scheduled(every = "5m", concurrentExecution = Scheduled.ConcurrentExecution.SKIP)
    @Blocking
    void refresh() {
        if (!enabled) {
            return;
        }
        try {
            SummaryWriterService.WaitingStats stats = service.waitingStats();
            if (!stats.keyUserFound() && keyUserWarned.compareAndSet(false, true)) {
                logger.warn(ACTION, "summary_writer_metrics",
                        MESSAGE, "Summary writer user is missing or not enabled; reporting 0 waiting videos");
            }
            awaiting.set(stats.count());
            oldestAgeSeconds.set(stats.oldestCreatedAt() == null ? 0
                    : Math.max(0, Duration.between(stats.oldestCreatedAt(), clock.instant()).toSeconds()));
        } catch (RuntimeException e) {
            logger.warn(e, ACTION, "summary_writer_metrics", MESSAGE, "Failed to count videos waiting for a summary");
        }
    }

    long awaiting() {
        return awaiting.get();
    }

    long oldestAgeSeconds() {
        return oldestAgeSeconds.get();
    }
}
