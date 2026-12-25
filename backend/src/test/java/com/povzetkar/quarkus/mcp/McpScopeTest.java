package com.povzetkar.quarkus.mcp;

import com.povzetkar.quarkus.builder.ContentSourceBuilder;
import com.povzetkar.quarkus.builder.SummaryBuilder;
import com.povzetkar.quarkus.builder.TopicBuilder;
import com.povzetkar.quarkus.builder.UserBuilder;
import com.povzetkar.quarkus.builder.YouTubeVideoBuilder;
import com.povzetkar.quarkus.model.Briefing;
import com.povzetkar.quarkus.model.ContentItem;
import com.povzetkar.quarkus.model.ContentSource;
import com.povzetkar.quarkus.model.Summary;
import com.povzetkar.quarkus.model.Topic;
import com.povzetkar.quarkus.model.TranscriptChunk;
import com.povzetkar.quarkus.model.TranscriptChunkDraft;
import com.povzetkar.quarkus.model.User;
import com.povzetkar.quarkus.model.YouTubeVideo;
import com.povzetkar.quarkus.service.embedding.OllamaEmbeddingClient;
import io.quarkus.narayana.jta.QuarkusTransaction;
import io.quarkus.test.InjectMock;
import io.quarkus.test.junit.QuarkusTest;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;

import java.time.Instant;
import java.util.List;
import java.util.Map;
import java.util.Set;

import static org.assertj.core.api.Assertions.assertThat;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.when;

/** What the API key's user sees through the MCP tools, on the real database (POV-252). */
@QuarkusTest
class McpScopeTest {

    @InjectMock
    OllamaEmbeddingClient embeddingClient;

    private Long older;
    private Long newer;
    private Long otherTopicVideo;
    private Long foreign;

    @BeforeEach
    void setUp() {
        float[] vector = new float[768];
        vector[0] = 1;
        when(embeddingClient.embedQuery(any())).thenReturn(vector);
        QuarkusTransaction.requiringNew().run(() -> {
            User own = UserBuilder.aUser().withEmail(McpClient.API_KEY_EMAIL).withUsername("mcp-scope").build();
            own.persist();
            User other = UserBuilder.aUser().build();
            other.persist();
            Topic shared = topic("Own Topic", own);
            Topic second = topic("Second Topic", own);
            Topic foreignTopic = topic("Foreign Topic", other);
            // in a topic of both users
            ContentSource sharedSource = source("shared", Set.of(shared, foreignTopic));
            ContentSource secondSource = source("second", Set.of(second));
            ContentSource foreignSource = source("foreign", Set.of(foreignTopic));
            older = video("older", sharedSource, "2026-05-01T00:00:00Z", vector);
            newer = video("newer", sharedSource, "2026-05-02T23:59:59Z", vector);
            otherTopicVideo = video("second", secondSource, "2026-05-03T00:00:00Z", vector);
            foreign = video("foreign", foreignSource, "2026-05-02T12:00:00Z", vector);
        });
    }

    @AfterEach
    void tearDown() {
        QuarkusTransaction.requiringNew().run(() -> {
            TranscriptChunk.deleteAll();
            Briefing.deleteAll();
            Summary.deleteAll();
            ContentItem.deleteAll();
            ContentSource.deleteAll();
            Topic.deleteAll();
            User.deleteAll();
        });
    }

    private static Topic topic(String name, User user) {
        Topic topic = TopicBuilder.aTopic().withName(name).withUser(user).build();
        topic.persist();
        return topic;
    }

    private static ContentSource source(String name, Set<Topic> topics) {
        ContentSource source = ContentSourceBuilder.aContentSource().withName(name).build();
        source.persist();
        topics.forEach(t -> t.contentSources.add(source));
        return source;
    }

