"""Search snapshots contain private data. Exercise their boundaries on disposable pages."""
import base64
import hashlib
import io
import json
from pathlib import Path
import re
import sys
import tempfile
import unittest
from contextlib import redirect_stdout, redirect_stderr
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import kb_testkit

index = kb_testkit.load("kb-index.py")


class SnapshotTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.out = self.root / "KB/output"
        self.page = self.root / "KB/wiki/books/notes.md"
        self.page.parent.mkdir(parents=True)
        self.page.write_text("# Notes\n\n## Core Claim\nOne & two <tags> @@TITLE@@\n", encoding="utf-8")

    def build(self, expected=0):
        log = io.StringIO()
        with redirect_stdout(log), redirect_stderr(log):
            self.assertEqual(index.build(self.root), expected, log.getvalue())

    def test_external_text_is_data_and_inline_code_has_an_exact_hash(self):
        (self.root / "KB/kb.json").write_text(json.dumps({"title": "Plan <A> & @@INDEX@@"}))
        self.build()
        page = (self.out / "kb-search.html").read_text(encoding="utf-8")
        self.assertIn("Plan &lt;A&gt; &amp; @@INDEX@@", page)
        self.assertNotIn("<tags>", page)
        self.assertIn("default-src 'none'", page)
        script = re.findall(r"<script>(.*?)</script>", page, re.S)
        self.assertEqual(len(script), 1)
        digest = base64.b64encode(hashlib.sha256(script[0].encode()).digest()).decode()
        self.assertIn("script-src 'sha256-" + digest + "'", page)
        self.assertNotRegex(page, r"(?:src|href)=.https?:")
        self.assertNotIn("innerHTML", page)
        rows = self.payload(page)
        self.assertEqual(rows[0]["claim"], "One & two <tags> @@TITLE@@")

    def payload(self, page):
        return json.loads(page.split('id="index">', 1)[1].split('</script>', 1)[0])['articles']

    def test_paths_disambiguate_same_filename_in_different_categories(self):
        other = self.page.parents[1] / "music/notes.md"
        other.parent.mkdir()
        other.write_text("# Notes\n\n## Core Claim\nMusic.\n")
        self.build()
        page = (self.out / "kb-search.html").read_text(encoding="utf-8")
        self.assertEqual([row["path"] for row in self.payload(page)],
                         ["KB/wiki/books/notes.md", "KB/wiki/music/notes.md"])

    def test_snapshot_changed_during_scan_preserves_previous_outputs(self):
        self.build()
        before = {p: p.read_bytes() for p in self.out.iterdir()}
        with patch.object(index.prov, 'inputs_hash', return_value='0' * 64):
            self.build(1)
        self.assertEqual(before, {p: p.read_bytes() for p in self.out.iterdir()})

    def test_output_links_cannot_redirect_a_write(self):
        self.out.mkdir()
        sentinel = self.root / "private"
        sentinel.write_text("original")
        (self.out / "kb-index.json").symlink_to(sentinel)
        self.build()
        self.assertEqual(sentinel.read_text(), "original")
        self.assertFalse((self.out / "kb-index.json").is_symlink())
        for name in ("kb-index.json", "content-seeds.json", "kb-search.html"):
            self.assertEqual((self.out / name).stat().st_mode & 0o077, 0)

    def test_linked_input_or_output_directory_is_refused(self):
        linked = self.page.with_name("alias.md")
        linked.symlink_to(self.page)
        self.build(1)
        self.assertFalse(self.out.exists())
        linked.unlink()
        self.out.symlink_to(self.root, target_is_directory=True)
        self.build(1)
        self.assertFalse((self.root / "kb-index.json").exists())


if __name__ == "__main__":
    unittest.main()
