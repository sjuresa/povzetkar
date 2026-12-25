#!/usr/bin/env python3
"""Search quality runs and scoring for /api/v1/search (POV-254, acceptance criterion 4).

Query sets, raw hits, corpus snapshots, chunk exports and judgments are private data: keep them outside this
repository and pass their paths as arguments. This script holds no data.

  run    Run one query set against the search API and write the raw hits (JSON).
  score  Score raw hits: recall@5 per video and the share of queries whose target passage is returned (detail set),
         or the comparison with a baseline run (regression set).

The API key is read from an environment variable (default POVZETKAR_API_KEY) and sent only as the X-API-Key header.

A detail query's targetTime is the time marker of the target transcript line. A chunk's end_seconds is the time of its
last own line, so a passage covers the target when start_seconds <= targetTime <= end_seconds (acceptance criterion 4:
the target line lies between the passage's first and last line). A time inside a line, not at its marker, is not
supported. Lines that appear only in a chunk's leading overlap belong to the previous chunk.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

# scripts/ holds key_http.py, shared with the summary writer
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import key_http  # noqa: E402

TOP = 5
USER_AGENT = "search-quality/1.0"
_TIME = re.compile(r"^(?:(\d+):)?(\d{1,2}):(\d{2})$")


class UnmatchedPassageError(Exception):
    """A returned passage has no counterpart in the chunk export: the export is stale or incomplete."""


def parse_time(value: str) -> int:
    match = _TIME.match(value.strip())
    if not match:
        raise ValueError(f"not a time (M:SS or H:MM:SS): {value!r}")
    hours, minutes, seconds = match.groups()
    return int(hours or 0) * 3600 + int(minutes) * 60 + int(seconds)


def build_request(base_url: str, key: str, query: str, limit: int, published_to: str | None) -> urllib.request.Request:
    params = {"q": query, "limit": str(limit)}
    if published_to:
        params["publishedTo"] = published_to
    url = base_url.rstrip("/") + "/search?" + urllib.parse.urlencode(params)
    return urllib.request.Request(url, headers={"X-API-Key": key, "Accept": "application/json",
                                                "User-Agent": USER_AGENT})


def fetch_hits(request: urllib.request.Request) -> list[dict]:
    try:
        with key_http.open_without_redirects(request, timeout=60) as response:
            body = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        raise SystemExit(f"search failed: HTTP {e.code}") from None
    return body["data"] if isinstance(body, dict) and "data" in body else body


def _load(path: str):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _ids(values) -> set[int]:
    return {int(v) for v in values}


def top_hits(hits: list[dict], snapshot: dict, top: int = TOP) -> list[dict]:
    """The first `top` hits after dropping those whose summary or transcript was added after the baseline."""
    summaries, transcripts = _ids(snapshot["summaries"]), _ids(snapshot["transcripts"])
    kept = []
    for h in hits:
        item = int(h["contentItemId"])
        if h.get("summaryOverview") is not None and item not in summaries:
            continue
        if h.get("passages") and item not in transcripts:
            continue
        kept.append(h)
    return kept[:top]


def index_chunks(chunks: list[dict]) -> dict[tuple[int, int], list[dict]]:
    index: dict[tuple[int, int], list[dict]] = {}
    for c in chunks:
        index.setdefault((int(c["content_item_id"]), int(c["start_seconds"])), []).append(c)
    return index


def passage_covers(index: dict, item_id: int, passage: dict, target_seconds: int) -> bool:
    candidates = index.get((int(item_id), int(passage["startSeconds"])), [])
    text = passage["text"].strip()
    for c in candidates:
        if c["text"].strip() == text:
            return int(c["start_seconds"]) <= target_seconds <= int(c["end_seconds"])
    raise UnmatchedPassageError(f"item {item_id}, startSeconds {passage['startSeconds']}")


def score_detail(queries: list[dict], runs: dict[str, list[dict]], snapshot: dict, chunk_index: dict | None) -> dict:
    per_query, found, passage_found = {}, 0, 0
    for q in queries:
        target = int(q["contentItemId"])
        top = top_hits(runs.get(q["id"], []), snapshot)
        rank = next((i + 1 for i, h in enumerate(top) if int(h["contentItemId"]) == target), None)
        covered = None
        if rank is not None:
            found += 1
            if chunk_index is not None:
                seconds = parse_time(q["targetTime"])
                covered = any(passage_covers(chunk_index, target, p, seconds) for p in top[rank - 1].get("passages", []))
                passage_found += covered
        per_query[q["id"]] = {"rank": rank, "passage": covered}
    return {
        "recall_at_5": (found, len(queries)),
        "passage_hits": (passage_found, len(queries)) if chunk_index is not None else None,
        "per_query": per_query,
    }


def score_regression(query_ids: list[str], baseline: dict, current: dict, snapshot: dict, judgments: dict) -> dict:
    per_query, unjudged, worse = {}, [], 0
    for qid in query_ids:
        verdicts = judgments.get(qid, {})
        base = [int(h["contentItemId"]) for h in top_hits(baseline.get(qid, []), snapshot)]
        cur = [int(h["contentItemId"]) for h in top_hits(current.get(qid, []), snapshot)]
        unjudged += [(qid, i) for i in dict.fromkeys(base + cur) if str(i) not in verdicts]
        base_rel = sum(bool(verdicts.get(str(i))) for i in base)
        cur_rel = sum(bool(verdicts.get(str(i))) for i in cur)
        worse += max(0, base_rel - cur_rel)
        per_query[qid] = {"baseline": base, "current": cur, "baseline_relevant": base_rel, "current_relevant": cur_rel}
    return {"per_query": per_query, "unjudged": unjudged, "worse": None if unjudged else worse}


def _runs(path: str) -> dict[str, list[dict]]:
    return {r["id"]: r["hits"] for r in _load(path)}


def cmd_run(args) -> int:
    key = os.environ.get(args.key_env)
    if not key:
        raise SystemExit(f"environment variable {args.key_env} is not set")
    data = _load(args.queries)
    published_to = data.get("publishedTo")
    results = []
    for q in data[args.set]:
        hits = fetch_hits(build_request(args.base_url, key, q["query"], args.limit, published_to))
        results.append({"id": q["id"], "query": q["query"], "publishedTo": published_to, "limit": args.limit,
                        "hits": hits})
        print(f"{q['id']}: {len(hits)} hits")
    Path(args.out).write_text(json.dumps(results, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"wrote {len(results)} queries to {args.out}")
    return 0


def cmd_score(args) -> int:
    data = _load(args.queries)
    snapshot = _load(args.snapshot)
    if args.set == "detail":
        chunk_index = index_chunks(_load(args.chunks)) if args.chunks else None
        result = score_detail(data["detail"], _runs(args.hits), snapshot, chunk_index)
        found, total = result["recall_at_5"]
        print(f"recall@5 per video: {found} of {total}")
        if result["passage_hits"] is not None:
            print(f"target passage among the returned three: {result['passage_hits'][0]} of {total}")
    else:
        if not args.baseline:
            raise SystemExit("--baseline is required for the regression set")
        ids = [q["id"] for q in data["regression"]]
        judgments = _load(args.judgments) if args.judgments else {}
        result = score_regression(ids, _runs(args.baseline), _runs(args.hits), snapshot, judgments)
        if result["unjudged"]:
            print("unjudged hits (query, contentItemId): " + ", ".join(f"{q}:{i}" for q, i in result["unjudged"]))
        else:
            print(f"worse hits against the baseline: {result['worse']} of {TOP * len(ids)}")
    print(json.dumps(result["per_query"], indent=1))
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    run = sub.add_parser("run", help="run a query set against the API")
    run.add_argument("--queries", required=True)
    run.add_argument("--set", choices=["detail", "regression"], required=True)
    run.add_argument("--out", required=True)
    run.add_argument("--base-url", default="http://localhost:8080/api/v1")
    run.add_argument("--limit", type=int, default=20)
    run.add_argument("--key-env", default="POVZETKAR_API_KEY")
    score = sub.add_parser("score", help="score raw hits")
    score.add_argument("--queries", required=True)
    score.add_argument("--set", choices=["detail", "regression"], required=True)
    score.add_argument("--hits", required=True)
    score.add_argument("--snapshot", required=True)
    score.add_argument("--chunks", help="chunk-span export (detail set, after the backfill)")
    score.add_argument("--baseline", help="baseline raw hits (regression set)")
    score.add_argument("--judgments", help="relevance judgments {queryId: {contentItemId: bool}} (regression set)")
    args = parser.parse_args(argv)
    if args.command == "run" and not os.environ.get(args.key_env):
        raise SystemExit(f"environment variable {args.key_env} is not set")
    return cmd_run(args) if args.command == "run" else cmd_score(args)


if __name__ == "__main__":
    sys.exit(main())
