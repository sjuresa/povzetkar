"""Unit tests for scripts/qa/search-quality.py (POV-254)."""

from __future__ import annotations

import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

from _loader import load_qa_script

sq = load_qa_script("search_quality", "search-quality.py")


def hit(item_id, overview="overview", passages=None):
    return {"contentItemId": item_id, "summaryOverview": overview, "passages": passages or []}


def passage(start, text):
    return {"text": text, "startSeconds": start, "url": f"u&t={start}s", "score": 0.5}


SNAPSHOT = {"summaries": [1, 2, 3, 4, 5, 6, 7], "transcripts": [1, 2, 3, 4, 5, 6, 7]}


class ParseTimeTest(unittest.TestCase):
    def test_minutes_and_hours(self):
        self.assertEqual(sq.parse_time("04:33"), 273)
        self.assertEqual(sq.parse_time("0:56"), 56)
        self.assertEqual(sq.parse_time("1:02:03"), 3723)

    def test_rejects_garbage(self):
        with self.assertRaises(ValueError):
            sq.parse_time("4m33")


class BuildRequestTest(unittest.TestCase):
    def test_key_only_in_header(self):
        req = sq.build_request("https://example.test/api/v1", "secret-key", "a b", 20, "2026-12-22")
        self.assertNotIn("secret-key", req.full_url)
        self.assertEqual(req.get_header("X-api-key"), "secret-key")
        self.assertIn("q=a+b", req.full_url)
        self.assertIn("limit=20", req.full_url)
        self.assertIn("publishedTo=2026-12-22", req.full_url)

    def test_run_output_never_contains_the_key(self):
        queries = {"publishedTo": "2026-12-22", "detail": [{"id": "q1", "query": "x"}]}
        with tempfile.TemporaryDirectory() as tmp:
            qfile = Path(tmp, "q.json")
            qfile.write_text(json.dumps(queries), encoding="utf-8")
            out = Path(tmp, "out.json")
            fake = mock.MagicMock(return_value=[hit(1)])
            with mock.patch.dict("os.environ", {"POVZETKAR_API_KEY": "secret-key"}), \
                    mock.patch.object(sq, "fetch_hits", fake):
                buf = io.StringIO()
                with redirect_stdout(buf):
                    code = sq.main(["run", "--queries", str(qfile), "--set", "detail", "--out", str(out),
                                    "--base-url", "https://example.test/api/v1"])
            self.assertEqual(code, 0)
            self.assertNotIn("secret-key", out.read_text(encoding="utf-8"))
            self.assertNotIn("secret-key", buf.getvalue())

    def test_run_without_key_fails(self):
        with mock.patch.dict("os.environ", {}, clear=True):
            with self.assertRaises(SystemExit):
                sq.main(["run", "--queries", "q.json", "--set", "detail", "--out", "o.json"])


class TopHitsTest(unittest.TestCase):
    def test_drops_hits_added_after_the_baseline_and_moves_up(self):
        snapshot = {"summaries": [1, 2, 3, 4, 5, 6], "transcripts": [1]}
        hits = [hit(9), hit(1), hit(2, passages=[passage(0, "t")]), hit(3), hit(4), hit(5), hit(6)]
        # 9: summary added after the baseline; 2: passages but no transcript at baseline
        self.assertEqual([h["contentItemId"] for h in sq.top_hits(hits, snapshot)], [1, 3, 4, 5, 6])

    def test_video_without_summary_counts_only_through_its_transcript(self):
        snapshot = {"summaries": [], "transcripts": [7]}
        self.assertEqual([h["contentItemId"] for h in sq.top_hits([hit(7, overview=None, passages=[passage(0, "t")])],
                                                                   snapshot)], [7])


class PassageMatchTest(unittest.TestCase):
    CHUNKS = [
        {"content_item_id": 1, "start_seconds": 200, "end_seconds": 273, "text": "first chunk"},
        {"content_item_id": 1, "start_seconds": 273, "end_seconds": 340, "text": "second chunk"},
    ]

    def test_target_on_both_bounds_is_inside(self):
        index = sq.index_chunks(self.CHUNKS)
        self.assertTrue(sq.passage_covers(index, 1, passage(200, "first chunk"), 200))
        self.assertTrue(sq.passage_covers(index, 1, passage(200, "first chunk"), 273))
        self.assertFalse(sq.passage_covers(index, 1, passage(200, "first chunk"), 274))
        self.assertFalse(sq.passage_covers(index, 1, passage(273, "second chunk"), 272))

    def test_unmatched_passage_is_an_error_not_a_miss(self):
        index = sq.index_chunks(self.CHUNKS)
        with self.assertRaises(sq.UnmatchedPassageError):
            sq.passage_covers(index, 1, passage(200, "other text"), 210)


class ScoreDetailTest(unittest.TestCase):
    def test_recall_and_passage_share(self):
        queries = [
            {"id": "q1", "contentItemId": 1, "targetTime": "03:30"},
            {"id": "q2", "contentItemId": 2, "targetTime": "00:10"},
            {"id": "q3", "contentItemId": 8, "targetTime": "00:10"},
        ]
        runs = {
            "q1": [hit(1, passages=[passage(200, "first chunk")])],
            "q2": [hit(2, passages=[passage(100, "late chunk")])],
            "q3": [hit(1)],
        }
        chunks = [
            {"content_item_id": 1, "start_seconds": 200, "end_seconds": 273, "text": "first chunk"},
            {"content_item_id": 2, "start_seconds": 100, "end_seconds": 150, "text": "late chunk"},
        ]
        result = sq.score_detail(queries, runs, SNAPSHOT, sq.index_chunks(chunks))
        self.assertEqual(result["recall_at_5"], (2, 3))
        self.assertEqual(result["passage_hits"], (1, 3))
        self.assertEqual(result["per_query"]["q3"]["rank"], None)

    def test_without_chunk_export_passages_are_not_scored(self):
        queries = [{"id": "q1", "contentItemId": 1, "targetTime": "03:30"}]
        result = sq.score_detail(queries, {"q1": [hit(1)]}, SNAPSHOT, None)
        self.assertEqual(result["recall_at_5"], (1, 1))
        self.assertIsNone(result["passage_hits"])


class ScoreRegressionTest(unittest.TestCase):
    def test_counts_worse_hits_against_baseline_with_judgments(self):
        baseline = {"A2": [hit(1), hit(2), hit(3), hit(4), hit(5)]}
        current = {"A2": [hit(1), hit(6), hit(3), hit(4), hit(7)]}
        judgments = {"A2": {"1": True, "2": True, "3": True, "4": True, "5": True, "6": True, "7": False}}
        result = sq.score_regression(["A2"], baseline, current, SNAPSHOT | {"summaries": [1, 2, 3, 4, 5, 6, 7]},
                                     judgments)
        self.assertEqual(result["per_query"]["A2"]["baseline_relevant"], 5)
        self.assertEqual(result["per_query"]["A2"]["current_relevant"], 4)
        self.assertEqual(result["worse"], 1)
        self.assertEqual(result["unjudged"], [])

    def test_lists_unjudged_hits(self):
        result = sq.score_regression(["A2"], {"A2": [hit(1)]}, {"A2": [hit(2)]}, SNAPSHOT, {"A2": {"1": True}})
        self.assertEqual(result["unjudged"], [("A2", 2)])
        self.assertIsNone(result["worse"])


if __name__ == "__main__":
    unittest.main()
