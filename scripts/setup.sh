#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REPO_ROOT"

chmod +x .githooks/pre-commit scripts/apply.py scripts/setup.sh
git config core.hooksPath .githooks

python3 scripts/apply.py init

echo ""
echo "job-pilot is initialized."
echo "Next steps:"
echo "  1. Drop your CV PDF into private/cv/CV.pdf"
echo "  2. Open this repo in T3 Code and ask the agent to run cv-ingest on private/cv/CV.pdf"
echo "  3. Start a thread with your target roles & locations to discover and apply!"
