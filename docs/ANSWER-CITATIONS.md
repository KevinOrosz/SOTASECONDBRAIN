# Check previously delivered answers

Use a private folder for receipts. They contain the full question, answer, wiki paths and quoted text. The CLI writes JSON to stdout. The shell redirections below save files only where you choose.

## Find a line to cite

Start with `bin/kb tour` to test the complete lookup on temporary sample pages. It uses a sealed copy of the bundled example wiki and removes that copy on exit. Try `bin/kb tour "spaced repetition"` for another topic. The tour leaves your instance alone.

In an initialized instance, use `bin/kb passages` to see a line from each top-ranked article, with the file name and line number. For example, in a demo instance run the following commands.

```bash
bin/kb passages "How often should I turn the compost pile?"
bin/kb passages "How often should I turn the compost pile?" --k 2 --json
```

The command searches the same approved pages as `bin/kb query --approved-only`. It picks one body line per page, favoring words in the question and then the best-ranked section. If no exact tokens match, a result marked **page context** supplies a related passage. Read the section before using the quote. The command returns text from the page and makes no judgment about its accuracy.

- `--k` sets how many articles to inspect, from 1 to 50. The default is 3. Articles without suitable body text are skipped.
- `--json` returns a `results` array. Each citation includes a path relative to `KB/wiki`, a SHA-256 hash, one-based line numbers and the original text. Terminal output replaces control characters with spaces.
- `--receipt` writes an answer receipt to standard output using the first quotation as the entire answer. No match produces no receipt and exits 1. Invalid input or a missing seal exits 2.
- `--root` selects a different instance. The [local MCP adapter](CORRECTION-FIRST.md#local-mcp) exposes the same read-only lookup as `kb_passages`.

To keep and later recheck one quote, choose a fresh private location. These commands assume the demo wiki is installed.

```bash
receipts="$(mktemp -d)"
bin/kb passages "How often should I turn the compost pile?" --receipt > "$receipts/compost.answer.json" &&
  bin/kb answers check "$receipts/compost.answer.json"
```

The sample uses a temporary directory. Move a receipt you need long-term to a private location. Files ending in `.answer.json` are ignored by the supplied Git settings. A receipt holds excerpts in plain text.

## Check a written answer

1. **Capture** a reply with one or more cited wiki passages. Page paths are relative to `KB/wiki`. Line numbers are one-based and inclusive. The cited bytes must match the wiki seal or ledger.
2. **Check** a receipt after changes. Unchanged pages pass. If the exact quotation persists on a revised page, review its new context. Missing, repeated, removed or directly edited passages require citation review.
3. **Audit** a folder. The command checks top-level `*.answer.json` files in name order, reports each result and counts malformed receipts separately.
4. **Queue** the review work. Results are grouped by affected page and sorted by number of affected receipt files. Each entry names the question, receipt file and finding. Invalid receipts and changed histories have no trustworthy page assignment.

Example using an existing sealed instance and a private directory:

    bin/kb answers capture --question "When is the meeting?" --answer-file reply.md \
      --cite operations/meeting.md 12 13 > private/meeting.answer.json
    bin/kb answers check private/meeting.answer.json
    bin/kb answers audit private
    bin/kb answers queue private

Repeat `--cite PAGE FIRST LAST` for another passage. Use `bin/kb answers --root /path/to/instance COMMAND ...` for another brain. Use an absolute answer-file or receipt directory when launching from outside the repository, since the bin wrapper changes to the repository directory.

Receipts carry a checksum over the question, answer, citations and history reference. Verification checks the original seal and ledger prefix, allowing later ledger entries. A changed seal, shortened ledger or changed prefix yields `history_changed`. Identical copies of an instance share history. Checksums detect accidental edits and provide no signer identity. A current citation confirms the captured text remains on a matching approved page. A human or external judge must assess whether it supports the answer. Following RAW source changes is a separate [evidence review](EVIDENCE-REVIEW.md).

Exit codes: 0 for successful capture or an all-current review, 1 when review is needed, 2 for a command error, including an empty collection or malformed individual receipt.
