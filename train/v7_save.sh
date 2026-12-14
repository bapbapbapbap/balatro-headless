#!/usr/bin/env bash
# Completionist++ on one new save, phase 1 (docs/hypotheses-v7.md, 2026-12-13 13:21 section): v7xs-add7, frozen,
# temperature 0, plays a new profile run after run on random seeds until the game's record shows a Gold win on
# every deck (or a stop rule fires), then the whole save is replayed and checked on a new profile.
# First a pre-flight: 2 runs into a throwaway save, checked the same way, so a fault shows up in minutes.
# Resumes: play_save.py rebuilds the profile from the file and continues.
# Attempt 2 on (12-14): the player goes to the main menu after every run (career unlocks), checked first by
# tools/check_main_menu.py. The second argument names the save (default cplus1, attempt 1's file).
#   bash train/v7_save.sh /mnt/c/Users/Jacobi/balatro-work cplus2
set -uo pipefail
WK="${1:?work folder}"
R="$(cd "$(dirname "$0")/.." && pwd)"
SRC="${BALATRO_SRC:-$HOME/balatro/local/source}"
W="$WK/runs/v7xs-add7/best.pt"
NAME="${2:-cplus1}"
SAVE="$WK/saves/$NAME.jsonl"
mkdir -p "$WK/saves" "$WK/gold"
exec > >(tee -a "$WK/gold/v7_save_$NAME.log") 2>&1
echo "== v7 save start $(date '+%F %T')  $(git -C "$R" log -1 --format='%h %s')"
[ -f "$W" ] || { echo "== no $W"; exit 1; }
. "${BALATRO_HOME:-$HOME/balatro}/venv/bin/activate"
if [ ! -f "$SAVE" ]; then
  echo "== pre-flight $(date '+%T')"
  python3 "$R/tools/check_main_menu.py" --src "$SRC" || { echo "== main-menu check FAILED: stopping"; exit 1; }
  python3 "$R/tools/check_moves.py" --src "$SRC" || { echo "== moves check FAILED: stopping"; exit 1; }
  rm -f "$WK/saves/preflight.jsonl"
  python3 "$R/tools/play_save.py" --src "$SRC" --weights "$W" --save "$WK/saves/preflight.jsonl" --runs 2 \
    || { echo "== pre-flight play FAILED: stopping"; exit 1; }
  python3 "$R/train/verify_games.py" --src "$SRC" --save "$WK/saves/preflight.jsonl" \
    || { echo "== pre-flight check FAILED: stopping"; exit 1; }
fi
echo "== save $(date '+%T')"
python3 "$R/tools/play_save.py" --src "$SRC" --weights "$W" --save "$SAVE" --runs 5000 ${PLAY_ARGS:-}
echo "== check $(date '+%T')"
python3 "$R/train/verify_games.py" --src "$SRC" --save "$SAVE" | tail -6
echo "== profile $(date '+%T')"
python3 "$R/tools/save_profile.py" --src "$SRC" --save "$SAVE" --out "$WK/saves/${NAME}_profile.json" | grep -v "replayed$"
echo "== v7 save done $(date '+%F %T')"
