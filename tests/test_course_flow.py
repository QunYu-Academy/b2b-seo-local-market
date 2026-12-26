"""Use isolated sites and synthetic reports to test learner-facing next steps."""
from __future__ import annotations

import os
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

SKILL = Path(os.environ.get("TEST_LOCAL_MARKET", Path(__file__).resolve().parents[1] / "skills/b2b-seo-local-market"))
SCRIPT = SKILL / "scripts/market.py"


class GuidanceTest(unittest.TestCase):
    def setUp(self) -> None:
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name).resolve()
        self.de, self.en = root / "DE", root / "EN"
        self.de.mkdir()
        self.en.mkdir()
        self.note = self.en / "清单.md"
        self.note.write_text("E01 模拟数据", encoding="utf-8")
        self.initial = self.run_market("init", "--english-root", str(self.en), "--handoff", str(self.note),
                                       "--market", "DE", "--language", "de", "--product", "迷你挖掘机",
                                       "--buyer", "经销商", "--goal", "询价")
        self.folders = sorted((self.de / "网站架构资料").iterdir())

    def run_market(self, *args: str, expect: int = 0) -> str:
        result = subprocess.run([sys.executable, "-B", str(SCRIPT), *args, "--project-root", "."],
                                cwd=self.de, text=True, capture_output=True)
        self.assertEqual(result.returncode, expect, result.stdout + result.stderr)
        return result.stdout

    def reports(self) -> None:
        for folder, text in zip(self.folders, [
            "Suchanfrage,Datenbank,Sprache\nMinibagger,DE,de-DE",
            "Webseite,Land,主语言,目标市场\nmaschine.example,AT,Deutsch,DE",
            "Keyword,Organische Position,Ziel-URL,Datenbank,Sprache\nMinibagger,2,https://maschine.example/de/,DE,de",
            "URL,Organische Keywords,Organischer Traffic,Datenbank,Sprache\nhttps://maschine.example/de/,5,0,DE,de",
        ], strict=True):
            (folder / "sample.csv").write_text(text, encoding="utf-8-sig")

    def test_empty_project_starts_with_translation(self) -> None:
        self.assertIn("第 2 步", self.initial)
        self.assertIn("翻译", self.initial)
        self.assertEqual(len(self.folders), 4)
        self.assertTrue(all(not list(x.iterdir()) for x in self.folders))
        self.assertEqual(self.note.read_text(encoding="utf-8"), "E01 模拟数据")

    def test_missing_only_one_peer_report(self) -> None:
        self.reports()
        for i, content in enumerate(["官网,主语言,目标市场\nzweite.example,de,DE",
                                     "Keyword,Position,URL,Database,Language\nMinibagger,1,https://zweite.example/,DE,de"], 1):
            (self.folders[i] / "second.csv").write_text(content, encoding="utf-8")
        before = {f: f.read_bytes() for f in self.de.rglob("*") if f.is_file()}
        out = self.run_market("check", expect=1)
        self.assertIn("zweite.example　待补 竞品 Top Pages", out)
        self.assertIn("第 5 步", out)
        self.assertIn("04 竞品 Top Pages", out)
        self.assertIn("maschine.example　两张表均有可用行", out)
        self.assertEqual(before, {f: f.read_bytes() for f in self.de.rglob("*") if f.is_file()})

    def test_localized_reports_and_resume(self) -> None:
        self.reports()
        out = self.run_market("check")
        self.assertIn("第 6 步", out)
        self.assertIn("$b2b-seo-site-architecture", out)
        self.assertIn("四类原表结构已核", out)

    def test_no_invented_volume_or_wrong_market(self) -> None:
        self.reports()
        page = self.folders[3] / "sample.csv"
        page.write_text("URL,Keywords,Traffic,Database,Language\nhttps://maschine.example/de/,5,,DE,de")
        self.assertIn("缺整页流量", self.run_market("check", expect=1))
        page.write_text("URL,Keywords,Traffic,Database,Language\nhttps://maschine.example/de/,5,20,US,en")
        self.assertIn("市场或语言不符", self.run_market("check", expect=1))

    def test_report_in_seed_folder(self) -> None:
        self.reports()
        (self.folders[0] / "sample.csv").write_text(
            "Keyword,Position,URL,Database,Language\nMinibagger,2,https://maschine.example/de/,DE,de")
        out = self.run_market("check", expect=1)
        self.assertIn("疑似同行报告", out)
        self.assertIn("第 3 步", out)

    def test_does_not_rely_on_domain_suffix(self) -> None:
        self.reports()
        (self.folders[1] / "sample.csv").write_text("Domain,Country,主语言\nbeispiel.de,DE,en\nmaschine.example,AT,de")
        out = self.run_market("check", expect=1)
        self.assertIn("市场或语言不符", out)
        self.assertIn("maschine.example　两张表均有可用行", out)
        self.assertNotIn("beispiel.de　待补", out)


if __name__ == "__main__":
    unittest.main()
