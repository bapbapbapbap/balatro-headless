#!/usr/bin/env bash
# Model v7: AnteZero's recorded Gold games on the 7 decks the deck test flagged as needing teacher data
# (docs/hypotheses-v7.md, 2026-12-05 section). Data only: no training. Records in steps of games per deck
# (500, 1000, 2000, 4000, 6000; 6,000 = what B/G/Y got) and labels each step before the next, so a stop at any
# time leaves a fully labeled, deck-balanced prefix. Seeds: their own stream (az-teach-7d). Resumes.
#   bash train/v7_teach7.sh /mnt/c/Users/Jacobi/balatro-work
set -uo pipefail
WK="${1:?work folder}"
R="$(cd "$(dirname "$0")/.." && pwd)"
SRC="${BALATRO_SRC:-$HOME/balatro/local/source}"
AZ="${ANTEZERO:-$HOME/balatro/antezero}"
CKPT="$WK/antezero/antezero-v0.2.0.pt"
REC="$WK/teach_az_gold_7d"; LAB="$WK/teach_az_gold_7d_e4a"
DECKS="b_magic,b_red,b_ghost,b_checkered,b_nebula,b_plasma,b_black"
mkdir -p "$WK/gold" "$REC" "$LAB"
exec > >(tee -a "$WK/gold/v7_teach7.log") 2>&1
. "${BALATRO_HOME:-$HOME/balatro}/venv/bin/activate"
[ -f "$CKPT" ] || { echo "== no checkpoint at $CKPT"; exit 1; }
[ -d "$AZ" ] || { echo "== no AnteZero clone at $AZ"; exit 1; }
cd "$R/reproduce/antezero"
echo "== v7 teacher data, 7 decks: $(date '+%F %T')  $(git -C "$R" log -1 --format='%h %s')"
for PC in 500 1000 2000 4000 6000; do
  echo "== step $PC per deck: record $(date '+%T')"
  python3 teach_az.py record --az "$AZ" --ckpt "$CKPT" --backs "$DECKS" --stakes 8 --per-cell "$PC" \
    --seed-stream az-teach-7d --threads 8 --out "$REC" | tail -3
  echo "== step $PC per deck: label $(date '+%T')"
  python3 teach_az.py label --src "$SRC" --dir "$REC" --to "$LAB" --enc 4 --growth az-gold-a --workers 12 | tail -1
  echo "== step $PC per deck: report $(date '+%T')"
  python3 teach_az.py report --dir "$REC" --to "$LAB" | tee "$LAB/report_$PC.txt"
done
echo "== v7 teacher data done $(date '+%F %T')"
