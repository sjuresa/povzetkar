package com.povzetkar.quarkus.model;

import com.povzetkar.quarkus.builder.ContentSourceBuilder;
import com.povzetkar.quarkus.builder.YouTubeVideoBuilder;
import io.quarkus.narayana.jta.QuarkusTransaction;
import io.quarkus.test.TestTransaction;
import io.quarkus.test.junit.QuarkusTest;
import jakarta.inject.Inject;
import jakarta.persistence.EntityManager;
import jakarta.persistence.Persistence;
import org.junit.jupiter.api.Test;

import java.time.Instant;
import java.util.List;
import java.util.UUID;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.Future;
import java.util.concurrent.TimeUnit;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.within;

/**
 * Verifies the transcript chunk storage (V40) and its queues against real PostgreSQL (QA rule 3, POV-254).
 */
@QuarkusTest
class TranscriptChunkPersistenceTest {

    private static final int DIMENSION = 768;
    private static final Instant NOW = Instant.parse("2026-12-23T08:00:00Z");

    @Inject
    EntityManager em;

    @Test
    @TestTransaction
    void replaceChunksStoresChunksAndMarksTheTranscriptAndReplacesEarlierOnes() {
        YouTubeVideo video = persistVideo("Replace", "(00:00) old");
        TranscriptChunk.replaceChunks(video.id, List.of(chunk(0, 0, 10, "old one"), chunk(1, 10, 20, "old two")), NOW);
        em.flush();
        em.clear();

        TranscriptChunk.replaceChunks(video.id, List.of(chunk(0, 0, 30, "new only")), NOW.plusSeconds(60));
        em.flush();
        em.clear();

        List<TranscriptChunk> chunks = TranscriptChunk.list("contentItem.id = ?1 order by chunkIndex", video.id);
        assertThat(chunks).hasSize(1);
        assertThat(chunks.getFirst().text).isEqualTo("new only");
        assertThat(chunks.getFirst().endSeconds).isEqualTo(30);
        assertThat(chunks.getFirst().embeddingAttempts).isZero();
        YouTubeVideo reloaded = YouTubeVideo.findById(video.id);
        assertThat(reloaded.transcriptChunkedAt).isEqualTo(NOW.plusSeconds(60));
    }

    @Test
    @TestTransaction
    void aTranscriptWithoutChunksIsOnlyMarked() {
        YouTubeVideo video = persistVideo("Tags only", "(00:00) [Music]");
        TranscriptChunk.replaceChunks(video.id, List.of(), NOW);
        em.flush();
        em.clear();

        assertThat(TranscriptChunk.count("contentItem.id", video.id)).isZero();
        assertThat(((YouTubeVideo) YouTubeVideo.findById(video.id)).transcriptChunkedAt).isEqualTo(NOW);
        assertThat(TranscriptChunk.findUnchunkedIds(10_000)).doesNotContain(video.id);
    }

    @Test
    @TestTransaction
    void unchunkedQueueHoldsStoredTranscriptsWithoutMarkerNewestFirst() {
        long baseline = TranscriptChunk.countUnchunked();
        YouTubeVideo older = persistVideo("Older", "(00:00) older text");
        persistVideo("No transcript", null);
        YouTubeVideo marked = persistVideo("Marked", "(00:00) marked text");
        YouTubeVideo newer = persistVideo("Newer", "(00:00) newer text");
        em.flush();
        TranscriptChunk.replaceChunks(marked.id, List.of(), NOW);   // the mark is written only by bulk statements
        em.clear();

        assertThat(TranscriptChunk.countUnchunked()).isEqualTo(baseline + 2);
        List<Long> top = TranscriptChunk.findUnchunkedIds(2);
        assertThat(top).hasSize(2);
        assertThat(top.getFirst()).isEqualTo(newer.id);
        assertThat(TranscriptChunk.findUnchunkedIds(10_000))
                .containsSubsequence(newer.id, older.id)
                .doesNotContain(marked.id);
    }

