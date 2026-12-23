package com.povzetkar.quarkus.model;

import com.povzetkar.quarkus.builder.ContentSourceBuilder;
import com.povzetkar.quarkus.builder.TopicBuilder;
import com.povzetkar.quarkus.builder.UserBuilder;
import com.povzetkar.quarkus.builder.YouTubeVideoBuilder;
import io.quarkus.test.TestTransaction;
import io.quarkus.test.junit.QuarkusTest;
import jakarta.inject.Inject;
import jakarta.persistence.EntityManager;
import org.junit.jupiter.api.Test;

import java.time.Instant;
import java.util.List;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.within;

/** Transcript chunk search queries (POV-254) against real PostgreSQL with pgvector (QA rule 3). */
@QuarkusTest
class TranscriptChunkSearchPersistenceTest {

    private static final Summary.SearchFilter NO_FILTER = new Summary.SearchFilter(null, null, null, null);
    private static final Instant PUBLISHED = Instant.parse("2026-05-10T12:00:00Z");
    private static final float[] QUERY = vector(1.0f, 0.0f);

    @Inject
    EntityManager em;

    @Test
    @TestTransaction
    void videosRankByTheirNearestEmbeddedChunk() {
        User viewer = persistUser();
        ContentSource source = persistSource(persistTopic(viewer));
        YouTubeVideo far = persistVideo(source, PUBLISHED);
        YouTubeVideo near = persistVideo(source, PUBLISHED);
        YouTubeVideo noVector = persistVideo(source, PUBLISHED);
        chunk(far, 0, vector(0.0f, 1.0f));
        chunk(far, 1, vector(1.0f, 1.0f));
        chunk(near, 0, vector(1.0f, 0.0f));
        chunk(noVector, 0, null);
        em.flush();
        em.clear();

        List<VideoMatch> matches = TranscriptChunk.findMostSimilarVideos(QUERY, ContentScope.of(viewer), NO_FILTER, 10);

        assertThat(matches).extracting(VideoMatch::contentItemId).containsExactly(near.id, far.id);
        assertThat(matches.get(0).distance()).isCloseTo(0.0, within(1e-6));
        assertThat(matches.get(1).distance()).isCloseTo(1 - Math.sqrt(0.5), within(1e-6));
        assertThat(TranscriptChunk.findMostSimilarVideos(QUERY, ContentScope.of(viewer), NO_FILTER, 1))
                .extracting(VideoMatch::contentItemId).containsExactly(near.id);
    }

    @Test
    @TestTransaction
    void anotherUsersVideoIsNotFoundEvenWithACloserChunk() {
        User viewer = persistUser();
        User other = persistUser();
        YouTubeVideo own = persistVideo(persistSource(persistTopic(viewer)), PUBLISHED);
        YouTubeVideo foreign = persistVideo(persistSource(persistTopic(other)), PUBLISHED);
        chunk(own, 0, vector(1.0f, 1.0f));
        chunk(foreign, 0, vector(1.0f, 0.0f));
        em.flush();
        em.clear();

        assertThat(TranscriptChunk.findMostSimilarVideos(QUERY, ContentScope.of(viewer), NO_FILTER, 10))
                .extracting(VideoMatch::contentItemId).containsExactly(own.id);
        assertThat(TranscriptChunk.findMostSimilarVideos(QUERY, ContentScope.unrestricted(), NO_FILTER, 10_000))
                .extracting(VideoMatch::contentItemId).contains(own.id, foreign.id);
    }

    @Test
    @TestTransaction
    void filtersApplyAsInTheSummarySearch() {
        User viewer = persistUser();
        Topic topic = persistTopic(viewer);
        ContentSource sourceA = persistSource(topic);
        ContentSource sourceB = persistSource(topic);
        Topic second = persistTopic(viewer);
        second.contentSources.add(sourceB);
        Instant dayStart = Instant.parse("2026-05-10T00:00:00Z");
        Instant dayEnd = Instant.parse("2026-05-11T00:00:00Z");
        YouTubeVideo before = persistVideo(sourceA, dayStart.minusSeconds(1));
        YouTubeVideo atStart = persistVideo(sourceA, dayStart);
        YouTubeVideo atEnd = persistVideo(sourceB, dayEnd);
        chunk(before, 0, vector(1.0f, 0.0f));
        chunk(atStart, 0, vector(1.0f, 0.1f));
        chunk(atEnd, 0, vector(1.0f, 0.2f));
        em.flush();
        em.clear();

        assertThat(search(viewer, new Summary.SearchFilter(sourceA.id, null, null, null))).containsExactly(before.id, atStart.id);
        assertThat(search(viewer, new Summary.SearchFilter(null, second.id, null, null))).containsExactly(atEnd.id);
        assertThat(search(viewer, new Summary.SearchFilter(null, null, dayStart, dayEnd))).containsExactly(atStart.id);
    }

