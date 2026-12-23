package com.povzetkar.quarkus.service.embedding;

import com.povzetkar.quarkus.model.TranscriptChunkDraft;
import org.junit.jupiter.api.Test;

import java.util.List;
import java.util.stream.Collectors;
import java.util.stream.IntStream;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

class TranscriptChunkerTest {

    private final TranscriptChunker chunker = new TranscriptChunker();

    @Test
    void blankOrMissingTranscriptYieldsNoChunk() {
        assertTrue(chunker.chunk(null).isEmpty());
        assertTrue(chunker.chunk("   \n ").isEmpty());
    }

    @Test
    void tagOnlyTranscriptYieldsNoChunk() {
        assertTrue(chunker.chunk("(00:00) [Music]\n(00:12) [Applause] [Music]").isEmpty());
    }

    @Test
    void aTimeInsideTheCaptionTextStaysText() {
        List<TranscriptChunkDraft> chunks = chunker.chunk("(00:05) Meet at (12:30) tomorrow.\n(00:09) Next line.");

        assertEquals(1, chunks.size());
        assertEquals("Meet at (12:30) tomorrow. Next line.", chunks.getFirst().text());
        assertEquals(5, chunks.getFirst().startSeconds());
        assertEquals(9, chunks.getFirst().endSeconds());
    }

    @Test
    void shortTranscriptIsOneChunkWithStartAndEndOfItsLines() {
        List<TranscriptChunkDraft> chunks = chunker.chunk("(00:05) Hello there.\n(01:10) Second line.\n(1:02:03) Late line.");

        assertEquals(1, chunks.size());
        TranscriptChunkDraft chunk = chunks.getFirst();
        assertEquals(0, chunk.index());
        assertEquals(5, chunk.startSeconds());
        assertEquals(3723, chunk.endSeconds());
        assertEquals("Hello there. Second line. Late line.", chunk.text());
    }

    @Test
    void timeMarkersAndTagsAreStrippedAndWhitespaceNormalised() {
        List<TranscriptChunkDraft> chunks = chunker.chunk("(00:00) [Music] Welcome\u00a0back,\n  everyone. [Applause]\n(00:30)   Next.");

        assertEquals("Welcome back, everyone. Next.", chunks.getFirst().text());
    }

    @Test
    void textWithoutAMarkerBelongsToThePrecedingLine() {
        // manual captions: line breaks inside one marked line
        List<TranscriptChunkDraft> chunks = chunker.chunk("(00:00) one\ntwo\n(00:20) three\nfour");

        assertEquals("one two three four", chunks.getFirst().text());
        assertEquals(0, chunks.getFirst().startSeconds());
        assertEquals(20, chunks.getFirst().endSeconds());
    }

    @Test
    void textBeforeTheFirstMarkerStartsAtZero() {
        List<TranscriptChunkDraft> chunks = chunker.chunk("intro words\n(00:40) body");

        assertEquals(0, chunks.getFirst().startSeconds());
        assertEquals("intro words body", chunks.getFirst().text());
    }

    @Test
    void linesAreGroupedUpTo2000CharactersWithoutSplittingALine() {
        // 10 lines of 350 characters: 5 fit in 2,000 (5 x 350 + 4 spaces = 1,754; a 6th would be 2,105)
        String transcript = IntStream.range(0, 10)
                .mapToObj(i -> String.format("(%02d:%02d) %s", i, 0, line(i, 350)))
                .collect(Collectors.joining("\n"));

        List<TranscriptChunkDraft> chunks = chunker.chunk(transcript);

        assertEquals(2, chunks.size());
        assertEquals(0, chunks.get(0).startSeconds());
        assertEquals(240, chunks.get(0).endSeconds());
        assertEquals(300, chunks.get(1).startSeconds());
        assertEquals(540, chunks.get(1).endSeconds());
        assertEquals(1, chunks.get(1).index());
        assertTrue(chunks.get(0).text().length() <= 2000);
    }

    @Test
    void aSingleLineLongerThanTheLimitIsKeptWhole() {
        List<TranscriptChunkDraft> chunks = chunker.chunk("(00:00) " + line(0, 2500) + "\n(00:50) short");

        assertEquals(2, chunks.size());
        assertEquals(2500, chunks.get(0).text().length());
        assertEquals(50, chunks.get(1).startSeconds());
    }

    @Test
    void nextChunkStartsWithTheTailOfThePreviousSnappedToAWord() {
        String first = "(00:00) " + "alpha ".repeat(330).trim();   // 1,979 characters
        String second = "(00:40) " + "omega ".repeat(10).trim();
        List<TranscriptChunkDraft> chunks = chunker.chunk(first + "\n" + second);

        assertEquals(2, chunks.size());
        String text = chunks.get(1).text();
        assertTrue(text.endsWith("omega omega"), text);
        String overlap = text.substring(0, text.indexOf("omega")).trim();
        assertTrue(overlap.length() <= 200 && overlap.length() >= 180, "overlap length " + overlap.length());
        assertTrue(overlap.startsWith("alpha"), "starts on a word boundary: " + overlap);
        assertFalse(overlap.contains("  "));
        assertEquals(40, chunks.get(1).startSeconds(), "the overlap does not move the start");
    }

    private static String line(int seed, int length) {
        StringBuilder sb = new StringBuilder();
        while (sb.length() < length) {
            sb.append("w").append(seed).append(' ');
        }
        return sb.substring(0, length - 1) + ".";
    }
}
