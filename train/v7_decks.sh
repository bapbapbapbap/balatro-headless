#!/usr/bin/env bash
# Model v7, the deck generalization test (docs/hypotheses-v7.md, 2026-12-02 09:22 section): the chosen arm's best.pt
# at Gold, temperature 0, seed set v7-decks, the same 1,000 seeds on each of the 15 decks; then the report. Resumes.
# Blue, Green, Yellow first (they set r_ref), then the 12 new decks.
#   bash train/v7_decks.sh /mnt/c/Users/Jacobi/balatro-work [arm]      (arm: the size rule's pick, default xs)
set -uo pipefail
WK="${1:?work folder}"
ARM="${2:-xs}"
R="$(cd "$(dirname "$0")/.." && pwd)"
SRC="${BALATRO_SRC:-$HOME/balatro/local/source}"
OUT="$WK/v7_decks"; mkdir -p "$OUT" "$WK/gold"
exec > >(tee -a "$WK/gold/v7_decks.log") 2>&1
. "${BALATRO_HOME:-$HOME/balatro}/venv/bin/activate"
W="$WK/runs/v7$ARM/best.pt"
[ -f "$W" ] || { echo "== v7$ARM: no best.pt at $W"; exit 1; }
echo "== v7 deck test: v7$ARM, $(date '+%F %T')  $(git -C "$R" log -1 --format='%h %s')"
for deck in b_blue b_green b_yellow b_red b_black b_magic b_nebula b_ghost b_abandoned b_checkered b_zodiac \
            b_painted b_anaglyph b_plasma b_erratic; do
  echo "== v7$ARM $deck $(date '+%T')"
  python3 "$R/tools/eval_ladder.py" --src "$SRC" --weights "$W" --back "$deck" --stake 8 --temp 0 \
    --games 1000 --seed-set v7-decks --workers 12 --out "$OUT/v7${ARM}_${deck}.jsonl" | tail -2
done
python3 "$R/analysis/v7_decks_report.py" "$OUT" "$ARM" | tee "$OUT/report.txt"
echo "== v7 deck test done $(date '+%F %T')"
