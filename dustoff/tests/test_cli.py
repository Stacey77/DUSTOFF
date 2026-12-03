"""End-to-end tests for the DUSTOFF CLI, driven through subprocess."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def run_cli(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, "-m", "dustoff", *args],
        cwd=ROOT, capture_output=True, text=True)


class TestCli(unittest.TestCase):
    def test_list_finds_bundled_skills(self):
        proc = run_cli("list")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        for name in ("git-digest", "csv-inspect", "text-stats"):
            self.assertIn(name, proc.stdout)

    def test_catalog_is_valid_json_with_metadata_only(self):
        proc = run_cli("catalog")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        data = json.loads(proc.stdout)
        names = {s["name"] for s in data["skills"]}
        self.assertTrue({"git-digest", "csv-inspect", "text-stats"} <= names)
        for skill in data["skills"]:
            self.assertLess(skill["metadata_bytes"], 300)
            self.assertTrue(skill["runnable"])

    def test_show_loads_full_body_on_demand(self):
        proc = run_cli("show", "text-stats")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("token", proc.stdout.lower())
        self.assertIn("Usage", proc.stdout)

    def test_show_unknown_skill_fails_cleanly(self):
        proc = run_cli("show", "nope")
        self.assertEqual(proc.returncode, 2)
        self.assertIn("unknown skill", proc.stderr)

    def test_search_matches_description(self):
        proc = run_cli("search", "csv")
        self.assertEqual(proc.returncode, 0)
        self.assertIn("csv-inspect", proc.stdout)

    def test_run_text_stats(self):
        proc = run_cli("run", "text-stats", "--", "README.md")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("~tokens", proc.stdout)
        self.assertIn("README.md", proc.stdout)

    def test_run_csv_inspect(self):
        with tempfile.NamedTemporaryFile(
                "w", suffix=".csv", delete=False) as fh:
            fh.write("name,age,joined\nalice,30,2024-01-01\nbob,25,2024-06-15\n")
            path = fh.name
        proc = run_cli("run", "csv-inspect", "--", path)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("rows: 2", proc.stdout)
        self.assertIn("integer", proc.stdout)
        self.assertIn("date", proc.stdout)
        Path(path).unlink()

    def test_new_scaffolds_runnable_skill(self):
        with tempfile.TemporaryDirectory() as tmp:
            proc = run_cli("new", "my-skill", "--dir", tmp)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertTrue((Path(tmp) / "my-skill" / "SKILL.md").is_file())
            proc = run_cli("run", "--skills-dir", tmp, "my-skill", "--", "hi")
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertIn("my-skill", proc.stdout)

    def test_new_rejects_bad_names(self):
        with tempfile.TemporaryDirectory() as tmp:
            proc = run_cli("new", "Bad Name!", "--dir", tmp)
            self.assertEqual(proc.returncode, 2)

    def test_stats_reports_savings(self):
        proc = run_cli("stats")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("context saved", proc.stdout)


if __name__ == "__main__":
    unittest.main()