    @Test
    @TestTransaction
    void embeddingQueueTakesNewestVideoFirstInChunkOrderAndSkipsEmbeddedAndRejectedChunks() {
        long missingBaseline = TranscriptChunk.countWithoutEmbedding();
        long rejectedBaseline = TranscriptChunk.countRejected();
        YouTubeVideo older = persistVideo("Older video", "(00:00) x");
        YouTubeVideo newer = persistVideo("Newer video", "(00:00) y");
        TranscriptChunk.replaceChunks(older.id, List.of(chunk(0, 0, 5, "older a")), NOW);
        TranscriptChunk.replaceChunks(newer.id,
                List.of(chunk(0, 0, 5, "newer a"), chunk(1, 5, 9, "newer b"), chunk(2, 9, 12, "newer c"),
                        chunk(3, 12, 15, "newer d")), NOW);
        em.flush();
        em.clear();
        List<TranscriptChunk> newerChunks = TranscriptChunk.list("contentItem.id = ?1 order by chunkIndex", newer.id);
        TranscriptChunk.updateEmbedding(newerChunks.get(1).id, unitVector(1));
        for (int i = 0; i < TranscriptChunk.MAX_EMBEDDING_ATTEMPTS; i++) {
            TranscriptChunk.incrementAttempts(List.of(newerChunks.get(2).id));
        }
        TranscriptChunk.incrementAttempts(List.of(newerChunks.get(3).id));
        em.flush();
        em.clear();

        assertThat(TranscriptChunk.countWithoutEmbedding()).isEqualTo(missingBaseline + 3);
        assertThat(TranscriptChunk.countRejected()).isEqualTo(rejectedBaseline + 1);
        List<TranscriptChunkEmbeddingCandidate> queue = TranscriptChunk.findEmbeddingCandidates(10_000);
        assertThat(queue.stream().map(TranscriptChunkEmbeddingCandidate::id))
                .containsSubsequence(newerChunks.get(0).id, newerChunks.get(3).id)
                .doesNotContain(newerChunks.get(1).id, newerChunks.get(2).id);
        int newerFirst = queue.indexOf(new TranscriptChunkEmbeddingCandidate(newerChunks.get(0).id, "Newer video", "newer a"));
        int olderFirst = queue.stream().map(TranscriptChunkEmbeddingCandidate::text).toList().indexOf("older a");
        assertThat(newerFirst).isNotNegative().isLessThan(olderFirst);
    }

    @Test
    @TestTransaction
    void embeddingRoundTripsLazilyAndAttemptsCount() {
        YouTubeVideo video = persistVideo("Vector", "(00:00) v");
        TranscriptChunk.replaceChunks(video.id, List.of(chunk(0, 0, 5, "vector text")), NOW);
        em.flush();
        em.clear();
        Long id = TranscriptChunk.<TranscriptChunk>find("contentItem.id", video.id).firstResult().id;

        assertThat(TranscriptChunk.updateEmbedding(id, unitVector(4))).isEqualTo(1);
        assertThat(TranscriptChunk.incrementAttempts(List.of(id, -1L))).isEqualTo(1);
        em.flush();
        em.clear();

        TranscriptChunk reloaded = TranscriptChunk.findById(id);
        assertThat(Persistence.getPersistenceUtil().isLoaded(reloaded, "embedding")).isFalse();
        assertThat(reloaded.embedding).hasSize(DIMENSION);
        assertThat(reloaded.embedding[4]).isCloseTo(1.0f, within(1e-6f));
        assertThat(reloaded.embeddingAttempts).isEqualTo(1);
    }

    @Test
    @TestTransaction
    void deletingTheVideoDeletesItsChunks() {
        YouTubeVideo video = persistVideo("Cascade", "(00:00) c");
        TranscriptChunk.replaceChunks(video.id, List.of(chunk(0, 0, 5, "cascade text")), NOW);
        em.flush();
        em.clear();

        em.createNativeQuery("DELETE FROM content_items WHERE id = :id").setParameter("id", video.id).executeUpdate();

        assertThat(TranscriptChunk.count("contentItem.id", video.id)).isZero();
    }

    @Test
    @TestTransaction
    void clearChunksDeletesThemAndUnmarksTheTranscript() {
        YouTubeVideo video = persistVideo("Re-fetch", "(00:00) r");
        TranscriptChunk.replaceChunks(video.id, List.of(chunk(0, 0, 5, "stale text")), NOW);
        em.flush();
        em.clear();

        YouTubeVideo managed = YouTubeVideo.findById(video.id);
        TranscriptChunk.clearChunks(managed);
        em.flush();
        em.clear();

        assertThat(TranscriptChunk.count("contentItem.id", video.id)).isZero();
        assertThat(((YouTubeVideo) YouTubeVideo.findById(video.id)).transcriptChunkedAt).isNull();
    }

    @Test
    @TestTransaction
    void chunkIfUnmarkedChunksTheStoredTranscriptAndSkipsAMarkedOne() {
        YouTubeVideo open = persistVideo("Open", "(00:00) current text");
        YouTubeVideo marked = persistVideo("Marked", "(00:00) other text");
        em.flush();
        TranscriptChunk.replaceChunks(marked.id, List.of(chunk(0, 0, 5, "kept")), NOW);
        em.flush();
        em.clear();
        java.util.function.Function<String, List<TranscriptChunkDraft>> chunker =
                text -> List.of(chunk(0, 0, 1, text));

        assertThat(TranscriptChunk.chunkIfUnmarked(open.id, chunker, NOW)).isTrue();
        assertThat(TranscriptChunk.chunkIfUnmarked(marked.id, chunker, NOW)).isFalse();
        assertThat(TranscriptChunk.chunkIfUnmarked(-1L, chunker, NOW)).isFalse();
        em.flush();
        em.clear();

        assertThat(TranscriptChunk.<TranscriptChunk>find("contentItem.id", open.id).firstResult().text)
                .isEqualTo("(00:00) current text");
        assertThat(TranscriptChunk.<TranscriptChunk>find("contentItem.id", marked.id).firstResult().text).isEqualTo("kept");
    }

