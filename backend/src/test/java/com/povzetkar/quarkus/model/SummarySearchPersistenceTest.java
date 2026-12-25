package com.povzetkar.quarkus.model;

import com.povzetkar.quarkus.builder.BriefingBuilder;
import com.povzetkar.quarkus.builder.ContentSourceBuilder;
import com.povzetkar.quarkus.builder.SummaryBuilder;
import com.povzetkar.quarkus.builder.TopicBuilder;
import com.povzetkar.quarkus.builder.UserBuilder;
import com.povzetkar.quarkus.builder.YouTubeVideoBuilder;
import com.povzetkar.quarkus.test.util.QueryCountAssert;
import io.quarkus.test.TestTransaction;
import io.quarkus.test.junit.QuarkusTest;
import jakarta.inject.Inject;
import jakarta.persistence.EntityManager;
import jakarta.persistence.Persistence;
import org.junit.jupiter.api.Test;

import java.time.Instant;
import java.util.List;
import java.util.Map;
import java.util.Set;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.within;

/** The semantic-search queries of {@link Summary} against real PostgreSQL (POV-243, QA rule 3). */
@QuarkusTest
class SummarySearchPersistenceTest {

    private static final Summary.SearchFilter NO_FILTER = new Summary.SearchFilter(null, null, null, null);
    private static final Instant PUBLISHED = Instant.parse("2026-05-10T12:00:00Z");

    @Inject
    EntityManager em;

    @Inject
    QueryCountAssert queryCount;

    @Test
    @TestTransaction
    void ordersByCosineDistanceAndSkipsSummariesWithoutAVector() {
        User viewer = persistUser();
        ContentSource source = persistSource(persistTopic(viewer));
        Summary orthogonal = persistSummary(source, PUBLISHED, vector(0.0f, 1.0f));
        Summary exact = persistSummary(source, PUBLISHED, vector(1.0f, 0.0f));
        Summary diagonal = persistSummary(source, PUBLISHED, vector(1.0f, 1.0f));
        persistSummary(source, PUBLISHED, null);
        em.flush();
        em.clear();

        List<SummaryMatch> matches = Summary.findMostSimilar(vector(1.0f, 0.0f), ContentScope.of(viewer), NO_FILTER, 10);

        assertThat(matches).extracting(SummaryMatch::id).containsExactly(exact.id, diagonal.id, orthogonal.id);
        assertThat(matches.get(0).contentItemId()).isEqualTo(exact.contentItem.id);
        assertThat(matches.get(0).distance()).isCloseTo(0.0, within(1e-6));
        assertThat(matches.get(1).distance()).isCloseTo(1 - Math.sqrt(0.5), within(1e-6));
        assertThat(matches.get(2).distance()).isCloseTo(1.0, within(1e-6));
        assertThat(Summary.findMostSimilar(vector(1.0f, 0.0f), ContentScope.of(viewer), NO_FILTER, 2))
                .extracting(SummaryMatch::id).containsExactly(exact.id, diagonal.id);
    }

    @Test
    @TestTransaction
    void equalDistancesAreCutByContentItemIdNotBySummaryId() {
        User viewer = persistUser();
        ContentSource source = persistSource(persistTopic(viewer));
        YouTubeVideo older = persistVideo(source, PUBLISHED);
        YouTubeVideo newer = persistVideo(source, PUBLISHED);
        // the newer video's summary is written first, so the summary ids run against the item ids
        Summary ofNewer = persistSummaryOf(newer, vector(1.0f, 0.0f));
        Summary ofOlder = persistSummaryOf(older, vector(1.0f, 0.0f));
        em.flush();
        em.clear();

        assertThat(ofNewer.id).isLessThan(ofOlder.id);
        assertThat(Summary.findMostSimilar(vector(1.0f, 0.0f), ContentScope.of(viewer), NO_FILTER, 1))
                .extracting(SummaryMatch::contentItemId).containsExactly(older.id);
    }

    @Test
    @TestTransaction
    void aViewerSeesTopicAndBriefingItemsButNobodyElses() {
        User viewer = persistUser();
        User other = persistUser();
        Topic viewerTopic = persistTopic(viewer);
        ContentSource own = persistSource(viewerTopic);
        Topic otherTopic = persistTopic(other);
        ContentSource foreign = persistSource(otherTopic);

        Summary inTopic = persistSummary(own, PUBLISHED, vector(1.0f, 1.0f));
        Summary onlyBriefed = persistSummary(foreign, PUBLISHED, vector(1.0f, 0.5f));
        Summary hidden = persistSummary(foreign, PUBLISHED, vector(1.0f, 0.0f));
        em.persist(BriefingBuilder.aBriefing().withTopic(viewerTopic).withSummaries(Set.of(onlyBriefed)).build());
        // another user's briefing must not make its summary visible
        em.persist(BriefingBuilder.aBriefing().withTopic(otherTopic).withSummaries(Set.of(hidden)).build());
        em.flush();
        em.clear();

        assertThat(Summary.findMostSimilar(vector(1.0f, 0.0f), ContentScope.of(viewer), NO_FILTER, 50))
                .extracting(SummaryMatch::id)
                .containsExactly(onlyBriefed.id, inTopic.id);
        assertThat(Summary.findMostSimilar(vector(1.0f, 0.0f), ContentScope.unrestricted(), NO_FILTER, 1000))
                .extracting(SummaryMatch::id)
                .contains(hidden.id, onlyBriefed.id, inTopic.id);
    }

