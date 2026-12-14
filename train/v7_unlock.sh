#!/usr/bin/env bash
# Stage 2 practice (docs/hypotheses-v7.md, 2026-12-14 16:53 section): v7xs-unlock (PPO, 10 h), then the registered
# test, the run's latest.pt vs add7 on the same seeds at White on cplus2's profile. Resumes (launch.sh resumes the run).
#   bash train/v7_unlock.sh /mnt/c/Users/Jacobi/balatro-work
set -uo pipefail
WK="${1:?work folder}"
R="$(cd "$(dirname "$0")/.." && pwd)"
SRC="${BALATRO_SRC:-$HOME/balatro/local/source}"
OUT="$WK/v7_unlock"; mkdir -p "$OUT" "$WK/gold"
exec > >(tee -a "$WK/gold/v7_unlock.log") 2>&1
echo "== v7 unlock start $(date '+%F %T')  $(git -C "$R" log -1 --format='%h %s')"
[ -f "$WK/runs/v7xs-add7/best.pt" ] || { echo "== no runs/v7xs-add7/best.pt"; exit 1; }
[ -f "$WK/saves/cplus2_profile.json" ] || { echo "== no saves/cplus2_profile.json"; exit 1; }
if [ ! -f "$WK/runs/v7xs-unlock/latest.pt" ] || ! grep -q "stopped" "$WK/runs/v7xs-unlock/train.log" 2>/dev/null; then
  echo "== train $(date '+%T')"
  bash "$R/train/launch.sh" v7xs-unlock --work "$WK" || { echo "== train FAILED: stopping"; exit 1; }
fi
. "${BALATRO_HOME:-$HOME/balatro}/venv/bin/activate"
echo "== test $(date '+%T')"
python3 "$R/tools/unlock_test.py" --src "$SRC" --profile "$WK/saves/cplus2_profile.json" \
  --weights "$WK/runs/v7xs-unlock/latest.pt" "$WK/runs/v7xs-add7/best.pt" --games 200 --workers 12 \
  --out "$OUT/test.jsonl" | grep -v " of .* games$" | tee "$OUT/report.txt"
echo "== v7 unlock done $(date '+%F %T')"
