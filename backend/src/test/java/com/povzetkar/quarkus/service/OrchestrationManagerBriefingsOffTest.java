package com.povzetkar.quarkus.service;

import io.micrometer.core.instrument.simple.SimpleMeterRegistry;
import org.junit.jupiter.api.Test;

import java.time.Clock;
import java.time.Duration;
import java.time.LocalDate;

import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.verifyNoInteractions;

/**
 * POV-255: with briefings off both briefing paths of the orchestration return at once — no topic query, no task, no
 * Gemini call. Plain unit test: a database or executor access would fail here (both are absent).
 */
class OrchestrationManagerBriefingsOffTest {

    private final BriefingService briefingService = mock(BriefingService.class);
    private final OrchestrationManager manager = new OrchestrationManager(null, null, briefingService, null, null, null,
            new SimpleMeterRegistry(), Clock.systemUTC(), Duration.ofMinutes(15), new BriefingSwitch(false));

    @Test
    void briefingsForADateAreSkipped() {
        manager.generateBriefingsForDate(LocalDate.of(2026, 12, 23), null).await().atMost(Duration.ofSeconds(1));

        verifyNoInteractions(briefingService);
    }

    @Test
    void briefingForATopicIsSkipped() {
        manager.generateBriefingForTopicUni(1L, LocalDate.of(2026, 12, 23)).await().atMost(Duration.ofSeconds(1));

        verifyNoInteractions(briefingService);
    }
}
