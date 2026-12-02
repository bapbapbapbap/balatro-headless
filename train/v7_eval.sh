#!/usr/bin/env bash
# Model v7 size pilot, the registered eval (docs/hypotheses-v7.md, 2026-12-02 09:22): each trained arm's best.pt at
# Gold, temperature 0, seed set v7-size, 1,000 seeds on each of Blue, Green, Yellow; then the report. Resumes.
#   bash train/v7_eval.sh /mnt/c/Users/Jacobi/balatro-work [arms...]
set -uo pipefail
WK="${1:?work folder}"; shift
ARMS="${*:-s m xs l}"
R="$(cd "$(dirname "$0")/.." && pwd)"
SRC="${BALATRO_SRC:-$HOME/balatro/local/source}"
OUT="$WK/v7_eval"; mkdir -p "$OUT"
exec > >(tee -a "$WK/gold/v7_eval.log") 2>&1
. "${BALATRO_HOME:-$HOME/balatro}/venv/bin/activate"
for arm in $ARMS; do
  W="$WK/runs/v7$arm/best.pt"
  [ -f "$W" ] || { echo "== v7$arm: no best.pt, skipped"; continue; }
  for deck in b_blue b_green b_yellow; do
    echo "== v7$arm $deck"
    python3 "$R/tools/eval_ladder.py" --src "$SRC" --weights "$W" --back "$deck" --stake 8 --temp 0 \
      --games 1000 --seed-set v7-size --workers 12 --out "$OUT/v7${arm}_${deck}.jsonl" | tail -2
  done
done
python3 "$R/analysis/v7_size_report.py" "$OUT" | tee "$OUT/report.txt"
