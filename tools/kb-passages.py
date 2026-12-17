#!/usr/bin/env python3
"""Find exact lines in approved articles, or try the same lookup on the bundled demo."""
import argparse
import importlib.util
import json
from pathlib import Path
import re
import shutil
import sys
import tempfile

ROOT = Path(__file__).resolve().parent.parent
EXAMPLE = "How often should I turn the compost pile?"

spec = importlib.util.spec_from_file_location("kb_answers", ROOT / "tools/kb-answers.py")
answers = importlib.util.module_from_spec(spec)
spec.loader.exec_module(answers)
search = answers.evidence.load("kb-graph-query.py")


def choose_line(text, terms, section):
    """Prefer a body line with query words. Use the ranked section for inflected matches."""
    lines = text.splitlines()
    start = answers.writer.kblint.parse_header("\n".join(lines))["header_end"]
    if start is None:
        return None
    heading, best = "", None
    for number, line in enumerate(lines[start:], start + 1):
        match = re.match(r"^#{1,6}\s+(.+?)\s*$", line)
        if match:
            heading = match[1]
            continue
        if not line.strip() or heading.casefold() == "connections":
            continue
        hits = sorted(terms.intersection(search.tokenize(line)))
        score = (len(hits), bool(section) and heading == section, heading.casefold() == "core claim")
        if any(score) and (best is None or score > best[0]):
            best = score, number, heading, hits
    return best[1:] if best else None


def passages(wiki, question, k):
    data = search.verb_search(wiki.root, None, question, k, approved=wiki)
    if "error" in data:
        raise ValueError(data["error"])
    results = []
    for page in data["results"]:
        name = Path(page["path"]).relative_to("KB/wiki").as_posix()
        status, text, digest = wiki.page(name)
        if status != "approved":
            raise ValueError("article approval changed during search")
        selection = choose_line(text, set(data["terms"]), page["best_section"])
        if selection:
            line, section, hits = selection
            results.append({"title": page["title"], "section": section, "matched_terms": hits,
                            "citation": answers.evidence.pin_lines(name, text, digest, line, line)})
    wiki.check_snapshot()
    return {"query": question, "results": results, "degraded": data["degraded"], "retrieval": data["retrieval"]}


def receipt(wiki, result):
    pin = result["results"][0]["citation"]
    record = answers.capture(wiki, result["query"], pin["lines"][0],
                             [(pin["source"], pin["first"], pin["last"])])
    wiki.check_snapshot()
    return record


def display(value):
    """Keep control characters from pasted notes out of terminal output."""
    return "".join(ch if ch.isprintable() else " " for ch in value)


def render(result):
    if result["degraded"]:
        print(display(result["degraded"]), file=sys.stderr)
    if not result["results"]:
        print("No matching approved passages. Try a different term or run bin/kb status.")
    for page in result["results"]:
        pin = page["citation"]
        label = " / ".join(filter(None, (page["title"], page["section"])))
        if not page["matched_terms"]:
            label += " (page context)"
        print(f"\n{display(label)}")
        print("  " + display(pin["lines"][0]))
        print(f"  KB/wiki/{display(pin['source'])}:{pin['first']}")


def tour(question):
    source = ROOT / "examples/demo-wiki"
    if source.resolve() != source or any(p.is_symlink() for p in source.rglob("*")):
        raise ValueError("demo wiki must contain regular local files")
    with tempfile.TemporaryDirectory(prefix="kb-tour-") as work:
        root = Path(work).resolve()
        shutil.copytree(source, root / "KB/wiki")
        answers.writer.cmd_seal(root, answers.writer.parser().parse_args(["seal"]))
        wiki = answers.Wiki(root)
        result = passages(wiki, question, 1)
        print("SECOND BRAIN  /  Offline tour  /  Sample notes")
        print("\n" + display(question))
        render(result)
        if result["results"]:
            record = receipt(wiki, result)
            check = answers.inspect(answers.Wiki(root), record)
            if check["status"] != "current":
                raise ValueError("sample receipt failed its citation check")
            print("\nCitation checked. The quoted line matches the sealed page.")
    print("\nSample removed. Run make sandbox to keep a playground, or make init to start your own.")
    return int(not result["results"])


def main():
    parser = argparse.ArgumentParser(prog="bin/kb", description=__doc__)
    verbs = parser.add_subparsers(dest="verb", required=True)
    demo = verbs.add_parser("tour", help="try a search and receipt check in a temporary sample wiki")
    demo.add_argument("query", nargs="?", default=EXAMPLE)
    p = verbs.add_parser("passages", help="quote approved lines with their original file and line number")
    p.add_argument("query")
    p.add_argument("--root", type=Path, default=ROOT)
    p.add_argument("--k", type=int, default=3, help="number of ranked articles to inspect (1 to 50)")
    fmt = p.add_mutually_exclusive_group()
    fmt.add_argument("--json", action="store_true", help="output exact passages as JSON")
    fmt.add_argument("--receipt", action="store_true", help="output the first quotation as a private answer receipt")
    args = parser.parse_args()
    try:
        if args.verb == "tour":
            return tour(args.query)
        if not 1 <= args.k <= 50:
            raise ValueError("--k must be between 1 and 50")
        wiki = answers.Wiki(args.root)
        result = passages(wiki, args.query, args.k)
        if args.receipt:
            if not result["results"]:
                print("No approved passage found. No receipt produced.", file=sys.stderr)
                return 1
            print(json.dumps(receipt(wiki, result), indent=2))
        elif args.json:
            print(json.dumps(result, indent=2))
        else:
            render(result)
        return 0
    except (ValueError, OSError, TypeError, KeyError, answers.writer.Fail) as exc:
        print("kb: " + display(str(exc)), file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
