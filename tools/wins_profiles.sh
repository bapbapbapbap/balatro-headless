#!/usr/bin/env bash
# The training wins played from a set profile (tools/wins_profiles.py picks them), each replayed on the untouched game from its setup
# (train/publish_wins.py --replay --full; wins/setups/); only exact wins are kept. Then P2 and P3 (docs/hypotheses-cplusplus.md
# 2027-01-01, the wins-profiles task): a sample of cplus2 routes and every practice-lists route, replayed with no setup.
# Writes $BALATRO_WORK/wins-profiles/: src/, p2/, p3/ (the chunks), out/, out-p2/, out-p3/ (what each kept), logs/ (one per chunk),
# p2.log, p3.log, run.log. Resumes: a chunk whose log has its summary line is skipped. 12 chunks at a time.
#   wsl bash -lc "cd ~/balatro/balatro-headless && git fetch && git checkout wins-profiles && git pull && bash tools/wins_profiles.sh"
set -u
W="${BALATRO_WORK:-$HOME/balatro-work}"
REPO="$(cd "$(dirname "$0")/.." && pwd)"
SRC="$HOME/balatro/local/source"
B="$W/wins-profiles"
J="${WINS_PROFILES_JOBS:-12}"
mkdir -p "$B/out" "$B/out-p2" "$B/out-p3" "$B/logs"
. "$HOME/balatro/venv/bin/activate"
LOG="$B/run.log"
echo "== wins profiles start $(date '+%F %T') $(git -C "$REPO" rev-parse --short HEAD), $J at a time" | tee -a "$LOG"
[ -f "$B/src/.done" ] || { python3 "$REPO/tools/wins_profiles.py" --work "$W" --out "$B" --repo "$REPO" | tee -a "$LOG" \
  && [ "${PIPESTATUS[0]}" = 0 ] && touch "$B/src/.done"; } || { echo "== picking failed" | tee -a "$LOG"; exit 1; }
# one <chunk> <test>: test is p1 (from its setup), p2 or p3 (no setup)
one() {
  c="$1"; t="$2"
  if [ "$t" = p1 ]; then name="$(basename "$(dirname "$c")")__$(basename "$c" .jsonl)"; out="$B/out/$name"; extra=""
  else name="${t}__$(basename "$c" .jsonl)"; out="$B/out-$t/$name"; extra="--no-setup"; fi
  lg="$B/logs/$name.log"
  if [ -f "$lg" ] && grep -q "seeds added" "$lg"; then echo "$name: done before, skipped"; return 0; fi
  rm -rf "$out"
  python3 "$REPO/train/publish_wins.py" --src "$SRC" --out "$out" --replay --full $extra "$c" > "$lg" 2>&1
  echo "$name: $(grep "seeds added" "$lg" || tail -n 1 "$lg")"
}
export -f one; export B SRC REPO
find "$B/src" -name 'chunk_*.jsonl' | sort | xargs -P "$J" -I{} bash -c 'one "$1" p1' _ {} | tee -a "$LOG"
count() { for f in "$@"; do [ -f "$f" ] && { case "$f" in *.gz) zcat "$f";; *) cat "$f";; esac; }; done | grep -c . ; }
tried=$(count "$B"/src/*/chunk_*.jsonl)
kept=$(count "$B"/out/*/setups/*.routes.jsonl.gz "$B"/out/*/routes.jsonl)
echo "== P1 $(date '+%F %T'): $kept kept of $tried replayed from their setup" | tee -a "$LOG"
for t in p2 p3; do
  find "$B/$t" -name 'chunk_*.jsonl' | sort | xargs -P "$J" -I{} bash -c "one \"\$1\" $t" _ {} | tee -a "$B/$t.log"
  n=$(count "$B/$t"/chunk_*.jsonl); k=$(count "$B/out-$t"/*/routes.jsonl)
  echo "== $t $(date '+%F %T'): $n replayed with no setup, $k reach their win, $((n - k)) don't" | tee -a "$B/$t.log" "$LOG"
done
all=$(find "$B/src" "$B/p2" "$B/p3" -name 'chunk_*.jsonl' | wc -l)
fin=$(grep -l "seeds added" "$B"/logs/*.log 2>/dev/null | wc -l)
echo "== done $(date '+%F %T'): $fin of $all chunks finished; routes kept: $kept" | tee -a "$LOG"