    @Test
    @TestTransaction
    void aStaleCopyOfTheVideoDoesNotOverwriteTheChunkedMark() {
        YouTubeVideo video = persistVideo("Stale", "(00:00) s");
        em.flush();
        em.clear();
        YouTubeVideo stale = YouTubeVideo.findById(video.id);   // loaded before the catch-up marks it

        TranscriptChunk.replaceChunks(video.id, List.of(chunk(0, 0, 5, "s")), NOW);
        stale.title = "Changed by another writer";
        em.flush();
        em.clear();

        YouTubeVideo reloaded = YouTubeVideo.findById(video.id);
        assertThat(reloaded.title).isEqualTo("Changed by another writer");
        assertThat(reloaded.transcriptChunkedAt).isEqualTo(NOW);
    }

    /**
     * A manual re-fetch that overlaps a chunking run (separate transactions): the re-fetch waits for the chunker's
     * row lock and then removes the chunks of the old transcript and re-queues the new one.
     */
    @Test
    void aReFetchDuringChunkingRemovesTheOldChunksAndRequeuesTheNewTranscript() throws Exception {
        Long[] ids = QuarkusTransaction.requiringNew().call(() -> {
            YouTubeVideo video = persistVideo("Overlap", "(00:00) old transcript");
            return new Long[] {video.id, video.contentSource.id};
        });
        Long videoId = ids[0];
        CountDownLatch locked = new CountDownLatch(1);
        CountDownLatch release = new CountDownLatch(1);
        ExecutorService pool = Executors.newFixedThreadPool(2);
        try {
            Future<Boolean> chunking = pool.submit(() -> QuarkusTransaction.requiringNew().call(() ->
                    TranscriptChunk.chunkIfUnmarked(videoId, text -> {
                        locked.countDown();
                        awaitQuietly(release);
                        return List.of(chunk(0, 0, 1, text));
                    }, NOW)));
            assertThat(locked.await(10, TimeUnit.SECONDS)).isTrue();
            // the write of ContentItemService.fetchTranscript
            Future<?> reFetch = pool.submit(() -> QuarkusTransaction.requiringNew().run(() -> {
                YouTubeVideo managed = YouTubeVideo.findById(videoId);
                managed.transcript = "(00:00) new transcript";
                TranscriptChunk.clearChunks(managed);
            }));
            Thread.sleep(500);
            assertThat(reFetch.isDone()).as("the re-fetch waits for the chunker's row lock").isFalse();
            release.countDown();
            assertThat(chunking.get(10, TimeUnit.SECONDS)).isTrue();
            reFetch.get(10, TimeUnit.SECONDS);

            QuarkusTransaction.requiringNew().run(() -> {
                YouTubeVideo video = YouTubeVideo.findById(videoId);
                assertThat(video.transcript).isEqualTo("(00:00) new transcript");
                assertThat(video.transcriptChunkedAt).isNull();
                assertThat(TranscriptChunk.count("contentItem.id", videoId)).isZero();
            });
            QuarkusTransaction.requiringNew().run(() -> assertThat(
                    TranscriptChunk.chunkIfUnmarked(videoId, text -> List.of(chunk(0, 0, 1, text)), NOW)).isTrue());
            QuarkusTransaction.requiringNew().run(() -> assertThat(
                    TranscriptChunk.<TranscriptChunk>find("contentItem.id", videoId).firstResult().text)
                    .isEqualTo("(00:00) new transcript"));
        } finally {
            release.countDown();
            pool.shutdownNow();
            QuarkusTransaction.requiringNew().run(() -> {
                YouTubeVideo.deleteById(videoId);
                ContentSource.deleteById(ids[1]);
            });
        }
    }

    private static void awaitQuietly(CountDownLatch latch) {
        try {
            latch.await(10, TimeUnit.SECONDS);
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
        }
    }

    private YouTubeVideo persistVideo(String title, String transcript) {
        ContentSource source = ContentSourceBuilder.aContentSource().build();
        em.persist(source);
        YouTubeVideo video = YouTubeVideoBuilder.aYouTubeVideo()
                .withContentSource(source)
                .withVideoId(UUID.randomUUID().toString().substring(0, 11))
                .withTitle(title)
                .withPublishedAt(NOW)
                .build();
        video.transcript = transcript;
        em.persist(video);
        return video;
    }

    private static TranscriptChunkDraft chunk(int index, int start, int end, String text) {
        return new TranscriptChunkDraft(index, start, end, text);
    }

    private static float[] unitVector(int index) {
        float[] v = new float[DIMENSION];
        v[index] = 1.0f;
        return v;
    }
}
