package com.povzetkar.quarkus.mcp;

import com.povzetkar.quarkus.builder.SummaryBuilder;
import com.povzetkar.quarkus.builder.UserBuilder;
import com.povzetkar.quarkus.builder.YouTubeVideoBuilder;
import com.povzetkar.quarkus.model.ContentItem;
import com.povzetkar.quarkus.model.Summary;
import com.povzetkar.quarkus.model.User;
import com.povzetkar.quarkus.model.YouTubeVideo;
import com.povzetkar.quarkus.service.ContentSearchService;
import io.quarkus.narayana.jta.QuarkusTransaction;
import io.quarkus.panache.mock.PanacheMock;
import io.quarkus.test.InjectMock;
import io.quarkus.test.junit.QuarkusTest;
import org.jboss.logmanager.formatters.PatternFormatter;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;

import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.concurrent.CopyOnWriteArrayList;
import java.util.logging.Handler;
import java.util.logging.LogRecord;
import java.util.logging.Logger;

import static org.assertj.core.api.Assertions.assertThat;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.anyInt;
import static org.mockito.Mockito.when;

/** Neither the key nor query text or content reaches the log, stack traces included (POV-252, AC 6). */
@QuarkusTest
class McpLoggingTest {

    // single words: the JSON parser quotes an unknown token only up to the first character that is not a letter or digit
    private static final String QUERY = "confidentialquerytext";
    private static final String CONTENT = "confidentialtranscripttext";

    @InjectMock
    ContentSearchService searchService;

    private final List<String> entries = new CopyOnWriteArrayList<>();
    private final PatternFormatter formatter = new PatternFormatter("%c %s%e");
    private final Handler collector = new Handler() {
        @Override
        public void publish(LogRecord logRecord) {
            entries.add(formatter.format(org.jboss.logmanager.ExtLogRecord.wrap(logRecord)));
        }

        @Override
        public void flush() {
            // entries are kept in memory; nothing to flush
        }

        @Override
        public void close() {
            // no resources held
        }
    };

    @BeforeEach
    void setUp() {
        QuarkusTransaction.requiringNew().run(() ->
                UserBuilder.aUser().withEmail(McpClient.API_KEY_EMAIL).withUsername("mcp-log").build().persist());
        Logger.getLogger("").addHandler(collector);
    }

    @AfterEach
    void tearDown() {
        Logger.getLogger("").removeHandler(collector);
        QuarkusTransaction.requiringNew().run(() -> User.delete("email", McpClient.API_KEY_EMAIL));
    }

    @Test
    void callsAndFailuresLeaveNoContentInTheLog() {
        when(searchService.search(any(), any(), any(), anyInt())).thenReturn(List.of())
                .thenThrow(new IllegalStateException("probe failure"));

        McpClient.call("search_videos", Map.of("query", QUERY));
        McpClient.call("search_videos", Map.of("query", QUERY)); // unexpected error, logged by the extension
        McpClient.error("search_videos", Map.of("query", QUERY, "publishedFrom", QUERY));
        McpClient.error("search_videos", Map.of("query", QUERY, "limit", QUERY));
        McpClient.error("list_recent_videos", Map.of("topic", QUERY));

        assertThat(entries).anyMatch(e -> e.contains("probe failure")); // the collector does see the extension's log
        assertNoSecrets();
    }

    @Test
    void returnedContentIsNotLogged() {
        YouTubeVideo video = YouTubeVideoBuilder.aYouTubeVideo().withId(11L).build();
        video.transcript = "(00:00) " + CONTENT;
        PanacheMock.mock(ContentItem.class);
        PanacheMock.mock(Summary.class);
        when(ContentItem.findVisibleByIdWithAssociations(any(), any())).thenReturn(Optional.of(video));
        when(Summary.findVisibleByContentIdWithAssociations(any(), any())).thenReturn(Optional.of(
                SummaryBuilder.aSummary().withContentItem(video).withSummaryText(CONTENT).build()));
        when(searchService.search(any(), any(), any(), anyInt())).thenReturn(List.of(new ContentSearchService.Hit(
                video, CONTENT, 0.5, List.of(new ContentSearchService.Passage(CONTENT, 0, 0.75)), 0.75)));

        assertThat(McpClient.text("search_videos", Map.of("query", QUERY))).contains(CONTENT);
        assertThat(McpClient.text("get_video_summary", Map.of("contentItemId", 11))).contains(CONTENT);
        assertThat(McpClient.text("get_video_transcript", Map.of("contentItemId", 11))).contains(CONTENT);

        Logger.getLogger(McpLoggingTest.class.getName()).severe("collector probe");
        assertThat(entries).anyMatch(e -> e.contains("collector probe")); // an empty log would prove nothing
        assertNoSecrets();
    }

    @Test
    void malformedBodiesLeaveNoContentInTheLog() {
        for (String body : List.of(QUERY, "{\"params\":\"" + CONTENT, "{\"a\": " + CONTENT + "}", "\"" + QUERY + "\"",
                "[\"" + CONTENT + "\"]", "{\"jsonrpc\":\"2.0\",\"id\":1,\"method\":\"" + QUERY + "\"}")) {
            McpClient.post(body);
        }

        assertNoSecrets();
    }

    private void assertNoSecrets() {
        assertThat(entries).noneMatch(e -> e.contains(QUERY) || e.contains(CONTENT) || e.contains(McpClient.API_KEY));
    }
}
