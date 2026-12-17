![Second Brain by Kevin Orosz, with a mountain lake and a red sun](docs/assets/ink-tide.jpg)

# From a question to a reviewed page

Start in a [fresh clone](README.md#try-a-question) with Python, Git and Make on macOS or Linux. This walkthrough uses the bundled gardening notes. To work with your own sources, return to the original clone and run `make init` there.

## Start a sample library

```bash
make sandbox
```

When verification finishes, run the **`cd` command it prints**. The rest of this guide runs inside that sample folder. Your regular instance stays separate.

## Check one quotation

```bash
bin/kb passages "How often should I turn the compost pile?" --k 1
bin/kb passages "How often should I turn the compost pile?" --receipt > KB/output/compost.answer.json
bin/kb answers check KB/output/compost.answer.json
```

Look for `"status": "current"`. Compare the exact line at `KB/wiki/gardening/composting.md:13` with `KB/RAW/soil-notes.md`. Open `KB/output/kb-search.html` to follow the connection to *Soil Health*. The receipt contains a copy of the quote. Keep it private.

## Propose a page

These commands create a draft in the sample output folder, cite the garden journal and submit it to the review inbox. Read `KB/RAW/garden-journal.md` first and decide which sentences are observations and which are suggestions.

```bash
cat > KB/output/field-check.md <<'DRAFT'
# A morning field check

## Core Claim
Check the soil near the roots before watering. A gardener can record the result alongside a planting experiment without assuming that one plant helped another.

## Evidence
The garden journal suggests pushing a finger into the soil to the second knuckle to feel how moist the root zone is. It recommends watering at the base of the plant early in the morning. These are two separate observations to record in the notebook. What did the soil feel like, and when did the bed receive water?

The journal also mentions basil near tomatoes. It calls for treating traditional pairings as experiments. A useful entry could identify the bed, the date and which plants grew together. A single entry would document the arrangement. It would leave the question of whether the pairing helped open for later comparison.
DRAFT

bin/kb write put --agent GURU --kind article --category gardening \
  --slug morning-field-check --type article --confidence moderate \
  --source-ref raw:garden-journal.md --body-file KB/output/field-check.md
bin/kb write list --diff
```

The draft is pending. Look at its proposed path, its evidence and any overlaps. No approval is needed to stop here.

## Review as the owner

If you decide to approve the sample, replace `ID_FROM_LIST` with the complete ID from the last command. Read the confirmation prompt and enter `approve` only for the change you reviewed.

```bash
make land ID=ID_FROM_LIST
make status
```

To undo the same approval, use `make unland ID=ID_FROM_LIST REASON="practice"`. Run `make verify` to recheck the library. If you see a failed check, read the indicated error before retrying.

[Use your own notes](docs/UPGRADING.md#import-existing-notes) · [Save a backup](docs/BACKUPS.md) · [Correct an answer](docs/CORRECTION-TUTORIAL.md) · [Return to the guide](README.md)
