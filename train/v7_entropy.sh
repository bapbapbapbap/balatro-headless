#!/usr/bin/env bash
# What makes PPO lose wins (docs/hypotheses-v7.md, 2026-12-15, after chud's 21:17 message): v7xs-noent (2 h) and its
# test, then v7xs-winonly (2 h) and its test. The report is rewritten after each, so the first answer doesn't wait for
# the second. Run again to resume: finished parts are skipped.
#   bash train/v7_entropy.sh /mnt/c/Users/Jacobi/balatro-work
set -uo pipefail
WK="${1:?work folder}"
R="$(cd "$(dirname "$0")/.." && pwd)"
SRC="${BALATRO_SRC:-$HOME/balatro/local/source}"
OUT="$WK/v7_entropy"; mkdir -p "$WK/gold" "$OUT"
exec > >(tee -a "$WK/gold/v7_entropy.log") 2>&1
export LAUNCH_UPDATED=1     # launch.sh must not pull between the two runs: both use the code this started with
echo "== v7 entropy start $(date '+%F %T')  $(git -C "$R" log -1 --format='%h %s')"
for f in runs/v7xs-unlock/ckpt_00020.pt runs/v7xs-fresh/latest.pt saves/cplus2_profile.json v7_unlock/test.jsonl; do
  [ -f "$WK/$f" ] || { echo "== missing: $f"; exit 1; }
done

train() {
  grep -q "stopped: time limit" "$WK/runs/$1/train.log" 2>/dev/null && { echo "== $1 already trained"; return 0; }
  echo "== train $1 $(date '+%T')"
  bash "$R/train/launch.sh" "$1" --work "$WK" || return 1
  grep -q "stopped: time limit" "$WK/runs/$1/train.log"
}
# One policy a call: each worker holds one game and one model, so memory stays where v7xs-unlock's test had it or lower.
play() {
  [ -s "$OUT/$1.jsonl" ] && { echo "== $1 already tested"; return 0; }
  echo "== test $1 $(date '+%T')"
  ( . "${BALATRO_HOME:-$HOME/balatro}/venv/bin/activate"
    python3 "$R/tools/unlock_test.py" --src "$SRC" --profile "$WK/saves/cplus2_profile.json" --weights "$WK/$2" \
      --games 200 --workers 12 --out "$OUT/$1.jsonl" | grep -v " of .* games$" )
}
report() {
  ( . "${BALATRO_HOME:-$HOME/balatro}/venv/bin/activate"
    python3 "$R/analysis/entropy_report.py" "$WK" | tee "$OUT/report.txt" )
}

if train v7xs-noent; then
  play start runs/v7xs-unlock/ckpt_00020.pt
  play v7xs-fresh runs/v7xs-fresh/latest.pt
  play v7xs-noent runs/v7xs-noent/latest.pt
  report
else
  echo "== v7xs-noent did not finish; going on to v7xs-winonly"
fi
if train v7xs-winonly; then
  play start runs/v7xs-unlock/ckpt_00020.pt
  play v7xs-fresh runs/v7xs-fresh/latest.pt
  play v7xs-winonly runs/v7xs-winonly/latest.pt
else
  echo "== v7xs-winonly did not finish"
fi
report
echo "== v7 entropy done $(date '+%F %T')"
