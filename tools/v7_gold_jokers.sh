#!/usr/bin/env bash
# v7's Gold wins to verified routes (each replayed on the fast sim and on the untouched game, jokers held recorded),
# then which jokers have a Gold win: published routes, v7, and the teacher's recordings (counted apart). Resumes.
#   bash tools/v7_gold_jokers.sh /mnt/c/Users/Jacobi/balatro-work
set -uo pipefail
WK="${1:?work folder}"
export R="$(cd "$(dirname "$0")/.." && pwd)"
export SRC="${BALATRO_SRC:-$HOME/balatro/local/source}"
OUT="$WK/v7_routes"; mkdir -p "$OUT" "$WK/gold"
exec > >(tee -a "$WK/gold/v7_gold_jokers.log") 2>&1
. "${BALATRO_HOME:-$HOME/balatro}/venv/bin/activate"
echo "== v7 Gold jokers $(date '+%F %T')  $(git -C "$R" log -1 --format='%h %s')"

convert() {   # <eval file> <routes file>
  python3 "$R/tools/ladder_to_routes.py" "$1" --src "$SRC" --out "$2" --enc 4 --repo "$R" > "$2.log" 2>&1
  echo "$(basename "$2"): $(tail -2 "$2.log" | head -1)"
}
export -f convert
for f in "$WK"/v7_eval/v7*_b_*.jsonl "$WK"/v7_decks/v7*_b_*.jsonl; do
  o="$OUT/$(basename "$(dirname "$f")")_$(basename "$f")"
  [ -s "$o" ] || printf '%s\n%s\n' "$f" "$o"
done | xargs -P 12 -n 2 bash -c 'convert "$0" "$1"'

echo "== tally $(date '+%T')"
python3 "$R/tools/gold_jokers.py" --src "$SRC" --workers 12 --out "$WK/gold/gold_jokers_v7.json" \
  "published=$R/wins/routes.jsonl" "v7=$OUT/*.jsonl" \
  "teacher_byg=$WK/teach_az_gold_byg_e4a/gold_stickers.json" "teacher_7d=$WK/teach_az_gold_7d_e4a/gold_stickers.json"
echo "== done $(date '+%F %T')"
