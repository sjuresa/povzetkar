-- POV-254 (ADR-0015): transcript passages with their embeddings, for search over summaries and passages.
-- Additive only: a new table, a nullable column and indexes; an older image ignores them.

CREATE TABLE transcript_chunks (
    id                 BIGSERIAL PRIMARY KEY,
    content_item_id    BIGINT  NOT NULL REFERENCES content_items (id) ON DELETE CASCADE,
    chunk_index        INT     NOT NULL,
    start_seconds      INT     NOT NULL,
    end_seconds        INT     NOT NULL,
    text               TEXT    NOT NULL,
    embedding          vector(768),
    -- failed embedding attempts; a chunk leaves the queue at 3 (TranscriptChunk.MAX_EMBEDDING_ATTEMPTS)
    embedding_attempts INT     NOT NULL DEFAULT 0,
    CONSTRAINT uc_transcript_chunks_item_index UNIQUE (content_item_id, chunk_index)
);

-- When the video's transcript was last split into chunks; NULL = to be chunked (also after a manual re-fetch).
ALTER TABLE content_items ADD COLUMN transcript_chunked_at TIMESTAMPTZ;

-- Embedding queue: newest video first; rejected chunks (3 attempts) are outside the index predicate.
CREATE INDEX idx_transcript_chunks_embedding_missing
    ON transcript_chunks (content_item_id DESC, chunk_index)
    WHERE embedding IS NULL AND embedding_attempts < 3;

-- Chunking queue: transcripts not yet chunked, newest first.
CREATE INDEX idx_content_items_transcript_unchunked
    ON content_items (id DESC)
    WHERE transcript IS NOT NULL AND transcript_chunked_at IS NULL;

-- No vector index: search uses an exact scan (ADR-0015, switch rule); the HNSW index comes with the switch.
