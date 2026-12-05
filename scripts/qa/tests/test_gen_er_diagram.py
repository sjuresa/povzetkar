"""Unit tests for scripts/qa/gen-er-diagram.py (POV-231)."""

from __future__ import annotations

import io
import random
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from _loader import load_qa_script

gen = load_qa_script("gen_er_diagram", "gen-er-diagram.py")

# Tagged rows as psql -A -t -F '\t' prints them for the three catalogue queries.
FIXTURE_ROWS = [
    # users: sole PK, unique e-mail via a unique index
    "C\tusers\tid\tint8\tt\t1",
    "C\tusers\temail\tvarchar\tt\t2",
    # topics: non-null FK to users, nullable FK to topics (self reference)
    "C\ttopics\tid\tint8\tt\t1",
    "C\ttopics\tuser_id\tint8\tt\t2",
    "C\ttopics\tparent_id\tint8\tf\t3",
    # summaries: unique non-null FK (one-to-one), vector + enum types, a column with attnum >= 10
    "C\tsummaries\tid\tint8\tt\t1",
    "C\tsummaries\ttopic_id\tint8\tt\t2",
    "C\tsummaries\tembedding\tvector\tf\t3",
    "C\tsummaries\tstatus\tprocessing_status_enum\tt\t10",
    "C\tsummaries\tcreated_at\ttimestamptz\tt\t9",
    # onboarding: the FK is the sole PK column
    "C\tonboarding\tuser_id\tint8\tt\t1",
    # join table with a composite PK
    "C\ttopic_users\ttopic_id\tint8\tt\t1",
    "C\ttopic_users\tuser_id\tint8\tt\t2",
    # Flyway's own table
    "C\tflyway_schema_history\tinstalled_rank\tint4\tt\t1",
    "K\tusers\tp\tid\t\t\t",
    "K\ttopics\tp\tid\t\t\t",
    "K\ttopics\tf\tuser_id\tpublic\tusers\tid",
    "K\ttopics\tf\tparent_id\tpublic\ttopics\tid",
    "K\tsummaries\tp\tid\t\t\t",
    "K\tsummaries\tu\ttopic_id\t\t\t",
    "K\tsummaries\tf\ttopic_id\tpublic\ttopics\tid",
    "K\tonboarding\tp\tuser_id\t\t\t",
    "K\tonboarding\tf\tuser_id\tpublic\tusers\tid",
    "K\ttopic_users\tp\ttopic_id,user_id\t\t\t",
    "K\ttopic_users\tf\ttopic_id\tpublic\ttopics\tid",
    "K\ttopic_users\tf\tuser_id\tpublic\tusers\tid",
    "K\tflyway_schema_history\tp\tinstalled_rank\t\t\t",
    "U\tusers\temail",
]

EXPECTED_BODY = """```mermaid
erDiagram
    onboarding {
        int8 user_id PK, FK
    }
    summaries {
        int8 id PK
        int8 topic_id FK, UK
        vector embedding
        timestamptz created_at
        processing_status_enum status
    }
    topic_users {
        int8 topic_id PK, FK
        int8 user_id PK, FK
    }
    topics {
        int8 id PK
        int8 user_id FK
        int8 parent_id FK
    }
    users {
        int8 id PK
        varchar email UK
    }
    users ||--o| onboarding : "user_id"
    topics ||--o| summaries : "topic_id"
    topics ||--o{ topic_users : "topic_id"
    users ||--o{ topic_users : "user_id"
    topics |o--o{ topics : "parent_id"
    users ||--o{ topics : "user_id"
```
"""


def fixture_text(rows: list[str] | None = None) -> str:
    return "\n".join(FIXTURE_ROWS if rows is None else rows) + "\n"


