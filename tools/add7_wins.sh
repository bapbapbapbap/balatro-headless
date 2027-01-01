#!/usr/bin/env bash
# add7's Gold Stake eval wins (tools/eval_ladder.py, 1,000 seeds on each of the 15 decks, everything unlocked,
# temperature 0; docs/hypotheses-v7.md, Results 2026-12-13) turned into routes: each win replayed on the fast sim
# and on the untouched game, kept only if both win with the same final state (tools/ladder_to_routes.py).
# Reads  $BALATRO_WORK/v7_add7/add7_b_<deck>.jsonl
# Writes $BALATRO_WORK/wins-add7/add7/<deck>.jsonl (the folder name "add7" names the model in the tally)
#        $BALATRO_WORK/wins-add7/run.log, and one log per deck beside it.
# Resumes: a deck whose log already ends in PASS is skipped. 12 decks at a time.
#   wsl bash -lc "cd ~/balatro/balatro-headless && git checkout main && git pull && bash tools/add7_wins.sh"
set -u
W="${BALATRO_WORK:-$HOME/balatro-work}"
REPO="$(cd "$(dirname "$0")/.." && pwd)"
SRC="$HOME/balatro/local/source"
OUT="$W/wins-add7"
mkdir -p "$OUT/add7"
. "$HOME/balatro/venv/bin/activate"
LOG="$OUT/run.log"
echo "== add7 wins start $(date '+%F %T') $(git -C "$REPO" rev-parse --short HEAD)" | tee -a "$LOG"
one() {
  f="$1"; deck="$(basename "$f" .jsonl)"; deck="${deck#add7_}"
  dl="$OUT/$deck.log"
  if [ -f "$dl" ] && tail -n 1 "$dl" | grep -qx PASS; then echo "$deck: already PASS, skipped"; return 0; fi
  python3 "$REPO/tools/ladder_to_routes.py" "$f" --src "$SRC" --out "$OUT/add7/$deck.jsonl" \
    --repo "$REPO" --actions ordered-capped --enc 4 > "$dl" 2>&1
  echo "$deck: $(tail -n 2 "$dl" | head -n 1) | $(tail -n 1 "$dl")"
}
export -f one; export OUT SRC REPO
ls "$W"/v7_add7/add7_b_*.jsonl | xargs -P 12 -I{} bash -c 'one "$1"' _ {} | tee -a "$LOG"
echo "== done $(date '+%F %T'): $(grep -l "^PASS$" "$OUT"/b_*.log 2>/dev/null | wc -l) of 15 decks PASS; routes: $(cat "$OUT"/add7/*.jsonl 2>/dev/null | wc -l)" | tee -a "$LOG"
