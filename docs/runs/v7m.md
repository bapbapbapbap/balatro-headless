# v7m: model v7, size pilot, arm m

**What it is.** Imitation of AnteZero's bot (v0.2.0, its recorded moves) from random weights on its 18,000 Gold games
(Blue, Green, Yellow; `balatro-work/teach_az_gold_byg_e4a`, encoding 4, growth table az-gold-a), 192 / 4 / 6 (v6's size), 3.23M parameters, up to 24
passes (patience 3). Registered in [docs/hypotheses-v7.md](../hypotheses-v7.md) (2026-12-02, after chud's 09:22 CST
message), with the size rule, the conditional large arm and the predictions.

**Status:** registered; not started.

**Eval (registered):** Gold, temperature 0, seed set v7-size, 1,000 seeds on each of Blue, Green and Yellow, by
`tools/eval_ladder.py`; scored by `analysis/v7_size_report.py`. The run's own 60-game eval after imitation plays the
fixed eval seeds and is a smoke play, not a result.

Started by `train/v7_pilot.sh` (arms in the order s, m, xs). Alone, from main:

    wsl bash -lc "cd ~/balatro/balatro-headless && git checkout main && git pull && bash train/launch.sh v7m --work /mnt/c/Users/Jacobi/balatro-work"

Output: `balatro-work/runs/v7m/` (`train.log`, `metrics.jsonl`: the `imitate` lines per pass).
