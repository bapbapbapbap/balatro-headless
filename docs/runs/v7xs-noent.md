# v7xs-noent: model v7, what makes PPO lose wins (1 of 2)

**What it is.** v7xs-fresh again, from the same checkpoint (v7xs-unlock's `ckpt_00020.pt`) on the same game seeds, with
one change: no entropy bonus (`ent = 0`, `shop_ent = 0`; it was 0.01 and 0.001). 2 hours, about 35 rounds.

**Why.** v7xs-fresh's updates ran whole and it still won less than it did at the start. This asks whether the bonus for random play is the cause.

Registered in [docs/hypotheses-v7.md](../hypotheses-v7.md) (2026-12-15, after chud's 21:17 CST message), predictions
E1-E4.

**Status:** done; scored 2026-12-16 ([docs/hypotheses-v7.md](../hypotheses-v7.md), "Results 2026-12-16: v7xs-noent and v7xs-winonly").
789 wins on the 1,000 White test seeds, -1.6 points against its start [-4.3, +1.1]; E1, E2 and E4 missed, E3 hit. The premise (that
v7xs-fresh lost wins) was wrong on 1,000 seeds.

Started by `train/v7_entropy.sh`, which runs both arms and tests each at temperature 0 on 1,000 paired seeds.
Output: `balatro-work/runs/v7xs-noent/`, `balatro-work/v7_entropy/report.txt`.
