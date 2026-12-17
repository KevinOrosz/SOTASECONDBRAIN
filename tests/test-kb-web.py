"""Search snapshots contain private data. Exercise their boundaries on disposable pages."""
import base64
import hashlib
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from contextlib import redirect_stdout, redirect_stderr
from html.parser import HTMLParser
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import kb_testkit

index = kb_testkit.load("kb-index.py")


class ScriptBlocks(HTMLParser):
    """Read the actual script elements, including mixed-case tags and attributes."""

    def __init__(self, page):
        super().__init__()
        self.blocks = []
        self.in_script = False
        self.feed(page)
        self.close()

    def handle_starttag(self, tag, attrs):
        if tag == "script":
            self.blocks.append((dict(attrs), []))
            self.in_script = True

    def handle_data(self, data):
        if self.in_script:
            self.blocks[-1][1].append(data)

    def handle_endtag(self, tag):
        if tag == "script":
            self.in_script = False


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
        _, script = self.scripts(page)
        digest = base64.b64encode(hashlib.sha256(script.encode()).digest()).decode()
        self.assertIn("script-src 'sha256-" + digest + "'", page)
        self.assertNotRegex(page, r"(?:src|href)=.https?:")
        self.assertNotIn("innerHTML", page)
        rows = self.payload(page)
        self.assertEqual(rows[0]["claim"], "One & two <tags> @@TITLE@@")

    def scripts(self, page):
        blocks = ScriptBlocks(page).blocks
        self.assertEqual([attrs for attrs, _ in blocks],
                         [{"type": "application/json", "id": "index"}, {}])
        return ["".join(parts) for _, parts in blocks]

    def payload(self, page):
        data, _ = self.scripts(page)
        return json.loads(data)['articles']

    def test_extra_mixed_case_script_is_detected(self):
        self.build()
        page = (self.out / "kb-search.html").read_text(encoding="utf-8")
        with self.assertRaises(AssertionError):
            self.scripts(page + '<ScRiPt defer></ScRiPt>')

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
