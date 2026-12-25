package com.povzetkar.quarkus.api;

import com.povzetkar.quarkus.builder.TopicBuilder;
import com.povzetkar.quarkus.builder.UserBuilder;
import com.povzetkar.quarkus.model.BackgroundJob;
import com.povzetkar.quarkus.model.JobStatus;
import com.povzetkar.quarkus.model.JobType;
import com.povzetkar.quarkus.model.Topic;
import com.povzetkar.quarkus.model.User;
import com.povzetkar.quarkus.service.BriefingSwitch;
import com.povzetkar.quarkus.service.OrchestrationManager;
import io.quarkus.narayana.jta.QuarkusTransaction;
import io.quarkus.test.InjectMock;
import io.quarkus.test.junit.QuarkusTest;
import io.quarkus.test.junit.QuarkusTestProfile;
import io.quarkus.test.junit.TestProfile;
import io.quarkus.test.security.TestSecurity;
import io.restassured.http.ContentType;
import io.smallrye.mutiny.Uni;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.mockito.Mockito;

import java.util.Map;
import java.util.UUID;

import static io.restassured.RestAssured.given;
import static org.assertj.core.api.Assertions.assertThat;
import static org.hamcrest.Matchers.equalTo;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

/** POV-255: with briefings off every briefing-only trigger answers 409 BRIEFINGS_DISABLED and creates no job. */
@QuarkusTest
@TestProfile(BriefingsDisabledTest.BriefingsOff.class)
class BriefingsDisabledTest {

    public static class BriefingsOff implements QuarkusTestProfile {
        @Override
        public Map<String, String> getConfigOverrides() {
            return Map.of("povzetkar.briefings.enabled", "false");
        }
    }

    @InjectMock
    OrchestrationManager orchestrationManager;

    private Long topicId;

    @BeforeEach
    void setUp() {
        Mockito.reset(orchestrationManager);
        when(orchestrationManager.runOrchestrationManually(any())).thenReturn(Uni.createFrom().voidItem());
        topicId = QuarkusTransaction.requiringNew().call(() -> {
            User user = UserBuilder.aUser().withUsername("briefing-owner").withEmail("briefing-owner@test.local").build();
            user.persist();
            UserBuilder.aUser().withUsername("admin").withEmail("admin@test.local").build().persist();
            Topic topic = TopicBuilder.aTopic().withName("Briefing topic").withUser(user).build();
            topic.persist();
            return topic.id;
        });
    }

    @AfterEach
    void tearDown() {
        QuarkusTransaction.requiringNew().run(() -> {
            BackgroundJob.deleteAll();
            Topic.deleteAll();
            User.deleteAll();
        });
    }

    private static long jobs() {
        return QuarkusTransaction.requiringNew().call(() -> BackgroundJob.count());
    }

    private static Map<String, Object> run(boolean processPending, boolean summarize, boolean createBriefing,
                                           boolean previewOnly) {
        return Map.of("processPending", processPending, "summarize", summarize, "createBriefing", createBriefing,
                "previewOnly", previewOnly);
    }

    @Test
    @TestSecurity(user = "briefing-owner", roles = {"user", "TOPIC_TRIGGER_RUN", "TOPIC_VIEW"})
    void topicBriefingTriggerIsRefused() {
        given().contentType(ContentType.JSON).header("Idempotency-Key", UUID.randomUUID().toString())
                .when().post("/api/v1/topics/" + topicId + "/commands/generate-briefing")
                .then().statusCode(409).body("error.errorCode", equalTo(BriefingSwitch.CODE_DISABLED));

        assertThat(jobs()).isZero();
    }

    @Test
    @TestSecurity(user = "admin", roles = {"admin", "ADMIN_SYSTEM_TRIGGER"})
    void adminBriefingJobIsRefused() {
        for (String type : new String[] {"GENERATE_BRIEFINGS", "GENERATE_TOPIC_BRIEFING"}) {
            given().contentType(ContentType.JSON).body("{\"jobType\": \"" + type + "\"}")
                    .when().post("/api/v1/admin/jobs/trigger")
                    .then().statusCode(409).body("error.errorCode", equalTo(BriefingSwitch.CODE_DISABLED));
        }
        assertThat(jobs()).isZero();
    }

    @Test
    @TestSecurity(user = "admin", roles = {"admin", "ADMIN_JOB_UPDATE"})
    void restartOfFailedBriefingJobsIsRefused() {
        UUID all = failedJob(JobType.GENERATE_BRIEFINGS, null);
        UUID topic = failedJob(JobType.GENERATE_TOPIC_BRIEFING, topicId);

        for (UUID id : new UUID[]{all, topic}) {
            given().contentType(ContentType.JSON)
                    .when().post("/api/v1/admin/jobs/" + id + "/restart")
                    .then().statusCode(409).body("error.errorCode", equalTo(BriefingSwitch.CODE_DISABLED));
        }
        assertThat(jobs()).isEqualTo(2);
    }

    private static UUID failedJob(JobType type, Long topicId) {
        return QuarkusTransaction.requiringNew().call(() -> {
            BackgroundJob job = new BackgroundJob(type);
            job.status = JobStatus.FAILED;
            job.topicId = topicId;
            job.persist();
            return job.id;
        });
    }

    @Test
    @TestSecurity(user = "admin", roles = {"admin", "ADMIN_SYSTEM_TRIGGER"})
    void orchestratorRunWithOnlyABriefingIsRefused() {
        given().contentType(ContentType.JSON).body(run(false, false, true, false))
                .when().post("/api/v1/orchestrator/run")
                .then().statusCode(409).body("error.errorCode", equalTo(BriefingSwitch.CODE_DISABLED));

        verify(orchestrationManager, never()).runOrchestrationManually(any());
    }

    @Test
    @TestSecurity(user = "admin", roles = {"admin", "ADMIN_SYSTEM_TRIGGER"})
    void orchestratorPreviewWithABriefingRunsAsBefore() {
        given().contentType(ContentType.JSON).body(run(false, false, true, true))
                .when().post("/api/v1/orchestrator/run")
                .then().statusCode(202).body("data.message", equalTo("Orchestration process started."));
    }

    @Test
    @TestSecurity(user = "admin", roles = {"admin", "ADMIN_SYSTEM_TRIGGER"})
    void orchestratorRunWithSummariesAndABriefingStartsAndSaysTheBriefingIsSkipped() {
        given().contentType(ContentType.JSON).body(run(false, true, true, false))
                .when().post("/api/v1/orchestrator/run")
                .then().statusCode(202).body("data.message",
                        equalTo("Orchestration process started; briefing step skipped: briefings are switched off."));

        verify(orchestrationManager).runOrchestrationManually(any());
    }
}
