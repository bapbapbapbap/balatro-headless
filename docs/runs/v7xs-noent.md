# v7xs-noent: model v7, what makes PPO lose wins (1 of 2)

**What it is.** v7xs-fresh again, from the same checkpoint (v7xs-unlock's `ckpt_00020.pt`) on the same game seeds, with
one change: no entropy bonus (`ent = 0`, `shop_ent = 0`; it was 0.01 and 0.001). 2 hours, about 35 rounds.

**Why.** v7xs-fresh's updates ran whole and it still won less than it did at the start. This asks whether the bonus for random play is the cause.

Registered in [docs/hypotheses-v7.md](../hypotheses-v7.md) (2026-12-15, after chud's 21:17 CST message), predictions
E1-E4.

**Status:** registered; not started.

Started by `train/v7_entropy.sh`, which runs both arms and tests each at temperature 0 on 1,000 paired seeds.
Output: `balatro-work/runs/v7xs-noent/`, `balatro-work/v7_entropy/report.txt`.
