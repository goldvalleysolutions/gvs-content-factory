#!/usr/bin/env bash
# verify-local.sh: compile the Python files, lint the repository, and run the unit tests.
# Exit: non-zero if any step fails.
set -u
cd "$(dirname "$0")/.." || exit 2
FAILED=0
step() {
  local label=$1; shift
  if "$@" >.verify-local.log 2>&1; then
    echo "PASS  $label"
  else
    echo "FAIL  $label"
    sed 's/^/      /' .verify-local.log
    FAILED=1
  fi
}
step "py_compile tools/gvsdiagram.py scripts/lint-content.py" python3 -m py_compile tools/gvsdiagram.py scripts/lint-content.py
step "lint-content.py (repository)" python3 scripts/lint-content.py
step "unittest tests/" python3 -m unittest discover -s tests -v
rm -f .verify-local.log
if [ $FAILED -eq 0 ]; then echo "verify-local: PASS"; else echo "verify-local: FAIL"; fi
exit $FAILED