    @Test
    @TestTransaction
    void topChunksPerVideoAreTheNearestThreeEmbeddedOnes() {
        ContentSource source = persistSource(persistTopic(persistUser()));
        YouTubeVideo many = persistVideo(source, PUBLISHED);
        YouTubeVideo few = persistVideo(source, PUBLISHED);
        YouTubeVideo none = persistVideo(source, PUBLISHED);
        chunk(many, 0, vector(0.0f, 1.0f));
        chunk(many, 1, vector(1.0f, 0.0f));
        chunk(many, 2, vector(1.0f, 1.0f));
        chunk(many, 3, vector(1.0f, 0.5f));
        chunk(many, 4, null);
        chunk(few, 0, vector(1.0f, 0.0f));
        chunk(few, 1, null);
        chunk(none, 0, null);
        em.flush();
        em.clear();

        List<ChunkMatch> top = TranscriptChunk.findTopForVideos(QUERY, List.of(many.id, few.id, none.id), 3);

        assertThat(top.stream().filter(c -> c.contentItemId().equals(many.id)).map(ChunkMatch::text))
                .containsExactly("chunk 1", "chunk 3", "chunk 2");
        assertThat(top.stream().filter(c -> c.contentItemId().equals(few.id)).map(ChunkMatch::text))
                .containsExactly("chunk 0");
        assertThat(top).noneMatch(c -> c.contentItemId().equals(none.id));
        ChunkMatch nearest = top.stream().filter(c -> c.contentItemId().equals(many.id)).findFirst().orElseThrow();
        assertThat(nearest.startSeconds()).isEqualTo(10);
        assertThat(nearest.distance()).isCloseTo(0.0, within(1e-6));
        assertThat(TranscriptChunk.findTopForVideos(QUERY, List.of(), 3)).isEmpty();
    }

    private List<Long> search(User viewer, Summary.SearchFilter filter) {
        return TranscriptChunk.findMostSimilarVideos(QUERY, ContentScope.of(viewer), filter, 50)
                .stream().map(VideoMatch::contentItemId).toList();
    }

    private void chunk(YouTubeVideo video, int index, float[] embedding) {
        TranscriptChunk chunk = new TranscriptChunk();
        chunk.contentItem = video;
        chunk.chunkIndex = index;
        chunk.startSeconds = index * 10;
        chunk.endSeconds = index * 10 + 9;
        chunk.text = "chunk " + index;
        chunk.embedding = embedding;
        em.persist(chunk);
    }

    private User persistUser() {
        User user = UserBuilder.aUser().build();
        em.persist(user);
        return user;
    }

    private Topic persistTopic(User user) {
        Topic topic = TopicBuilder.aTopic().withUser(user).build();
        em.persist(topic);
        return topic;
    }

    private ContentSource persistSource(Topic topic) {
        ContentSource source = ContentSourceBuilder.aContentSource().build();
        em.persist(source);
        topic.contentSources.add(source);
        return source;
    }

    private YouTubeVideo persistVideo(ContentSource source, Instant publishedAt) {
        YouTubeVideo video = YouTubeVideoBuilder.aYouTubeVideo()
                .withContentSource(source)
                .withVideoId("v" + System.nanoTime())
                .withPublishedAt(publishedAt)
                .build();
        em.persist(video);
        return video;
    }

    /** A 768-dim vector in the plane of the first two axes. */
    private static float[] vector(float x, float y) {
        float[] v = new float[768];
        float norm = (float) Math.sqrt(x * x + y * y);
        v[0] = x / norm;
        v[1] = y / norm;
        return v;
    }
}
