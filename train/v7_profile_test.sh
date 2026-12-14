#!/usr/bin/env bash
# The save-profile read and test (docs/hypotheses-v7.md, 2026-12-13 23:35 section): rebuild saves/cplus1.jsonl's
# profile and list what is still locked, then v7xs-add7 at Gold, temperature 0, seed set v7-add7, 1,000 seeds on
# each of the 15 decks with that profile's unlock state, then the report against add7's fully unlocked eval of 12-06.
# A 20-game smoke on Black first. Resumes (eval_ladder resumes its files; the read is skipped once written).
#   bash train/v7_profile_test.sh /mnt/c/Users/Jacobi/balatro-work
set -uo pipefail
WK="${1:?work folder}"
R="$(cd "$(dirname "$0")/.." && pwd)"
SRC="${BALATRO_SRC:-$HOME/balatro/local/source}"
W="$WK/runs/v7xs-add7/best.pt"
PROF="$WK/saves/cplus1_profile.json"
OUT="$WK/v7_profile"; mkdir -p "$OUT" "$WK/gold"
exec > >(tee -a "$WK/gold/v7_profile_test.log") 2>&1
echo "== v7 profile test start $(date '+%F %T')  $(git -C "$R" log -1 --format='%h %s')"
. "${BALATRO_HOME:-$HOME/balatro}/venv/bin/activate"
if [ ! -s "$PROF" ]; then
  echo "== read $(date '+%T')"
  python3 "$R/tools/save_profile.py" --src "$SRC" --save "$WK/saves/cplus1.jsonl" --out "$PROF" \
    || { echo "== read FAILED: stopping"; exit 1; }
fi
echo "== smoke $(date '+%T')"
rm -f "$OUT/smoke.jsonl"
python3 "$R/tools/eval_ladder.py" --src "$SRC" --weights "$W" --profile "$PROF" --back b_black --stake 8 --temp 0 \
  --games 20 --seed-set v7-add7 --workers 12 --out "$OUT/smoke.jsonl" | tail -3 \
  || { echo "== smoke FAILED: stopping"; exit 1; }
grep -q '"error"' "$OUT/smoke.jsonl" && { echo "== smoke had errors: stopping"; grep -m1 '"error"' "$OUT/smoke.jsonl" | cut -c1-600; exit 1; }
for deck in b_black b_plasma b_magic b_red b_ghost b_checkered b_nebula b_blue b_green b_yellow \
            b_zodiac b_abandoned b_erratic b_anaglyph b_painted; do
  echo "== eval $deck $(date '+%T')"
  python3 "$R/tools/eval_ladder.py" --src "$SRC" --weights "$W" --profile "$PROF" --back "$deck" --stake 8 --temp 0 \
    --games 1000 --seed-set v7-add7 --workers 12 --out "$OUT/add7_${deck}.jsonl" | tail -1
done
python3 "$R/analysis/v7_profile_report.py" "$WK" | tee "$OUT/report.txt"
echo "== v7 profile test done $(date '+%F %T')"
