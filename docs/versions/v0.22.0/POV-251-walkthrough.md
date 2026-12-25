# POV-251 Walkthrough — Spike: compare embedding providers (Gemini, Voyage AI, local) for POV-242

**Task:** POV-251 (Task, Normal, Blocks POV-242) · **Branch:** `POV-251` → `v0.22.0` · **Date:** 2026-12-17

## 1. What was done

Empirically evaluated six embedding models across three provider categories (Gemini API, Voyage AI, and local Ollama in Docker CPU-only and native host modes) and three YouTube metadata/cleaning utilities on a read-only sample exported from production into gitignored `agent_logs/pov-251-spike/`. No application code, database migrations, or compose files were changed.

### Evaluation corpus & protocol

- **Sample (gitignored locally):** 80 real summaries stratified across 80 distinct channels (excluding the 2–14 December short-lite window noted in POV-248; cleaned length: min 2,312, mean 5,422, max 21,183 chars; 6/80 = 7.5% exceed 8,000 chars) plus full transcripts for 8 longer videos (15–45 min, 106 raw chunks at mean 2,004 chars with ~200-char overlap).
- **Fixed input preparation (identical across all 6 models):**
  - *Summaries:* `title + "\n\n" + summary_text` with timestamp links `[M:SS](url…)` / `[H:MM:SS](url…)` stripped and other Markdown links reduced to link text.
  - *Transcripts:* `TimeTextFormatter` lines grouped into ~2,000-char chunks with ~200-char overlap, first line's `(mm:ss)` stored as `start_seconds`, inline `(mm:ss)` and `[Music]`/`[Applause]` tags stripped, prefixed with `Video: <title>\n\n`.
- **Pre-labelled query set (authored and PO-approved at Checkpoint A before any retrieval run):** 15 English (`en01`–`en15`) + 15 Slovenian cross-lingual (`sl01`–`sl15`) summary queries, plus 13 transcript detail queries (`tr01`–`tr13`) spanning all 8 chunked videos (matched by `video_id` + `target_seconds ± 30 s`).
- **Per-model retrieval modes & parameters:**
  - `gemini-embedding-2` (`1536`, `v1` REST `:batchEmbedContents` / `:embedContent`): `outputDimensionality=1536`, `taskType="RETRIEVAL_DOCUMENT"` vs. `"RETRIEVAL_QUERY"` (both confirmed accepted on `v1`).
  - `voyage-4` & `voyage-4-lite` (`1024`, `https://api.voyageai.com/v1/embeddings`): `output_dimension=1024`, `input_type="document"` vs. `"query"`.
  - `embeddinggemma` (`768`, Ollama `/api/embed`, `truncate=true`): document `title: <title> | text: <body>`, query `task: search result | query: <query>`.
  - `qwen3-embedding:0.6b` (`1024`, Ollama `/api/embed`, `truncate=true`): raw document text, query `Instruct: Given a web search query, retrieve relevant passages that answer the query\nQuery: <query>`.
  - `bge-m3` (`1024`, Ollama `/api/embed`, `truncate=true`): symmetric raw text per model documentation.
- **L2 normalisation check:** all six models — including `gemini-embedding-2` at 1536 dimensions — returned already L2-normalised unit vectors (`norm = 1.000000`, no client-side re-normalisation needed).

### Embedding provider results

| Model (mode) | Dim | EN R@5 | EN MRR@5 | SI R@5 | SI MRR@5 | Cosine margin | TR Raw R@5 / MRR@5 | TR SB MRR@5* | Query p50 | Doc (ms/sum) |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | :---: | ---: | ---: | ---: |
| **`embeddinggemma`** (Docker CPU / Native†) | 768 | **100.0%** | **1.0000** | **100.0%** | **1.0000** | 0.4611 | **100.0%** / **0.9000** | 0.8615 | **36.9 / 27.5 ms** | 605.5 / 505.1 ms |
| **`gemini-embedding-2`** (`v1`) | 1536 | **100.0%** | **1.0000** | **100.0%** | **1.0000** | 0.2341 | **100.0%** / 0.7692 | 0.7077 | 785.7 ms | **158.6 ms** |
| **`voyage-4`** | 1024 | **100.0%** | **1.0000** | **100.0%** | **1.0000** | **0.5247** | 92.3% / 0.7949 | 0.7718 | 643.9 ms | 409.6 ms |
| **`voyage-4-lite`** | 1024 | **100.0%** | **1.0000** | **100.0%** | 0.9556 | 0.4940 | 92.3% / 0.7718 | 0.7333 | 569.0 ms | 267.7 ms |
| **`bge-m3`** (Docker CPU / Native†) | 1024 | **100.0%** | 0.9667 | **100.0%** | **1.0000** | 0.3279 | 92.3% / 0.7885 | 0.7692 | 62.4 / 49.9 ms | 2,303.5 / 2,118.6 ms |
| **`qwen3-embedding:0.6b`** (Docker CPU / Native†) | 1024 | **100.0%** | **1.0000** | 100.0% / 93.3% | 0.9022 / 0.8889 | 0.4723 | 84.6% / 0.7308 | 0.7308 | 125.4 / 126.5 ms | 3,338.1 / 3,421.1 ms |

