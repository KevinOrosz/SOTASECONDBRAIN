#!/usr/bin/env bash
# Create a second-brain instance. On rerun, keep personal data and rebuild generated files.
#   ./bootstrap.sh                 asks for your owner id
#   ./bootstrap.sh --owner sam     no prompt
#   ./bootstrap.sh --demo          start from the example wiki instead of one welcome page
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$HERE"
for option in "$@"; do
  case "$option" in -h|--help) exec python3 scripts/bootstrap.py --help ;; esac
done
say() { printf '  %s\n' "$*"; }
echo "second-brain-loop bootstrap"

# 1. prerequisites
command -v python3 >/dev/null || { echo "need python3 (3.9 or newer)" >&2; exit 1; }
python3 -c 'import sys; sys.exit(0 if sys.version_info >= (3, 9) else 1)' \
  || { echo "need python3 >= 3.9, found $(python3 -V 2>&1)" >&2; exit 1; }
command -v git >/dev/null || { echo "need git (package versioning and legacy undo fallback)" >&2; exit 1; }
say "python3 $(python3 -c 'import platform; print(platform.python_version())') and git found"

if ! python3 -c 'import sys; sys.exit(sys.version_info < (3, 11))'; then
  say "Legacy Python runtime. Install a maintained Python 3.11 or newer for security updates."
fi

# Prepare only missing instance data. Git staging and commits are left to the owner.
python3 scripts/bootstrap.py "$@"

# Build derived files, then establish the first seal.
python3 tools/kb-index.py >/dev/null
python3 tools/kb-graph.py >/dev/null
say "built search index + graph"
if [ ! -f KB/inbox/_seal.json ]; then
  python3 tools/kb-write.py seal >/dev/null
  say "sealed KB/wiki (every page hash recorded)"
else
  say "seal exists, kept"
fi

for option in "$@"; do
  if [ "$option" = --no-verify ]; then exit 0; fi
done
echo
exec bash scripts/verify.sh
