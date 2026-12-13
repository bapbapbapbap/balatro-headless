#!/usr/bin/env bash
# Completionist++ on one new save, phase 1 (docs/hypotheses-v7.md, 2026-12-13 13:21 section): v7xs-add7, frozen,
# temperature 0, plays a new profile run after run on random seeds until the game's record shows a Gold win on
# every deck (or a stop rule fires), then the whole save is replayed and checked on a new profile.
# First a pre-flight: 2 runs into a throwaway save, checked the same way, so a fault shows up in minutes.
# Resumes: play_save.py rebuilds the profile from the file and continues.
#   bash train/v7_save.sh /mnt/c/Users/Jacobi/balatro-work
set -uo pipefail
WK="${1:?work folder}"
R="$(cd "$(dirname "$0")/.." && pwd)"
SRC="${BALATRO_SRC:-$HOME/balatro/local/source}"
W="$WK/runs/v7xs-add7/best.pt"
SAVE="$WK/saves/cplus1.jsonl"
mkdir -p "$WK/saves" "$WK/gold"
exec > >(tee -a "$WK/gold/v7_save.log") 2>&1
echo "== v7 save start $(date '+%F %T')  $(git -C "$R" log -1 --format='%h %s')"
[ -f "$W" ] || { echo "== no $W"; exit 1; }
. "${BALATRO_HOME:-$HOME/balatro}/venv/bin/activate"
if [ ! -f "$SAVE" ]; then
  echo "== pre-flight $(date '+%T')"
  rm -f "$WK/saves/preflight.jsonl"
  python3 "$R/tools/play_save.py" --src "$SRC" --weights "$W" --save "$WK/saves/preflight.jsonl" --runs 2 \
    || { echo "== pre-flight play FAILED: stopping"; exit 1; }
  python3 "$R/train/verify_games.py" --src "$SRC" --save "$WK/saves/preflight.jsonl" \
    || { echo "== pre-flight check FAILED: stopping"; exit 1; }
fi
echo "== save $(date '+%T')"
python3 "$R/tools/play_save.py" --src "$SRC" --weights "$W" --save "$SAVE" --runs 5000
echo "== check $(date '+%T')"
python3 "$R/train/verify_games.py" --src "$SRC" --save "$SAVE" | tail -6
echo "== v7 save done $(date '+%F %T')"
