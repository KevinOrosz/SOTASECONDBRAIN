"""Check the package index before pushing, without logging personal paths."""
import subprocess
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SAMPLES = (
    b"KB/RAW/example.md", b"KB/wiki/notes/welcome.md", b"KB/output/kb-search.html",
    b"evals/regressions.jsonl", b"agents/sample/notes.md", b"copies/brain.kbbackup.zip",
    b".kb-backup-example/manifest.json", b"receipts/sample.answer.json",
)


def private_path(path):
    """Mirror the data boundaries in the package .gitignore, even for forced adds."""
    parts = path.lower().split(b"/")
    return (parts[0] in (b"kb", b"agents", b"evals")
            or parts[-1].endswith((b".zip", b".answer.json"))
            or any(part.startswith(b".kb-backup-") for part in parts))


class PublicFiles(unittest.TestCase):
    def test_examples_and_backups_are_distinct(self):
        for path in SAMPLES + (b"KB/new\npage", b"copies/REPORT.ZIP", b"kb/RAW/source"):
            self.assertTrue(private_path(path))
        for path in (b"examples/demo-wiki/notes.md", b"docs/AGENTS.md", b"bin/kb",
                     b"templates/regressions.jsonl", b"tests/test-kb-backup.py"):
            self.assertFalse(private_path(path))

    def test_index_has_no_instance_data(self):
        tracked = subprocess.check_output(["git", "ls-files", "-z"], cwd=ROOT)
        count = sum(private_path(path) for path in tracked.split(b"\0") if path)
        self.assertEqual(count, 0, "Private paths in the Git index. Review git ls-files locally.")

    def test_package_ignores_instance_data(self):
        # Read the origin of each matching rule. A machine-wide ignore file alone
        # cannot protect a different user's checkout.
        result = subprocess.run(
            ["git", "check-ignore", "--no-index", "--verbose", "--stdin", "-z"],
            input=b"\0".join(SAMPLES) + b"\0", cwd=ROOT, stdout=subprocess.PIPE, check=True,
        )
        # Git returns four NUL-separated fields per match with --verbose -z.
        fields = result.stdout.rstrip(b"\0").split(b"\0")
        self.assertEqual(len(fields), len(SAMPLES) * 4)
        for i, sample in enumerate(SAMPLES):
            origin, _, rule, path = fields[i * 4:i * 4 + 4]
            self.assertEqual(path, sample)
            self.assertEqual(origin, b".gitignore")
            self.assertFalse(rule.startswith(b"!"))


if __name__ == "__main__":
    unittest.main()