*\*TR SB MRR@5 drop across all five affected models (`embeddinggemma`, `gemini-embedding-2`, `voyage-4`, `voyage-4-lite`, `bge-m3`) was traced to a single query (`tr06`) — all other 12/13 queries had identical rank — caused by a 5-second evaluator window artifact after removing an earlier sponsor segment shifted the target line (`525 s`) out of `560 ± 30 s` (`embeddinggemma` actually ranked that shifted chunk #1 with higher cosine similarity, `0.6084` vs. `0.5872`). Net SponsorBlock impact on transcript retrieval is neutral across all six models.*
*†Native Ollama (`0.40.23`) ran with `size_vram = 0 MB` in `/api/ps` (host CPU fallback without Vulkan offload flag): faster than Docker CPU for `embeddinggemma` (~17–25%) and `bge-m3` (~8–20%), and on par for `qwen3-embedding:0.6b` (the two SI values on `qwen3-embedding:0.6b` are Docker CPU vs. native CPU: a single borderline query `sl06` shifted from rank 5 to >5 due to runtime floating-point differences). Docker CPU footprint: `embeddinggemma` 661 MB model / ~3.1 GiB RAM peak during batched backfill; `bge-m3` 1,186 MB / ~4.0 GiB; `qwen3-embedding:0.6b` 1,180 MB / ~1.9 GiB.*

- **Qualitative check (5 summary → summary nearest-neighbour seeds across quantum/crypto, Java routing, nutrition/health, physics, and AI coding):** all top three models surfaced strongly coherent neighbours on multi-video clusters (e.g. post-quantum crypto, AI coding, health); `gemini-embedding-2` had the cleanest top-3 coherence on the health seed, while `embeddinggemma` and `voyage-4` matched closely across all topical clusters and `qwen3-embedding:0.6b` produced off-topic neighbours on the health seed.

### Quotas, data terms & full-corpus projections

Scaled to an illustrative corpus of ~6,100 summaries (~6.4M tokens), a ~15× future transcript corpus (~92,000 chunks, ~43.6M tokens), and ~8,100 new summaries/year (~8.4M tokens/year):

- **Ollama (`embeddinggemma`, 768 dim):** \$0 cost, zero rate limits, 100% local (no third-party data transfer), ~1.0 h summary backfill in CPU-only Docker (~0.86 h native CPU), ~5.4–7.3 h for 15× transcripts, half the `pgvector` HNSW storage/RAM of 1536 dim. Trade-offs: dedicated `ollama` service (in-stack container or private-LAN host; ~661 MB model size, ~3.1 GiB observed RAM peak during batched backfill in Docker CPU, or ~4.4 s cold load after idle unload with `OLLAMA_KEEP_ALIVE`), `ALTER COLUMN` to `vector(768)` (column is currently empty), and 2,048-token context window (truncates the tail of ~7.5% longest summaries >8k chars; 4× larger than needed for ~2,000-char transcript/article/book chunks).
- **Gemini (`gemini-embedding-2`, 1536 dim, `v1`):** separate free-tier quota row verified in Google AI Studio (**100 RPM / 30,000 TPM / 1,000 RPD** — independent of `gemini-3.8-flash`). Batches of 20 summaries (~27k tokens) hit `429` on back-to-back calls against the 30k TPM cap; pacing batches under ~14k tokens ran cleanly with zero `429`s. Free-tier backfill: ~3.5 h for summaries (~24 h for 15× transcripts). Paid tier (\$0.20/1M standard, \$0.10/1M batch): ~\$1.27/\$0.64 for summaries, ~\$8.73/\$4.36 for 15× transcripts. Zero extra runtime service; ~786 ms p50 single-query latency.
- **Voyage AI (`voyage-4` / `voyage-4-lite`, 1024 dim):** 200M free tokens cover backfill + 15× transcripts + >15 years of summaries (paid: \$0.06/1M `voyage-4`, \$0.02/1M `voyage-4-lite`). However, without a payment method attached, free tier is throttled to **3 RPM and 10,000 TPM** (~10.6 h summary backfill, ~73 h for 15× transcripts) and — per Voyage AI's Terms of Service and Privacy Policy checked on 2026-12-17 — default terms grant a license to train on submitted content (Zero Data Retention requires adding a payment method and opting out in the dashboard).

### Recommendation for POV-242 P1 (Decision Rule)

1. **Recommended primary choice (PO-confirmed at Checkpoint B): `embeddinggemma` (768 dimensions, Ollama HTTP API)** — retrieval quality is tied across the top three models on the saturated 30-query summary set (100% EN + 100% SI, MRR@5 1.0000), and the transcript lead (100% vs. 92.3% R@5, 0.9000 vs. 0.7949 MRR@5) is within noise on `n = 13` (one query of 13). The PO decision therefore rests primarily on operational advantages: 17–28× lower single-query latency for local vs. network-bound cloud calls (~28–37 ms vs. 644–786 ms for interactive semantic search in POV-243), \$0 cost, zero cloud quota risk for future transcript embeddings (planned to be split from US-ING-008 in POV-242) and non-YouTube sources, 100% local privacy, and native `pgvector` HNSW compatibility (`768 <= 2000`, half the index footprint of 1536). Because Ollama exposes a plain HTTP REST API (`/api/embed`), the service URL is a single config key (either an in-stack Docker container or a private-network host).
2. **Cloud runner-up:** `gemini-embedding-2` (1536 dim, `v1`) — zero extra runtime service and 8K context window, at ~20× higher network-bound query latency (~786 ms) and external quota dependency.
3. **Local 8K fallback:** `bge-m3` (1024 dim, 8,192 tokens) if full-document >2K-token single-vector embedding is ever required locally.

### YouTube metadata & cleaning utilities (80-video sample)

- **Video descriptions (`videos.list` vs. `playlistItems.list` `snippet`, 4 YT API quota units):** 79 of 80 sampled videos were returned by `videos.list` (1 unavailable/deleted on YouTube); of those 79, **46.8%** (37/79) contain chapter timestamps and **92.4%** (73/79) contain external URLs (median length 1,572 chars, max 4,881). Comparing the two longest descriptions (4,881 and 4,708 chars) against `playlistItems.list("snippet")` returned **character-for-character identical** strings — showing no truncation on the two longest sampled items, so `YouTubeDataApiClient.java:79` already receives full descriptions at zero extra quota cost.
- **SponsorBlock (`sponsor`, `selfpromo`, `interaction`, `outro`):** **21.2%** of sampled videos covered (17/80, 38 segments: 16 sponsor, 14 selfpromo, 5 outro, 3 interaction) despite 54% of sampled videos being >14 days old (median age 16.7 days). Popular channels are tagged quickly, while smaller channels receive no segments at all. Across all 28 timestamped segments (clustered in those 17 covered videos), median submission lag was **3.15 h** after publish and **+1.87 h** after `summaries.created_at` (for context, Povzetkar's median summarisation lag across all 80 sampled videos is 3.04 h after publish; 6/28 = 21.4% of segments across 6/17 covered videos = 7.5% of all 80 videos arrived before `summaries.created_at`, and 22/28 = 78.6% arrived after). On the 8 transcript videos, 2/8 had segments (3.25% and 6.17% chars removed; **1.16%** overall), with neutral chunk-retrieval impact across all six models once the single `tr06` window artifact is accounted for.
- **DeArrow (`/api/branding`):** **5.0%** coverage (4/80 videos with non-original replacement titles, 0 locked).

All three utilities were recorded as empirically grounded entries in `docs/backlog/improvements.md`, alongside updates to `CHANGELOG.md`, `docs/versions/v0.22.0/retrospective.md`, and `docs/versions/v0.22.0/version.md`.

**Verification:**

- `python scripts/qa/validate-planning.py --current-version v0.22.0 --fail-on all`: passed (0 violations).
- `python scripts/qa/check-links.py`: passed (220 files, 0 broken links, 3 pre-existing historical anchor notes).
- Public-content sweep (`sweep-patterns.txt`, 28 patterns over added lines of `git diff v0.22.0`, per line and joined): 0 hits.
- `git status`: confirms only the 5 documentation/changelog files are modified/added and zero benchmark scripts, `.env.spike`, exported data, or raw outputs are tracked in git.

## 2. Planned vs. actual scope

- **As planned:** read-only export of 80 summaries + 8 transcripts, fixed input preparation, Checkpoint A PO-approved query set (15 EN + 15 SI + 13 transcript detail queries), all 6 embedding models across Gemini / Voyage AI / Ollama (Docker CPU + native host), all 3 YouTube utilities, Checkpoint B PO review, and repository close-out documentation + 3 backlog entries.
- **Out of scope (preserved):** `ADR-0014` (stays in POV-242), application code, migrations, compose changes, and committing local spike files.

## 3. Time delta

Estimate: 4 h. Actual active time measured up to pre-commit review Round 1: **2 h 26 min** (146 min; excluding the 16 h 39 min overnight PO wait logged as `[paused: PO]`, remaining review verification, and the post-push PR loop).

| Phase | Time (CET) | Minutes |
| :--- | :--- | ---: |
| Brainstorm, task definition & self-review (2.0–2.1) | 2026-12-16 21:29–21:54 | 25 |
| Definition cross-agent review (`claude` R1–R2 + `agy` fixes) | 2026-12-16 21:54–22:01 | 7 |
| Planning interview & plan self-review (2.2) | 2026-12-16 22:03–22:06; 12-17 14:45–14:54 | 12 |
| Phases 1–3 (export, prep, Checkpoint A, YouTube utilities) | 2026-12-17 14:54–15:11 | 17 |
| Phase 4 benchmark execution (`[wait: benchmark]`, all 6 models) | 2026-12-17 15:11–15:49 | 38 |
| Phase 5 evaluation & Checkpoint B review | 2026-12-17 15:49–16:28 | 39 |
| Phase 6 close-out docs & verification | 2026-12-17 16:28–16:33 | 5 |
| Pre-commit cross-agent review Round 1 (`claude`) | 2026-12-17 16:34–16:37 | 3 |
| **Total (measured through Round 1)** | | **146** |

## 4. Deviations

1. **Definition cross-agent review (`claude`, approved in round 2):** 4 `technical` findings (2 `medium`, 2 `low`), all fixed interactively (headless `agy` Author turn failed on denied `Bash`, known backlog issue) — added explicit Evaluation Protocol & decision rule, isolated Gemini sampling with hard stop on first `429`, read-only prod DB + Voyage AI terms check, and batched `videos.list` vs. `playlistItems.list` check.
2. **Plan cross-agent review skipped (PO-approved):** after a 2-round definition review and zero application-code changes, the PO confirmed skipping a separate cross-agent plan review.
3. **Voyage AI & Gemini free-tier TPM pacing:** initial batch-20 calls hit `429` against Voyage AI's unverified-billing cap (**3 RPM / 10,000 TPM**) and Gemini's **30,000 TPM** cap (on call #5). `run_embeddings.py` was updated with dynamic char-budget batching (<10K TPM for Voyage, <14K tokens for Gemini) and SponsorBlock chunk deduplication (reusing unchanged raw chunk vectors), completing all runs with zero further `429`s.
4. **Native Ollama CPU fallback:** native Windows Ollama `0.40.23` reported `size_vram = 0 MB` (host CPU fallback without Vulkan offload env flag); measurements are reported transparently as native CPU vs. Docker CPU.
5. **PO selection of local `embeddinggemma` (768 dim) at Checkpoint B:** based on the 17–28× lower local vs. cloud query latency (~28–37 ms vs. 644–786 ms), \$0 / zero-quota scalability for future non-YouTube sources (articles, Reddit, X, Discord, books), local privacy, and simple HTTP configurability (`ollama.base-url`).
6. **Pre-commit cross-agent review (2.5a, `claude` reviewer over `git diff v0.22.0`):** Round 1 raised 7 findings (1 `medium`, 6 `low`), all fixed interactively (`agy` headless Author hit the known denied `Bash` issue) — removed premature completion claim and future timestamp in §3/§4, verified `tr06` as the sole SponsorBlock rank change across all five affected models, added per-video clustering caveat (6/17 covered videos early), moderated the `n = 13` transcript lead, explained the `qwen3` Docker vs. native `sl06` boundary shift, and pointed `retrospective.md` to walkthrough §4 only. Round 2 verified F2–F7 and reopened F1 to remove an unlogged reference to a restarted attempt (removed before Round 3).

## 5. Traceability

N/A — research spike comparing embedding providers and YouTube preprocessing utilities with no application code or functional changes; no US/UC/TC.

**Design docs:** none — no migration, schema meaning, API convention, endpoint, UI/PBAC, NFR, or component/data-flow change.
