#!/usr/bin/env bash
# Model v7 size pilot (docs/hypotheses-v7.md, 2026-12-02 09:22): smoke run, then arms s, m, xs one after another
# (each: pre-flight checks, imitation from random weights, the run's short eval, stop). Re-running resumes: an arm
# whose runs/<arm>/best.pt exists and whose train.log says it stopped is skipped.
#   bash train/v7_pilot.sh /mnt/c/Users/Jacobi/balatro-work
set -uo pipefail
WK="${1:?work folder}"
R="$(cd "$(dirname "$0")/.." && pwd)"
LOG="$WK/gold/v7_pilot.log"
exec > >(tee -a "$LOG") 2>&1
echo "== v7 pilot start ($(git -C "$R" log --oneline -1))"
if [ ! -f "$WK/runs/v7s-smoke/best.pt" ]; then
  echo "== smoke (v7s, 40 games, one pass)"
  bash "$R/train/launch.sh" v7s --work "$WK" --smoke || { echo "smoke FAILED: stopping"; exit 1; }
fi
for arm in v7s v7m v7xs; do
  if [ -f "$WK/runs/$arm/best.pt" ] && grep -q "stage 1 scored" "$WK/runs/$arm/train.log" 2>/dev/null; then
    echo "== $arm already done"; continue
  fi
  echo "== $arm"
  bash "$R/train/launch.sh" "$arm" --work "$WK" || { echo "$arm FAILED: stopping"; exit 1; }
done
echo "== v7 pilot done: next, train/v7_eval.sh"
