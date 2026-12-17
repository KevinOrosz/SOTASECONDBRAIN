"""Setup and sandbox behavior in disposable, populated and empty source packages."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "scripts"))
import kb_config
import kb_testkit
import sandbox


class Setup(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.temp = Path(tmp.name).resolve()
        self.package = self.temp / "package with spaces"
        sandbox.prepare(ROOT, self.package)

    def bootstrap(self, *args, rc=0):
        p = subprocess.run(["./bootstrap.sh", "--no-verify", *args], cwd=self.package,
                           capture_output=True, text=True, stdin=subprocess.DEVNULL)
        self.assertEqual(p.returncode, rc, p.stdout + p.stderr)
        self.assertNotIn("Traceback", p.stderr)
        return p

    def test_no_git_side_effects_and_no_owner_reassignment(self):
        (self.package / "draft.md").write_text("personal draft")
        self.bootstrap("--owner", "demo")
        self.assertFalse((self.package / ".git").exists())
        before = kb_testkit.tree_digest(self.package / "KB")
        self.assertIn("owner differs", self.bootstrap("--owner", "different", rc=1).stderr)
        self.assertEqual(kb_testkit.tree_digest(self.package / "KB"), before)
        self.assertEqual((self.package / "draft.md").read_text(), "personal draft")

    def test_seed_collision_preserves_existing_note_and_evaluation(self):
        raw = self.package / "KB/RAW/welcome.md"
        raw.parent.mkdir(parents=True)
        raw.write_text("original words\n")
        self.assertIn("conflicts", self.bootstrap("--owner", "demo", rc=1).stderr)
        self.assertEqual(raw.read_text(), "original words\n")
        self.assertFalse((self.package / "KB/kb.json").exists())
        evaluation = self.package / "KB/output/retrieval-eval.json"
        evaluation.parent.mkdir()
        evaluation.write_text('{"questions": []}')
        self.bootstrap("--owner", "demo", "--demo")
        self.assertEqual(evaluation.read_text(), '{"questions": []}')
        self.assertEqual(raw.read_text(), "original words\n")

    def test_empty_wiki_with_prior_history_is_never_reseeded(self):
        history = self.package / "KB/inbox/_seal.json"
        history.parent.mkdir(parents=True)
        history.write_text("{}")
        self.assertIn("history exists", self.bootstrap("--demo", rc=1).stderr)
        self.assertFalse((self.package / "KB/wiki").exists())

    def test_sandbox_copies_current_package_and_excludes_personal_data(self):
        self.bootstrap("--demo")
        files = ["draft.md", "backup.kbbackup.zip", "note.answer.json", "agents/LOCAL/soul.md",
                 "KB/RAW/client.md", ".git/config", ".env", "evals/private.jsonl"]
        for rel in files:
            path = self.package / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("private")
        (self.package / "README.md").write_text("current working copy")
        target = self.temp / "playground/repo"
        sandbox.prepare(self.package, target)
        self.assertEqual((target / "README.md").read_text(), "current working copy")
        for rel in files:
            self.assertFalse((target / rel).exists(), rel)
        self.assertEqual(target.stat().st_mode & 0o077, 0)
        self.assertTrue((target / "bin/kb").is_file())
        self.assertFalse((target / "KB").exists())

    def test_sandbox_refuses_existing_target_and_links(self):
        target = self.temp / "already there/repo"
        target.mkdir(parents=True)
        sentinel = target / "keep.md"
        sentinel.write_text("kept")
        with self.assertRaises(FileExistsError):
            sandbox.prepare(self.package, target)
        self.assertEqual(sentinel.read_text(), "kept")
        with self.assertRaises(ValueError):
            sandbox.prepare(self.package, self.package / "repo")
        (self.package / "docs/linked.md").symlink_to(sentinel)
        with self.assertRaises(ValueError):
            sandbox.prepare(self.package, self.temp / "another")
        self.assertFalse((self.temp / "another").exists())

    def test_invalid_dashboard_stops_before_seeding(self):
        config = self.package / "KB/kb.json"
        config.parent.mkdir()
        config.write_text(json.dumps({"dashboard": "../other.html"}))
        self.assertIn("dashboard", self.bootstrap(rc=1).stderr)
        self.assertFalse((self.package / "KB/wiki").exists())

    def test_index_root_selects_same_instance_for_graph_and_search(self):
        other = kb_testkit.fixture(self.temp / "other instance", indexes=False)
        graph = other / "KB/output/kb-graph.json"
        sentinel = self.temp / "keep.json"
        sentinel.write_text("other data")
        graph.symlink_to(sentinel)
        command = ["bin/kb", "index", "--root", str(other)]
        proc = subprocess.run(command, cwd=self.package, capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertFalse((self.package / "KB").exists())
        self.assertFalse(graph.is_symlink())
        self.assertEqual(graph.stat().st_mode & 0o077, 0)
        self.assertEqual(sentinel.read_text(), "other data")
        self.assertEqual(json.loads(graph.read_text())["inputs_hash"],
                         json.loads((other / "KB/output/kb-index.json").read_text())["inputs_hash"])
        previous = graph.read_bytes()
        (other / "KB/RAW/linked.md").symlink_to(sentinel)
        proc = subprocess.run(["bin/kb", "graph", "--root", str(other)], cwd=self.package, capture_output=True)
        self.assertEqual(proc.returncode, 1, proc.stderr)
        self.assertEqual(graph.read_bytes(), previous)

    def test_custom_dashboard_must_stay_local_and_regular(self):
        root = kb_testkit.fixture(self.temp / "fixture", indexes=False)
        config = root / "KB/kb.json"
        outside = self.temp / "sensitive.html"
        outside.write_text("preserve")
        (root / "shortcut.html").symlink_to(outside)
        os.link(outside, root / "linked.html")
        for name in (None, str(outside), "../sensitive.html", "shortcut.html", "linked.html",
                     "tools/kb-search.html", "Scripts/test.html", "KB/inbox/report.html", "KB/RAW/page.htm", "KB/wiki/alpha/first.md", ".git/report.html"):
            config.write_text(json.dumps({"dashboard": name}))
            with self.assertRaises(ValueError):
                kb_config.path(root, "dashboard")
        config.write_text(json.dumps({"dashboard": "my pages/search.htm"}))
        self.assertEqual(kb_config.path(root, "dashboard"), root / "my pages/search.htm")
        self.assertEqual(outside.read_text(), "preserve")


if __name__ == "__main__":
    unittest.main()
