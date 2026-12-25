package com.povzetkar.quarkus.service.embedding;

import org.junit.jupiter.api.Test;

import static org.assertj.core.api.Assertions.assertThat;

class SummaryEmbeddingTextPreparerTest {

    private final SummaryEmbeddingTextPreparer preparer = new SummaryEmbeddingTextPreparer();

    @Test
    void formatsTheSearchQueryWithTheModelsTemplate() {
        assertThat(preparer.formatQuery("vector indexes")).isEqualTo("task: search result | query: vector indexes");
    }

    @Test
    void stripsDoubleBracketedTimestampLinksAndCommaSeparatedLists() {
        String raw = """
                Overview sentence about pgvector [[0:42](https://youtu.be/abc?t=42)].

                ### Key Takeaways
                - Supports HNSW indexes [[1:15](https://youtu.be/abc?t=75), [2:30](https://youtu.be/abc?t=150), [1:02:03](https://youtu.be/abc?t=3723)].
                - Keeps non-timestamp [API] tags intact [[4:00](https://youtu.be/abc?t=240)]!
                """;

        String cleaned = preparer.cleanSummaryText(raw);

        assertThat(cleaned).isEqualTo("""
                Overview sentence about pgvector.

                ### Key Takeaways
                - Supports HNSW indexes.
                - Keeps non-timestamp [API] tags intact!""");
        assertThat(cleaned).doesNotContain("[]").doesNotContain("()");
    }

    @Test
    void stripsParenthesizedAndBareTimestampLinks() {
        String raw = "First point ([2:10](https://youtu.be/x?t=130)), second point ([3:05](https://youtu.be/x?t=185), [1:10:00](https://youtu.be/x?t=4200)) and bare [0:15](https://youtu.be/x?t=15) plus [12:34:56](https://youtu.be/x?t=45296).";

        String cleaned = preparer.cleanSummaryText(raw);

        assertThat(cleaned).isEqualTo("First point, second point and bare plus.");
    }

    @Test
    void reducesRegularMarkdownLinksParenthesizedUrlsAndImagesToLabelText() {
        String raw = "See [Quarkus Hibernate Vector](https://quarkus.io/guides/hibernate-orm), [Foo](https://en.wikipedia.org/wiki/Foo_(bar)) and ![Architecture Diagram](https://example.com/arch.png) for details.";

        String cleaned = preparer.cleanSummaryText(raw);

        assertThat(cleaned).isEqualTo("See Quarkus Hibernate Vector, Foo and Architecture Diagram for details.");
    }

    @Test
    void normalizesWhitespaceAndBlankLinesWithoutAlteringNonTimestampPunctuationSpacing() {
        String raw = "  Line one\t\twith   spaces, ratio a : b and French quoi ?  \r\n\r\n\r\n\r\nSecond paragraph; end.  \n";

        String cleaned = preparer.cleanSummaryText(raw);

        assertThat(cleaned).isEqualTo("Line one with spaces, ratio a : b and French quoi ?\n\nSecond paragraph; end.");
    }

    @Test
    void handlesNullAndBlankInputsAndFormatsDocumentTemplate() {
        assertThat(preparer.cleanSummaryText(null)).isEmpty();
        assertThat(preparer.cleanSummaryText("   \n\t  ")).isEmpty();
        assertThat(preparer.formatDocument(null, null)).isEqualTo("title:  | text: ");
        assertThat(preparer.formatDocument("  Local Embeddings Deep Dive  ", "Summary [[0:10](https://youtu.be/a?t=10)]."))
                .isEqualTo("title: Local Embeddings Deep Dive | text: Summary.");
    }

    @Test
    void handlesVeryLongMarkdownUrlsAndLargeTimestampListsWithoutStackOverflow() {
        String longUrl = "https://example.com/" + "a".repeat(5_000) + "_(nested_(ok))";
        String withLongLink = "Read [Very Long Link](" + longUrl + ") carefully.";
        assertThat(preparer.cleanSummaryText(withLongLink)).isEqualTo("Read Very Long Link carefully.");

        StringBuilder manyTimestamps = new StringBuilder("Topic covered [");
        for (int i = 0; i < 1_500; i++) {
            if (i > 0) {
                manyTimestamps.append(", ");
            }
            manyTimestamps.append("[1:23](https://youtu.be/x?t=").append(i).append(')');
        }
        manyTimestamps.append("].");
        assertThat(preparer.cleanSummaryText(manyTimestamps.toString())).isEqualTo("Topic covered.");
    }

    @Test
    void handlesLargeRunsOfUnmatchedBracketsInLinearTimeAndPreservesFollowingLinks() {
        String prefix = "[".repeat(20_000);
        String input = prefix + "![Logo](https://example.com/logo.png) and [Docs](https://example.com/docs)";

        String cleaned = preparer.cleanSummaryText(input);

        assertThat(cleaned).isEqualTo(prefix + "Logo and Docs");
        assertThat(preparer.cleanSummaryText(prefix + "]")).isEqualTo(prefix + "]");
    }
}
