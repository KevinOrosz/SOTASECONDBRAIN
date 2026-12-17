"""Passage lookup and receipt behavior on a sealed, synthetic corpus."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import kb_testkit

passages = kb_testkit.load("kb-passages.py")
mcp = kb_testkit.load("kb-mcp.py")


class Passages(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.temp = Path(tmp.name).resolve()
        self.root = kb_testkit.fixture(self.temp / "instance", indexes=False)
        self.page = self.root / "KB/wiki/alpha/first.md"
        self.cli("write", "seal")

    def cli(self, command, *args, rc=0):
        proc = subprocess.run([str(ROOT / "bin/kb"), command, *args, "--root", str(self.root)],
                              text=True, capture_output=True)
        self.assertEqual(proc.returncode, rc, proc.stdout + proc.stderr)
        self.assertNotIn("Traceback", proc.stderr)
        return proc

    def test_passages_match_exact_lines_without_writing(self):
        before = kb_testkit.tree_digest(self.root)
        data = json.loads(self.cli("passages", "zebrafish", "--json").stdout)
        row = data["results"][0]
        self.assertEqual(row["section"], "Evidence")
        self.assertEqual(row["matched_terms"], ["zebrafish"])
        pin = row["citation"]
        self.assertEqual(pin["source"], "alpha/first.md")
        self.assertEqual(pin["lines"], self.page.read_text().splitlines()[pin["first"] - 1:pin["last"]])
        self.assertEqual(kb_testkit.tree_digest(self.root), before)

    def test_receipt_checks_and_flags_drift(self):
        path = self.temp / "private.answer.json"
        path.write_text(self.cli("passages", "first", "--receipt").stdout)
        def inspect(rc):
            proc = subprocess.run([str(ROOT / "bin/kb"), "answers", "--root", str(self.root), "check", str(path)],
                                  text=True, capture_output=True)
            self.assertEqual(proc.returncode, rc, proc.stdout + proc.stderr)
            return json.loads(proc.stdout)["status"]
        self.assertEqual(inspect(0), "current")
        self.page.write_text(self.page.read_text() + "\nChanged.\n")
        self.assertEqual(inspect(1), "review_citation")

    def test_unapproved_text_absent_from_cli_and_mcp(self):
        self.page.write_text(self.page.read_text() + "\nUnreviewed axolotl.\n")
        for q in ("axolotl", "zebrafish"):
            self.assertEqual(json.loads(self.cli("passages", q, "--json").stdout)["results"], [])
            self.assertEqual(mcp.call(self.root, "kb_passages", {"query": q})["results"], [])
        self.assertEqual(self.cli("passages", "axolotl", "--receipt", rc=1).stdout, "")

    def test_mcp_exact_citations_and_validation(self):
        result = mcp.call(self.root, "kb_passages", {"query": "first", "k": 1})
        self.assertEqual(result["results"][0]["citation"]["source"], "alpha/first.md")
        for extra in ({"k": 0}, {"k": True}, {"root": str(self.temp)}):
            with self.assertRaises(ValueError):
                mcp.call(self.root, "kb_passages", {"query": "first", **extra})

    def test_refuse_unsealed_and_invalid_queries(self):
        for query, extra in (("the", []), ("first", ["--k", "-3"]), ("first", ["--k", "51"])):
            self.cli("passages", query, *extra, rc=2)
        (self.root / "KB/inbox/_seal.json").rename(self.temp / "moved-seal")
        self.assertIn("seal", self.cli("passages", "first", rc=2).stderr)

    def test_no_control_characters_or_implicit_metadata_quotes(self):
        self.assertEqual(passages.display("line\x1b[2J\rnext"), "line [2J next")
        self.assertIsNone(passages.choose_line("# Title\n**Sources:** private\n", {"private"}, ""))
        self.assertIsNone(passages.choose_line("# Title\n## Connections\n- [[private]]", {"private"}, ""))

    def test_tour_cleans_up_on_success_and_no_result(self):
        work = self.temp / "test parent"
        work.mkdir()
        original = kb_testkit.tree_digest(self.root)
        for query, rc, message in (([], 0, "Citation checked"), (["noresultsavailable"], 1, "No matching")):
            proc = subprocess.run([str(ROOT / "bin/kb"), "tour", *query], cwd=self.root, text=True,
                                  env=dict(os.environ, TMPDIR=str(work)), capture_output=True)
            self.assertEqual(proc.returncode, rc, proc.stderr)
            self.assertIn(message, proc.stdout)
            # System launchers may put unrelated caches in TMPDIR.
            self.assertEqual(list(work.glob("kb-tour-*")), [])
            self.assertEqual(kb_testkit.tree_digest(self.root), original)


if __name__ == "__main__":
    unittest.main()
