# v7xs-fresh: model v7, the stale-data test on the game

**What it is.** v7xs-unlock resumed from its round 20 (`ckpt_00020.pt`) with one change, `--overlap 0`: each round is
played by the weights being trained, not by weights one update old. 2 hours, about 30 rounds.

**Why.** From round 34 to 139 v7xs-unlock's updates stopped at the KL limit after about 6% of their planned
minibatches. This asks whether stale data is the cause on the game.

Registered in [docs/hypotheses-v7.md](../hypotheses-v7.md) (2026-12-15, after chud's 08:52 CST message), predictions
G1 and G2.

**Status:** stopped at its 2-hour limit, 2026-12-15 14:13 (35 rounds). G1 and G2 hit: every update ran whole, so stale
data was the cause. It still won less in training than v7xs-unlock over the same rounds (68.9% against 73.9%). Results in
[docs/hypotheses-v7.md](../hypotheses-v7.md) (2026-12-15).

Started by `train/v7_fresh.sh`, which first runs `tools/stuck_probe.py` and ends with `analysis/update_share.py`.
Output: `balatro-work/runs/v7xs-fresh/`, `balatro-work/v7_fresh/report.txt`, `balatro-work/stuck/probe.jsonl`.
