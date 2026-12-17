"""Prepare an instance without replacing notes, configuration, tests or Git history."""
import argparse
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import kb_config


def seed_paths(demo):
    prefix = "examples/demo" if demo else "templates/starter"
    for kind, target in (("wiki", "KB/wiki"), ("raw", "KB/RAW")):
        source = Path(f"{prefix}-{kind}")
        pages = sorted(source.rglob("*.md"))
        if not pages:
            raise ValueError(f"missing seed files in {source}")
        for page in pages:
            if page.resolve() != ROOT / page or not page.is_file():
                raise ValueError(f"expected a regular seed file at {page}")
            yield page, Path(target) / page.relative_to(source)


def write_missing(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as stream:
        stream.write(data)


def prepare(owner, demo):
    config, wiki = Path(kb_config.CONFIG), Path("KB/wiki")
    for name in ("KB", config, wiki, "KB/RAW", "KB/output", "KB/inbox", "evals",
                 "KB/output/retrieval-eval.json", "KB/SYSTEM.md", "evals/regressions.jsonl",
                 "KB/inbox/_seal.json", "KB/inbox/_ledger.jsonl"):
        if Path(name).is_symlink():
            raise ValueError(f"{name} is a symlink. Use a regular instance folder.")
    kb_config.path(ROOT, "dashboard")
    seed = not wiki.exists() or not any(wiki.iterdir())
    pending = []
    if seed:
        if any(Path(name).exists() for name in ("KB/inbox/_seal.json", "KB/inbox/_ledger.jsonl")):
            raise ValueError("wiki empty but history exists. Restore your backup before continuing.")
        for source, target in seed_paths(demo):
            if target.resolve() != ROOT / target:
                raise ValueError(f"refusing linked seed destination {target}")
            if not target.exists():
                pending.append((source, target))
            elif not target.is_file() or target.read_bytes() != source.read_bytes():
                raise ValueError(f"{target} conflicts with a sample source. Kept your file. "
                                 "Use bin/kb tour for an isolated demo.")

    if config.exists():
        current = kb_config.load(ROOT)["owner"]
        if owner is not None and owner != current:
            raise ValueError("owner differs from KB/kb.json. Omit --owner to keep the existing setting.")
        print("  KB/kb.json exists, kept")
    else:
        if owner is None:
            owner = input("  Your owner id (lowercase, e.g. sam): ") if sys.stdin.isatty() else "owner"
        if not re.fullmatch("[a-z][a-z0-9_-]{1,31}", owner):
            raise ValueError("owner id must be lowercase letters/digits/-/_, 2-32 chars, start with a letter")
        cfg = json.loads(Path("kb.example.json").read_text(encoding="utf-8"))
        cfg["owner"] = owner
        write_missing(config, (json.dumps(cfg, indent=2) + "\n").encode())
        print(f"  wrote KB/kb.json (owner: {owner})")

    for name in ("KB/wiki", "KB/RAW", "KB/inbox", "KB/output", "evals"):
        Path(name).mkdir(parents=True, exist_ok=True)
    for source, target in pending:
        write_missing(target, source.read_bytes())
    if seed:
        print("  seeded demo pages" if demo else "  seeded starter pages")
    else:
        print("  KB/wiki has pages, kept")
    prefix = "examples/demo" if demo else "templates/starter"
    for source, target in ((f"{prefix}-retrieval-eval.json", "KB/output/retrieval-eval.json"),
                           ("templates/SYSTEM.md", "KB/SYSTEM.md"),
                           ("templates/regressions.jsonl", "evals/regressions.jsonl")):
        if not Path(target).exists():
            write_missing(Path(target), Path(source).read_bytes())
            print(f"  wrote {target}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(prog="./bootstrap.sh", allow_abbrev=False)
    parser.add_argument("--owner", help="lowercase owner id for a fresh instance")
    parser.add_argument("--demo", action="store_true", help="seed sample pages in an empty instance")
    parser.add_argument("--no-verify", action="store_true", help="skip final verification")
    args = parser.parse_args()
    try:
        if Path.cwd() != ROOT:
            raise ValueError("run ./bootstrap.sh from the package")
        prepare(args.owner, args.demo)
    except (OSError, ValueError, EOFError) as exc:
        sys.exit(f"bootstrap: {exc}")
