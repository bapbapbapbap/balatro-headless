# v7xs-fresh: model v7, the stale-data test on the game

**What it is.** v7xs-unlock resumed from its round 20 (`ckpt_00020.pt`) with one change, `--overlap 0`: each round is
played by the weights being trained, not by weights one update old. 2 hours, about 30 rounds.

**Why.** From round 34 to 139 v7xs-unlock's updates stopped at the KL limit after about 6% of their planned
minibatches. This asks whether stale data is the cause on the game.

Registered in [docs/hypotheses-v7.md](../hypotheses-v7.md) (2026-12-15, after chud's 08:52 CST message), predictions
G1 and G2.

**Status:** registered; not started.

Started by `train/v7_fresh.sh`, which first runs `tools/stuck_probe.py` and ends with `analysis/update_share.py`.
Output: `balatro-work/runs/v7xs-fresh/`, `balatro-work/v7_fresh/report.txt`, `balatro-work/stuck/probe.jsonl`.
