#!/usr/bin/env bash
# Model v7, the 7-deck data test (docs/hypotheses-v7.md, 2026-12-06 10:37 section): arms v7xs-ctl then v7xs-add7
# (each warm-started from runs/v7xs/best.pt, 12 passes), then the evals at Gold, temperature 0, seed set v7-add7,
# 1,000 seeds on each of the 15 decks for ctl, add7 and the base v7xs, then the report. Resumes: a trained arm is
# skipped, and eval_ladder resumes its own files.
#   bash train/v7_add7.sh /mnt/c/Users/Jacobi/balatro-work
set -uo pipefail
WK="${1:?work folder}"
R="$(cd "$(dirname "$0")/.." && pwd)"
SRC="${BALATRO_SRC:-$HOME/balatro/local/source}"
OUT="$WK/v7_add7"; mkdir -p "$OUT" "$WK/gold"
exec > >(tee -a "$WK/gold/v7_add7.log") 2>&1
echo "== v7 add7 start $(date '+%F %T')  $(git -C "$R" log -1 --format='%h %s')"
[ -f "$WK/runs/v7xs/best.pt" ] || { echo "== no runs/v7xs/best.pt"; exit 1; }
[ -d "$WK/teach_az_gold_7d_e4a/games" ] || { echo "== no teach_az_gold_7d_e4a"; exit 1; }
for arm in v7xs-ctl v7xs-add7; do
  if [ -f "$WK/runs/$arm/best.pt" ] && grep -q "imitation done" "$WK/runs/$arm/train.log" 2>/dev/null; then
    echo "== $arm already trained"; continue
  fi
  echo "== $arm train $(date '+%T')"
  bash "$R/train/launch.sh" "$arm" --work "$WK" || { echo "$arm FAILED: stopping"; exit 1; }
done
. "${BALATRO_HOME:-$HOME/balatro}/venv/bin/activate"
for pol in ctl add7 base; do
  if [ "$pol" = base ]; then W="$WK/runs/v7xs/best.pt"; else W="$WK/runs/v7xs-$pol/best.pt"; fi
  for deck in b_magic b_red b_ghost b_checkered b_nebula b_plasma b_black b_blue b_green b_yellow \
              b_zodiac b_abandoned b_erratic b_anaglyph b_painted; do
    echo "== eval $pol $deck $(date '+%T')"
    python3 "$R/tools/eval_ladder.py" --src "$SRC" --weights "$W" --back "$deck" --stake 8 --temp 0 \
      --games 1000 --seed-set v7-add7 --workers 12 --out "$OUT/${pol}_${deck}.jsonl" | tail -1
  done
  python3 "$R/analysis/v7_add7_report.py" "$OUT" | tee "$OUT/report.txt"
done
echo "== v7 add7 done $(date '+%F %T')"
