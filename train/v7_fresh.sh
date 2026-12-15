#!/usr/bin/env bash
# 2026-12-15 (docs/hypotheses-v7.md): the no-legal-move probe (minutes), then v7xs-fresh (2 h), then its comparison with
# v7xs-unlock. Run again to resume.
#   bash train/v7_fresh.sh /mnt/c/Users/Jacobi/balatro-work
set -uo pipefail
WK="${1:?work folder}"
R="$(cd "$(dirname "$0")/.." && pwd)"
SRC="${BALATRO_SRC:-$HOME/balatro/local/source}"
mkdir -p "$WK/gold" "$WK/v7_fresh"
exec > >(tee -a "$WK/gold/v7_fresh.log") 2>&1
echo "== v7 fresh start $(date '+%F %T')  $(git -C "$R" log -1 --format='%h %s')"
[ -f "$WK/runs/v7xs-unlock/ckpt_00020.pt" ] || { echo "== no runs/v7xs-unlock/ckpt_00020.pt"; exit 1; }
( . "${BALATRO_HOME:-$HOME/balatro}/venv/bin/activate"
  echo "== probe $(date '+%T')"
  python3 "$R/tools/stuck_probe.py" --src "$SRC" --work "$WK" || echo "== probe failed (the run goes on)" )
if ! grep -q "stopped: time limit" "$WK/runs/v7xs-fresh/train.log" 2>/dev/null; then
  echo "== train $(date '+%T')"
  bash "$R/train/launch.sh" v7xs-fresh --work "$WK" || { echo "== train FAILED: stopping"; exit 1; }
fi
. "${BALATRO_HOME:-$HOME/balatro}/venv/bin/activate"
python3 "$R/analysis/update_share.py" "$WK/runs/v7xs-fresh" "$WK/runs/v7xs-unlock" --rounds 21-30 31-50 35-50 \
  | tee "$WK/v7_fresh/report.txt"
echo "== v7 fresh done $(date '+%F %T')"