    @Test
    @TestTransaction
    void sourceTopicAndDateFiltersNarrowTheResult() {
        User viewer = persistUser();
        Topic first = persistTopic(viewer);
        Topic second = persistTopic(viewer);
        ContentSource sourceA = persistSource(first);
        ContentSource sourceB = persistSource(second);
        Instant dayStart = Instant.parse("2026-05-10T00:00:00Z");
        Instant dayEnd = Instant.parse("2026-05-11T00:00:00Z");

        Summary before = persistSummary(sourceA, dayStart.minusSeconds(1), vector(1.0f, 0.0f));
        Summary atStart = persistSummary(sourceA, dayStart, vector(1.0f, 0.1f));
        Summary lastSecond = persistSummary(sourceB, dayEnd.minusSeconds(1), vector(1.0f, 0.2f));
        Summary atEnd = persistSummary(sourceB, dayEnd, vector(1.0f, 0.3f));
        em.flush();
        em.clear();

        assertThat(search(viewer, new Summary.SearchFilter(sourceA.id, null, null, null)))
                .containsExactly(before.id, atStart.id);
        assertThat(search(viewer, new Summary.SearchFilter(null, second.id, null, null)))
                .containsExactly(lastSecond.id, atEnd.id);
        assertThat(search(viewer, new Summary.SearchFilter(null, null, dayStart, null)))
                .containsExactly(atStart.id, lastSecond.id, atEnd.id);
        assertThat(search(viewer, new Summary.SearchFilter(null, null, null, dayEnd)))
                .containsExactly(before.id, atStart.id, lastSecond.id);
        assertThat(search(viewer, new Summary.SearchFilter(sourceB.id, second.id, dayStart, dayEnd)))
                .containsExactly(lastSecond.id);
    }

    @Test
    @TestTransaction
    void findDistancesCoversOnlyEmbeddedSummariesOfTheGivenItems() {
        ContentSource source = persistSource(persistTopic(persistUser()));
        Summary embedded = persistSummary(source, PUBLISHED, vector(1.0f, 1.0f));
        Summary notEmbedded = persistSummary(source, PUBLISHED, null);
        Summary notAsked = persistSummary(source, PUBLISHED, vector(1.0f, 0.0f));
        em.flush();
        em.clear();

        List<SummaryMatch> matches = Summary.findDistances(vector(1.0f, 0.0f),
                List.of(embedded.contentItem.id, notEmbedded.contentItem.id));

        assertThat(matches).singleElement().satisfies(m -> {
            assertThat(m.id()).isEqualTo(embedded.id);
            assertThat(m.contentItemId()).isEqualTo(embedded.contentItem.id);
            assertThat(m.distance()).isCloseTo(1 - Math.sqrt(0.5), within(1e-6));
        });
        assertThat(matches).extracting(SummaryMatch::id).doesNotContain(notAsked.id);
        assertThat(Summary.findDistances(vector(1.0f, 0.0f), List.of())).isEmpty();
    }

    @Test
    @TestTransaction
    void findsSummaryTextsByItemEmbeddedOrNotInASingleQuery() {
        ContentSource source = persistSource(persistTopic(persistUser()));
        Summary embedded = persistSummary(source, PUBLISHED, vector(1.0f, 0.0f));
        embedded.summaryText = "Embedded text";
        Summary notEmbedded = persistSummary(source, PUBLISHED, null);
        notEmbedded.summaryText = "Text without a vector";
        em.flush();
        em.clear();
        queryCount.reset();

        Map<Long, String> texts = Summary.findTextsByContentItemIds(
                List.of(embedded.contentItem.id, notEmbedded.contentItem.id, -1L));

        assertThat(queryCount.getActualCount()).isEqualTo(1);
        assertThat(texts).containsOnly(
                Map.entry(embedded.contentItem.id, "Embedded text"),
                Map.entry(notEmbedded.contentItem.id, "Text without a vector"));
        assertThat(Summary.findTextsByContentItemIds(List.of())).isEmpty();
    }

    @Test
    @TestTransaction
    void loadsItemsWithTheirSource() {
        ContentSource source = persistSource(persistTopic(persistUser()));
        Summary first = persistSummary(source, PUBLISHED, null);
        em.flush();
        em.clear();

        List<ContentItem> loaded = ContentItem.listByIdsWithSource(List.of(first.contentItem.id, -1L));
        em.clear();

        assertThat(loaded).singleElement().satisfies(item -> {
            assertThat(item).isInstanceOf(YouTubeVideo.class);
            assertThat(Persistence.getPersistenceUtil().isLoaded(item.contentSource)).isTrue();
        });
        assertThat(ContentItem.listByIdsWithSource(List.of())).isEmpty();
    }

    private List<Long> search(User viewer, Summary.SearchFilter filter) {
        return Summary.findMostSimilar(vector(1.0f, 0.0f), ContentScope.of(viewer), filter, 50)
                .stream().map(SummaryMatch::id).toList();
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

    private Summary persistSummary(ContentSource source, Instant publishedAt, float[] embedding) {
        return persistSummaryOf(persistVideo(source, publishedAt), embedding);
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

    private Summary persistSummaryOf(YouTubeVideo video, float[] embedding) {
        Summary summary = SummaryBuilder.aSummary().withContentItem(video).build();
        summary.embedding = embedding;
        em.persist(summary);
        return summary;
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