class RenderTests(unittest.TestCase):
    def test_render_fixture_exactly(self) -> None:
        rendered = gen.render_mermaid(gen.parse_catalog(fixture_text()))
        self.assertTrue(rendered.startswith(gen.HEADER))
        self.assertEqual(rendered[len(gen.HEADER):], EXPECTED_BODY)

    def test_flyway_history_excluded(self) -> None:
        schema = gen.parse_catalog(fixture_text())
        self.assertNotIn("flyway_schema_history", schema.tables)
        self.assertNotIn("flyway_schema_history", gen.render_mermaid(schema))

    def test_shuffled_rows_give_identical_lf_output(self) -> None:
        expected = gen.render_mermaid(gen.parse_catalog(fixture_text()))
        rows = list(FIXTURE_ROWS)
        for seed in range(5):
            random.Random(seed).shuffle(rows)
            self.assertEqual(gen.render_mermaid(gen.parse_catalog(fixture_text(rows))), expected)
        self.assertNotIn("\r", expected)
        self.assertTrue(expected.endswith("```\n"))

    def test_same_column_fks_to_different_parents_sort_by_parent(self) -> None:
        a = "K\ttopics\tf\tuser_id\tpublic\taccounts\tid"
        b = "K\ttopics\tf\tuser_id\tpublic\tusers\tid"
        base = [row for row in FIXTURE_ROWS if row != b]
        first = gen.render_mermaid(gen.parse_catalog(fixture_text(base + [a, b])))
        second = gen.render_mermaid(gen.parse_catalog(fixture_text(base + [b, a])))
        self.assertEqual(first, second)
        self.assertLess(
            first.index('accounts ||--o{ topics : "user_id"'), first.index('users ||--o{ topics : "user_id"')
        )

    def test_crlf_psql_output_is_parsed(self) -> None:
        text = fixture_text().replace("\n", "\r\n")
        self.assertEqual(
            gen.render_mermaid(gen.parse_catalog(text)),
            gen.render_mermaid(gen.parse_catalog(fixture_text())),
        )

    def test_composite_foreign_key_is_rejected(self) -> None:
        rows = FIXTURE_ROWS + ["K\ttopic_users\tf\ttopic_id,user_id\tpublic\tpairs\ta,b"]
        with self.assertRaises(gen.UnsupportedSchemaError):
            gen.parse_catalog(fixture_text(rows))

    def test_foreign_key_outside_public_is_rejected(self) -> None:
        rows = FIXTURE_ROWS + ["K\ttopics\tf\tuser_id\tauth\taccounts\tid"]
        with self.assertRaises(gen.UnsupportedSchemaError):
            gen.parse_catalog(fixture_text(rows))

    def test_unexpected_row_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            gen.parse_catalog("X\tsomething\n")


class CommandTests(unittest.TestCase):
    ENV = {
        "PGHOST": "localhost",
        "PGPORT": "5433",
        "PGUSER": "someone",
        "PGPASSWORD": "s3cret-value",
        "PGDATABASE": "somedb",
    }

    def test_container_forwards_names_only(self) -> None:
        cmd = gen.build_psql_command(gen.SQL_STATEMENTS, "povzetkar-db-test", self.ENV)
        self.assertEqual(cmd[:2], ["docker", "exec"])
        self.assertNotIn("-i", cmd[: cmd.index("psql")])
        for name in ("PGUSER", "PGPASSWORD", "PGDATABASE"):
            self.assertIn(name, cmd)
        for name in ("PGHOST", "PGPORT"):
            self.assertNotIn(name, cmd)
        for value in self.ENV.values():
            self.assertFalse(any(value in arg for arg in cmd), value)
        self.assertEqual(cmd[cmd.index("psql") - 1], "povzetkar-db-test")

    def test_container_skips_unset_variables(self) -> None:
        cmd = gen.build_psql_command(gen.SQL_STATEMENTS, "db", {"PGUSER": "u"})
        self.assertEqual(cmd[: cmd.index("psql")], ["docker", "exec", "-e", "PGUSER", "db"])

    def test_host_psql_has_no_docker_or_env(self) -> None:
        cmd = gen.build_psql_command(gen.SQL_STATEMENTS, None, self.ENV)
        self.assertEqual(cmd[0], "psql")
        self.assertNotIn("-e", cmd)
        self.assertIn("-X", cmd)
        self.assertEqual(cmd.count("-c"), 3)


