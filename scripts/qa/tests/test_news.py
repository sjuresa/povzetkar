"""The news for users (`system.news` in the locale files) carry the release dates of CHANGELOG.md (POV-264)."""

import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
HEADING = re.compile(r"^## \[v?([^\]]+)\]\s*(?:-\s*)?(\d{4}-\d{2}-\d{2})\b", re.MULTILINE)


class NewsDatesTest(unittest.TestCase):
    def test_date_is_the_one_in_the_changelog_and_empty_before_the_release(self) -> None:
        changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
        released = dict(HEADING.findall(changelog))
        self.assertEqual(released["0.22.0"], "2026-12-25")

        for language in ("en", "sl"):
            path = ROOT / "frontend" / "public" / "locales" / f"{language}.json"
            news = json.loads(path.read_text(encoding="utf-8"))["system"]["news"]
            self.assertTrue(news)
            for release in news:
                with self.subTest(language=language, version=release["version"]):
                    self.assertEqual(release["date"], released.get(release["version"], ""))

    def test_newest_release_stands_first(self) -> None:
        for language in ("en", "sl"):
            path = ROOT / "frontend" / "public" / "locales" / f"{language}.json"
            news = json.loads(path.read_text(encoding="utf-8"))["system"]["news"]
            versions = [tuple(map(int, release["version"].split("."))) for release in news]
            with self.subTest(language=language):
                self.assertEqual(versions, sorted(versions, reverse=True))


if __name__ == "__main__":
    unittest.main()
