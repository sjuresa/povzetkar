-- POV-242 (ADR-0014): resize summaries.embedding from 1536 to 768 for local embeddinggemma
-- and add HNSW cosine-distance index + partial index for the catch-up queue.
-- Safe on existing databases: no code wrote to summaries.embedding before POV-242 (all rows NULL).
ALTER TABLE summaries ALTER COLUMN embedding TYPE vector(768);

CREATE INDEX idx_summaries_embedding_hnsw
    ON summaries USING hnsw (embedding vector_cosine_ops)
    WITH (m = 16, ef_construction = 64);

CREATE INDEX idx_summaries_embedding_missing
    ON summaries (id DESC)
    WHERE embedding IS NULL;
