#!/bin/bash
# Run SWI-Prolog on all .pl files in a directory and print their output.
#
# Usage:
#   bash scripts/run_swipl.sh <case_directory> [--verbose]
#
# Environment variables:
#   TIMEOUT_DURATION: Seconds before timeout (default: 10)
#   STDERR_DIR: if set, each program's stderr (errors, warnings) is saved to
#               $STDERR_DIR/<file>.stderr instead of discarded. stdout is unchanged.
#
# Output format (stdout):
#   For each .pl file: filename, then SWI-Prolog stdout, then on timeout:
#   "Result: timeout"

case_directory="${1:-cases}"
TIMEOUT_DURATION="${TIMEOUT_DURATION:-10}"
VERBOSE=false

if [[ "$*" == *"--verbose"* ]]; then
  VERBOSE=true
fi

trap "exit" SIGINT

for file in "$case_directory"/*.pl; do
  echo "$file"
  # Capture stdout so it can always be terminated with a newline: a program whose last
  # output lacks one (e.g. format('housing_answer(~w).', [R]) with no ~n) would otherwise
  # be glued to the next filename line, and the parsers would read that line as a path
  # and lose the answer.
  if [ "$VERBOSE" = true ]; then
    out=$(timeout --signal=TERM --kill-after=2s "$TIMEOUT_DURATION" swipl -q -f "$file" < /dev/null)
  elif [ -n "${STDERR_DIR:-}" ]; then
    mkdir -p "$STDERR_DIR"
    out=$(timeout --signal=TERM --kill-after=2s "$TIMEOUT_DURATION" swipl -q -f "$file" < /dev/null 2>"$STDERR_DIR/$(basename "$file").stderr")
  else
    out=$(timeout --signal=TERM --kill-after=2s "$TIMEOUT_DURATION" swipl -q -f "$file" < /dev/null 2>/dev/null)
  fi
  rc=$?
  [ -n "$out" ] && printf '%s\n' "$out"
  if [ $rc -eq 124 ]; then
    echo "Result: timeout"
    echo "Label: -2"
  fi
done
