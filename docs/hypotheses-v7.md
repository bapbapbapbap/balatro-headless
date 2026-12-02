# Model v7

A new lineage on the corrected harness: a student of AnteZero's bot (namecallfilter/antezero v0.2.0, MIT; its
recorded moves only, none of its code), trained from random weights. v7 is the model chud uses from here on; v6's
verified routes stand, v6's policy is not built on (it learned on inputs the 11-27 fixes changed).

## Added 2026-12-02, after chud's 09:22 CST message: the v7 size pilot and the deck generalization test, registered before its code

The decisions are chud's: a new lineage, the model he uses (09:18); train the pilot on the three decks recorded
(Blue, Green, Yellow: the decks his own from-scratch all-deck model won most, 09:19); and, instead of recording more
teacher games, let the student show which decks need them, as a generalization experiment (09:22). His stated
beliefs are recorded as his predictions. The design below is Claude's, reviewed by chud; the size rule and the
conditional large arm were put to chud at 09:04; his answer (09:16): "that's reasonable but we need to discuss one
level higher first", and the higher-level discussion ended in this pilot (09:22).

**Data.** `balatro-work/teach_az_gold_byg_e4a`: the 18,000 recorded Gold games (fresh seeds; Blue, Green, Yellow),
relabeled 12-01 on main 577c7eb: 17,994 games, 3,179,451 labeled decisions, encoding 4, phi_build's growth table
az-gold-a, before step out (docs/hypotheses-v6.md, 12-01 results). The teacher in our harness: 3,504/17,994 won
(19.5%). Held out: 1 game in 20 by sha256 of the seed (`train/imitate.held_out`), never trained on.

**Network.** v6's form at four sizes: two whole networks (table, shop), encoding 4, ordered actions with the
joker-drag cap, offer and play values, reward "blinds" with v4b's credit settings for the value head. Two networks
is kept from v4b-v6 and is not tested here (AnteZero uses one); stated as a confound of any size comparison with it.

| Arm | d / layers / heads | Parameters | Acting ms per decision (laptop, batch 1, 1 thread) | Training decisions/s (laptop GPU) |
|---|---|---|---|---|
| xs | 96 / 2 / 4 | 0.56M | 1.0 | 2,548 |
| s | 128 / 3 / 4 | 1.22M | 1.3 | 1,929 |
| m | 192 / 4 / 6 | 3.23M (v6's) | 2.7 | 1,159 |
| l | 256 / 6 / 8 | 7.76M | 5.2 | 427 |

From `tools/size_probe.py` (12-02 09:04, descriptive); the game itself is 22.5 ms per move with phi, offer and play
values, so size barely changes playing speed; it changes training time.

**Training (each arm).** Imitation only, from random weights, seed 3, lr 3e-4, up to 24 passes, patience 3 (v6e and
v6eb both stopped at the 16-pass cap with held-out loss still falling). The kept weights are the pass with the
lowest held-out move loss. Order: s, m, xs; l only as below.

**Measures.**
- Held-out move loss and agreement with the teacher (the agreement set: 2,000 held-out labeled decisions).
- **Gold win rate**, temperature 0 (the teacher's numbers are greedy), on the seed set `v7-size`
  (`common.seed_set`, PR #147): the same 1,000 seeds on each of Blue, Green and Yellow, 3,000 games per arm, paired
  across arms. Every game keeps its moves, so every win is a route.
- Pooled = the three decks together. Differences between arms: paired bootstrap over seeds (2,000 draws), 95%.

**The large arm.** l is trained only if m's pooled Gold win rate minus s's has its 95% interval above 0 (the curve
still rising at v6's size).

**The size rule.** v7's size is the smallest arm whose pooled Gold win rate is not below the best arm's with the
difference's 95% interval entirely below 0. Exact ties go to the smaller arm.

**The deck generalization test (chud's framing), on the chosen arm only.** Gold, temperature 0, seed set
`v7-decks`, 1,000 seeds on each of the 15 decks. Teacher reference: AnteZero v0.2.0's published Gold table (its own
sim; on our harness we measured Blue 22.8%, Yellow 21.5%, Green 14.2% against its 24%, 21%, 13%). Per deck the
ratio r = student / teacher; r_ref = the pooled Blue/Green/Yellow ratio on this seed set. A deck **needs teacher
data** if r's 95% interval (Wilson on the student's wins, the teacher's rate fixed) lies entirely below r_ref. A deck
is **unresolved** if the interval covers both r_ref and r_ref / 2; it gets more eval games, not teacher games. The
amount of teacher data for a deck that needs it is a later registration (added in steps until r stops rising).

**Predictions.**
- chud's (stated 09:22, recorded as predictions): C1, Black is the hardest deck: the student's Gold win rate is
  lowest on Black of the 15. C2, Blue is the easiest for ML: highest on Blue of the 15.
- Claude's: S1, l is trained (m beats s): 35%. S2, the chosen size is s or m: 70%. S3, the best arm's pooled Gold
  win rate is between 8% and 17% (the teacher has 19.5%; v6dt reached 0.65 of Balatro Lab at White): 70%. S4,
  xs's agreement is at least 3 points below the best arm's: 75%. S5, at most 4 of the 12 new decks need teacher
  data: 60%. C1 and C2, Claude's own odds: C1 80%, C2 45%.

**Cost.** At the probe's rates one pass over the training decisions is about 20 min (xs), 26 (s), 43 (m), 118 (l);
v6e's loop ran about 1.8 times faster than the probe's. The three arms: roughly 1 to 1.5 days of the laptop; l
alone another day or more. Each eval: 3,000 Gold games, about half an hour on 12 workers.
