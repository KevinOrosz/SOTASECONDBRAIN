#!/usr/bin/env python3
"""KB access layer — read-only parser + index + seed extractor + search dashboard.

Usage:  python3 tools/kb-index.py [--root R]   (from the package root or anywhere)
        --root re-roots WIKI, OUT and DASH together, so a fixture build never touches the live dashboard
Reads:  KB/wiki/**/*.md   (articles only; _index.md excluded; KB never modified)
Writes: KB/output/kb-index.json       — full machine-readable article index
        KB/output/content-seeds.json  — core-claim seed candidates for content mining
        <dashboard> (kb.json, default KB/output/kb-search.html) — self-contained search dashboard (zero deps)

Stdlib only. Regenerate any time the KB changes. Built 2026-06-09 (upgrade Rank 5).
"""
import argparse
import base64
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
import sys as _sys
_sys.path.insert(0, str(Path(__file__).resolve().parent))
import html  # noqa: E402
import kb_config  # noqa: E402
import importlib.util  # noqa: E402

_spec = importlib.util.spec_from_file_location("kb_provenance", Path(__file__).resolve().parent / "kb-provenance.py")
prov = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(prov)


def paths(root: Path):
    """WIKI, OUT, DASH under one root — they move together, never separately."""
    return root / "KB" / "wiki", root / "KB" / "output", kb_config.path(root, "dashboard")

META_RE = re.compile(r"^\*\*(Category|Sources|Updated):\*\*\s*(.+?)\s*$", re.M)
H1_RE = re.compile(r"^#\s+(.+?)\s*$", re.M)
SECTION_RE = re.compile(r"^##\s+(.+?)\s*$", re.M)
LINK_RE = re.compile(r"\[\[([^\]]+)\]\]")


def parse_article(path: Path, root: Path = ROOT, raw=None) -> dict:
    if raw is None:
        raw = path.read_bytes()
    text = raw.decode("utf-8", errors="replace")
    title_m = H1_RE.search(text)
    meta = {k.lower(): v for k, v in META_RE.findall(text)}
    # Core Claim = body between '## Core Claim' and the next '## '
    claim = ""
    cm = re.search(r"^##\s+Core Claim\s*$(.*?)(?=^##\s|\Z)", text, re.M | re.S)
    if cm:
        claim = " ".join(cm.group(1).split())
    links = [l.split("|")[0].strip() for l in LINK_RE.findall(text)]
    raw_sources = [l for l in links if l.startswith("RAW/")]
    wiki_links = [l for l in links if not l.startswith("RAW/") and not l.startswith("http")]
    return {
        "stem": path.stem,
        "category": path.parent.name,
        "path": str(path.relative_to(root)),
        "content_hash": hashlib.sha256(raw).hexdigest(),
        "title": title_m.group(1) if title_m else path.stem,
        "claim": claim,
        "updated": meta.get("updated", ""),
        "sources": raw_sources,
        "links": sorted(set(wiki_links)),
        "sections": SECTION_RE.findall(text),
        "words": len(text.split()),
    }


def build(root: Path = ROOT) -> int:
    root = root.resolve()
    try:
        return _build(root)
    except (OSError, ValueError) as exc:
        print(f"index: {exc}", file=sys.stderr)
        return 1


def _build(root: Path) -> int:
    WIKI, OUT, DASH = paths(root)
    if not WIKI.is_dir() or WIKI.resolve() != WIKI or OUT.resolve() != OUT:
        raise ValueError("use regular KB/wiki and KB/output folders inside your instance")
    articles = []
    for p in sorted(WIKI.rglob("*.md")):
        if p.name == "_index.md":
            continue
        if p.resolve() != p or not p.is_file():
            raise ValueError(f"expected a regular article at {p.relative_to(root)}")
        articles.append(parse_article(p, root))

    # Hash the bytes we parsed. Do not stamp stale rows with a newer wiki's hash.
    rows = ["%s %s" % (Path(a["path"]).as_posix(), a["content_hash"]) for a in articles]
    snapshot = hashlib.sha256("\n".join(rows).encode("utf-8")).hexdigest()
    if snapshot != prov.inputs_hash(root):
        raise ValueError("wiki changed while indexing. Run bin/kb index again")
    index = {
        "generated": __import__("datetime").date.today().isoformat(),
        "inputs_hash": snapshot,
        "article_count": len(articles),
        "categories": sorted({a["category"] for a in articles}),
        "articles": articles,
    }
    page = dashboard_html(index, kb_config.load(root)["title"])
    prov.write_private(OUT / "kb-index.json", json.dumps(index, ensure_ascii=False, indent=1))

    seeds = [
        {
            "seed": a["claim"],
            "article": a["stem"],
            "category": a["category"],
            "path": a["path"],
            "sources": a["sources"],
        }
        for a in articles
        if a["claim"]
    ]
    prov.write_private(OUT / "content-seeds.json",
        json.dumps(
            {
                "generated": index["generated"],
                "inputs_hash": index["inputs_hash"],
                "note": "Mechanical extraction: every core claim = one seed candidate. "
                "Ranking and fit are judgment work, not script work.",
                "seed_count": len(seeds),
                "seeds": seeds,
            },
            ensure_ascii=False,
            indent=1,
        ),
    )
    prov.write_private(DASH, page)
    print(f"parsed:   {len(articles)} articles, 0 errors")
    print(f"index:    {OUT / 'kb-index.json'}  ({(OUT / 'kb-index.json').stat().st_size // 1024}KB)")
    print(f"seeds:    {len(seeds)} -> {OUT / 'content-seeds.json'}")
    print(f"dashboard:{DASH}")
    return 0


def dashboard_html(index: dict, title: str = "Knowledge Base") -> str:
    """Render once. User data cannot introduce new placeholders or executable markup."""
    tools = Path(__file__).resolve().parent
    template = (tools / "kb-search.html").read_text(encoding="utf-8")
    script = template.split("<script>", 1)[1].split("</script>", 1)[0]
    keys = ("stem", "category", "path", "title", "claim", "updated", "sources", "links", "words")
    rows = [{k: a[k] for k in keys} for a in index["articles"]]
    payload = json.dumps({"articles": rows, "categories": index["categories"]}, ensure_ascii=False)
    if not re.fullmatch("[0-9a-f]{64}", index["inputs_hash"]):
        raise ValueError("invalid index fingerprint")
    parts = {
        "HASH": index["inputs_hash"],
        "TITLE": html.escape(str(title)),
        "DATE": html.escape(str(index["generated"])),
        "ICON": base64.b64encode((tools / "ko-192.png").read_bytes()).decode("ascii"),
        "INDEX": payload.replace("<", "\\u003c"),
        "SCRIPT_HASH": base64.b64encode(hashlib.sha256(script.encode()).digest()).decode("ascii"),
    }
    return re.sub(r"@@([A-Z_]+)@@", lambda m: parts[m.group(1)], template)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Build kb-index.json, content-seeds.json and the search dashboard.")
    ap.add_argument("--root", default=str(ROOT), help="repo root; WIKI, OUT and DASH all resolve under it")
    sys.exit(build(Path(ap.parse_args().root).resolve()))