    private static Long video(String id, ContentSource source, String publishedAt, float[] vector) {
        YouTubeVideo video = YouTubeVideoBuilder.aYouTubeVideo().withVideoId(id).withTitle("Title " + id)
                .withContentSource(source).withPublishedAt(Instant.parse(publishedAt)).build();
        video.transcript = "(00:00) transcript of " + id;
        video.persist();
        Summary summary = SummaryBuilder.aSummary().withContentItem(video).withSummaryText("Summary of " + id).build();
        summary.embedding = vector;
        summary.persist();
        TranscriptChunk.replaceChunks(video.id, List.of(new TranscriptChunkDraft(0, 0, 10, "passage " + id)),
                Instant.now());
        TranscriptChunk.<TranscriptChunk>list("contentItem.id", video.id).forEach(chunk -> chunk.embedding = vector);
        return video.id;
    }

    private static List<Long> ids(String tool, Map<String, Object> arguments) {
        return McpClient.json(tool, arguments).getList("contentItemId", Long.class);
    }

    @Test
    void listIsNewestFirstAndOnlyInScope() {
        assertThat(ids("list_recent_videos", Map.of())).containsExactly(otherTopicVideo, newer, older);
        assertThat(ids("list_recent_videos", Map.of("limit", 1))).containsExactly(otherTopicVideo);
    }

    @Test
    void theDateRangeIsInclusiveInUtcDays() {
        assertThat(ids("list_recent_videos", Map.of("publishedFrom", "2026-05-02", "publishedTo", "2026-05-02")))
                .containsExactly(newer);
        assertThat(ids("list_recent_videos", Map.of("publishedTo", "2026-05-01"))).containsExactly(older);
        assertThat(ids("search_videos", Map.of("query", "a", "publishedFrom", "2026-05-03")))
                .containsExactly(otherTopicVideo);
    }

    @Test
    void theTopicFilterAppliesToTheListAndTheSearch() {
        assertThat(ids("list_recent_videos", Map.of("topic", "own topic"))).containsExactly(newer, older);
        assertThat(ids("search_videos", Map.of("query", "a", "topic", "Own Topic")))
                .containsExactlyInAnyOrder(newer, older);
    }

    @Test
    void searchStaysInScope() {
        assertThat(ids("search_videos", Map.of("query", "a", "limit", 50)))
                .containsExactlyInAnyOrder(older, newer, otherTopicVideo);
    }

    @Test
    void aForeignVideoIsNotFoundLikeAnUnknownOne() {
        for (String tool : List.of("get_video_summary", "get_video_transcript")) {
            String unknown = McpClient.error(tool, Map.of("contentItemId", 999_999_999));
            assertThat(McpClient.error(tool, Map.of("contentItemId", foreign))).isEqualTo(unknown);
        }
        assertThat(McpClient.text("get_video_summary", Map.of("contentItemId", older))).endsWith("Summary of older");
        assertThat(McpClient.text("get_video_transcript", Map.of("contentItemId", older)))
                .endsWith("(00:00) transcript of older");
    }

    @Test
    void aBlankVideoIdIsAReadableError() {
        // the extension turns a blank text into null after its own check for missing arguments
        for (String tool : List.of("get_video_summary", "get_video_transcript")) {
            for (String blank : List.of("", " ")) {
                assertThat(McpClient.error(tool, Map.of("contentItemId", blank))).isEqualTo("contentItemId is required");
            }
        }
    }

    @Test
    void aTopicStoredWithOuterSpacesIsFoundByItsName() {
        QuarkusTransaction.requiringNew().run(() ->
                topic(" Padded Topic ", User.find("email", McpClient.API_KEY_EMAIL).firstResult()));

        for (String name : List.of("Padded Topic", " Padded Topic ", "padded topic")) {
            assertThat(ids("list_recent_videos", Map.of("topic", name))).isEmpty();
        }
    }

    @Test
    void anotherUsersTopicNameAppearsNowhere() {
        String all = McpClient.call("list_recent_videos", Map.of()).prettify()
                + McpClient.call("search_videos", Map.of("query", "a")).prettify()
                + McpClient.call("get_video_summary", Map.of("contentItemId", older)).prettify()
                + McpClient.call("get_video_transcript", Map.of("contentItemId", older)).prettify()
                + McpClient.call("list_recent_videos", Map.of("topic", "Foreign Topic")).prettify();
        assertThat(all).contains("Own Topic").doesNotContain("Foreign Topic");
    }
}
