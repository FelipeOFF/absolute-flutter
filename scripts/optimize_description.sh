#!/usr/bin/env bash
#
# Optimize (or at minimum validate) the absolute-flutter skill's trigger
# description against evals/trigger-eval.json.
#
# WHY: the SKILL.md `description` is the sole signal Claude uses to decide
# whether to consult this skill. After editing the skill, run this to confirm
# the description still fires on the right requests and ignores the near-misses.
#
# It prefers the full optimization loop from the skill-creator plugin (which
# proposes better descriptions, splitting the eval set into train/test). If that
# plugin is not installed, it falls back to scripts/validate_description.py — a
# self-contained PASS/FAIL trigger check with no external dependency.
#
# Usage:
#   scripts/optimize_description.sh                 # auto-detect
#   MODEL=claude-opus-4-8 scripts/optimize_description.sh
#   MAX_ITER=5 scripts/optimize_description.sh
#   scripts/optimize_description.sh --validate-only # skip the loop, just check
#
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SKILL_DIR="$ROOT/skills/absolute-flutter"
EVAL="$ROOT/evals/trigger-eval.json"
MODEL="${MODEL:-claude-opus-4-8}"
MAX_ITER="${MAX_ITER:-5}"

if ! command -v claude >/dev/null 2>&1; then
  echo "error: the 'claude' CLI is required on PATH." >&2
  exit 127
fi

run_validate() {
  echo ">> Running self-contained validation (scripts/validate_description.py)"
  exec python3 "$ROOT/scripts/validate_description.py" \
    --skill-path "$SKILL_DIR" --eval-set "$EVAL" --model "$MODEL"
}

if [ "${1:-}" = "--validate-only" ]; then
  run_validate
fi

# Look for an installed skill-creator plugin (path layout: .../skills/skill-creator/scripts/run_loop.py)
SC=""
if [ -d "$HOME/.claude/plugins" ]; then
  SC="$(find "$HOME/.claude/plugins" -type f -path '*skills/skill-creator/scripts/run_loop.py' 2>/dev/null | head -1)"
fi

if [ -n "$SC" ]; then
  SC_DIR="$(cd "$(dirname "$SC")/.." && pwd)"
  echo ">> Using skill-creator optimization loop at: $SC_DIR"
  cd "$SC_DIR"
  exec python3 -m scripts.run_loop \
    --eval-set "$EVAL" \
    --skill-path "$SKILL_DIR" \
    --model "$MODEL" \
    --max-iterations "$MAX_ITER" \
    --verbose
fi

echo ">> skill-creator plugin not found — falling back to validation only."
echo "   (Install the skill-creator plugin to get the full optimization loop.)"
run_validate
