<picture>
  <source media="(prefers-reduced-motion: reduce)" srcset="docs/assets/ink-tide.jpg">
  <img src="docs/assets/ink-tide.gif" alt="SOTA Second Brain by Kevin Orosz. Cranes cross a mountain lake in ink and vermilion." width="1500">
</picture>

# SOTASECONDBRAIN

Search your Markdown notes, quote the exact line behind an answer and check whether that line still holds up after an edit.

[Quickstart](QUICKSTART.md) · [Import notes](docs/UPGRADING.md#import-existing-notes) · [Connect an agent](docs/AGENTS.md) · [CI](https://github.com/KevinOrosz/SOTASECONDBRAIN/actions/workflows/ci.yml) · [MIT](LICENSE)

## Try a question

On macOS or Linux, use Git and a maintained Python 3 release. The local tools use the standard library. No server, model account or API key is required.

```bash
git clone https://github.com/KevinOrosz/SOTASECONDBRAIN.git
cd SOTASECONDBRAIN
bin/kb tour
```

**How often should I turn the compost pile?** The tour searches a temporary copy of the sample notes. Here’s the end of the matching line.

> Turning the pile weekly keeps it aerobic and stops the smell.
>
> [Composting, line 13](examples/demo-wiki/gardening/composting.md#evidence) · [Original soil notes](examples/demo-raw/soil-notes.md)

The tour checks that the quotation matches the saved page, then removes its sample workspace. You decide whether the source supports the conclusion. Try another question with `bin/kb tour "spaced repetition"`.

> [!TIP]
> **Prefer a guided start?** Open this folder in a file-aware agent and type **`WIZARD`**. The [setup guide](souls/WIZARD/soul.md) walks through a question and a proposal. Review your agent provider’s data settings before letting it read personal notes.

## User guide

| What you want | Where to start |
|---|---|
| Experiment with the sample library | `make sandbox` prints a folder to keep. Follow the [worked example](QUICKSTART.md). |
| Set up your own library | Run `make init` in the clone. Pick a short lowercase owner ID. You’ll need Make and Git. |
| Bring existing notes | Preview a folder with the [importer](docs/UPGRADING.md#import-existing-notes). Review its proposals before approving any. |
| Update an existing installation | [Back up your instance](docs/BACKUPS.md) first, then read the [upgrade notes](docs/UPGRADING.md). |

### Find a passage

After `make init`, start with the welcome page. Replace the search terms as your wiki grows.

```bash
bin/kb query "welcome"
bin/kb passages "welcome" --k 1
```

`query` ranks pages using text and links. `passages` retrieves lines from approved pages and includes their paths and line numbers. Use `--json` for a tool or `--receipt` to save the first quote for a [later check](docs/ANSWER-CITATIONS.md). The [evidence guide](docs/EVIDENCE-REVIEW.md) helps you trace changes to the underlying sources.

### Browse offline

Open `KB/output/kb-search.html` in a browser. Search titles, claims, paths or sources. Choose a category, sort by date, or follow a backlink to the pages that cite a note. Press `/` to search, use the arrow keys to browse and press `Esc` to reset.

The browser reads a snapshot with its own ranking. Run `bin/kb index` to refresh it. Keep that HTML file private. It contains excerpts from your wiki.

### Grow the library

Save source material in `KB/RAW/`. Ask an [agent](docs/AGENTS.md) to propose a page grounded in a source, or [write one yourself](QUICKSTART.md#propose-a-page). Review the changes before they enter the wiki.

```bash
bin/kb write list --diff
make status
```

As the owner, use `make land ID=…` to approve a proposal. Use the full ID printed by the list command. The ledger records the change, and `make unland ID=… REASON="needs revision"` requests an undo. For a wrong answer, the [correction tutorial](docs/CORRECTION-TUTORIAL.md) turns the fix into a reviewed edit and a repeatable test.

> [!IMPORTANT]
> **Approval is a workflow rule.** A process with write access can bypass it. An owner ID alone cannot authenticate a person. [Trust boundaries](docs/TRUST.md) covers optional signed approvals and the limits of the checks.

### Keep your data separate

The package ignores `KB/` and `evals/` in Git. Keep those exclusions. Store backups and answer receipts privately and check that a backup restores before relying on it. [Restore instructions](docs/BACKUPS.md)

Run `make verify` after changes. Look for `RESULT: 0 fail(s)` and review warnings. A failed health check names the problem. Preserve your files and inspect that message before retrying an approval or changing a seal.

## For builders

| Topic | Reference |
|---|---|
| Agent access and the local MCP server | [Agent rules](docs/AGENTS.md) · [Roles](docs/SWARM.md) · [Integrations](docs/CORRECTION-FIRST.md) |
| Storage, indexes and checks | [Architecture](docs/ARCHITECTURE.md) · [Specification](docs/SPEC.md) · [Settings](kb.example.json) |
| Testing and maintenance | [Contributing](CONTRIBUTING.md) · [Changelog](CHANGELOG.md) · [Private security reports](SECURITY.md) |

Pair the library with [SOTACOMMAND](https://github.com/KevinOrosz/SOTACOMMAND) to give a team of agents shared research and a review inbox. [Connect the two projects](https://github.com/KevinOrosz/SOTACOMMAND/blob/main/integrations/second-brain/README.md).

Built by [Kevin Orosz](https://github.com/KevinOrosz). Released under the [MIT license](LICENSE).
