# v7xs-winonly: model v7, what makes PPO lose wins (2 of 2)

**What it is.** v7xs-fresh again, from the same checkpoint (v7xs-unlock's `ckpt_00020.pt`) on the same game seeds, with
one change: no unlock bonus and no unlock shaping, so winning is all it is paid for. 2 hours, about 35 rounds.

**Why.** v7xs-fresh's updates ran whole and it still won less than it did at the start. This asks whether the unlock reward is the cause.

Registered in [docs/hypotheses-v7.md](../hypotheses-v7.md) (2026-12-15, after chud's 21:17 CST message), predictions
E1-E4.

**Status:** registered; not started.

Started by `train/v7_entropy.sh`, which runs both arms and tests each at temperature 0 on 1,000 paired seeds.
Output: `balatro-work/runs/v7xs-winonly/`, `balatro-work/v7_entropy/report.txt`.
