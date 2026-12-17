#!/usr/bin/env bash
# A persistent sample instance, isolated from personal notes and repository history.
set -euo pipefail
SRC="$(cd "$(dirname "$0")/.." && pwd)"
if [ "$#" -gt 1 ]; then echo "usage: scripts/sandbox.sh [parent-folder]" >&2; exit 2; fi
DEST="${1:-$(mktemp -d "${TMPDIR:-/tmp}/kb-sandbox.XXXXXX")}"
python3 -B "$SRC/scripts/sandbox.py" "$DEST/repo"
cd "$DEST/repo"
printf 'Preparing sample in %q\n' "$PWD"
./bootstrap.sh --owner sandbox --demo --no-verify
# verify includes every test suite, with the correction loop last.
make -s verify
printf '\nSandbox ready. Your sample owner id is sandbox.\n  cd %q\n' "$PWD"
printf '%s\n' '  bin/kb passages "How often should I turn the compost pile?"' \
  '  Open KB/output/kb-search.html in a browser to explore your sample notes.' \
  '  The playground stays here until you discard this repo folder.'
