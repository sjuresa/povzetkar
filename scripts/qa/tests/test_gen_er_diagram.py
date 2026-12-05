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
    "C	users	id	bigint	t	1",
    "C	users	email	character varying(255)	t	2",
    # topics: non-null FK to users, nullable FK to topics (self reference), unique (user_id, name) constraint,
    # unique (name, parent_id) index
    "C	topics	id	bigint	t	1",
    "C	topics	user_id	bigint	t	2",
    "C	topics	parent_id	bigint	f	3",
    "C	topics	name	character varying(100)	t	4",
    # summaries: unique non-null FK (one-to-one), vector + enum + numeric types, a column with attnum >= 10
    "C	summaries	id	bigint	t	1",
    "C	summaries	topic_id	bigint	t	2",
    "C	summaries	embedding	vector(1536)	f	3",
    "C	summaries	score	numeric(3,2)	f	4",
    "C	summaries	status	processing_status_enum	t	10",
    "C	summaries	created_at	timestamp with time zone	t	9",
    # onboarding: the FK is the sole PK column
    "C	onboarding	user_id	bigint	t	1",
    # join table with a composite PK
    "C	topic_users	topic_id	bigint	t	1",
    "C	topic_users	user_id	bigint	t	2",
    # Flyway's own table
    "C	flyway_schema_history	installed_rank	integer	t	1",
    "K	users	p	id			",
    "K	topics	p	id			",
    "K	topics	f	user_id	public	users	id",
    "K	topics	f	parent_id	public	topics	id",
    "K	topics	u	user_id,name			",
    "K	summaries	p	id			",
    "K	summaries	u	topic_id			",
    "K	summaries	f	topic_id	public	topics	id",
    "K	onboarding	p	user_id			",
    "K	onboarding	f	user_id	public	users	id",
    "K	topic_users	p	topic_id,user_id			",
    "K	topic_users	f	topic_id	public	topics	id",
    "K	topic_users	f	user_id	public	users	id",
    "K	flyway_schema_history	p	installed_rank			",
    "U	users	email",
    "U	topics	name,parent_id",
]

EXPECTED_BODY = """```mermaid
erDiagram
    onboarding {
        bigint user_id PK, FK
    }
    summaries {
        bigint id PK
        bigint topic_id FK, UK "not null"
        vector(1536) embedding
        numeric(3_2) score
        timestamptz created_at "not null"
        processing_status_enum status "not null"
    }
    topic_users {
        bigint topic_id PK, FK
        bigint user_id PK, FK
    }
    topics {
        bigint id PK
        bigint user_id FK "not null; unique (user_id, name)"
        bigint parent_id FK "unique (name, parent_id)"
        varchar(100) name "not null; unique (name, parent_id); unique (user_id, name)"
    }
    users {
        bigint id PK
        varchar(255) email UK "not null"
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

    def _render_with(self, old: str, new: str) -> str:
        rows = [new if row == old else row for row in FIXTURE_ROWS]
        self.assertNotEqual(rows, FIXTURE_ROWS, old)
        return gen.render_mermaid(gen.parse_catalog(fixture_text(rows)))

    def test_type_modifier_change_changes_output(self) -> None:
        base = gen.render_mermaid(gen.parse_catalog(fixture_text()))
        for old, new in (
            ("C	summaries	embedding	vector(1536)	f	3", "C	summaries	embedding	vector(3072)	f	3"),
            ("C	users	email	character varying(255)	t	2", "C	users	email	character varying(320)	t	2"),
        ):
            self.assertNotEqual(self._render_with(old, new), base, new)

    def test_nullability_change_changes_output(self) -> None:
        base = gen.render_mermaid(gen.parse_catalog(fixture_text()))
        changed = self._render_with(
            "C	summaries	embedding	vector(1536)	f	3", "C	summaries	embedding	vector(1536)	t	3"
        )
        self.assertNotEqual(changed, base)
        self.assertIn('vector(1536) embedding "not null"', changed)

    def test_composite_unique_key_change_changes_output(self) -> None:
        base = gen.render_mermaid(gen.parse_catalog(fixture_text()))
        for old, new in (
            ("K	topics	u	user_id,name			", "K	topics	u	user_id,parent_id,name			"),
            ("U	topics	name,parent_id", "U	topics	name"),
        ):
            self.assertNotEqual(self._render_with(old, new), base, new)

    def test_composite_unique_key_is_not_a_uk_mark(self) -> None:
        # UK on one column of a composite key would read as that column alone being unique (and one-to-one).
        rendered = gen.render_mermaid(gen.parse_catalog(fixture_text()))
        self.assertIn('bigint user_id FK "not null; unique (user_id, name)"', rendered)
        self.assertIn('users ||--o{ topics : "user_id"', rendered)

    def test_mermaid_type_is_one_word(self) -> None:
        cases = {
            "character varying(255)": "varchar(255)",
            "character varying": "varchar",
            "character varying(64)[]": "varchar(64)[]",
            "character(3)": "char(3)",
            "timestamp without time zone": "timestamp",
            "timestamp(3) with time zone": "timestamp(3)_with_time_zone",
            "timestamp with time zone": "timestamptz",
            "double precision": "float8",
            "vector(1536)": "vector(1536)",
            "numeric(3,2)": "numeric(3_2)",
            "bit varying(8)": "bit_varying(8)",
        }
        for type_name, expected in cases.items():
            self.assertEqual(gen.mermaid_type(type_name), expected, type_name)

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
            stale = target.read_text(encoding="utf-8").replace('        varchar(255) email UK "not null"\n', "")
            target.write_text(stale, encoding="utf-8", newline="\n")
            code, out, err = self.run_main(["--output", str(target), "--check"], self.fixture_runner)
            self.assertEqual(code, 1)
            self.assertIn('+        varchar(255) email UK "not null"', out)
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