class MainTests(unittest.TestCase):
    def run_main(self, argv: list[str], runner) -> tuple[int, str, str]:
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = gen.main(argv, environ={}, runner=runner)
        return code, out.getvalue(), err.getvalue()

    @staticmethod
    def fixture_runner(_cmd) -> str:
        return fixture_text()

    def test_write_then_check(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "er.md"
            code, _, _ = self.run_main(["--output", str(target)], self.fixture_runner)
            self.assertEqual(code, 0)
            self.assertNotIn(b"\r\n", target.read_bytes())
            code, out, _ = self.run_main(["--output", str(target), "--check"], self.fixture_runner)
            self.assertEqual(code, 0)
            self.assertIn("up to date", out)

    def test_check_reports_stale_file_with_diff(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "er.md"
            self.run_main(["--output", str(target)], self.fixture_runner)
            stale = target.read_text(encoding="utf-8").replace("        varchar email UK\n", "")
            target.write_text(stale, encoding="utf-8", newline="\n")
            code, out, err = self.run_main(["--output", str(target), "--check"], self.fixture_runner)
            self.assertEqual(code, 1)
            self.assertIn("+        varchar email UK", out)
            self.assertIn("DRIFT", err)

    def test_check_missing_file(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            code, out, _ = self.run_main(
                ["--output", str(Path(tmp) / "absent.md"), "--check"], self.fixture_runner
            )
            self.assertEqual(code, 1)
            self.assertIn("does not exist", out)

    def test_psql_failure_returns_2(self) -> None:
        def failing(_cmd) -> str:
            raise gen.PsqlError("psql exited with 2: could not connect")

        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "er.md"
            code, _, err = self.run_main(["--output", str(target), "--check"], failing)
            self.assertEqual(code, 2)
            self.assertIn("could not connect", err)
            self.assertFalse(target.exists())

    def test_composite_fk_returns_2(self) -> None:
        def runner(_cmd) -> str:
            return fixture_text(FIXTURE_ROWS + ["K\ttopic_users\tf\ttopic_id,user_id\tpublic\tpairs\ta,b"])

        code, _, err = self.run_main(["--check"], runner)
        self.assertEqual(code, 2)
        self.assertIn("composite foreign key", err)

    def test_unreadable_file_in_check_returns_2(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "er.md"
            target.write_bytes(bytes([0xFF, 0xFE]) + b" not utf-8 " + bytes([0x80]))
            code, _, err = self.run_main(["--output", str(target), "--check"], self.fixture_runner)
            self.assertEqual(code, 2)
            self.assertIn("ERROR", err)

    def test_output_is_a_directory_returns_2(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            code, _, err = self.run_main(["--output", tmp], self.fixture_runner)
            self.assertEqual(code, 2)
            self.assertIn("ERROR", err)

    def test_queries_skip_partitions(self) -> None:
        for sql in gen.SQL_STATEMENTS:
            self.assertIn("NOT c.relispartition", sql)

    def test_bad_argument_returns_2(self) -> None:
        code, _, _ = self.run_main(["--no-such-flag"], self.fixture_runner)
        self.assertEqual(code, 2)

    def test_main_leaves_caller_streams_unchanged(self) -> None:
        out = io.TextIOWrapper(io.BytesIO(), encoding="cp1252")
        err = io.TextIOWrapper(io.BytesIO(), encoding="cp1252")
        with tempfile.TemporaryDirectory() as tmp, redirect_stdout(out), redirect_stderr(err):
            code = gen.main(["--output", str(Path(tmp) / "er.md")], environ={}, runner=self.fixture_runner)
        self.assertEqual(code, 0)
        self.assertEqual(out.encoding, "cp1252")
        self.assertEqual(err.encoding, "cp1252")


if __name__ == "__main__":
    unittest.main()
