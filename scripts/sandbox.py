"""Prepare a fresh playground from the working files, even in a source ZIP."""
from pathlib import Path
import shutil
import sys

ROOT = Path(__file__).resolve().parents[1]

# Only the application, its documentation, tests and shipped examples.
# Never clone Git history, copy instance data, or recurse through arbitrary folders.
FILES = (
    ".gitignore", "AGENTS.md", "CLAUDE.md", "README.md", "QUICKSTART.md", "LICENSE",
    "VERSION", "Makefile", "bootstrap.sh", "bin/kb", "kb.example.json",
    "scripts/bootstrap.py", "scripts/check-git-privacy.py", "scripts/sandbox.py", "scripts/sandbox.sh", "scripts/verify.sh",
    "skills/kb-correct.md", "souls/GURU/soul.md", "souls/WIZARD/soul.md",
    "templates/SYSTEM.md", "templates/regressions.jsonl", "templates/starter-retrieval-eval.json",
    "examples/demo-retrieval-eval.json", "tools/brain-doctor.py",
)
PATTERNS = (
    "docs/assets/ink-tide.gif", "docs/assets/ink-tide.jpg", "tools/kb-search.html", "tools/ko-192.png",
    "tools/kb*.py", "tests/test-kb-*.py", "docs/*.md",
    "templates/starter-raw/*.md", "templates/starter-wiki/*.md", "templates/starter-wiki/*/*.md",
    "examples/demo-raw/*.md", "examples/demo-wiki/*.md", "examples/demo-wiki/*/*.md",
    "examples/correction-walkthrough/*.json",
)


def prepare(root, target):
    root = root.resolve()
    if target.resolve().is_relative_to(root):
        raise ValueError("choose a sandbox outside the source package")
    files = [root / rel for rel in FILES]
    for pattern in PATTERNS:
        files.extend(root.glob(pattern))
    for path in files:
        if path.resolve() != path or not path.is_file():
            raise ValueError(f"expected a regular package file at {path.relative_to(root)}")
    target.mkdir(mode=0o700, parents=True, exist_ok=False)
    for path in files:
        dest = target / path.relative_to(root)
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, dest)


if __name__ == "__main__":
    try:
        prepare(ROOT, Path(sys.argv[1]))
    except (OSError, ValueError) as exc:
        sys.exit(f"sandbox: {exc}")
