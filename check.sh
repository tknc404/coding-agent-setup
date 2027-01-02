#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
tools="$HOME/.cache/check-tools-ruff0.16.9-ds1.5.0"
[ -x "$tools/bin/detect-secrets-hook" ] || { python3 -m venv "$tools" && "$tools/bin/pip" install -q --disable-pip-version-check ruff==0.16.9 detect-secrets==1.5.0; }
PATH="$tools/bin:$PATH"
python3 checks/leaks.py
git ls-files -z | xargs -0 detect-secrets-hook --disable-filter detect_secrets.filters.heuristic.is_indirect_reference
[ "$(grep -c 'run:' .github/workflows/tests.yml)" = 1 ] || { echo "tests.yml has more than one run step: put the new check here, so CI and the pre-push hook stay the same"; exit 1; }
log="$(mktemp)"
python3 test_leaks.py > "$log" 2>&1 & leaks=$!
python3 test_setup.py
python3 test_vet.py
wait "$leaks" || { cat "$log"; exit 1; }
cat "$log"; rm "$log"
ruff check .
python3 checks/no_comments.py --all
