#!/usr/bin/env bash
# Every training win never published that fits wins/'s format (tools/wins_backlog.py says which), replayed on the untouched
# game with the corrected win check (train/publish_wins.py --replay --full); only exact wins are kept.
# Writes $BALATRO_WORK/wins-backlog/src/<run>/chunk_*.jsonl, out/<run>__<chunk>/routes.jsonl, one log per chunk, run.log.
# Resumes: a chunk whose log has its summary line is skipped. 12 chunks at a time.
#   wsl bash -lc "cd ~/balatro/balatro-headless && git checkout main && git pull && bash tools/wins_backlog.sh"
set -u
W="${BALATRO_WORK:-$HOME/balatro-work}"
REPO="$(cd "$(dirname "$0")/.." && pwd)"
SRC="$HOME/balatro/local/source"
B="$W/wins-backlog"
mkdir -p "$B/src" "$B/out" "$B/logs"
. "$HOME/balatro/venv/bin/activate"
LOG="$B/run.log"
echo "== wins backlog start $(date '+%F %T') $(git -C "$REPO" rev-parse --short HEAD)" | tee -a "$LOG"
[ -f "$B/src/.done" ] || { python3 "$REPO/tools/wins_backlog.py" --work "$W" --out "$B/src" --repo "$REPO" | tee -a "$LOG" && touch "$B/src/.done"; }
one() {
  c="$1"; run="$(basename "$(dirname "$c")")"; name="${run}__$(basename "$c" .jsonl)"
  lg="$B/logs/$name.log"
  if [ -f "$lg" ] && grep -q "seeds added" "$lg"; then echo "$name: done before, skipped"; return 0; fi
  python3 "$REPO/train/publish_wins.py" --src "$SRC" --out "$B/out/$name" --replay --full "$c" > "$lg" 2>&1
  echo "$name: $(grep "seeds added" "$lg" || tail -n 1 "$lg")"
}
export -f one; export B SRC REPO
find "$B/src" -name 'chunk_*.jsonl' | sort | xargs -P 12 -I{} bash -c 'one "$1"' _ {} | tee -a "$LOG"
kept=$(cat "$B"/out/*/routes.jsonl 2>/dev/null | wc -l)
echo "== done $(date '+%F %T'): $(grep -l "seeds added" "$B"/logs/*.log 2>/dev/null | wc -l) of $(find "$B/src" -name 'chunk_*.jsonl' | wc -l) chunks finished; routes kept: $kept" | tee -a "$LOG"
