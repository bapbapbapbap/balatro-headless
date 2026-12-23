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

## Results 2026-12-04 (size pilot), written after chud's 09:14 CST message

Training (`balatro-work/gold/v7_pilot.log`, 12-02 21:03 → 12-03 19:03): every arm ran all 24 passes and kept pass
23. Held-out move loss / agreement: xs 0.557 / 81.5%, s 0.522 / 82.5%, m 0.524 / 82.0%.

Registered eval (`analysis/v7_size_report.py`, 3,000 paired games per arm, seed set `v7-size`):

| Arm | Gold B/G/Y pooled | Blue | Green | Yellow |
|---|---|---|---|---|
| xs | 284/3000 = 9.47% [8.47, 10.57] | 109 | 68 | 107 |
| s | 272/3000 = 9.07% [8.09, 10.15] | 104 | 61 | 107 |
| m | 273/3000 = 9.10% [8.12, 10.18] | 101 | 67 | 105 |

Paired: s − xs −0.40 points [−1.43, +0.63]; m − xs −0.37 [−1.40, +0.70]; m − s +0.03 [−1.10, +1.10]. **l is not
trained; the size rule picks xs.** Predictions: S1 (l trained, 35%) no; S2 (s or m, 70%) miss; S3 (best arm 8-17%,
70%) hit; S4 (xs ≥ 3 agreement points below the best, 75%) miss (1.0 point).

Descriptive, not registered: the arms win largely different seeds. 499 of the 3,000 (deck, seed) pairs are won by
at least one arm, 103 by all three; xs and s share 50 Blue wins against ~11 expected if independent.

The deck generalization test runs next on xs: `train/v7_decks.sh`, scored by `analysis/v7_decks_report.py`.

## Results 2026-12-04 (deck generalization test), written after chud's 18:32 CST message

`train/v7_decks.sh` on v7xs (`analysis/v7_decks_report.py`; Gold, t0, seed set `v7-decks`, 1,000 seeds per deck;
the report re-run from the raw files matches chud's). Teacher rates: AnteZero v0.2.0 README, Gold column.
r_ref (Blue + Green + Yellow) = 271/2,999 = 9.04% over 19.33% = **0.467**; r_ref / 2 = 0.234.

| Deck | Student wins | Rate [95%] | Teacher | r [95%] | Verdict |
|---|---|---|---|---|---|
| Blue | 109/1000 | 10.90% [9.12, 12.98] | 24% | 0.454 [0.380, 0.541] | reference |
| Yellow | 100/999 | 10.01% [8.30, 12.03] | 21% | 0.477 [0.395, 0.573] | reference |
| Zodiac | 67/1000 | 6.70% [5.31, 8.42] | 17% | 0.394 [0.312, 0.495] | ok |
| Green | 62/1000 | 6.20% [4.87, 7.87] | 13% | 0.477 [0.374, 0.605] | reference |
| Magic | 48/1000 | 4.80% [3.64, 6.31] | 15% | 0.320 [0.243, 0.420] | needs teacher data |
| Abandoned | 40/1000 | 4.00% [2.95, 5.40] | 11% | 0.364 [0.268, 0.491] | ok |
| Red | 38/1000 | 3.80% [2.78, 5.17] | 12% | 0.317 [0.232, 0.431] | needs teacher data |
| Erratic | 37/1000 | 3.70% [2.70, 5.06] | 10% | 0.370 [0.270, 0.506] | ok |
| Ghost | 36/998 | 3.61% [2.62, 4.95] | 12% | 0.301 [0.218, 0.413] | needs teacher data |
| Checkered | 32/1000 | 3.20% [2.28, 4.48] | 12% | 0.267 [0.190, 0.374] | needs teacher data |
| Anaglyph | 28/1000 | 2.80% [1.94, 4.02] | 8% | 0.350 [0.243, 0.502] | ok |
| Nebula | 27/999 | 2.70% [1.86, 3.90] | 10% | 0.270 [0.186, 0.390] | needs teacher data |
| Painted | 20/1000 | 2.00% [1.30, 3.07] | 5% | 0.400 [0.260, 0.614] | ok |
| Plasma | 9/1000 | 0.90% [0.47, 1.70] | 6% | 0.150 [0.079, 0.284] | needs teacher data |
| Black | 6/1000 | 0.60% [0.28, 1.30] | 3% | 0.200 [0.092, 0.434] | needs teacher data |

**7 of the 12 new decks need teacher data** (Magic, Red, Ghost, Checkered, Nebula, Plasma, Black); 5 are ok
(Zodiac, Abandoned, Erratic, Anaglyph, Painted); none unresolved. Every new deck's point ratio is below r_ref.
Predictions: chud's C1 (Black lowest) **hit**; chud's C2 (Blue highest) **hit**; Claude's S5 (at most 4 need data)
**miss** (7).

**A harness fault, 4 of 15,015 games.** Three seeds raised `ValueError: attempt to get argmax of an empty sequence`
at `train/rollout.py` (the policy was offered zero legal actions): 2WRUAVF4 and 8QDZMAFQ on Ghost, BVPG9WP6 on both
Yellow and Nebula. The report drops errored games, so those decks have 998-999. Too few to move a verdict; the
cause (a state where `harness/env.lua` lists no action) is not yet found. The size eval had none.

The amount of teacher data per deck is a later registration (12-02 section).

## Added 2026-12-05, after chud's 19:46 CST message: teacher recordings for the 7 flagged decks (data only), registered before its code

chud asked (19:46) for an overnight run Claude would vouch for, saying he was not in a place to decide anything.
This is Claude's, not yet reviewed by chud. It records data and trains nothing. The amount of teacher data per
deck, and whether any is trained on, stay with the later registration (12-02 section), which is chud's call.

**Why this run.** Any form of the next step needs it: the deck test flagged 7 decks (Magic, Red, Ghost, Checkered,
Nebula, Plasma, Black), and every way of adding their teacher data needs their recorded games. It also measures the
teacher on those decks in our harness. The deck test's r values divide by the README's Gold column; for B/G/Y our
harness agreed with the README within about 1.5 points, and this checks the other 7.

**Run.** `train/v7_teach7.sh`: AnteZero v0.2.0 greedy, Gold, the 7 decks, interleaved by deck. Steps of 500, 1,000,
2,000, 4,000 and 6,000 games per deck (6,000 = what each of B/G/Y got). Each step is recorded (`teach_az.py
record`), labeled on encoding 4 with growth az-gold-a (as `teach_az_gold_byg_e4a`), and reported before the next
step starts, so a stop at any point leaves a labeled prefix with the decks balanced. Seeds come from their own
stream, `random.Random("az-teach-7d")`. The B/G/Y recording's stream (`az-teach`) would have handed these decks
the same seed strings B/G/Y played. Overlap with the first 18,000 of `az-teach`, checked: 0. Recording:
`balatro-work/teach_az_gold_7d`; labels: `balatro-work/teach_az_gold_7d_e4a`; report per step `report_<n>.txt`.
Code change: `teach_az.py` gets `--seed-stream` (default `az-teach`, so the 11-28 recording resumes unchanged)
and per-deck lines in `report`.

**Predictions (Claude's), scored at the largest step completed:**
- P1: each deck's teacher rate in its sim is within 3 points of the README's Gold column (Magic 15, Red 12, Ghost
  12, Checkered 12, Nebula 10, Plasma 6, Black 3).
- P2: Black is the lowest of the 7 and Magic the highest.
- P3: at least 99.9% of recorded games label to the end (B/G/Y: 17,994/18,000), and wins on the game's code match
  wins in its sim except for errored games.
- P4 (the fault owed from 12-04): label replays the teacher's moves through `harness/env.lua`'s legal actions.
  Any game where the teacher acts in a state our harness offers no action shows up as a label error. No
  prediction on the count. Any such seed is a reproduction case for the zero-legal-actions fault.

## Results 2026-12-06 (teacher recordings, 7 decks), written after chud's 08:59 CST message

`train/v7_teach7.sh` on 972556a, 12-05 20:17 → 12-06 08:44, every step finished (6,000 per deck). Report:
`balatro-work/teach_az_gold_7d_e4a/report_6000.txt`. 42,000 games, 42,000 distinct seeds; selfcheck fails 0;
undecodable actions 0.

| Deck | Teacher, its sim [95%] | README Gold | Difference |
|---|---|---|---|
| Magic | 898/6000 = 15.0% [14.1, 15.9] | 15 | 0.0 |
| Ghost | 703/6000 = 11.7% [10.9, 12.6] | 12 | −0.3 |
| Checkered | 691/6000 = 11.5% [10.7, 12.3] | 12 | −0.5 |
| Red | 613/6000 = 10.2% [9.5, 11.0] | 12 | −1.8 |
| Nebula | 545/6000 = 9.1% [8.4, 9.8] | 10 | −0.9 |
| Plasma | 466/6000 = 7.8% [7.1, 8.5] | 6 | +1.8 |
| Black | 193/6000 = 3.2% [2.8, 3.7] | 3 | +0.2 |

- **P1 hit:** every deck is within 3 points of the README's figure (largest gaps: Red −1.8, Plasma +1.8).
- **P2 hit:** Black is lowest and Magic highest.
- **P3 hit:** 41,991/42,000 labeled to the end (99.98%); 5,663,940/5,664,598 decisions labeled (99.99%; 658
  move_joker unmapped). In all 41,991 labeled games, the win on the game's code equals the win in its sim.
  The 9 errors: 5 lockstep divergences on `discard[i].debuff` (the AnteZero-sim divergence class seen in B/G/Y)
  and 4 where the codes ran out.
- **P4:** no label error came from a missing legal action, so there are no reproduction seeds. In 42,000 games the
  teacher never reached the state where `env.lua` offers nothing. The fault is still open.

Descriptive, not a verdict: the deck test's verdicts stand as registered (README denominators). If the student's
deck-test rates are divided by these measured rates instead, r becomes Magic 0.32, Red 0.37, Ghost 0.31,
Checkered 0.28, Nebula 0.30, Plasma 0.12, Black 0.19. Red moves the most, to the level of the decks rated ok, but
those decks' teacher rates were never measured in our harness.

The data: `balatro-work/teach_az_gold_7d_e4a`, 41,991 labeled games, encoding 4, growth az-gold-a; recording
`teach_az_gold_7d`. Any training on it is a later registration (chud's).

## Added 2026-12-06, after chud's 10:37 CST message: the 7-deck teacher data, with a control for extra passes, registered before its code

The deck test flagged 7 decks as needing teacher data (12-04), and that data was recorded on 12-05/06. This
registration trains on it. The design is Claude's; chud asked for the data to be used (10:37). The confound: every
v7 arm was still improving when it hit the 24-pass cap (held-out move loss down about 0.005 a pass over passes
19-23, train and held-out within 0.01-0.03). Training on new data means training longer, so a control arm
trains equally long without it.

**Arms.** Both warm-start from `runs/v7xs/best.pt` (pass 23) with v7xs's settings, a fresh optimizer, lr 3e-4, 12
passes, no early stop (patience 12), keeping the pass with the lowest held-out move loss on the arm's own data:
- **v7xs-ctl:** `teach_az_gold_byg_e4a` only (as v7xs).
- **v7xs-add7:** `teach_az_gold_byg_e4a` + `teach_az_gold_7d_e4a`, all of it (6,000 games per deck, the same per
  deck as B/G/Y; 10 decks in all).
The held-out split is the same rule as v7 (sha256 of the seed), so none of either arm's held-out games is trained
on. The held-out sets differ between arms (ctl: B/G/Y only; add7: all 10 decks), so pass selection is stated as a
difference, not a confound of the eval.

**Eval.** Gold, temperature 0, new seed set `v7-add7`, the same 1,000 seeds on each of the 15 decks, for three
policies: v7xs-ctl, v7xs-add7, and v7xs itself (the base, so the passes have a comparison). Order: ctl, add7, base.
Report (`analysis/v7_add7_report.py`): per deck wins and Wilson 95%. Paired differences pooled over deck groups
use the same seeds and decks, mean of per-game differences ± 1.96 SE. Groups:
- F, the 7 flagged decks (Magic, Red, Ghost, Checkered, Nebula, Plasma, Black);
- T, the 3 training decks (Blue, Green, Yellow);
- U, the 5 decks no arm trains on (Zodiac, Abandoned, Erratic, Anaglyph, Painted).
Games with errors are dropped from every arm's pair.

**Predictions (Claude's).**
- D1, the data on F: add7 − ctl pooled over F is above 0, its 95% interval above 0.
- D2, the cost on T: add7 − ctl pooled over T has an interval that includes 0.
- D3, transfer to U: add7 − ctl pooled over U has an interval that includes 0.
- D4, the passes: ctl − base pooled over all 15 decks is above 0 and under 1 point.
chud gave no predictions before the run.

Descriptive alongside: r per flagged deck against the teacher's rates measured 12-06 (not the README's).

## Results 2026-12-13 (the 7-deck data test), written after chud's 13:02 CST message

`train/v7_add7.sh` on 4d56b13, 12-06 19:23 → 12-07 12:52 CST, every step finished (exit 0 for both arms). Report:
`balatro-work/v7_add7/report.txt`; log `balatro-work/gold/v7_add7.log`. Nobody read it until 12-13.

**Training.** Both arms kept pass 12 of 12.
- v7xs-ctl: held-out move loss 0.532, agreement 82.2% (911 held-out games; passes 1-12 between 0.532 and 0.575,
  not monotone).
- v7xs-add7: held-out move loss 0.487, agreement 84.2% (2,966 held-out games), down on every pass from 0.553.
  Still improving at the cap. The two held-out sets differ (as registered), so the losses don't compare across arms.

**Eval** (Gold, temperature 0, seed set `v7-add7`, 1,000 seeds × 15 decks). One ctl game (Ghost) hit the
zero-legal-actions fault and is dropped from every arm's pair.

| | base (v7xs) | ctl | add7 |
|---|---|---|---|
| All 15 decks | 918/15,000 = 6.12% | 938/14,999 = 6.25% | 1,016/15,000 = 6.77% |

Per deck (base / ctl / add7, %): Magic 5.5 / 6.4 / 8.4; Red 5.6 / 6.4 / 5.5; Ghost 5.7 / 4.5 / 6.3; Checkered
4.9 / 5.2 / 6.3; Nebula 6.9 / 6.0 / 5.8; Plasma 2.1 / 1.6 / 4.5; Black 1.2 / 1.6 / 2.4; Blue 13.4 / 12.5 / 14.2;
Green 8.9 / 9.1 / 8.2; Yellow 12.9 / 13.4 / 13.8; Zodiac 9.4 / 9.6 / 8.9; Abandoned 4.1 / 5.3 / 5.3; Erratic
4.8 / 4.7 / 5.5; Anaglyph 4.5 / 4.9 / 4.3; Painted 1.9 / 2.6 / 2.2.

Paired differences, points [95%]:
- add7 − ctl: F +1.07 [+0.52, +1.62]; T +0.40 [−0.74, +1.54]; U −0.18 [−0.82, +0.46]; all +0.52 [+0.11, +0.93].
- ctl − base: F −0.03 [−0.53, +0.47]; T −0.07 [−1.22, +1.09]; U +0.48 [−0.13, +1.09]; all +0.13 [−0.25, +0.52].
- add7 − base: F +1.04 [+0.51, +1.58]; T +0.33 [−0.81, +1.48]; U +0.30 [−0.32, +0.92]; all +0.65 [+0.26, +1.05].

**Verdicts.**
- **D1 hit:** add7 − ctl on F, interval above 0.
- **D2 hit:** on T the interval includes 0.
- **D3 hit:** on U the interval includes 0.
- **D4 hit as worded, weakly:** the registration asked for the pooled difference to be above 0 and under 1 point,
  and gave no interval condition; the point estimate is +0.13, but its interval [−0.25, +0.52] includes 0. Read
  plainly: 12 more passes on the same data did about nothing for wins, so add7's gain is the 7 decks' data.

Descriptive: r on the flagged decks against the teacher's rates measured 12-06 (base / ctl / add7): Magic
0.37 / 0.43 / 0.56, Red 0.55 / 0.63 / 0.54, Ghost 0.49 / 0.39 / 0.54, Checkered 0.43 / 0.45 / 0.55, Nebula
0.76 / 0.66 / 0.64, Plasma 0.27 / 0.21 / 0.58, Black 0.37 / 0.50 / 0.75.

**v7xs-add7 is the best v7 policy** (`balatro-work/runs/v7xs-add7/best.pt`).

## Added 2026-12-13, after chud's 13:21 CST message: Completionist++ on one new save, registered before its code

**What.** One save played from a new profile by v7xs-add7, every run on a random seed, every run kept (wins,
losses and runs cut short, in order), until the game's own record shows a Gold Stake win on every deck
(Completionist+) and then a Gold Stake win holding every joker (Completionist++). The deck and stake unlocks are
the game's own (save mode, `harness/env.py`): a deck is played only once the game has unlocked it, and a stake only
once the game would let a player pick it on that deck (one above the highest won there). The number of runs in the
file is the result: how many games it takes. Challenges are not part of this (they are not in Completionist++).

**Design** (the two phases and the reward are chud's, reviewed by Claude; the schedule and the run mechanics are
Claude's, reviewed by chud):
- **Seeds:** random, as the game deals them (chud: "random seeds are what the game is"). A fixed stream from the
  save's name and the run's number; no seed is chosen, scouted or skipped by its outcome.
- **Phase 1, Completionist+:** the policy is frozen (v7xs-add7, temperature 0). Next run: the unlocked deck with the
  lowest highest-stake-won, at the next stake (ties by deck key). Phase 1 ends when all 15 decks have a Gold win.
  It stops early, for chud to decide, if every unlocked deck has a Gold win and a deck is still locked (its unlock
  condition isn't being met by play), or if a run doesn't replay.
- **Runs cut short:** a run that reaches the step cap, or the harness's zero-legal-actions state (the open fault,
  5 games in ~33,000 so far), is kept as an abandoned run with its moves up to that point: a player may always start
  a new run, and the moves already made changed the profile. It is never replayed with another seed in its place.
- **Phase 2, the jokers (chud's design):** starts only after phase 1. Blue Deck at Gold Stake (chud: the easiest
  deck to win; Blue was highest in every v7 eval and chud's C2 hit). The policy keeps learning between runs: a reward
  for the first Gold win holding a joker the game hasn't yet given a Gold sticker, on top of winning. No joker is
  forced to be bought or held. The policy needs to see which jokers already have the sticker (a player sees it on the
  card): an input the encoding lacks today. The reward's size, the update schedule and the new input are registered
  in an addendum before phase 2's code. The routes are moves, so a policy that changes during the save doesn't change
  what the check replays.
- **Check:** `python3 train/verify_games.py --src <game source> --save <file>` replays every run in order on a new
  profile, checks each was selectable when played, and reads the game's record; it reports Completionist+ and
  Completionist++ by the game's record.

**Predictions (Claude's), phase 1:**
- K1: phase 1 ends with Gold wins on all 15 decks, with no deck left locked.
- K2: runs at Gold Stake in phase 1: 200 to 500. (From add7's Gold rates on `v7-add7`, the expected sum of 1/rate
  over the 15 decks is about 306.)
- K3: all runs in phase 1 (every stake, losses and abandoned runs): 500 to 2,000.
- K4: jokers with a Gold sticker at the end of phase 1: 30 to 80.
- K5: the save replays: `verify_games.py --save` prints no mismatch and no unselectable run.
chud gave no numeric predictions; his, before the run: Blue is the easiest deck to win.

## Added 2026-12-13, after chud's 13:29 CST message: phase 1's predictions from data, before the save is played

chud pointed out that K3 and K4 above weren't derived from data. That's right: K2 was, roughly, and K3 and K4 were guesses.
These replace them. The 13:21 section stays as committed, and the save hasn't been played. Derivation:
`analysis/v7_save_predict.py` (20,000 trials each).

- **Runs.** A deck must be won once at each stake, White to Gold, so its runs at each stake are geometric in the
  student's win rate there. Gold rates are add7's on `v7-add7`. Below Gold, v7 was never measured. The shape comes
  from AnteZero v0.2.0's README table (every deck and stake), anchored per deck at add7's Gold rate by the student's
  odds ("odds") or rate ("linear") as a fixed multiple of the teacher's.
  - Odds model: expected 647 runs; 5/50/95% 509 / 638 / 815.
  - Linear model: expected 717; 575 / 710 / 886.
  - Gold runs: expected 286, not "about 306" as the 13:21 section said (an arithmetic slip). 5/50/95% 170 / 277 / 438.
- **Jokers.** Phase 1 ends at each deck's first Gold win, so its Gold stickers come from 15 Gold wins, one per deck.
  The estimate bootstraps one lineup per deck from v7's 1,488 verified Gold wins with jokers held
  (`balatro-work/v7_routes`; 5.3 jokers per win): 5/50/95% 27 / 32 / 37.

**Predictions (Claude's), replacing K2-K4:**
- K2': runs at Gold Stake in phase 1 between 170 and 440.
- K3': all runs in phase 1 between 510 and 890, before any runs a locked deck's unlock adds. Neither model accounts
  for those. If the save needs runs just to unlock decks, they're counted and reported apart.
- K4': jokers with a Gold sticker at the end of phase 1 between 27 and 37.
- K1 and K5 stand. K1 (no deck left locked) is a judgment, not from data: the decks' unlock conditions are in the
  game's code, not read yet.

Known weak points: the stake curve below Gold is the teacher's, not the student's. A student trained only on Gold
games could fall off at low stakes more or less than its teacher does. A fresh profile also holds some jokers locked
for part of the save, which can only lower K4'.

## Results 2026-12-13 (Completionist++ save, phase 1), written after chud's 23:20 CST message

`train/v7_save.sh` on 5bd46cf (#155 merged), 12-13 18:59 → 20:24 CST. The 2-run pre-flight and its check passed.
Save `balatro-work/saves/cplus1.jsonl`, log `balatro-work/gold/v7_save.log`. Play took 0.97 h (~4-13 s a run).

**Completionist+ proven on one new profile.** 894 runs, 120 won, 0 abandoned, every seed random. `verify_games.py
--save` replayed all 894 in order on a new profile: 0 mismatches, 0 runs not selectable when played. The game's
record: Gold Stake win on 15/15 decks, 31/150 jokers with a Gold sticker, 0/20 challenges, 46/185 (24.86%).

**Verdicts** (the data-derived predictions of the 13:29 section; K1 and K5 from 13:21):
- **K1 hit:** all 15 decks unlocked by play and won at Gold. Erratic, the last to unlock, first played on run 289.
- **K2' miss:** 466 runs at Gold, against 170-440. Under add7's eval rates, 466 or more has probability 0.03.
- **K3' miss, by 4:** 894 runs in all, against 510-890. No run was played only to unlock a deck: the schedule plays
  unlocked decks, and each run advanced one.
- **K4' hit:** 31 jokers, against 27-37.
- **K5 hit:** the save replays exactly.

**Runs per deck at Gold** (expected from add7's `v7-add7` rate; probability of needing that many or more):
Black 199 (42; 0.008), Plasma 85 (22; 0.021), Checkered 41 (16; 0.07), Nebula 28 (17), Red 25 (18), Ghost 22 (16),
Blue 20 (7; 0.05), Abandoned 15 (19), Erratic 14 (18), Anaglyph 9 (23), Magic 2, Zodiac 2, Painted 2, Green 1,
Yellow 1. Below Gold: 428 runs (the odds model's 95th percentile was 438). The win rate by stake, every deck
together: White 15/25 (60%), Red 15/24, Green 15/34, Black 15/44, Blue 15/38, Purple 15/116 (13%), Orange 15/147
(10%), Gold 15/466 (3.2%). The teacher wins about 94% at White.

**Read** (Claude's, not tested). The overrun is in Black and Plasma at Gold, and in low stakes being harder for the
student than the teacher's curve says (60% at White). One difference between the save and every eval so far is that
a new profile has jokers and vouchers locked, and the evals run fully unlocked. That would lower the win rate on a
real save, most on decks that lean on particular cards. It is the first thing to test before reading v7's eval rates
as save rates. A test: add7 at Gold on Black and Plasma on this save's profile at its end vs fully unlocked, same
seeds.

**Phase 2 starts from 31/150.** Before its addendum, the save's profile is read for which jokers are still locked:
a locked joker can't be offered, so no reward reaches it.

## Added 2026-12-13, after chud's 23:35 CST message: the save's profile, read and tested before phase 2, registered before its code

Phase 1 needed 466 Gold runs where add7's eval rates predicted 170-440 (P = 0.03), most of the excess on Black and
Plasma. A new profile holds jokers and vouchers locked, and every eval so far ran fully unlocked: that is the first
suspect, and phase 2 can't be designed without knowing what is still locked (a locked joker is never offered).

**The read.** Rebuild `saves/cplus1.jsonl`'s profile by replaying it in save mode, then list every center the game
still marks locked, by set (`tools/save_profile.py` -> `saves/cplus1_profile.json`).

**The test** (Claude's design, reviewed by chud). v7xs-add7 at Gold, temperature 0, seed set `v7-add7`, 1,000 seeds
on each of the 15 decks, with the unlock state of the save's end profile (`eval_ladder.py --profile`: every center
the read lists stays locked, everything else unlocked, re-applied before every game so no game's unlocks reach the
next). Paired seed for seed with add7's fully unlocked eval of 12-06 (`balatro-work/v7_add7/add7_b_*.jsonl`, same
weights, seeds, stake, temperature). Paired difference profile − unlocked, per deck and pooled, as in the 12-06 report.
This measures the end profile, the one phase 2 starts from. The early save, with more locked, isn't tested.

**Predictions (Claude's; judgments, not derived from data):**
- L1: at least 10 jokers are still locked on the end profile.
- L2: pooled over 15 decks, profile − unlocked has its 95% interval entirely below 0.
- L3: Black's and Plasma's point differences are each below the pooled one.
chud gave no predictions.

## Results 2026-12-14 (the save's profile, read and tested), written after chud's 10:46 CST message

`train/v7_profile_test.sh`, 12-13 23:38 → 12-14 02:14 CST. The read finished, and the 20-game smoke on Black had
0 errors. The read is in `balatro-work/saves/cplus1_profile.json`, the report in `balatro-work/v7_profile/report.txt`.

**The read.** The end profile has 18 jokers and 13 vouchers still locked:
- **Jokers:** Acrobat, Astronomer, Brainstorm, Burnt Joker, The Duo, Glass Joker, Hit the Road, Merry Andy,
  Mr. Bones, Onyx Agate, Rough Gem, Seeing Double, Sock and Buskin, Stuntman, Swashbuckler, Throwback, Golden Ticket,
  Wee Joker.
- **Vouchers:** the second-tier upgrades Antimatter, Illusion, Liquidation, Nacho Tong, Observatory, Omen Globe,
  Overstock Plus, Petroglyph, Planet Tycoon, Recyclomancy, Reroll Glut, Retcon, Tarot Tycoon.
- **Joker stickers:** 31 jokers have a Gold sticker and 101 are unlocked without one. Ceremonial Dagger and
  Troubadour are among the 101, so they can be offered.

**The test** (add7 at Gold, `v7-add7`, 1,000 seeds per deck; the end profile's locks vs fully unlocked, same
seeds), wins unlocked → profile, difference in points [95%]:
- Magic 84 → 92, +0.80 [−0.79, +2.39]
- Red 55 → 50, −0.50 [−1.87, +0.87]
- Ghost 63 → 62, −0.10 [−1.66, +1.46]
- Checkered 63 → 74, +1.10 [−0.38, +2.58]
- Nebula 58 → 49, −0.90 [−2.24, +0.44]
- **Plasma 45 → 30, −1.50 [−2.59, −0.41]**
- **Black 24 → 12, −1.20 [−2.03, −0.37]**
- Blue 142 → 141, −0.10 [−2.09, +1.89]
- Green 82 → 77, −0.50 [−2.01, +1.01]
- Yellow 138 → 120, −1.80 [−3.62, +0.02]
- Zodiac 89 → 99, +1.00 [−0.80, +2.80]
- Abandoned 53 → 46, −0.70 [−2.01, +0.61]
- Erratic 55 → 48, −0.70 [−1.95, +0.55]
- Anaglyph 43 → 42, −0.10 [−1.29, +1.09]
- Painted 22 → 23, +0.10 [−0.84, +1.04]

All 15 decks pooled: −0.34 [−0.71, +0.03], 15,000 paired games.

**Verdicts.**
- **L1 hit:** 18 jokers are locked.
- **L2 miss:** the pooled interval reaches +0.03.
- **L3 hit:** Black −1.20 and Plasma −1.50 are each below the pooled −0.34. Not registered, and only descriptive:
  they are the only two decks whose own intervals sit entirely below 0, and the locks halve Black's wins and cut
  Plasma's by a third.

**Read** (Claude's). On the end profile, the locks cost little overall, but Black and Plasma lose a large share.
That fits where phase 1's overrun was (Black 199 Gold runs, Plasma 85). It is untested which locked cards matter,
and so is the earlier save, which had more locked. Blue is unaffected (−0.10), so its eval rate holds for phase 2.
Phase 2 can't reach the 18 locked jokers through a sticker reward until the game unlocks them, so their unlock
conditions are the next thing to read.

## Added 2026-12-14, after chud's 11:21 CST message: the main menu, a save's missing step; attempt 2 registered before its code

**Finding.** In the game's code, `Game:main_menu` is the only place that checks the career-stat unlocks. It loops
over the profile's `career_stats` calling `check_for_unlock{type = 'career_stat'}`, then runs
`check_for_unlock{type = 'blind_discoveries'}`, then `set_discover_tallies()` and `set_profile_progress()`.

So in the real game, Mr. Bones, Acrobat, Burnt Joker, Sock and Buskin, Swashbuckler, the 11 career vouchers and
Retcon unlock only when the player goes to the main menu: on launch, or with the Main Menu button.

The harness never went there. The career stats themselves counted: the first 50 runs of `cplus1` show 21 losses,
1,758 hands and 435 cards sold, with Mr. Bones still locked.

**Correction to the 12-14 roadmap's claim that `cplus1` isn't a real save.** `cplus1` is the save of a player who
launched the game once and then always pressed New Run, never the main menu. That is a legal way to play, so it
isn't invalid. It is just a save that never collects its career unlocks. Whether the rest of save mode matches the
untouched game is still to check (roadmap stage 0.5).

**Design** (Claude's, reviewed by chud).
- Visiting the main menu becomes a recorded step in a save: `menu_after` on a run means the player went to the main
  menu after it.
- At that step the harness calls `H.main_menu_checks()`, the same four calls `Game:main_menu` makes, in that order.
  It doesn't build the menu, because the menu draws nothing that changes the profile.
- `play_save.py` visits the menu after every run by default (`--no-menu` turns it off).
- `verify_games.py --save`, the profile rebuild in `play_save.py`, and `save_profile.py` all make the visit wherever
  a run carries `menu_after`. Saves without the field (`cplus1`) replay as before.
- Before the save starts, a check on a fresh profile sets `c_losses` to 5, visits the menu, and requires Mr. Bones
  unlocked (`tools/check_main_menu.py`). This is also the start of the roadmap's per-type unlock checks.

**Attempt 2 (`saves/cplus2.jsonl`).** The same as attempt 1 (v7xs-add7 frozen, temperature 0, random seeds, phase 1
to Completionist+), with a menu visit after every run.

**Predictions (Claude's):**
- M1: Mr. Bones, Acrobat, Burnt Joker, Sock and Buskin and Swashbuckler are all unlocked by the end of phase 1.
  `cplus1` passed all five thresholds within its first 50 runs (21 losses, 1,758 hands, 435 cards sold, 1,636 face
  cards, 343 jokers sold).
- M2: `verify_games.py --save` passes on `cplus2`: 0 mismatches, 0 runs not selectable.
- M3: fewer runs at Gold than attempt 1's 466. The 12-14 profile test put the locks' cost on Black and Plasma, and
  fewer things stay locked this time. This is a judgment: the new jokers also widen the pool.
- M4: fewer than 15 jokers still locked at the end of phase 1 (`cplus1` had 18). The 5 career jokers unlock; the
  feats mostly don't.

## Results 2026-12-14 (save attempt 2, with the main menu), written after chud's 14:54 CST message

`bash train/v7_save.sh <work> cplus2` (#161 merged), finished 12-14 12:59 CST. The main-menu pre-flight and the
2-run pre-flight passed. Save `balatro-work/saves/cplus2.jsonl`, log `gold/v7_save_cplus2.log`, end profile
`saves/cplus2_profile.json`. Play took 0.77 h.

**Completionist+ proven again, on a save that visits the main menu after every run.** 626 runs, 120 won, 0
abandoned, a menu visit after every run. `verify_games.py --save` replayed all 626 on a new profile with 0
mismatches and 0 runs not selectable. Game's record: Gold on 15/15 decks, 30/150 jokers, 45/185 (24.32%).

**Verdicts.**
- **M1 hit:** Acrobat, Burnt Joker, Mr. Bones, Sock and Buskin and Swashbuckler are all unlocked.
- **M2 hit:** the save replays exactly.
- **M3 hit:** 215 runs at Gold, against attempt 1's 466.
- **M4 miss:** 15 jokers still locked at the end, against "fewer than 15".
  - The Duo (a feat) unlocked.
  - Arrowhead, Bloodstone and Satellite, unlocked by feats on attempt 1's path, stayed locked on this one.

**Runs by stake** (runs / wins): White 16/15, Red 28/15, Green 30/15, Black 31/15, Blue 37/15, Purple 84/15,
Orange 185/15, Gold 215/15.

**Gold runs per deck:** Anaglyph 46, Erratic 42, Zodiac 41, Nebula 22, Red 19, Green 10, Yellow 10, Checkered 6,
Magic 5, Painted 4, Blue 3, Black 3, Abandoned 2, Ghost 1, Plasma 1. Black and Plasma, 199 and 85 in attempt 1,
took 3 and 1. That is consistent with the profile test's read (the locks cost Black and Plasma), but one save per
condition can't separate it from luck.

**Still locked at the end:**
- **15 jokers:** Arrowhead, Astronomer, Bloodstone, Brainstorm, Glass Joker, Hit the Road, Merry Andy, Onyx
  Agate, Rough Gem, Satellite, Seeing Double, Stuntman, Throwback, Golden Ticket, Wee Joker. All are feats, plus
  Throwback (save and continue).
- **4 vouchers:** Antimatter (redeem Blank 10 times), Illusion (buy 20 playing cards; the policy has bought 0),
  Liquidation (10 vouchers in one run), Petroglyph (Ante 12, endless mode).
- **105 jokers** are unlocked without a Gold sticker. Those are the ones phase 2's sticker reward can reach now.

## Added 2026-12-14, after chud's 16:02 CST message: two player moves for a save, registered before their code

These are roadmap stage 1 (`claude/ROADMAP.md`, Claude's map, which chud asked Claude to make). Both copy the
game's own flow, read from its code on 12-14.

**Endless Mode.** The win screen's Endless Mode button is `G.FUNCS.exit_overlay_menu`: it closes the win screen and
play goes on.
- With `--endless`, once `win_game()` has run and the win screen has settled, the harness presses that button, and
  the run continues until it is lost. A run in endless is not terminal.
- The game's own `update_game_over` counts a loss only when the ante is within `win_ante`, so an endless loss isn't a
  career loss.
- The win, its stickers and the deck win are credited by `win_game()` before the button.

**Save and continue.**
- **When the game saves:** it autosaves with `save_run()`, which puts the run's table in `G.ARGS.save_run`.
- **What Continue does:** a player who quits to the main menu and presses Continue gets that table back from the
  save file, which is a `STR_PACK` → `STR_UNPACK` round trip, through `Game:start_run{savetext = ...}`. That call
  fires `check_for_unlock{type = 'continue_game'}`, which unlocks Throwback.
- **What the harness does:**
  - It marks each autosave fresh until the next move.
  - A run asked to continue does so at its first fresh autosave: the same round trip, the main-menu step, then
    `start_run{savetext}`.
  - Because the autosave is fresh, the resumed state is the one the player was looking at.
- **In the record:** the run carries `continue`, and every replay makes the same continue at the same point.

**Check before any save uses them** (`tools/check_moves.py`, added to `train/v7_save.sh`'s pre-flight):
- the first published win (Y45RM46C), replayed with endless on, is the game's win and goes on with moves offered;
- a run asked to continue on a new save-mode profile continues, and Throwback goes from locked to unlocked.

**Prediction (Claude's):** both checks pass on their first run on chud's machine. If one fails, the failure is
reported before any fix.

## Added 2026-12-14, after chud's 16:18 CST message: reading progress toward each locked joker (stage 2's first part), registered before its code

Roadmap stage 2 unlocks the jokers whose conditions are feats. It needs a number for "how close", per locked joker,
read from the game's state. That number is for the policy's input, for the shaping, and for this section's
measurement.

**The reader** (`H.unlock_progress()`, Claude's design). It gives 0 to 1 for each joker still in `G.P_LOCKED`, using
the same fields the game's own `check_for_unlock` tests (read from the game's code on 12-14). Proxies are marked.
- **30 cards of a suit** (Arrowhead, Bloodstone, Onyx Agate, Rough Gem): cards with that `base.suit` / 30.
- **Glass Joker:** Glass Cards / 5.
- **Seeing Double (proxy):** 7 of Clubs in the deck / 4. The game's test is a played hand with four.
- **Golden Ticket (proxy):** Gold Cards in the deck / 5. The game's test is a 5-card hand of only Gold Cards.
- **Hit the Road:** half for Jacks in the deck / 5, half for Jacks in hand / 5.
- **Brainstorm (proxy):** the most of 10-A of one suit held at once / 5. The game's test is discarding a Royal
  Flush.
- **Stuntman:** log of the run's best hand / log of 100,000,000.
- **Satellite:** money / $400.
- **Merry Andy and Wee Joker:** blinds skipped / the skips a win needs (24 − 12 and 24 − 18 rounds).
- **A win without a hand type** (The Duo, if locked): not yet played × ante / 8.
- **Astronomer:** Planets discovered / 12.
- **Throwback:** 0 (the save-and-continue move unlocks it).

**The measurement** (`tools/unlock_reach.py`). Replay `cplus2` in order and record each locked joker's best progress
and the run it unlocked in. It is descriptive: no prediction rides on it. It is the data stage 2's predictions will
come from.

## Results 2026-12-14 (save mode on the untouched game; the reach of `cplus2`), written after chud's 16:49 CST message

**Stage 0: `cplus2` on the untouched game.** `verify_games.py --save saves/cplus2.jsonl --full`, with nothing
stripped, replayed all 626 runs in order on a new profile. Result: 0 mismatches, 0 runs not selectable, the same
record (Gold on 15/15 decks, 30/150 jokers, 45/185), PASS (log `gold/cplus2_full_check.log`). Save mode reproduces
the untouched game, run by run, apart from the main-menu step, which is the harness's copy of the four calls
`Game:main_menu` makes.

**Reach of `cplus2`** (`tools/unlock_reach.py`, `saves/cplus2_reach.json`). Best progress toward each joker still
locked at the end, and the run it was reached in:

**One move short.** Progress reached 1.0, but the game's test is an event that never happened:
- Hit the Road: 5 Jacks in hand at once (run 264), never discarded together.
- Seeing Double: four 7 of Clubs in the deck (run 232), never in one played hand.
- Golden Ticket: 5 Gold Cards in the deck (run 18), never one 5-card hand of them.
- Brainstorm: 10 through Ace of one suit in hand (run 54), never discarded.
- Bloodstone: 30 Hearts in the deck (run 468), still locked. The game checks suit counts only when a card is
  modified (`card.lua`, `check_for_unlock{type = 'modify_deck'}` in two card-change functions), so reaching 30 by
  adding cards needs a later change to some card while the count holds.

**Close:**
- Arrowhead 0.90 (27 Spades)
- Satellite 0.85 ($339)
- Astronomer 0.83 (10 of 12 Planets; the last are the secret ones)
- Stuntman 0.81 (best hand about 3 million on the log scale)
- Glass Joker 0.80 (4 Glass Cards)
- Rough Gem 0.77 (23 Diamonds)
- Onyx Agate 0.70 (21 Clubs)

**Never started:** Merry Andy and Wee Joker at 0.00 (the policy skipped no blind in 626 runs), and Throwback (the
save-and-continue move, not yet used in a save).

**Unlocked by play** in `cplus2`, with the run: Family 1, Oops 1, Matador 1, Flower Pot 1, Blueprint 1, Ring Master 1,
Troubadour 1, Tribe 2, Bootstraps 2, Hanging Chad 2, Trio 3, Shoot the Moon 4, Swashbuckler 4, Burnt Joker 5,
Acrobat 6, Driver's License 7, Sock and Buskin 9, Mr. Bones 17, Cartomancer 35, Invisible Joker 37, Idol 49,
The Order 112, Smeared Joker 166, Certificate 186, The Duo 310.

**Read** (Claude's), for stage 2's design:
- Five of the fifteen are one move from unlocking in states the policy already reaches. A bonus on the unlock event
  itself has something to find there.
- The seven close ones need the deck pushed further, which is what the shaping is for.
- Merry Andy and Wee Joker need blinds skipped, which the policy never does. That is the largest change stage 2 asks
  of it.

## Added 2026-12-14, after chud's 16:53 CST message: stage 2 practice (v7xs-unlock), registered before its code

**What.** v7xs-add7 learns by PPO to unlock the 15 jokers still locked on `cplus2`'s profile. It practises on random
seeds outside the save, as v7 learned from teacher games outside it. The save itself is played afterwards by the
trained policy (a later section).

**Practice games** (Claude's design, reviewed by chud):
- **The profile:** every game starts from `cplus2`'s unlock state (`saves/cplus2_profile.json`: those 15 jokers and
  4 vouchers locked, everything else unlocked). The runtime runs in save mode, so the game's own unlock checks fire
  as they would on a save.
- **The reset:** before every game, the locked set is put back and `G.P_LOCKED` rebuilt the way `Game:init_item_
  prototypes` builds it (locked `j_`, `b_` and `v_` centers, sorted by `order`). Unlocking in one game never carries
  to the next. `--profile` evals get the same fix: before it, a card unlocked during one game left `G.P_LOCKED` and
  could not unlock again in that worker.
- **Stake:** White.
- **Decks:** Checkered, Red, Blue, Erratic and Yellow, one per game by the seed's hash. Checkered starts with 26
  Spades and 26 Hearts, Erratic with random suits; the other three are the strong ones.

**Reward:**
- **Base:** `win` (+1 for winning the run). Not `blinds`: that pays +1 per blind beaten, so every skip would cost the
  +1 its blind pays, and Merry Andy (≤12 rounds) and Wee Joker (≤18) need 12 and 6 skips.
- **Unlock bonus:** +1 per joker unlocked in the game (`--unlock-bonus 1`), so an unlock is worth a win.
- **Shaping:** potential-based (Ng, Harada and Russell, 1999), `--unlock-shaping 1`.
  - Φ = Σ over the profile's locked jokers of 1 if unlocked this game, else `H.unlock_progress()`; 0 at the end of
    the game.
  - Over a game it telescopes to a constant, so the best policy for win + unlocks is unchanged.
  - The blind-chips shaping is kept as in v6g (`--shaping 1`). The build shaping is off.

**Run:**
- **Warm start:** v7xs-add7 `best.pt`, with a fresh optimizer.
- **Settings:** 12 workers, lr 5e-5, critic rounds 10, the v6g PPO settings otherwise.
- **Length:** 10 hours. No stall stop: the trainer's eval counts wins, not unlocks.

**The test after the run** (`tools/unlock_test.py`). The run's `last.pt` and add7, each at temperature 0, on the same
200 seeds per deck (Checkered, Red, Blue, Erratic, Yellow) at White, on `cplus2`'s profile, counting the games in
which each joker unlocks.

**Predictions (Claude's):**
- U1: the trained policy unlocks at least 4 of the 15 in at least one game; add7 unlocks at most 1.
- U2: Merry Andy and Wee Joker unlock in no game; skipping 6 or more blinds and still winning is too far for 10
  hours.
- U3: the trained policy wins at White at no less than 90% of add7's rate on the same seeds.

## Added 2026-12-15, after chud's 08:52 CST message: why v7xs-unlock's updates were cut short, and two fixes; registered before the test and the code

chud asked to fix the bugs and find what went wrong. Claude's, reviewed by chud.

**Already seen, so not predictions** (metrics.jsonl and train.log of every PPO run in `balatro-work/runs`). The share
of an update's planned minibatches that ran before the KL stop (`--target-kl` 0.04, stop past 1.5x):
- v7xs-unlock: 0.75 in the first sixth of the run, then 0.05 to 0.10. Right after the workers restarted at round 140
  it was 1.00 for six rounds, 0.5 by the ninth and 0.06 by the seventeenth.
- The same jump to about 1.00 follows resumes in moe2, v2, v2b, v4 and v4b, and most rejected updates (after which
  the learning rate is also halved). Every run used `--overlap 1`.

What those events share: the round after them is played by the weights being trained. In every other overlapped round
the games were played by weights one update old.

**Hypothesis.** The stale round is the cause: each update starts from weights its data did not come from, the gap
between successive policies compounds, and after about ten rounds every update hits the KL stop almost at once. The
learning rate sets how fast. Rivals: the learning rate alone; worker age (a restart also makes new sims); the seed
stream starting over (it also restarts, see below).

**Test without the game** (`analysis/overlap_toy.py`). The repo's own `Net` and `ppo_update` on a synthetic game with
a noisy win at the end, from a pretrained policy. It has no sims that age and no seed stream, so the rivals other
than the learning rate are absent. Arms: overlap 1 and 0 at lr 5e-5, overlap 1 at 1.25e-5, 40 rounds each, three
seeds; the overlap arms play one fresh round at round 30. Predictions:
- O1: overlap 1 at 5e-5 runs under 0.5 of its planned minibatches over rounds 20-29; overlap 0 runs at least 0.9.
- O2: after the fresh round, overlap 1 runs at least 0.9 over rounds 30-32.
- O3: overlap 1 at 1.25e-5 runs at least 0.9 over rounds 20-29.
The toy can show that the mechanism exists in this trainer. Only a run on the game can show it is the cause there.

**Fix 1, the seed stream.** `worker_main` seeds its game generator with `<seed>-<worker>`, so a restarted or resumed
worker deals the same games again (v7xs-unlock rounds 140-169 replayed the seeds of rounds 0-29). Each round's seeds
will come from the run's seed, the worker and the round, with a restart count for a round played again.

**Fix 2, a game with no legal move.** It ends a whole round and the route is lost. Training will drop that game from
the round, keep its seed, route and the game's state in `stuck.jsonl`, and go on. Evals will carry the same record in
their error. `tools/stuck_probe.py` replays the known cases (2WRUAVF4 and 8QDZMAFQ on Ghost, BVPG9WP6 on Yellow and
Nebula, 97PV2WH7 on Ghost with v7xs-ctl) to find the cause: these are temperature-0 evals, so they reproduce.

## Added 2026-12-15, after chud's 08:52 CST message: the stale-data test on the game (v7xs-fresh), registered before its config

The toy can only show the mechanism exists. This is the same question on the game. Claude's, reviewed by chud.

**Run.** v7xs-fresh resumes v7xs-unlock from `ckpt_00020.pt` (its weights, optimizer and trained critic, before its
updates shrank) with every setting the same but `--overlap 0`: each round is played by the weights being trained. It
runs 2 hours, about 30 rounds. A round waits for its update, about 41 s on top of 173 s of play.

**Comparison.** v7xs-unlock itself, from the same checkpoint: it ran 25% of its planned minibatches over rounds 21-30
and 7% over rounds 31-50. New workers alone don't explain a difference past about ten rounds: after its own restart
at round 140 v7xs-unlock was back to 20% by the tenth round.

**Predictions.**
- G1: over rounds 35-50 v7xs-fresh runs at least 80% of its planned minibatches.
- G2: no update is rejected.
If G1 misses, stale data isn't the main cause on the game, and the learning rate is tested next. Wins and unlocks are
reported but decide nothing: 30 rounds are too few to see either move.

## Results 2026-12-15: v7xs-unlock (U1-U3), and the stale-data toy (O1-O3), written after chud's 08:52 CST message

**v7xs-unlock** (170 rounds, 16,320 games, stopped at 10 h; test 1,000 paired seeds at White, temperature 0):

| | v7xs-unlock | add7 |
|---|---|---|
| Won | 765 (76.5%) | 822 (82.2%) |
| Jokers of the 15 unlocked in some game | 3 | 4 |
| Arrowhead / Bloodstone / Satellite / Glass (games) | 5 / 1 / 12 / 0 | 4 / 2 / 5 / 1 |

- **U1 miss**, on both halves (3, not at least 4; add7 4, not at most 1). **U2 hit.** **U3 hit** as registered (93% of
  add7's rate), but the loss is real: -5.7 points [-8.5, -2.9], paired.
- In training the unlock rate never rose: 17, 18, 22, 16, 15 per 1,000 games by fifths of the run. Wins fell from 76%
  to 67%.
- U2 holds for a plain reason: the policy skipped no blind in 16,320 games, so those two gave it nothing to learn from.
- Unlocks in training games: Satellite 99 (44 of them in 3,260 Yellow games), Bloodstone 83 and Arrowhead 80 (all in
  3,288 Checkered games), Glass 16, Golden Ticket 10, Brainstorm 1. The other nine never.
- Rounds 140-169 replayed the game seeds of rounds 0-29 (fix 1). The test's seeds are separate and unaffected.
  v6gd's two worker restarts (rounds 251 and 503) and every resumed run dealt old seeds again the same way.

**The toy** (`analysis/overlap_toy.py`, `analysis/results/overlap_toy/rounds.jsonl`), share of planned minibatches:

| Arm | Seed | Rounds 0-9 | 20-29 | 30-32 (after one fresh round) |
|---|---|---|---|---|
| overlap 1, lr 5e-5 | 0 / 1 / 2 | 0.75 / 0.54 / 0.77 | 0.17 / 0.09 / 0.11 | 1.00 / 1.00 / 1.00 |
| overlap 0, lr 5e-5 | 0 / 1 / 2 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 |
| overlap 1, lr 1.25e-5 | 0 / 1 / 2 | 1.00 / 1.00 / 1.00 | 1.00 / 0.81 / 0.63 | 1.00 / 1.00 / 1.00 |

- **O1 hit, O2 hit** in every seed. With fresh data each update moved the policy about 0.009 (KL) from first round to
  last; with stale data the move grew from about 0.016 to 0.07.
- **O3 miss** in two of three seeds: a four times lower learning rate slows the build-up, it doesn't stop it.
- The toy has no sims and no seed stream, so worker age and repeated seeds aren't needed to produce the pattern.
- It does not show that fresh data learns more: the picked cards' average score rose by 0.06 with it and 0.03 without
  (lr 5e-5), with one seed of three falling in both.

**Read** (Claude's): `--overlap 1` is the likely cause of v7xs-unlock's cut-short updates, and it was on in every PPO
run so far. v7xs-fresh decides it for the game. The default stays 1 until then, so old configs mean what they meant.

## Added 2026-12-15, after chud's 20:50 CST message: the jokers passed up in the ante 8 shops of won Gold games, registered before its code

A Gold sticker goes to the jokers held when the run is won, not to the ones that won it. So a run that is already
strong enough could pick up jokers that still need one in its last shops. This measures how often it could have.
Claude's, reviewed by chud. chud's view, 20:50: the weights should get what a human player gets, and a human can see
which jokers still need a sticker and aim for them.

**Correction first** (Claude's error, made in chat and in STATUS on 12-15, 20:45). Claude said frozen v7 "tops out" at
106 jokers on Blue and that more volume can't finish Completionist++. That came from resampling 423 recorded wins,
which can't return a joker those wins don't hold, so it's a limit of the sample and not of the bot. In the same wins
the count was still climbing at the end (all decks: 100 jokers at 400 wins, 114 at 800, 125 at 1,488).

**Data.** The 1,488 verified v7 Gold wins (`balatro-work/v7_routes`, weights v7xs / v7s / v7m, everything unlocked). If
all of them take too long, a random sample with a fixed seed, its size reported.

**Part A, the offers.** Each win is replayed. In every shop at ante 8 (three: before the Small, the Big and the Boss
Blind), record each joker shown for sale (rerolls included) and each joker shown in a Buffoon Pack the run opened.
Count a joker as *passed up* if it was shown and isn't held at the win, and as *takeable* if at that moment the game's
own check lets it be bought with the money in hand, and there is a free slot or a joker that can be sold for one.

**Part B, the swaps.** At the moment the run leaves its last shop, each takeable joker still on display is tried on
its own replay: buy it, selling one joker picked at random (fixed seed) if there is no room, then play the rest of the
recorded moves by their text. A swap *holds* if the game is won with the new joker in hand. A recorded move that is
no longer offered counts as a failure, so the rate is a lower bound on what a policy that could react would get.

**Predictions (Claude's):**
- N1: at least 80% of wins pass up at least one takeable joker in the ante 8 shops.
- N2: at least 50% of swaps hold over all, and at least 85% of those into a free slot.
- N3: of the 25 jokers in none of the 1,488 wins, at least 18 are takeable in some win's ante 8 shops. The three
  legendaries among them (Perkeo, Triboulet, Yorick) can't be, since shops and packs don't sell them.

**What it decides.** N1 and N2 both hit: the next step is an input for "this joker still needs a Gold sticker" and a
reward for its first one, with the late shops as the place it can pay at once. N1 misses: stickers have to come from
building differently early, and that is a larger change. The swaps use each seed's own future only to check a choice,
not to make it. No swapped route goes into `wins/` or counts for a save.

## Results 2026-12-15: v7xs-fresh (G1-G2) and the no-legal-move probe, written after chud's 20:41 CST message

**v7xs-fresh** (35 rounds from v7xs-unlock's round 20, `--overlap 0`, stopped at 2 h):
- **G1 hit:** 100% of the planned minibatches over rounds 35-50, against 5% for v7xs-unlock over the same rounds.
  **G2 hit:** no update was rejected. Stale data was the cause of the cut-short updates on the game too.
- **Wins, reported but not registered to decide anything:** rounds 21-55, 2,315 of 3,360 (68.9%) against v7xs-unlock's
  2,484 of 3,360 (73.9%). At the round 40 eval (120 games, temperature 0) 76 won against 86. Games with an unlock: 56
  against 61. So whole updates took the policy down faster, not up.
- **Suspect (Claude's, untested):** the entropy bonus, 0.01 on table moves, v6g's setting, on a policy that started
  from imitation. Table entropy rose from 0.99 to 1.26 in 35 rounds (v7xs-unlock: 0.96 to 1.06). Rival: the unlock
  reward and its shaping.

**The probe** (`tools/stuck_probe.py`): all five known cases stick again, also with nothing stripped, and no move
appears in 3,000 more frames. Each has a Tarot or Spectral Pack open, one pick left, an empty hand, and only eternal
jokers. Each stretch starts with one card used or picked without a target right after the pack opens. Likely Immolate
(destroys 5 cards) on a 5-card hand; players report the same dead end in the real game. The card itself isn't
confirmed yet. If it is Immolate, these are the game's own dead ends and should count as losses.

## Results 2026-12-15: the jokers passed up in the ante 8 shops (N1-N3), written after chud's 20:50 CST message

A random sample of 315 of the 1,488 wins (the first 315 of the fixed random order; stopped for time, not for the
result). Every plain replay won with the recorded jokers. `tools/late_shops.py`, `analysis/late_shops_report.py`,
`analysis/results/late_shops/`. The tool copies the game at the last shop instead of replaying it for each swap; on 8
wins the copies gave the same result as whole replays for 15 of 15 swaps.

| | Result | Predicted |
|---|---|---|
| N1 wins that passed up a takeable joker at ante 8 | 310/315 = 98.4% [96.3, 99.3] | at least 80%: **hit** |
| N2 last-shop swaps that still win holding the joker | 75/446 = 16.8% [13.6, 20.6] | at least 50%: **miss** |
| N2 into a free slot | 4/4 | at least 85%: too few to say |
| N3 of the 25 jokers in none of the 1,488 wins, takeable in some win | 22 | at least 18: **hit** |

- **The offers are there:** 12.3 takeable jokers passed up a win on average. The 22 include Ceremonial Dagger (14 wins)
  and Troubadour (19), the two that no source, AnteZero included, has a Gold win with. The other three are legendaries.
- **The swap isn't free.** There was almost never a free slot at the last shop, so a joker had to go, and one picked at
  random usually cost the win.

**Not registered:**
- With the best of the possible sales, picked by its result (hindsight), 170 of 446 (38.1%) jokers on display could
  have been held at the win, in 109 of 315 wins (34.6%).
- It matters which joker goes. Share of sales that still won: Mr. Bones 52%, Burglar 36%, Card Sharp 26%, Green Joker
  10%, Constellation 1%, Blueprint 0 of 48, Stuntman 0 of 37. Selling the leftmost or the rightmost does no better than
  random (17%, 19%).
- With that hindsight swap, going from `cplus2`'s 30 stickers to 90 takes about 128 Gold wins instead of about 300
  (resampled from these wins, all decks, so a guide).

**Limits.** The moves after the swap are the recorded ones, so the bot never adapts to its new lineup: these rates are
a lower bound on what a policy that plays on would get. v7's older weights, everything unlocked.

**Read** (Claude's): the registered rule asked for both N1 and N2, so the late shops alone aren't shown to be enough.
What's missing is judgment about which joker the build can spare, and starting early enough to have one to spare. That
is what a policy that sees which jokers still need a sticker, and is paid for the first one, would have to learn.

## Added 2026-12-15, after chud's 21:17 CST message: what makes PPO lose wins, two runs (v7xs-noent, v7xs-winonly), registered before their configs

v7xs-fresh's updates ran whole and the policy still won less (the G1-G2 results above). Claude's, reviewed by chud.

**Hypothesis.** The entropy bonus is the cause. Its setting (0.01 on table moves, 0.001 in the shop) comes from v6g.
add7 starts from imitation, already sure of most moves, and every minibatch pays it to be less sure. **Rival:** the
unlock reward and its shaping pull it toward plays that cost wins.

**Runs.** Both resume v7xs-unlock's `ckpt_00020.pt`, like v7xs-fresh, with `--overlap 0`, the same seed (so every round
deals v7xs-fresh's game seeds) and 2 hours, about 35 rounds. One change each from v7xs-fresh:
- **v7xs-noent:** `ent = 0`, `shop_ent = 0`.
- **v7xs-winonly:** `unlock_bonus = 0`, `unlock_shaping = 0`; the entropy bonus stays. The profile and the decks are the
  same. Its critic was trained with the unlock terms and has to adjust, which could cost it a few rounds.

**The test decides, not training wins.** Training games are sampled, and a policy that is less random wins more
sampled games without being any better. So each policy plays at temperature 0 on the 1,000 paired seeds of
v7xs-unlock's test (`tools/unlock_test.py`, 200 per deck, White, `cplus2`'s profile): v7xs-noent, v7xs-winonly and
v7xs-fresh at their last round, and the checkpoint all three started from. add7's 822 of 1,000 on those seeds is
already recorded. Differences are paired by seed, with 95% intervals.

**Predictions (Claude's):**
- E1 (the change took): table entropy averaged over rounds 51-55 is below 1.00 in v7xs-noent (v7xs-fresh: 1.26).
- E2: v7xs-noent wins at least 3 points more than v7xs-fresh.
- E3: v7xs-noent is not below the checkpoint it started from: the interval of the difference reaches 0 or above.
- E4: v7xs-winonly's gain over v7xs-fresh is smaller than v7xs-noent's.

**What it decides.**
- E2 and E3 hit: v7's PPO runs without the entropy bonus from here on, and the Gold sticker input and reward are
  built on that setup.
- v7xs-winonly holds its wins and v7xs-noent doesn't: the unlock reward is the cause, and a sticker reward needs the
  same care before it is used.
- Neither holds: the cause is in what they share (the win signal's noise over 96 games a round, the learning rate), and
  that is tested before any new reward.
Thirty-five rounds are too few to show that training helps. This only asks what stops it from hurting.

## Added 2026-12-15, after chud's 21:17 CST message: seeing which jokers still need a Gold sticker, and a reward for the first one (phase 2's input and reward), registered before its code

Phase 2 is chud's design (2026-12-13): a reward for the first Gold win holding each joker, on top of winning, with no
joker forced on the policy. chud, 20:50 on 12-15: the weights should get what a human player gets, and a human can see
Completionist++ and aim for it. The mechanics below are Claude's, reviewed by chud. This section registers the parts
and their checks. The training run that uses them gets its own section, after v7xs-noent and v7xs-winonly are scored.

**The input.** One more number per token: 1 on a joker that has no Gold sticker yet, 0 on everything else. It goes on
the jokers a player can see: held, in the shop, and in an open pack. A face-down joker carries 0, since the player
can't tell which one it is. It's appended after encoding 4's 32 features instead of changing them, so saved routes, their
hashes and every earlier checkpoint stay as they are. A player has the same fact from the sticker on the card and from
the collection screen.

**Where the record comes from.**
- Playing a save: the game's own record (`joker_usage`) at the start of each run.
- Practice: each game draws its own record from its seed, so a retry or a replay gets the same one. It starts from a
  save's stickers (`cplus2`: 30) and adds jokers picked at random until a total drawn evenly from 30 to 149. With one
  fixed record the policy could learn the names of 120 jokers and never read the number. With a new one each game, the
  number is the only thing that says which jokers pay.

**The reward.** `--sticker-bonus` for each joker that gets its first Gold sticker when the game is won at Gold Stake:
the distinct jokers held at that moment that the record lacks. It's paid on the winning move and nowhere else, so a lost
run pays nothing for what it held. No shaping to start with. The size is set in the run's registration.

**Starting from add7.** The new input's weights start at zero, so the model plays exactly as the checkpoint until it is
trained on it.

**Checks, before any run uses it** (`tests/sticker_input_check.py`, with the game):
1. With the input on, every other number the policy sees is unchanged, and the new one is right for each visible joker.
2. Warm-started from a v7 checkpoint, the model gives the same move scores and values on real positions.
3. The jokers the reward counts at a Gold win are the ones the game's own profile adds, on saved Gold wins played in
   save mode.
4. The same seed always draws the same record, and the draws cover the range.
5. A PPO update moves the new weights.

## Results 2026-12-16: v7xs-noent and v7xs-winonly (E1-E4), written after chud's 09:26 CST message

At temperature 0 on the same 1,000 White seeds, 35 rounds on fresh data cost no measurable wins and gained none.
Table: `v7_entropy/report.txt`; differences are paired by seed, in points, with 95% intervals.

| Weights | Wins | Minus the start | Minus add7 | Games with an unlock |
|---|---|---|---|---|
| add7 | 822 | | | 11 |
| start (v7xs-unlock's `ckpt_00020.pt`) | 805 | | -1.7 [-4.1, +0.7] | 10 |
| v7xs-fresh | 804 | -0.1 [-2.8, +2.6] | -1.8 [-4.4, +0.8] | 18 |
| v7xs-noent | 789 | -1.6 [-4.3, +1.1] | -3.3 [-6.1, -0.5] | 18 |
| v7xs-winonly | 808 | +0.3 [-2.2, +2.8] | -1.4 [-3.8, +1.0] | 6 |

- **E1 miss:** table entropy 1.03 over rounds 51-55, needed below 1.00. Only two of those rounds ran in the 2 hours.
- **E2 miss:** v7xs-noent minus v7xs-fresh is -1.5 [-4.2, +1.2], predicted at least +3.
- **E3 hit:** the interval against its start reaches above 0.
- **E4 miss:** v7xs-winonly gained +0.4 [-2.4, +3.2] over v7xs-fresh, more than v7xs-noent's -1.5.

**The premise was wrong.** The section that registered these runs starts from "v7xs-fresh still won less". That came
from sampled training games and a 120-game eval. On 1,000 seeds v7xs-fresh equals its start, so there was no loss for
either suspect to explain. The registered rule ("what it decides") assumed a loss, and none of its three cases fits:
every arm holds its start's wins.

**Not registered:**
- v7xs-unlock's last weights are 4.0 points below that start [-6.9, -1.1] and 3.9 below v7xs-fresh [-6.8, -1.0]. They
  had 149 rounds past the start, mostly on stale data, against 35. A slow loss on fresh data isn't ruled out.
- The unlock reward seems to work: 18 test games with an unlock in each arm that had it, 6 in the one that didn't
  (paired p 0.008 and 0.004). Mostly Satellite. Against add7's 11 it isn't significant (p 0.12 each), and no joker was
  new. Found after looking, on small counts.

**Limits.** A worker failed in v7xs-noent's round 28 and the restart dealt new games, so it shares v7xs-fresh's training
seeds only in rounds 21-27. v7xs-winonly shares them through its last round. The test seeds are the same for all.

## Added 2026-12-16, after chud's 09:36 CST message: the Immolate dead end counts as a loss, and a one-off Lua error doesn't cost a round; committed before the code

Claude's, reviewed by chud.

**The dead end is the game's own.** All five known no-legal-move games, replayed to the card: Immolate, used or picked
with a Tarot or Spectral Pack open and five cards in hand, left no hand. `can_skip_booster` (button_callbacks.lua) offers
Skip in those packs only while the hand holds a card or its limit is 0. With no pick that works without a target, and
nothing left to sell, a player can only give the run up. 97PV2WH7's hand size of 7 is explained: it was 5 at the
Immolate, and selling Stuntman raised it later.

**Change 1: that state ends the run as a loss** (`dead_end` in its progress), in training, evals and saves. Exactly: a
Tarot or Spectral Pack is open with a card in it, the hand is empty, its limit is above 0, and no move is offered. Until now
a training game was dropped, so the policy never paid for it, and an eval game stopped with an error. Any other state
with no move is still kept as a fault (`stuck.jsonl`).

**Change 2: a worker that gets a Lua error builds the game anew and plays its part of the round once more, same games,
same sampling.** In v7xs-noent's round 28 a worker failed on the game's global `G` being nil in `build_power_fresh`,
while checking a won game, in one of about 26,000 games in the four v7 PPO runs; the whole round was dealt again with
new seeds. A fault in the code fails the second time too and goes up as before. The trainer alerts on each such retry.

**Checks:** the five routes end as losses on the game; a state with no move that isn't this one is still a fault; an error
that happens once gives the round it would have given; one that repeats still fails the round.

## Added 2026-12-16, after chud's 12:03 CST message: unlock-run, registered before its data

Claude's, reviewed by chud. Form: `experiments/unlock-run.toml`.

**Question.** Can v7xs-add7, frozen, unlock Throwback, Arrowhead, Bloodstone, Satellite and Glass Joker on cplus2's save at White Stake?

**Why.** Fifteen jokers are still locked on that save, and Completionist++ needs all of them. What add7 unlocks by playing needs no training; what stays locked does. It doesn't make Completionist+ faster.

**Steps**
1. Copy cplus2's 626 runs to cplus2u, which goes on as the same save. `cplus2.jsonl` stays as it is, the proof of Completionist+.
2. Play on from run 627, at temperature 0 and White. Run 627 makes one save-and-continue (Throwback), and every won run goes on in Endless Mode until it is lost. The deck follows the locks: Checkered until Arrowhead and Bloodstone are both unlocked (it starts with 26 Spades and 26 Hearts), then Yellow until Satellite is, then Blue until Glass Joker is. How to play is left to the policy. Seeds are a fixed stream from the file's name and the run's number, none chosen or skipped, and every run is recorded. It stops when those four are unlocked, or after 1,000 new runs.

**Measured by** `{python} tools/measure_save.py --src {src} --save {work}/saves/cplus2u.jsonl --start 626 --cap 1000 --until j_arrowhead+j_bloodstone+j_satellite+j_glass --profile {work}/saves/cplus2u_profile.json`

**Already seen, so not predictions**
- add7's 1,000 test games at White on cplus2's locks, stopped at the win: Arrowhead 4 and Bloodstone 2 (200 Checkered games), Satellite 5 (3 of them in 200 Yellow games), Glass Joker 1.
- Glass Joker in 5,000 test games (add7 and the four sets of v7_entropy) and 16,320 sampled training games: Blue 9 of 4,261, every other deck 4 or 5 of about 4,200. Blue's lead is too small to be sure of.
- A pilot with Endless Mode, 96 games in the cloud on seeds of its own (`analysis/unlock_pilot.py`, `analysis/results/unlock_pilot/games.jsonl`): 87 won, and the won runs went on to ante 10 or 11 as a rule, 12 at most. Satellite unlocked in 4 of 31 Yellow, 2 of 25 Blue and 1 of 40 Checkered games: about 7 in 100, against 5 in 1,000 without Endless. Arrowhead and Bloodstone once each in the 40 Checkered games. Glass Joker never (at most 4 of its 5 Glass Cards). No stuck game, no step cap.

**Predictions**
- W1: Throwback is unlocked by run 627, the first new run: 95%. Decided by `unlocked_in.j_throwback <= 1`.
- W2: Arrowhead, Bloodstone and Satellite are all unlocked within 250 new runs: 85%. Decided by `unlocked_in.j_arrowhead <= 250` and `unlocked_in.j_bloodstone <= 250` and `unlocked_in.j_satellite <= 250`.
- W3: Glass Joker is unlocked within the 1,000 new runs: 75%. Decided by `unlocked_in.j_glass <= 1000`.
- W4: Golden Ticket stays locked: 65%. Decided by `unlocked_in.j_ticket never`.
- W5: The whole save replays on a new profile, every run the same and selectable when played: 95%. Decided by `mismatches == 0` and `unselectable == 0`.

**Limits**
- One save, one stream of seeds: it shows what happened on this save, not a rate.
- Astronomer and Stuntman could unlock too; neither is predicted. Planets discovered carry over between runs (cplus2 had 10 of 12), and the pilot's best hand was about 6 million of Stuntman's 100 million chips.

## Added 2026-12-16, after chud's 13:20 and 13:21 CST messages: one template for the harness's what-ifs, and what the nil `G` crash shows; committed before the code

Claude's, reviewed by chud. The template is chud's ask (systems-level thinking and templating), applied to `harness/`.

**What the round 28 traceback shows.** It names line 549 of `build_phi.lua` (launch commit 20c619f), the first line after
the `pcall` that values the board. That line reads the global `G` before anything looks at what the `pcall` returned.
- `G` was there just before the `pcall` (the line above it reads it) and gone just after. So it went while the board was
  being valued, not in the game's own frames or between moves.
- If it went during the valuing, the first error was caught by the `pcall` and then lost: the logged one is the second.
- In the game files read so far, the only write to a global named `G` is the constructor's `G = self`, never nil.
- Over 3 won games no valuing added, removed or changed a global. So LuaJIT 2.0.5's lost-table-key bug, which needs a
  key added, has nothing to act on there.

**Change: one template, `what_if`,** that borrows the game's state, runs a function, and puts everything back. Today
`build_power_fresh` and `play_scores` each write that out by hand. The template:
- puts the state back through references taken at the start, never through the global `G`;
- keeps the first error with its own stack trace;
- checks `G` afterwards. If it is gone, it puts it back and raises an error that says whether the key is still in the
  table, which other globals are missing, the first error, and the JIT's state. The worker's retry (the section above)
  then replays the games.
- `build_phi.lua` is split by job: the template, the scoring, the play values, and the potential with offer values.

**Not changed:** what the game does, and what the policy sees.

**Checks.** Old code against new on the same moves: the encoded observation, offer values, play values, phi_build, and the
survive and sticker flags are the same text at every decision. `cplus2` replays with 0 mismatches. The launch checks on
this code still pass. An error planted inside a what-if comes out as itself with the state put back; `G` set to nil inside
one is reported as that, with the first error, and the next valuing gives the old number. Sim time per move within 5%.

**Background test, running as this is written:** main's code replaying v7xs-noent's wins, comparing every global before
and after each what-if, once on LuaJIT 2.0.5 as used and once on the same version with its internal checks on.
No prediction is registered for it.

## Results 2026-12-16: the what-if template, and what is known about the nil `G` crash

Claude's, reviewed by chud. For the section registered after chud's 13:20 and 13:21 CST messages.

**The template changed nothing the policy sees.** Main's code against the new, 54 published wins (16,109 decisions, 108
different jokers held): observation, offer values, play values, phi_build, survive and sticker flags and the raw play
scores are the same text at every decision, and every game ends in the same state.
- `cplus2`: 626 runs, 0 mismatches. That replay doesn't load the valuing code, so it checks the rest of the harness; it
  ran before this branch was moved onto #171.
- `tests/what_if_check.py` passes on all 12 of its wins. It isn't a launch check yet: `train/launch.py` was another
  session's file. Sixteen launch checks pass on top of #171 (v5-play without its warm-start step). `clock` fails there and on main alike (`KeyError: 'gae'`:
  it looks for a function in `train.py` that isn't there any more).
- Sim time per move, 3 runs each: 48.2 ms before, 47.5 ms after.

**The crash: the cause is not found.**
- Setting `G` to nil inside a valuing on main's code gives round 28's message, line and call chain, with the caller one
  line off (609, the board as it is; round 28 had 610, the board with an offer taken). So the real one came while an
  offer was being valued, and any first error was lost.
- No Lua code can have done it on purpose: across the game's 47 files the only writes to the global `G` are
  the two at start-up, both setting the game object, and no valuing adds a global, which the lost-table-key bug needs.
- In the games traced, line 549 ran in the interpreter, not in compiled code. If that held in round 28, the table itself
  had no `G`, rather than one lookup going wrong.
- Every global compared before and after 361,154 valuings (30,124 of them on LuaJIT 2.0.5 with its internal checks on):
  none changed, no check failed. If one crash in about 26,000 games is the true rate and a stray write hits all 330
  globals alike, roughly 5 were due. One event is a poor measure of a rate, so this argues against that and doesn't
  rule it out.
- What is left is below Lua: a fault in code the JIT compiled, or in the machine's memory. The JIT dropped all its
  compiled code 120 times in 4 games, so it compiles far more than it needs to.
- If it happens again the alert will say which: whether the key is still in the table, what else is missing, the first
  error with its stack, and the JIT's state.

**Found on the way: discoveries carry over between practice games (not changed here).** With an unlock profile,
`apply_locked` puts the unlocks back before every game but not the discoveries. Five skip tags (Foil, Holographic,
Polychrome, Negative, Rare) are only dealt once their item is discovered, so the tags a game deals depend on the games that
worker played before it. Two of v7xs-noent's wins end with a different skip tag when replayed alone; each matches exactly
with the right discoveries set. It touches v7xs-unlock, v7xs-fresh, v7xs-noent and v7xs-winonly. It also means the
one-off-error retry, which starts from a new game, may not deal exactly the same games. A real save is right as it is.

## Added 2026-12-16, after chud's 17:53 CST message: making the sim faster without changing a game; committed before the code

Claude's, reviewed by chud. Goes into the same PR as the what-if template, so main takes both at once.

**Where the time goes** (5 Gold wins, 1,308 moves, 46.3 ms a move in the cloud, observing included): playing the move 53%,
play values 19%, offer values 18%, encoding 9%.
- Playing a move: a third of the instructions are `boot.lua`'s own layout function, run for 358 objects a frame. 94% of
  those calls change no position. 194 of the 358 are UI elements and about 60 are card shadows.
- Pricing: 30% of the instructions put state back between plays, and the game's hand detection runs up to three times on
  the same cards.
- The JIT gives almost nothing: with it off the sim is 4% slower. It drops all its code about 30 times a game.

**Changes, all in `harness/`:**
1. Objects nothing reads (sprites, text, particles, card shadows) leave the list the game walks every frame. UI elements
   leave it too, and are laid out only when something attached to them needs them.
2. The layout function does the same arithmetic with fewer table reads.
3. `what_if.lua` puts state back from a flat list, and a play's hand is detected once and reused.
4. The JIT's limits, or turning it off, whichever the measurements favour. Off would also remove one of the two suspects
   left for the nil `G` crash.

**Not changed:** what the game does, frames per move, and what the policy sees.

**Checks, for the total:** the same text at all 16,109 decisions recorded from main before any of this; the fast sim against
the untouched game (`diff_check`, complete state after every action) on every deck at White and Gold and on every
challenge (`tests/run_coverage_checks.sh`); `cplus2` with 0 mismatches; the launch checks. A change that fails one is
dropped. No prediction about the size of the gain; it is reported as measured.

## Results 2026-12-16: the sim is 2.5 times faster and plays the same games

Claude's, reviewed by chud. For the section registered after chud's 17:53 CST message.

**Time per move** (cloud, CPU time, 5 Gold wins, 3 runs of each, alternating; main at bf24637):

| | main | now | |
|---|---|---|---|
| with offer and play values, as the policy plays | 48.3 ms | 19.3 ms | 2.5x |
| without them, as a save is replayed | 29.1 ms | 10.0 ms | 2.9x |

It holds over a long session: 90 wins in one runtime stay at 18 to 22 ms a move, with Lua's memory under 55 MB. Not measured on
the laptop, where 12 workers share the machine.

**What gave it**
- Sprites, text, shadows and UI elements are out of the list the game walks every frame. The face-down deck and discard
  aren't laid out. Frames per move are unchanged (43.6).
- A what-if puts back only what a play can touch, from a flat list. The 16 deals and the hands in them are worked out once
  per decision, not once per offer. A play's hand is detected once.
- **The JIT stays on, with room.** At LuaJIT's default limits it threw its code away about 30 times a game, and once the
  rest was faster, switching it off beat leaving it on. Given 32 MB and 8,000 traces it never throws code away: 3,505
  traces compiled in 90 games, against 65,064 in 4 before. That leaves far fewer chances for a compiler fault, if that is
  what hit round 28; it doesn't rule one out. With the JIT off the sim takes about 23 ms a move (one line in `boot.lua`).

**Checks, all on this code**
- The same text as main at all 16,109 decisions of 54 published wins, and the same final states.
- `tests/run_coverage_checks.sh`: the fast sim's complete state equals the untouched game's after every action, on every
  deck at White and Gold and on all 20 challenges, 2 games each.
- `cplus2`: 626 runs, 0 mismatches. Both logged real games replay on the modded build with 0 mismatches (236 and 9 states).
- Both env checks and the fuzzer pass. The same 16 launch checks pass; `clock` still fails as it does on main.

**For any result given in hours:** hours from before this code and after it don't compare. `cplus2`'s 0.77 h of play was on
the slower sim; its runs do compare.

## Added 2026-12-17, after chud's 12:29 CST message: save-baseline, registered before its data

chud's (play a save until it is complete, start again from new, let it run), designed by Claude. Form: `experiments/save-baseline.toml`.

**Question.** How many runs, and how many hours of play, does v7xs-add7, frozen, take to bring a new save to Completionist+?

**Why.** The aim is an algorithm that does this as fast as it can, in runs and in hours. So far there are two saves, 894 and 626 runs, the first without main-menu visits, and one save says little: skill and luck can't be told apart. A change that is meant to speed it up gets compared with this set, not with cplus2's 626.

**Steps**
1. Play 36 saves, 12 side by side. Each starts from a new profile and is played at temperature 0, with a main-menu visit after every run, until the game's record has a Gold win on every deck; then the next new save starts. The number is fixed and every save is played to its end, because stopping after so many hours would keep the quick ones and cut off the slow ones. Seeds are fixed streams from each save's name, none chosen or skipped. A stop loses at most the run being played.

**Measured by** `{python} tools/measure_saves.py --src {src} --dir {work}/saves/base --name base --saves 36 --workers 12`

**Already seen, so not predictions**
- cplus1 (no main-menu visits): 894 runs, 466 of them at Gold. cplus2: 626 runs, 215 at Gold, 0.77 h of play on the slower sim.
- A forecast from what is recorded, 4,000 draws of 36 saves: at Gold each deck's 1,000 games of add7, everything unlocked and on cplus1's end profile, averaged; below Gold the two saves' own win rates (`analysis/save_forecast.py`). One save: median 727 runs, 570 to 946 in nine of ten. The mean of 36: 736, 671 to 817. The fastest of 36: 546, 472 to 622.
- So cplus2 was a quick save: the forecast gives a save of 626 runs or fewer 16% of the time.

**Predictions**
- B1: A save takes more runs on average than cplus2's 626: 92%. Decided by `runs_per_save.mean > 626`.
- B2: The average is from 670 to 820 runs: 75%. Decided by `runs_per_save.mean >= 670` and `runs_per_save.mean <= 820`.
- B3: The fastest of the 36 beats 626 runs, but not 450: 90%. Decided by `runs_per_save.least < 626` and `runs_per_save.least >= 450`.
- B4: At least 70% of all runs are at Purple, Orange and Gold: 88%. Decided by `share_purple_up >= 0.7`.
- B5: All 36 saves replay on new profiles, every run the same and selectable when played: 93%. Decided by `mismatches == 0` and `unselectable == 0`.

**Limits**
- One policy at temperature 0 and one rule for the next run (the unlocked deck with the lowest stake won). It measures them together.
- The forecast takes each run as independent with fixed rates. On a real save the locks change as it goes, and the rates below Gold rest on two saves.
- Hours are play with 12 saves going side by side on chud's laptop. They compare with another set played that way, not with cplus2's 0.77 h.

## Added 2026-12-17, after chud's 16:29 CST message: closing and opening the game again, for the save-baseline saves stuck without Ghost; committed before the code

chud's go; Claude's design. It changes how three saves of `save-baseline` finish, not its form: the question, steps, measure and predictions stay as they were fixed at 2f76fc6.

**What happened.** 33 of the 36 saves reached Completionist+. base-007, -009 and -033 stopped at 112 wins with Gold on 14 decks: Ghost Deck never unlocked, so `play_saves.py` ended with an error and nothing was measured.

**Cause: the game's own unlock check, on the untouched game.** `check_for_unlock` walks `G.P_LOCKED` and removes a card from it when the card unlocks. A deck that unlocks is discovered, and a discovery can start a second check inside the first (Black Deck unlocks at 100 discoveries); that shifts the list, and the outer walk then removes the next card, which is still locked. In all three saves this happened at Blue's first win (007 run 4, 009 and 033 run 2): Nebula unlocks, its discovery opens Black, and Ghost is dropped. Ghost's own condition (a win with Yellow Deck) was met at run 13 or so, but no check could reach it. The game builds `G.P_LOCKED` again only when it starts (`game.lua` init_item_prototypes), so a player who closes the game and opens it again gets Ghost at their next win; these saves never closed the game.

**The move.** Closing the game and opening it again is recorded as a player's move, like the main-menu visit (`boot.lua` H.reopen: `G.P_LOCKED` built again as start-up builds it, then the main menu's checks; nothing else a save keeps changes, since the profile is read back as written). A run whose record says `reopen_before` is preceded by it, in play and in every replay.

**When it is made** (`tools/play_save.py` unstick). Only when the save would otherwise stop: every unlocked deck has a Gold win and a locked deck's unlock is already earned by the game's record (a `win_deck` or `win_stake` condition, which every win checks again). Then the game is closed and opened again once, and the next runs are the game's first deck at its first stake (Red at White) until one is won; that win opens the deck, and the ordinary rule goes on (Ghost from White to Gold). If a run has been won since the reopen and the deck is still locked, the save stops as before, with that reason.

**What is counted.** Every run, the Red runs at White included. Dropping the three saves, or playing them again on other seeds, would keep or choose saves by how they went, which the fixed number of 36 is there to prevent.

**What it doesn't change.** The 33 finished saves never met the condition, so not a run of theirs changes. Rerunning the same command (`tools/experiment.py run save-baseline`) leaves them alone, finishes the three from where they stopped, then measures all 36.

**Expected, not scored** (the form's predictions were fixed before this; these are written before the three are played): all three reach Completionist+; each needs one or two Red runs at White before Ghost opens (add7 wins about 74% at White); then about 34 Ghost runs, as on the other saves. So the mean over 36 should land near 763 runs.

**Limits**
- The move is made when the save is stuck, not on a schedule. A player who restarts the game every day would have had Ghost sooner and climbed it in between; the count differs by about the Red runs at White, one or two a stuck save.
- The same drop can hit a joker or a voucher, which doesn't stop a save short of Completionist+ and so wouldn't show. Before C++ work, later experiments should reopen after every run, or check `H.dropped_locks()` on each save.

## Added 2026-12-18, after chud's 10:15 CST message: the unlock search (roadmap step 5), part 1: practice games no longer carry discoveries from one to the next; committed before the code

chud's order (build the unlock search, this part first); Claude's design, reviewed by chud. Parts 2 to 4 are registered in their own
sections, each before its code; the test on whole saves is registered last, before its data.

**The fault** (found 12-16 by #173's chat, `Results 2026-12-16: the what-if template`). A game played on a save's profile
(`Sim(unlock_profile=...)`: training, `tools/unlock_test.py`, `eval_ladder.py --profile`) gets the profile's locks put back before it
starts (`boot.lua` H.apply_locked), and nothing else. What it discovered stays for the worker's next game. Five skip tags are dealt
only once the thing they need is discovered (`game.lua`: Rare needs Blueprint, Negative, Foil, Holographic and Polychrome need their
edition; `common_events.lua` get_current_pool), so the tags a seed deals depend on the games played before it. Read from the code,
the same goes for the profile's own table (career stats, deck wins, joker and voucher use): an unlock that reads a career stat
(Troubadour's single-hand streak, Mr. Bones' losses ...) can fire in one order and not in another, and an unlock changes what the
shop deals from then on.

**The fix.** A profile is what the game itself keeps between sessions: for every card, blind and tag whether it is unlocked and
discovered (the game's meta file), and the profile table (`G.PROFILES[n]`). `tools/save_profile.py` writes all of it, the table
in the game's own packing (`STR_PACK`). A practice game starts from that, every time: the first game on a profile takes a copy of
the whole state after the profile is put on, and every later game puts that copy back first, as a new process would. A profile
written before today (locks only) gets the same treatment from what a new profile has, so it is order-free too, just not the save's
own discoveries. Real saves (`play_save.py`) never use a profile and don't change.

**`cplus2u`'s profile is rebuilt** from its 891 runs with the new fields (`saves/cplus2u_profile.json`).

**Check** (`tests/deal_order_check.py`, a launch check): on `cplus2u`'s profile, add7 at temperature 0 plays a few seeds in one order
on one sim and in the opposite order on a new sim; every seed must give the same moves, the same end and the same unlocks. A planted
fault must be caught: a discovery made by hand between two games (Foil) is undone before the next one, and with the fix switched off
the same plant changes that game.

**What it touches, not redone.** v7xs-unlock, -fresh, -noent, -winonly trained with the leak, and `unlock_test.py`'s 1,000-seed tests
compared policies on it. Claude's guess: a little noise, no tilt. The one-off-error retry starts a new game from the profile, so it now
deals exactly the same games.

## Added 2026-12-18, after chud's 10:15 CST message: the unlock search, part 2: the feat check at every hand; committed before the code

chud's design (at each hand decision, test whether any offered play or discard fires an unlock, and take it), written up by Claude.

**Why.** Four of the ten jokers still locked on `cplus2u` unlock on the cards of one play or one discard, checked by the game as it
happens (`state_events.lua`: a play calls `check_for_unlock{type = 'hand_contents', cards = G.play.cards}`, a discard
`{type = 'discard_custom', cards = <the discarded cards>}`; `common_events.lua`):

| Joker | The game's test |
|---|---|
| Golden Ticket | a play with 5 or more Gold Cards |
| Seeing Double | a play with 4 or more 7 of Clubs |
| Hit the Road | a discard with 5 or more Jacks |
| Brainstorm | a discard that the game's hand evaluation calls a Straight Flush, lowest rank 10 (a Royal Flush) |

The policy never aims at these: it doesn't know they exist. When the cards for one are in hand it plays what wins.

**What it does.** At every hand decision of every run of the save (any deck, any stake), while the game's lock list holds a joker
whose condition is checked on a play or a discard: for each play and each discard on offer, the game's own `check_for_unlock` is run
with those cards against a copy of its lock list, with `unlock_card` recording instead of unlocking. Nothing in the game changes; the
check reads only the cards. If any move fires an unlock: the policy's own move if it is one, otherwise the firing move the policy
ranks highest. Otherwise the policy's move stands. No joker is named; the game's condition types pick which checks run. The move is
an ordinary move, so the run replays on the untouched game as before. The run's record lists the moves the check took.

**Checks** (`tests/unlock_search_check.py`, a launch check): the game's complete state is the same before and after the check; a hand
built to hold the cards (five Jacks; a Royal Flush) is found and, played in the real game, unlocks the joker; without such cards no
move is changed; the run replays move for move.

**chud's prediction** (his words, 10:15): on the 12 base saves, Hit the Road, Seeing Double, Golden Ticket and Brainstorm unlock
within the first 300 runs wherever they're locked. He gave no confidence, so it is scored HIT or MISS and left out of the Brier
score. Decided in the test on whole saves (registered last): for each of the four, every save of base-001 to base-012 that has it
locked at Completionist+ unlocks it by run 300 past Completionist+.

**Claude's review.** A deck as dealt has 4 Jacks and one 7 of Clubs, and no Gold Cards. So Hit the Road needs a fifth Jack, Seeing
Double three more 7s of Clubs and Golden Ticket five Gold Cards, all in hand at once; only Brainstorm can come from a deck as dealt.
The check alone fires only when play has already put such cards in the deck. Getting them there is what part 3 searches for (tarot
and pack choices), so the prediction is a test of parts 2 and 3 together. Claude's own predictions, with confidences, come with the
test's registration, from a count over games already on record.

## Added 2026-12-18, after chud's 10:15 CST message: the unlock search, part 3: rehearsing choices for unlocks; committed before the code

chud's design (extend the rehearsal: its objective is unlocks fired plus the progress from `H.unlock_progress()`; it adds skip
versus play at the Small and Big Blinds, Tarot and pack choices, and Endless Mode; White Stake, losses allowed), written up by Claude.

**Read from the game's source first** (1.0.1o, as chud asked):
- **How `n_rounds` counts.** Merry Andy and Wee Joker have `unlock_condition = {type = 'win', n_rounds = 12}` and `18`. The check
  runs once, in `win_game` (`check_for_unlock{type = 'win'}`), and unlocks when `n_rounds >= G.GAME.round`. `G.GAME.round` starts at
  0 and goes up by 1 only when a blind is selected (`G.FUNCS.select_blind` -> `ease_round(1)`); skipping (`G.FUNCS.skip_blind`) adds
  to `G.GAME.skips` and not to the round. A win plays 24 blinds less the skips, and only the Small and Big Blinds can be skipped
  (16 in a run). So Merry Andy needs a win with at least 12 skips, Wee Joker one with at least 6. Endless Mode doesn't help: `win_game`
  runs once. `H.unlock_progress` already reads it this way (skips over 24 - `n_rounds`).
- **How the secret Planets are discovered.** Astronomer needs `planet_count = 12`: all twelve Planets discovered, counted by
  `set_discover_tallies`, which runs the check after every discovery. Planet X, Ceres and Eris (Five of a Kind, Flush House, Flush
  Five) have `softlock = true`: `get_current_pool` leaves them out of the shop, Celestial Packs and every other Planet draw until their
  hand has been played in this run (`G.GAME.hands[hand].played > 0`). A Planet is discovered when it is bought (`Card:add_to_deck`),
  used, picked from a pack (`G.FUNCS.use_card`), or made by a Blue Seal (which makes the Planet of the last hand played, secret ones
  included). Discoveries are kept by the profile, so this progress outlives a lost run; nothing else on `H.unlock_progress` does (it
  reads the deck, the hand, money, this run's best hand and its skips).

**When.** After Completionist+, before the sticker runs (the roadmap's call: a joker unlocked first is in the shop for every sticker
run after it). Runs at White Stake, losses allowed, on the 15 decks in turn (the next one by run number), while any joker is locked and
for at most a number of runs the test's registration fixes. The feat check (part 2) is on in these runs too. No joker is named and no
deck is picked for a joker.

**What a future is worth.** The jokers the game unlocks in it, plus, for every joker still locked at its end, the progress
`H.unlock_progress()` reads there. Progress that a lost run takes with it counts 0; the Planets discovered count either way.

**Which choices.**
1. At the Small and Big Blind: play it or skip it.
2. In an open pack: each pick on offer, and Skip.
3. A Tarot held in the consumable slots: each use on offer, against the policy's move.
4. At a win: stop, or go on in Endless Mode. Stopping ends the run, so it is worth the unlocks and the progress that outlive it; going
   on is played out like any other choice.

**How.** First a screen: each choice's move is made in a copy, with no future, and its worth read at once. If none differs from the
policy's own move, the policy's move stands and nothing is rehearsed (most decisions: nothing a choice can change is on the list).
Otherwise each choice is played out by the policy in copies whose random streams are dealt again from made-up seeds (as in the last-boss
rehearsal: a copy knows what a player knows), to the end of the ante (the next ante's first blind), a loss, or a cap of moves; the
choice with the best mean wins, ties to the policy's move. In Endless Mode the horizon is the end of the next ante. The run's record
lists each rehearsed decision with its choices' worth.

**Checks** (`tests/unlock_search_check.py`): the real game's complete state is the same after a rehearsal; with every hidden stream of
the real game dealt again, the choice is the same; a run with skips, pack picks and Endless Mode chosen at the win replays move for move
on a new profile with the run's record (Endless Mode from the start presses the button at the same frame); a skip is chosen while a
`win`/`n_rounds` joker is locked and not once it isn't.

**Not done here.** Buying in the shop for unlocks (a Planet for Astronomer, a Tarot for the deck's suits) and the Spectral cards. The
policy's own shop choices stand. Whether that leaves Astronomer, Onyx Agate or Rough Gem out of reach is part of what the test shows.

## Added 2026-12-18, after chud's 10:15 CST message: the unlock search, part 4: rehearsing a sale in the last boss; committed before the code

The idea is in STATUS from 12-17 (Claude's, noted while reading `rehearsal-test`'s games); chud's order to build it now. Design
Claude's, reviewed by chud.

**Why.** A joker earns its Gold sticker by being held when a Gold run is won. The last-boss rehearsal (`train/rehearse.py`) acts only in
the shop before the ante 8 boss. In the boss itself the policy sometimes sells a joker that still needs its sticker, and the sticker is
lost with it whether the sale helped win or not.

**What it does.** In the sticker runs (Gold, past Completionist+, with `--rehearse`), during the ante 8 Boss Blind: when the policy's move
sells a joker that still has no Gold sticker, two choices are played out by the policy in copies with re-dealt random streams, to the
end of the run:
1. the sale, as the policy chose it;
2. keep: the policy's highest-ranked move that doesn't sell that joker, and for the rest of the boss any later sale of it is replaced
   the same way.

Worth: the new stickers held at the win, 0 if the run is lost (the last-boss rehearsal's measure). 20 futures each (that rehearsal's
confirming count), the same made-up seeds for both choices. Keep wins only if it is worth more; a tie goes to the sale. If keep is
chosen, the real run holds the joker through the boss by the same rule. Each decision is recorded with both worths.

**Checks** (`tests/unlock_search_check.py`): the real game's complete state is the same after the rehearsal; with every hidden stream
of the real game dealt again, the choice is the same; a sale of a joker that has its sticker, or outside the last boss, or at any stake
below Gold, changes nothing; once keep is chosen the joker isn't sold in that boss; the run replays move for move.

## Added 2026-12-18, after chud's 10:15 CST message: unlock-search, registered before its data

The unlock search and its parts are chud's design (10:15), written up and built by Claude. F0 is chud's prediction; F1 to F10 are Claude's, reviewed by chud. Form: `experiments/unlock-search.toml`.

**Question.** From the same 12 saves at Completionist+ and on the same seeds, how many of the jokers still locked does the unlock search open in 500 runs, and what does it cost in Gold stickers and hours against playing on with the last boss rehearsed?

**Why.** C++ needs all 150 jokers unlocked, and ten have stayed locked on every save so far: the policy never aims at them. If the search opens some, it is the method for the save's tail; the ones it doesn't open say what to build next (shop choices for unlocks, the deck chosen for a joker). Its cost in stickers and hours says whether to run it before the sticker runs, as the roadmap has it, or alongside them.

**Steps**
1. Copy base-001 to base-012 up to their Completionist+ run. Play each on 500 runs past it: first up to 100 runs for the locked jokers (White Stake, the 15 decks in turn, losses allowed, choices rehearsed for unlocks: skip or play at the Small and Big Blind, pack picks, Tarot uses, Endless Mode at a win), stopping early if none is left; then the sticker runs on Blue Deck at Gold with the last boss rehearsed and sales in the last boss rehearsed. The feat check is on in every run. Seeds come from the name past, as in cplusplus-baseline.

**Measured by** `{python} tools/measure_saves.py --src {src} --dir {work}/saves/past-unlock --name unl --saves 12 --workers 12 --past-cplus 500 --against {work}/saves/past-reh reh`

**Already seen, so not predictions**
- At C+ on base-001 to base-012 (from the files' own unlock lists, not replayed): Golden Ticket was unlocked in ordinary play on 4 saves (base-001 run 90, -003 run 353, -010 run 394, -011 run 240), so it is locked at C+ on 8; none of the other nine (Astronomer, Brainstorm, Hit the Road, Merry Andy, Onyx Agate, Rough Gem, Seeing Double, Stuntman, Wee Joker) was unlocked on any.
- base-001's 1,072 recorded runs, replayed in the cloud with the feat check counting at every hand, changing nothing (0 mismatches): a move that would unlock Brainstorm was on offer in 15 runs (18 hands; 9 of the runs at Gold), Hit the Road in 2 (stakes 7 and 8), Golden Ticket in 2 (stakes 2 and 4, before its unlock at run 90), Seeing Double in none.
- cplusplus-baseline's rehearsed set (the comparison): 66.2 new Gold stickers a save in 500 runs [62.7, 69.7], 4.73 h of play a save; stickers held after every 100 runs 30, 50, 65, 77, 88, 96. Its unlocks are not counted yet.
- Cloud timing, 7 unlock runs on cplus2u's profile (rebuilt with discoveries), 4 futures, another job sharing the core: 28 to 225 s a run, 92 s on average; all 7 lost, at antes 2 to 8; of the 68 blinds it weighed, the rehearsal skipped 50. No joker unlocked.

**Predictions**
- F0: chud's: Hit the Road, Seeing Double, Golden Ticket and Brainstorm unlock within the first 300 runs past C+ wherever they're locked: none given. Decided by `unlocks.feats_missed_by_300 == 0`.
- F1: Every save unlocks at least one joker: 85%. Decided by `unlocks.unlocked.least >= 1`.
- F2: Brainstorm unlocks on every save where it is locked: 80%. Decided by `unlocks.by_joker.j_brainstorm.still_locked == 0`.
- F3: Hit the Road unlocks on 3 to 11 saves: 70%. Decided by `unlocks.by_joker.j_hit_the_road.unlocked >= 3` and `unlocks.by_joker.j_hit_the_road.unlocked <= 11`.
- F4: Seeing Double unlocks on at most 1 save: 90%. Decided by `unlocks.by_joker.j_seeing_double.unlocked <= 1`.
- F5: The jokers the rehearsal aims at and the feat check doesn't (Merry Andy, Wee Joker, Onyx Agate, Rough Gem, Stuntman, Astronomer) unlock at most 3 times in all 12 saves: 70%. Decided by `unlocks.events_not_feats <= 3`.
- F6: No save unlocks all of its locked jokers: 95%. Decided by `unlocks.saves_all_unlocked == 0`.
- F7: Fewer new Gold stickers than the rehearsed set, save for save (up to 100 runs go to unlocks): 80%. Decided by `paired.extra_new_stickers.mean < 0`.
- F8: More hours of play past C+ a save than the rehearsed set's 4.73: 75%. Decided by `past_cplus.hours_per_save > 4.73`.
- F9: The rehearsed set, played without the search, unlocks at most 3 jokers past C+ in all: 80%. Decided by `against.unlocks.events <= 3`.
- F10: All 24 saves replay on new profiles, every run the same and selectable: 85%. Decided by `mismatches == 0` and `against.mismatches == 0` and `unselectable == 0` and `against.unselectable == 0`.

**Limits**
- The same 12 saves as cplusplus-baseline, base-001 to base-012; the comparison set was played before this code, on the same seeds by run number. In the search set a seed can fall on another deck and stake.
- 100 unlock runs a save, at most: enough to see which jokers the search reaches, not how many runs each needs at the most.
- One base policy (add7) and one deck order (the 15 in turn). Shop buys and Spectral cards are not searched.
- Hours include the rehearsals, with 12 saves side by side on chud's laptop; they compare with cplusplus-baseline's, played the same way.

## Correction 2026-12-18 to part 3's checks, written before any data of the test

Claude's. Part 3's section says a check shows "a skip is chosen while a `win`/`n_rounds` joker is locked and not once it isn't". The
second half doesn't follow from the design: a skip tag can move other progress at once (money, a pack's cards), so with Merry Andy and
Wee Joker unlocked the rehearsal still weighed two blinds and skipped one. The check run instead (`tests/unlock_search_check.py` U3):
with no joker locked, nothing is rehearsed. The design is unchanged. All of the file's checks pass on the branch, as does the Endless
Mode check (pressed at the win, it matches Endless Mode set from the start, frame for frame, 257 moves); the runs the replay check
played with the rehearsal were both lost, so Endless chosen inside a real search run is first checked by the test's own replay (F10).

## Correction 2026-12-18 to unlock-search's registration, before its data

Claude's. Written before the test has run; the form is corrected to match, so the run fixes these versions.
- **More jokers are locked at C+ than the ten.** The registration took `cplus2u`'s ten locked jokers for the base saves'. A smoke replay
  of base-012 shows 14 locked at C+: also Arrowhead, Bloodstone, Certificate and Throwback. The saves were never played for unlocks;
  `cplus2u` was, in `unlock-run`.
- **F5 measured the wrong thing.** Its metric, `unlocks.events_not_feats`, counted every unlock outside the four feats, and these four
  extra jokers would have counted too. Arrowhead and Bloodstone opened at White on Checkered Deck in `unlock-run`, and the unlock runs play
  Checkered every 15th run. F5 is now decided per joker: Merry Andy, Wee Joker, Stuntman and Astronomer each unlock on at most 1 save,
  70%. Onyx Agate and Rough Gem are dropped from it: Claude has no count to rest them on.
- Added to "seen": base-012's locks, and the smoke run of the whole search on base-012. Three unlock runs (64, 27 and 11 s, all lost)
  and one Gold run; nothing unlocked; the 663 runs replay with 0 mismatches.

## Added 2026-12-20, after chud's message: challenge runs past Completionist+ (toward C+++, C++ plus all 20 challenges); committed before the code

The challenge runs are chud's design (his 2026-12-20 message), written up and built by Claude.

**What changes.** `tools/play_save.py` has played no challenge, by design (2026-12-13). The harness already starts one as the game's
challenge menu does (`boot.lua` `H.start_run`: stake 1, the challenge's own deck and rules), offers them as the game does
(`H.save_options`), replays them (`sim.replay` with the challenge) and counts them (`tools/save_progress.py`), and
`tests/run_coverage_checks.sh` passes on all 20. add7 never trained on one.

1. `play_save.py --challenge-runs N` (and `play_saves.py`, with `--start-from`). Once the save is at Completionist+ and after any
   `--unlock-runs` runs, each run is a challenge: the first by id that the game offers on the profile as it stands and its own record
   doesn't show as won (`train/saves.py` `next_challenge`). Losses count; the main-menu visit after each run is as for any run. The
   phase ends when all 20 are won, when N challenge runs are played, or when the game offers none still to win, and then it is over
   for that launch: it doesn't spin. Then the `--past-cplus` sticker runs go on as now; `--past-cplus` still counts every run past
   C+, challenge runs too, as it counts the unlock runs. A challenge run's last boss isn't rehearsed for stickers (a challenge win
   credits none: `state_events.lua` `win_game`).
2. **The game's own condition for the challenge menu**, logged when it offers none: it opens at a deck win once the profile has a win
   at White or above on `G.CHALLENGE_WINS` = 5 decks; from then on it offers the first min(20, challenges won + 5) of `G.CHALLENGES`,
   recomputed at every deck and challenge win (`misc_functions.lua` `set_challenge_unlock`). A save at C+ has wins on all 15 decks,
   so it is offered at least 5.
3. `tools/measure_saves.py` reports, for any set, challenges won per save by the game's own record, runs per challenge won, each
   challenge's runs and wins, the challenges no save won, and whether every save's record holds exactly the challenges its run
   list shows won.
4. `tools/eval_ladder.py --challenge ID` and `--challenges all` (or a comma list): add7, or any policy, on challenges outside a save,
   every challenge on the same seeds, one file; `--summary FILE --json` gives the wins per challenge.
5. A launch check, `challenge-loop` (`tests/challenge_loop_check.py`): base-012 copied up to its C+ run plays 10 challenge runs, then
   the whole save replays on a new profile. Pass = 0 mismatches, every run selectable, the challenge field set on each new run; also
   each run is the rule's pick, a second launch plays no more, the record holds exactly the challenges the list shows won, and a new
   profile is offered none, with the game's reason.

"Id order" is the ids sorted as text (`c_blast_off_1` first), as decks go by key; the game's menu lists them in `G.CHALLENGES` order.
Either way the pick is among the challenges the game offers.

## Added 2026-12-20, after chud's message (the challenge-loop task): challenge-loop, registered before its data

The challenge runs are chud's design (2026-12-20), written up and built by Claude. L1 to L4 are Claude's, reviewed by chud; chud gave none. Form: `experiments/challenge-loop.toml`.

**Question.** Does a save at Completionist+ play challenge runs as the game's challenge menu would, each one the rule's pick, and replay them exactly on a new profile?

**Why.** C+++ is C++ plus all 20 challenges, and until now no save has played one. If the loop replays exactly and picks as the rule says, challenge runs can go into the saves; if not, the mismatch says what to fix in the harness before any save is played for them.

**Steps**
1. The challenge-loop launch check (tests/challenge_loop_check.py), keeping its save in this experiment's folder: base-012 copied up to its Completionist+ run plays 10 challenge runs (play_save.py --challenge-runs 10), each the first challenge by id that the game offers and hasn't recorded as won, with the main-menu visit after each; it is started again and must play no more; then the whole save replays on a new profile.

**Measured by** `{python} tools/measure_saves.py --src {src} --dir {out} --name chloop --saves 1 --workers 1 --past-cplus 10`

**Already seen, so not predictions**
- base-012 reached Completionist+ at its last run, 659 (0.71 h of play): Gold on all 15 decks, 0 of 20 challenges won.
- tests/run_coverage_checks.sh passes on all 20 challenges (fast sim against the untouched game, 2 games each, before this branch).
- Smoke run of tools/eval_ladder.py --challenges, add7 at temperature 0, 2 seeds each: 15 Minute City won 1 of 2 (the other lost at ante 4), Jokerless lost both, at antes 2 and 3.

**Predictions**
- L1: The save replays on a new profile with 0 mismatches and every run selectable: 90%. Decided by `mismatches == 0` and `unselectable == 0`.
- L2: All 10 runs past C+ are challenge runs, and the game's record holds exactly the challenges the run list shows won: 90%. Decided by `challenges.runs == 10` and `challenges.record_agrees == True`.
- L3: At least one of the 10 challenge runs is won: 65%. Decided by `challenges.won >= 1`.
- L4: At most 4 challenges won in the 10 runs: 75%. Decided by `challenges.won_per_save.most <= 4`.

**Limits**
- One save (base-012) and 10 challenge runs: a test of the loop and the replay, not of how many challenges add7 wins (that is challenge-baseline).
- The pick is among the challenges the game offers, by id as text: with 10 runs it reaches only the first few the game opens.

## Added 2026-12-20, after chud's message (the challenge-loop task): challenge-baseline, registered before its data

Claude's, reviewed by chud. B1 to B8 are Claude's; chud gave none. Form: `experiments/challenge-baseline.toml`.

**Question.** How often does add7, frozen, at temperature 0, win each of the 20 challenges on fresh seeds, never having trained on one?

**Why.** C+++ needs a win on all 20. A challenge add7 wins often can be left to the save's challenge runs; one it wins rarely or never needs training on it (the trainer's --challenges), or a search, before a save can finish. The table says which, and how many challenge runs a save should budget.

**Steps**
1. add7 (v7xs-add7 best.pt), frozen, at temperature 0, plays each of the 20 challenges on the same 50 fresh seeds, drawn from the seed name challenge-baseline (common.seed_set): 1,000 games, each started as the game's challenge menu starts it (stake 1, the challenge's own deck and rules).

**Measured by** `{python} tools/eval_ladder.py --summary {out}/games.jsonl --json`

**Already seen, so not predictions**
- add7 wins about 74% at White Stake over the 15 decks in the saves (docs/hypotheses-v7.md, 2026-12-17); a challenge is always at White Stake.
- add7 never trained on a challenge: its challenge tokens (encoding 3 and up) were never seen in training.
- tests/run_coverage_checks.sh passes on all 20 challenges (2 games each, the fast sim against the untouched game).
- Smoke run of this command on 2 challenges and 2 other seeds (seed set smoke-x): 15 Minute City won 1 of 2 (the other lost at ante 4); Jokerless lost both, at antes 2 and 3; 1 to 4 s a game.

**Predictions**
- B1: Overall, add7 wins 10% to 40% of the 1,000 challenge games: 65%. Decided by `rate >= 0.1` and `rate <= 0.4`.
- B2: At least 12 of the 20 challenges are won at least once: 70%. Decided by `challenges_won >= 12`.
- B3: No challenge is won as often as add7 wins at White on a deck (74%): 75%. Decided by `best_rate < 0.74`.
- B4: At least one challenge is won at least half the time: 60%. Decided by `at_least_half >= 1`.
- B5: Jokerless is never won: 85%. Decided by `by_challenge.c_jokerless_1.won == 0`.
- B6: Golden Needle (one hand a round) is won at most twice: 75%. Decided by `by_challenge.c_golden_needle_1.won <= 2`.
- B7: Cruelty is won at most 5 times: 70%. Decided by `by_challenge.c_cruelty_1.won <= 5`.
- B8: At most 10 of the 1,000 games end in an error: 85%. Decided by `errors <= 10`.

**Limits**
- 50 games a challenge: a 95% interval about 25 points wide at a 50% rate. Enough to sort challenges into won often, rarely and never, not to rank close ones.
- Outside a save, with everything unlocked: a save's locked jokers and its record don't come into it.
- One policy (add7), one temperature (0), no search or rehearsal.

## Added 2026-12-20, after chud's message (the v7xs-jokerless task): v7xs-jokerless, a run to make add7 win Jokerless, registered before its code and config

The run and its settings are chud's (his 2026-12-20 message), reviewed by Claude. The predictions are Claude's, reviewed by chud;
chud gave none. Its test is `experiments/jokerless-test.toml`, registered in a section of its own before its data.

**Question.** add7 never wins Jokerless. Does PPO on Jokerless alone, rewarded for blinds beaten, teach it to?

**Already seen**
- challenge-baseline: add7 won 0 of its 50 Jokerless games (and 337 of all 1,000 challenge games).
- `ante` in an eval's games.jsonl is the ante the game ended in, not the furthest one reached. The Hieroglyph voucher lowers it: one
  game beat 11 blinds and ended in ante 2. So this run and its test count blinds beaten, not antes.
- A replay of those 50 losses (the chat "Jokerless challenge research"): about 68% of income went to rerolls. Jokerless's shop sells no
  jokers, but it still sells planets and tarots.
- A reroll probe (2026-12-20, a cloud chat, unregistered and exploratory). Frozen add7, temperature 0, 200 paired seeds
  (`common.seed_set("jokerless-probe", 200)`). A blocked move's logit is set to -inf unless nothing else is on offer.

  | Version | Wins | Blinds beaten, mean | Best game | Minus base, 95% interval |
  |---|---|---|---|---|
  | add7 as it is | 0 | 4.38 | 13 | |
  | rerolls blocked | 0 | 4.92 | 16 | +0.54 [0.23, 0.85] |
  | rerolls and consumable sales blocked | 0 | 4.90 | 16 | +0.52 [0.21, 0.83] |

  A win without skips or Hieroglyph is 24 blinds. Rerolling costs about half a blind, so it isn't why add7 loses. In the probe, add7
  rerolled 3.2 times a game and redeemed 0.1 vouchers a game. 2 of 200 games beat at least 12 blinds.
- With rerolls blocked the money went to packs (1.4 to 3.6 opened a game). The best hand level at the end rose only from 2.5 to 2.8.
  Plays are spread over Two Pair, Straight, Full House, Pair and High Card: the most-played hand took 40% of a game's plays on
  average. add7 doesn't stack one hand.
- phi_build does respond on a Jokerless board. Over 60 games it rose 0.05 on average per planet or tarot bought and used at once,
  and 0.00 per reroll.
- v7xs-fresh, -noent and -winonly: 35 rounds of PPO from add7's line on fresh data neither gained nor lost wins measurably on 1,000
  seeds.
- The Jokerless page of the Balatro wiki (balatrowiki.org/w/Jokerless) says what to look for: Straight as the steadiest hand;
  Telescope, then Observatory (x1.5 Mult per planet held), and Crystal Ball for planets; Blue and Gold Seals; Steel, Glass and Gold
  cards; Death and The Hanged Man for fixing the deck. None of this goes into code: it decides only what the logs report.

**Run (configs/v7xs-jokerless.toml, from configs/v7xs-unlock.toml).**
- Start: warm from `runs/v7xs-add7/best.pt` (fresh optimizer, round 0).
- Games: `challenges = ["c_jokerless_1"]`, `challenge_share = 1.0`; `back = "b_challenge"` and `backs = []`, so every training and
  eval game is the challenge (stake 1, its own deck and rules) and no other deck is played.
- Reward: `blinds`, with `shaping = 1.0` and `build_shaping = 1`. The unlock run had build_shaping at 0. Here it pays for a stronger
  build before the next blind shows it. It is potential-based (Ng et al. 1999), so what the run maximizes stays blinds beaten.
- `overlap = 0`, `sil_buffer = 64` (self-imitation on the run's 64 best games), `critic_rounds = 10`, `lr = 5e-5`, 10 hours.
- Dropped from the unlock config: the unlock profile, the unlock bonus and unlock shaping, and the `unlock-profile` check. Added: the
  self-imitation check below. Every other setting is the unlock run's. best.pt is picked by blinds beaten in the run's evals (the
  default, `best_by = "blinds"`).
- Rerolls are neither blocked nor penalised. The policy should learn what they cost; whether it does is measured.

**A fix this needs, before the config (its own commit).** `--sil-buffer` crashes with `--phase-split`. `replay_games` in
`train/rollout.py` builds its observations without `member`, so the self-imitation step of `ppo_update` calls PhaseNet without it
("PhaseNet.forward() missing 1 required positional argument: 'member'"). Reproduced in a cloud chat on the three deepest Jokerless
games of challenge-baseline; the same update without self-imitation runs, and the replays themselves match.
- `replay_games` sets `o["member"] = phase_member(sim.H.state_name())` on each observation when phase_split is on, as `play_games`
  does. It also turns phi_build on for the replay exactly when the run's build_shaping is on, as a training round does, so a replayed
  game's rewards are the ones it earned when it was played.
- A check, `sil-phase` (`tests/sil_phase_check.py`): saved Jokerless games are replayed through `replay_games` and one PPO update
  runs with their self-imitation data. It must fail before the fix and pass after it.

**Checked before any launch:** every training and eval game is `("b_challenge", 1, "c_jokerless_1")`; the observation carries the
challenge token at encoding 4; best.pt is picked by blinds beaten; the smoke run passes and has at least one update that uses the
self-imitation buffer (a round after the critic rounds).

**The test (experiments/jokerless-test.toml), after the run stops.** Jokerless at temperature 0 on 1,000 seeds of a new seed set
(not `jokerless-probe` or `challenge-baseline`): best.pt, latest.pt and add7, paired by seed. Reported: wins, blinds beaten, and the
share of games that beat at least 12 blinds. Then 1,000 Blue Deck Gold games, best.pt against add7, with no prediction: does the
specialist still play a normal deck?

**What the game logs will show** (each game's moves replayed on the game, read from the moves and the game's own counters; add7's
figures on the same 1,000 seeds are the comparison): rerolls a game; planets used a game (the game's own count); vouchers redeemed a
game, and the share of games that redeem Observatory; the best hand level at the end; and the share of a game's plays on its
most-played hand.

**Predictions (Claude's; the test's form holds the bounds that decide them).**
- J1: best.pt beats more blinds than add7 on the same seeds: the 95% interval of the paired difference is above 0. 80%.
- J2: the gain is at least 1 blind a game. 50%.
- J3: best.pt still wins no Jokerless game of the 1,000. 70%.
- J4: at least 3% of best.pt's games beat 12 blinds or more (the probe: 1% for add7). 55%.
- J5: latest.pt beats more blinds than add7 too (interval above 0). 70%.
- J6: best.pt rerolls fewer times a game than add7. 70%.
- J7: best.pt uses more planets a game than add7. 70%.
- J8: best.pt's best hand level at the end is at least 0.5 above add7's, on average. 50%.
- J9: best.pt puts a larger share of its plays on its most-played hand than add7 does. 60%.
- J10: best.pt redeems Observatory in fewer than 5% of its games. 80%.

**What it decides.** J1 and J5 hit: training on a challenge alone works, and the other challenges add7 rarely wins (challenge-baseline)
get the same kind of run. J1 misses: 10 hours of PPO from add7 can't move it on this board, and a win needs search or a teacher, not
more of the same. J3 misses: a Jokerless win can come from the policy, and the save's challenge runs can use the specialist. The
Blue Deck Gold games say whether that specialist can stand in for add7 elsewhere, or only on Jokerless.

**Limits.** One run, one seed. 10 hours from one start. The logs describe what changed, not why. best.pt is chosen on the run's own
eval seeds, so the test uses new ones.

## Added 2026-12-20, after chud's message (the v7xs-jokerless task): jokerless-test, registered before its data

The run is chud's, reviewed by Claude. J1 to J10 are Claude's, reviewed by chud; chud gave none. Form: `experiments/jokerless-test.toml`.

**Question.** After 10 hours of PPO on Jokerless alone, does v7xs-jokerless beat more Jokerless blinds than add7 on the same new seeds, win any, and play differently in the ways its game logs show?

**Why.** J1 and J5 hit: training on one challenge works, and the other challenges add7 rarely wins (challenge-baseline) get the same kind of run. J1 misses: 10 hours of PPO from add7 can't move it on this board, and a Jokerless win needs search or a teacher instead. J3 misses: a Jokerless win can come from the policy, and a save's challenge runs can use it. The Blue Deck Gold games say whether the specialist can stand in for add7 elsewhere.

**Steps**
1. add7 (v7xs-add7 best.pt), frozen, at temperature 0, plays Jokerless on 1,000 fresh seeds drawn from the seed name jokerless-test (common.seed_set).
2. v7xs-jokerless best.pt, at temperature 0, plays Jokerless on the same 1,000 seeds.
3. v7xs-jokerless latest.pt (where the run stopped), at temperature 0, plays Jokerless on the same 1,000 seeds.
4. v7xs-jokerless best.pt, at temperature 0, plays Blue Deck at Gold Stake on 1,000 fresh seeds drawn from the seed name jokerless-test-blue. No prediction.
5. add7, at temperature 0, plays Blue Deck at Gold Stake on the same 1,000 seeds.

**Measured by** `{python} tools/eval_ladder.py --src {src} --workers 12 --compare jk_add7={out}/jk_add7.jsonl jk_best={out}/jk_best.jsonl jk_latest={out}/jk_latest.jsonl blue_best={out}/blue_best.jsonl blue_add7={out}/blue_add7.jsonl --pairs best_vs_add7=jk_best:jk_add7 latest_vs_add7=jk_latest:jk_add7 blue_best_vs_add7=blue_best:blue_add7 --play-log jk_add7 jk_best jk_latest`

**Already seen, so not predictions**
- challenge-baseline: add7 won 0 of its 50 Jokerless games.
- ante in an eval's games.jsonl is the ante the game ended in: Hieroglyph lowers it (one game beat 11 blinds and ended in ante 2). This test counts blinds beaten.
- A replay of those 50 losses: about 68% of income went to rerolls. Jokerless's shop sells no jokers, but still sells planets and tarots.
- Reroll probe (2026-12-20, a cloud chat, unregistered, exploratory): frozen add7, temperature 0, 200 paired seeds (seed set jokerless-probe). As it is: 0 wins, 4.38 blinds a game, best game 13, 2 of 200 games at 12 blinds or more, 3.2 rerolls and 0.1 vouchers a game. Rerolls blocked: 0 wins, 4.92 blinds, +0.54 [0.23, 0.85]. Rerolls and consumable sales blocked: 0 wins, 4.90, +0.52 [0.21, 0.83]. A win without skips or Hieroglyph is 24 blinds.
- With rerolls blocked the money went to packs (1.4 to 3.6 opened a game); the best hand level at the end rose only from 2.5 to 2.8. The most-played hand took 40% of a game's plays on average: add7 doesn't stack one hand.
- phi_build responds on a Jokerless board: over 60 games it rose 0.05 on average per planet or tarot bought and used at once, 0.00 per reroll.
- v7xs-fresh, -noent and -winonly: 35 rounds of PPO from add7's line on fresh data neither gained nor lost wins measurably on 1,000 seeds.
- Smoke run of the measure (6 Jokerless seeds of seed set smoke-jk, add7 against itself): every game's moves replay to its recorded blinds; add7 rerolled 2.7 times and used 2.5 planets a game, best hand level 3.0, 40% of plays on the most-played hand.

**Predictions**
- J1: best.pt beats more Jokerless blinds than add7 on the same seeds: the 95% interval of the paired difference is above 0: 80%. Decided by `pairs.best_vs_add7.blinds_low95 > 0`.
- J2: best.pt's gain is at least 1 blind a game: 50%. Decided by `pairs.best_vs_add7.blinds_diff >= 1.0`.
- J3: best.pt still wins no Jokerless game of the 1,000: 70%. Decided by `arms.jk_best.won == 0`.
- J4: At least 3% of best.pt's Jokerless games beat 12 blinds or more: 55%. Decided by `arms.jk_best.share12 >= 0.03`.
- J5: latest.pt beats more Jokerless blinds than add7 too: the 95% interval of the paired difference is above 0: 70%. Decided by `pairs.latest_vs_add7.blinds_low95 > 0`.
- J6: best.pt rerolls fewer times a game than add7: 70%. Decided by `pairs.best_vs_add7.log.rerolls < 0`.
- J7: best.pt uses more planets a game than add7 (the game's own count): 70%. Decided by `pairs.best_vs_add7.log.planets > 0`.
- J8: best.pt's best hand level at the end is at least 0.5 above add7's, on average: 50%. Decided by `pairs.best_vs_add7.log.top_level >= 0.5`.
- J9: best.pt puts a larger share of a game's plays on its most-played hand than add7 does: 60%. Decided by `pairs.best_vs_add7.log.top_share > 0`.
- J10: best.pt redeems Observatory in fewer than 5% of its Jokerless games: 80%. Decided by `arms.jk_best.log.observatory < 0.05`.

**Limits**
- One run, one training seed: a gain or its absence is this run's, not PPO's in general.
- best.pt is picked on the run's own 120 eval seeds (sampled play); this test is on new seeds at temperature 0, so it can rank best.pt below latest.pt.
- The game logs say what changed, not why it helps.
- 1,000 games: a win rate under 0.3% can't be told from 0.

## Results 2026-12-21: v7xs-jokerless and jokerless-test (J1 to J10 all hit; no Jokerless win in 1,000 games)

Claude's, reviewed by chud. For the two 2026-12-20 sections above (the v7xs-jokerless task). Written after chud's message of 2026-12-21
(the jokerless-search task), from `balatro-work/runs/v7xs-jokerless/` and `balatro-work/experiments/jokerless-test/` (report.md,
measure.json).

**The run.** Launched from 4b8cee9; stopped on its 10.0 h limit at round 1,109, 106,464 games. Evals went from 4.28 blinds a game to
about 7.4 by round 200 and stayed there (best eval 7.93; the last, 7.54). In training it won 23 games, all 23 replay-verified: 21 on
retried seeds, 2 on fresh seeds in 53,356 fresh games, at temperature 1.

**jokerless-test.** 5,000 games, 2.62 h of play, 0.28 h on the clock. Every game's moves replay to its recorded blinds (0 mismatches in
the play log).

| Arm (Jokerless, temperature 0, 1,000 seeds) | Wins | Blinds a game | Games at 12+ blinds | Best game | Planets used | Best hand level at the end | Rerolls |
|---|---|---|---|---|---|---|---|
| add7 | 0 | 4.27 | 0.9% | 14 | 2.0 | 2.4 | 3.2 |
| best.pt | 0 | 8.12 | 17.2% | 26 | 9.3 | 5.2 | 2.3 |
| latest.pt | 0 | 7.82 | 12.9% | 24 | 8.7 | 4.9 | 1.8 |

- best.pt minus add7, paired by seed: +3.85 blinds [3.60, 4.10]; better on 776 seeds, worse on 101. latest.pt: +3.55 [3.31, 3.78].
- J1 to J10 all hit; Brier score 0.13. Observatory was redeemed in no game of any arm.
- **Blue Deck at Gold** (no prediction): best.pt wins 3.9%, add7 11.3%: -7.4 points [-9.4, -5.4]; -1.22 blinds a game [-1.67, -0.77].
  The specialist can't stand in for add7 anywhere but Jokerless.
- **What it decides, as registered:** J1 and J5 hit, so training on one challenge works, and the other challenges add7 rarely wins get
  the same kind of run. J3 hit: the policy alone wins no Jokerless game, so a win needs search or a teacher.

**A fault in Claude's design of the run (found after it stopped).** The self-imitation buffer keeps the 64 games of highest return, and
the return is blinds beaten. Hieroglyph lowers the ante, and the blinds of an ante played again count again, so a loss can beat 25 to 29
blinds while a win without Hieroglyph beats 24. Losses outranked wins: at the end the buffer held 4 wins of 64 (lowest return in it, 27),
although the run had won 23. Whether that caused the plateau from round 200 isn't known; nothing here tests it. A buffer for a run
that is meant to win should rank wins first. The jokerless-search worth (registered below) counts the hardest blind beaten, not
blinds, for the same reason.

**Limits.** One run and one training seed. 1,000 games can't tell a win rate under 0.3% from 0.

## Added 2026-12-21, after chud's message (the jokerless-search task): the shop search on Jokerless, its design; committed before the code

The task, its arms and what each outcome decides are chud's (2026-12-21), reviewed by Claude. The search's details below and the
predictions K1 to K3 are Claude's, reviewed by chud; chud gave none. Its test, jokerless-search, is registered in the next
section, with its form.

**Question.** v7xs-jokerless's best.pt loses because its build is too weak (Results 2026-12-21 above; in the blind it loses it has
scored a median 66% of what it needs). Can a search over its shop and pack moves, at play time and with no training, make it win?

**The search** (`train/shop_search.py`, a chooser beside the others: `args.chooser`, asked by `rollout.play_games`; on in
`tools/eval_ladder.py` and `tools/play_save.py`).
- **When:** in the shop and in an open pack. Never during a hand, never at the blind choice.
- **Choices:** the policy's own move, and up to 2 others that the policy gives at least 3% (its probabilities at temperature 1), most
  likely first. With no such other, the policy's move stands and nothing is tried.
- **Trying one:** each choice is played, then the policy plays on (temperature 0), in copies of the process (`rehearse.in_a_copy`) whose
  random streams and deck are dealt again from made-up seeds (`H.redeal`, with the peek fixed). The same 8 made-up seeds for every
  choice of one decision, so the choices are compared future for future.
- **Worth of a future:** the hardest blind beaten, counted 3 x (ante - 1) + 1, 2 or 3 for Small, Big and Boss (24 = the ante 8 boss),
  read from the ante the blind was played in; a win counts 30. Hieroglyph lowers the ante, so a count of blinds beaten would pay for
  playing antes again (the fault in v7xs-jokerless's buffer); the hardest blind can't be raised that way.
- **Taking another move:** only when its mean gain in worth over the policy's move, over the 8 paired futures, is more than one standard
  error of those 8 differences (and above 0). Of several such, the largest mean gain.
- **Cost:** timed first on 12 games on chud's laptop, seeds from `jokerless-search-timing`, looking at seconds only (no outcome is read).
  If a game takes over 10 minutes on one worker, every copy stops at the end of the next ante's boss (the boss of the ante after the one
  being played) instead of the end of the run, and adds phi_build / 10 to its worth. Which one is used, and why, is written in a dated
  section before the test's data.
- **Log:** each tried decision, as the other choosers log theirs: the policy's move, the move played, and each choice's worth.

**Also built, for saves (no prediction).** `tools/play_save.py` and `tools/play_saves.py` take `--challenge-weights c_jokerless_1=<weights>`
(that challenge is played with those weights, every other run with `--weights`) and `--challenge-search c_jokerless_1` (the shop search on
in that challenge). Each run records the weights and search it used; its replay needs neither.

**Predictions (Claude's; the form holds the bounds).**
- K1: with search it gets further on the same seeds (95% interval of the paired difference in the hardest blind beaten above 0). 85%.
- K2: it wins at least one game. 60%.
- K3, as chud's task gives it: it wins at least 1% of games, 35%. The form takes only confidences of 50% or more, so it holds the
  opposite: fewer than 1%, 65%. A HIT of the form's K3 is a miss of the task's.

**What it decides.** K2 hit: saves can finish the challenges with it. The task's K3 missed (the form's K3 hit): the next step is a
specialist trained on the searched games, wins ranked first.

## Added 2026-12-21, after chud's message (the jokerless-search task): jokerless-search, registered before its data

The task is chud's (2026-12-21), reviewed by Claude. The search's design and K1 to K3 are Claude's, reviewed by chud; chud gave none. Form: `experiments/jokerless-search.toml`.

**Question.** Does searching its shop and pack moves in copies with re-dealt futures make the frozen Jokerless specialist get further on the same new seeds, and win Jokerless?

**Why.** K2 hits: saves can finish the Jokerless challenge with the specialist and the search (tools/play_save.py --challenge-weights, --challenge-search). K3 hits (fewer than 1% won): the next step is a specialist trained on the searched games, with wins ranked first. K1 misses: the search, at this cost, doesn't move the policy, and shop choices aren't where its games are lost.

**Steps**
1. v7xs-jokerless best.pt, frozen, at temperature 0, plays Jokerless on the first N seeds of seed set jokerless-search (common.seed_set), as it plays. N is set from the timing (at least 300, so that the search arm fits in 8 hours on 12 workers) and written into this form before it runs.
2. The same policy on the same N seeds with the shop search (train/shop_search.py): in the shop and in an open pack, the policy's move and up to 2 others it gives at least 3%, each played on by the policy in 8 copies with re-dealt futures (streams and deck), the same 8 for each choice; another move is taken only when its mean gain in worth over the policy's move is more than one standard error of the paired differences.

**Measured by** `{python} tools/eval_ladder.py --src {src} --workers 12 --compare policy={out}/policy.jsonl search={out}/search.jsonl --pairs search_vs_policy=search:policy --verify-wins`

**Already seen, so not predictions**
- jokerless-test (5,000 games): best.pt beats 8.12 blinds a game, add7 4.27; 17.2% of best.pt's games beat 12 or more; 0 wins in 1,000 for each arm.
- In training, v7xs-jokerless won 23 games: 21 on retried seeds, 2 on fresh seeds in 53,356 fresh games at temperature 1.
- 250 of best.pt's test games replayed (exploratory): in the blind it loses, it has scored a median 66% of what it needs; 22% of losses reach 80% or more, 29% are under half. The build is too weak, more than its hands are misplayed.
- Search during hands (4 moves, 8 futures, to the end of the blind), 10 games (exploratory): mean +0.9 blinds, standard error 1.0; 84 s a game on a cloud core. Not a result.
- Search in the shop (3 moves, 8 futures, to the end of the run), exploratory: not one game finished in 8 minutes on a cloud core. Those copies could also see the deck's real order (the peek, fixed before this test).

**Predictions**
- K1: With search it gets further on the same seeds: the 95% interval of the paired difference in the hardest blind beaten is above 0: 85%. Decided by `pairs.search_vs_policy.hardest_low95 > 0`.
- K2: With search it wins at least one game: 60%. Decided by `arms.search.won >= 1`.
- K3: With search it still wins fewer than 1% of games (the task put it as its opposite: at least 1%, 35%): 65%. Decided by `arms.search.rate < 0.01`.

**Limits**
- One frozen policy at temperature 0. The search can only pick among the moves this policy gives at least 3%.
- 8 futures a choice: a small gain can't be told from noise in one decision, so most decisions keep the policy's move.
- If the timing put a game over 10 minutes, the copies stop at the end of the next ante's boss and add phi_build / 10, which is the run's own build potential, not a win.
- A win rate under about 1% can't be told from 0 in a few hundred games.

## Added 2026-12-21 (the jokerless-search task): jokerless-search's horizon and number of games, from the timing, before its data

Claude's, reviewed by chud. For the two jokerless-search sections above. Written before any game of the test.

**The timing**, as the design section says: 12 games of Jokerless with the shop search (horizon "end": every copy plays to the end of
the run), seeds `common.seed_set("jokerless-search-timing", 12)`, on chud's laptop, 12 workers side by side. Only the seconds were
read; no outcome of these games was looked at. Seconds a game: 138, 163, 181, 181, 187, 199, 218, 238, 259, 267, 268, 351 (mean 221;
the longest 5.9 minutes).

**Horizon: "end".** No game took over 10 minutes on one worker, so the copies play to the end of the run and phi_build isn't used.

**Number of games: 1,000 a arm** (the form's steps say `--games 1000`). At the timing's mean, 1,000 games on 12 workers take about
5.1 hours, and 8 hours holds a mean up to about 345 s a game, more than the timing's longest game but one; the search arm's games can
grow longer if it gets further. The arm without search takes minutes. At least 300 was required.

**The form's checks** add `shop-search` (tests/shop_search_check.py), which exists now.

## Added 2026-12-21, after chud's message (the cplus3-save task): a C+++ attempt from the saves at C+ with every rehearsal fair, its design; committed before the code

The task is chud's (2026-12-21), reviewed by Claude. The details below and the predictions of the registration that follows are Claude's,
reviewed by chud; chud gave none. Its test, cplus3-save, is registered in the next section, with its form.

**What is played.** `tools/play_saves.py`, one command, from `saves/base` (base-001 to base-012, copied up to their Completionist+ run; the
originals are read, never changed) into `saves/cplus3` (cpp3-001 to cpp3-012), seeds from the new name `cpp3`. Past C+, in the order
`tools/play_save.py` already plays them: up to 100 unlock runs (part 3 of the unlock search); up to 400 challenge runs, each the pick of the
existing rule (`saves.next_challenge`, not changed), Jokerless played with v7xs-jokerless best.pt (`--challenge-weights`) and every other
run with add7; then the sticker runs on Blue Deck at Gold, with the last boss rehearsed (`--rehearse`) and sales in it rehearsed
(`--boss-sells`). The feat check is on in every run. `--past-cplus` N counts every run past C+.

**Fair throughout.** The base saves used no rehearsal, and every rehearsal here (last boss, boss sales, unlock choices, the shop search if
it is on) plays in copies whose streams and deck are dealt again (`H.redeal`, the peek fixed in 734b25b). So the whole history of every
save uses only what a player sees. `saves/past-reh` and `saves/past-unlock` were played before that fix and are not continued.
**unlock-search's 11 finished saves used peeking rehearsals and aren't used here**, as starting points or as data.

**Jokerless.** Nothing on file has won it: add7 0 of 50 (challenge-baseline), the specialist 0 of 1,000 (jokerless-test) and 0 of 1,000
as it plays (jokerless-search's arm without search). The shop search is turned on in Jokerless only if jokerless-search's search arm wins
at least one game, its win replayed; otherwise not. That is decided from its report, in a dated section before this test's data. If
nothing wins Jokerless, this attempt cannot reach C+++: no strategy for it is written or trained here.

**What the pick rule does with a challenge never won** (read from the code and the game, before registering). The game offers the first
min(20, won + 5) challenges in its own order, Jokerless last; the rule picks the first by id among those not won. Jokerless is offered
only at 15 won, and by then the nine whose ids sort before `c_jokerless_1` have been picked first and won; from then on Jokerless is the
pick for every challenge run left. So a save that never wins Jokerless stops at 15 of 20, and its challenge runs after that are all
Jokerless. 400 challenge runs a save covers the 207 a simulation with challenge-baseline's rates puts before that point (90th percentile 327).

**Built first, each with a check that fails before it and passes after it.**
1. The unlock-rehearsal memory crash (unl-001, run 1127: "a rehearsal died", LuaJIT's "not enough memory" in a copy). Reproduced on a copy
   of unl-001 before the fix is written; the check is named in the results.
2. Whatever `play_saves.py` lacks for this command: one launch from saves/base doing all of the above, a stopped launch going on where it
   stopped, and `--past-cplus` raised later. Only what is missing is changed.

**Runs.** N is set from a timing on chud's laptop after jokerless-search ends, so that 12 saves side by side finish by 2026-12-24 18:00,
and written into the form, with a prediction on the hours, in a dated section before any of this test's data. Until then the form holds 1500 as a placeholder.

## Added 2026-12-21, after chud's message (the cplus3-save task): cplus3-save, registered before its data

The task is chud's (2026-12-21), reviewed by Claude. The design's details and P1 to P7 are Claude's, reviewed by chud; chud gave none. Form: `experiments/cplus3-save.toml`.

**Question.** From the 12 saves at Completionist+ (saves/base), played on in one command with every rehearsal fair (unlock runs, challenge runs with the Jokerless weights, then the Gold sticker runs with the last boss and its sales rehearsed), does any save reach C+++, and how far does each get in Gold stickers and challenges?

**Why.** C+++ is a Gold sticker on all 150 jokers and all 20 challenges won on one save. This is the first attempt whose whole history uses only what a player sees: the base saves used no rehearsal, and every rehearsal here deals the deck again (the peek fixed in 734b25b). If no save reaches it, the record says what is missing: the jokers still locked or without a sticker, and the challenges not won. A save stuck at 15 challenges with Jokerless the only pick says Jokerless is the wall; jokers never unlocked say the unlock search doesn't reach them.

**Steps**
1. Copy base-001 to base-012 up to their Completionist+ run into saves/cplus3 (cpp3-001 to cpp3-012), seeds from the new name cpp3. Play each on N runs past C+, in this order: up to 100 unlock runs (White, the 15 decks in turn, losses allowed, choices rehearsed for unlocks); then up to 400 challenge runs, each the rule's pick, Jokerless with v7xs-jokerless best.pt and every other with add7; then the sticker runs on Blue Deck at Gold, the last boss rehearsed and sales in it rehearsed. The feat check is on in every run. Every rehearsal deals the deck again. N, and whether the shop search is on in Jokerless (only if jokerless-search's search arm wins a game), are set from the timing and jokerless-search's report and written into this form before it runs.

**Measured by** `{python} tools/measure_saves.py --src {src} --dir {work}/saves/cplus3 --name cpp3 --saves 12 --workers 12 --past-cplus 1500`

**Already seen, so not predictions**
- save-baseline: 36 saves reached Completionist+, 0 mismatches in 27,448 runs. base-001 to base-012 are 12 of them; their runs used no rehearsal.
- cplusplus-baseline (same 12 saves, 500 runs past C+ on Blue at Gold, last boss rehearsed, before the peek was fixed): 66.2 new stickers a save, 96 held a save at the end; stickers held after every 100 runs 30, 50, 65, 77, 88, 96.
- Gold stickers held on one save, at most: 102 of 150 (past-reh reh-004, -005 and -010, 500 runs past C+ with the peeking rehearsal). 147 jokers have had one somewhere, in saves or rehearsal games; Astronomer, Hit the Road and Stuntman nowhere.
- rehearsal-fair: with the deck dealt again, the last-boss rehearsal still earns 1.47 times the new stickers of plain play (rehearsal-test, with the peek: 1.48).
- unlock-search: 11 of 12 saves finished, with rehearsals that could see the deck's real order; not scored, and not used here. Its unl-001 stops at run 1127 every time, LuaJIT's memory ceiling in an unlock rehearsal's copy.
- challenge-baseline (add7, 50 seeds a challenge, outside a save): 19 of 20 challenges won at least once, 33.7% of games; Jokerless 0 of 50; Fragile, Golden Needle and Luxury Tax 1 of 50 each, Cruelty 3.
- jokerless-test: v7xs-jokerless best.pt wins 0 of 1,000 Jokerless games (8.12 blinds a game); jokerless-search's arm without search 0 of 1,000. Its search arm was unfinished when this was registered.
- The pick rule (saves.next_challenge: the first by id that the game offers and hasn't recorded as won) and the game's menu (the first min(20, won + 5) challenges in G.CHALLENGES order, Jokerless last) were read before registering. With challenge-baseline's rates in a simulation (Claude's, exploratory): every save has 15 won when Jokerless is first offered, and Jokerless is then the pick for every challenge run left; that point comes after 207 challenge runs on average (median 191, 90th percentile 327).
- challenge-loop: base-012 played 10 challenge runs past C+ and replayed with 0 mismatches; 2 won.

**Predictions**
- P1: No save reaches 150 of 150 Gold stickers: 97%. Decided by `past_cplus.stickers_at_end.most < 150`.
- P2: The most Gold stickers on one save is more than the 102 any save has held: 80%. Decided by `past_cplus.stickers_at_end.most > 102`.
- P3: The most Gold stickers on one save is at most 140: 85%. Decided by `past_cplus.stickers_at_end.most <= 140`.
- P4: No save wins all 20 challenges: 93%. Decided by `challenges.saves_all_won == 0`.
- P5: No save wins more than 15 challenges (Jokerless is never won, so it holds back the four after it by id): 85%. Decided by `challenges.won_per_save.most <= 15`.
- P6: Every save wins at least 13 challenges: 70%. Decided by `challenges.won_per_save.least >= 13`.
- P7: All 12 saves replay on new profiles, every run the same and selectable: 90%. Decided by `mismatches == 0` and `unselectable == 0`.

**Limits**
- One policy (add7) for every run but Jokerless (v7xs-jokerless best.pt); no training. 12 saves, all from save-baseline.
- The pick rule isn't changed: a challenge that is never won holds back every challenge after it by id once the game offers it.
- Runs past C+ are fixed before the start, from a timing, so the run ends by 2026-12-24 18:00; whether more runs would add stickers is read from the curve, not tested.
- Hours are play with 12 saves side by side on chud's laptop; they compare only with sets played the same way.

## Added 2026-12-21 (the cplus3-save task): the unlock-rehearsal memory crash is the harness's action list, and its fix; committed before the code

Claude's, reviewed by chud. Found on a copy of unl-001 (the original is untouched), with the current code.

**What it is.** In run 1127 (Anaglyph, White, an unlock run), rehearsal copy 2967 weighs a skip of the ante 7 Big Blind (seed
`unlock-rehearsal-RCRE2NZ2-b_anaglyph-1-40-future-0`). After the skip the hand limit goes from 9 to 30 and the boss (The Club) deals 30
cards. In the `subsets` action set, `H.legal_actions` (harness/env.lua) offers a play and a discard for every set of 1 to 5 cards in hand
with no limit: C(30, 1..5) = 174,436 of each, and the encoder asks the game's `get_poker_hand_info` for every play. The Lua heap goes from
49 MB to LuaJIT 2.0's ceiling while one observation is built (traceback: encode.lua -> state_events.lua `get_poker_hand_info` ->
misc_functions.lua `get_X_same`), the copy dies, and the rehearsal raises "a rehearsal died". The game's own code does nothing wrong;
a player in that state picks 5 of 30 cards. +21 hand size is seven Juggle Tags' worth (+3 each); held Double Tags copy the next tag
gained, and unlock runs skip often. The check logs the tags to confirm it.

**How big hands have been.** Over the 77,571 runs on file (every save and experiment folder), the highest action index chosen is 43,409,
which fits a 20-card hand (21,699 plays and as many discards, then the jokers' and consumables' moves); the highest card position
played or discarded is 16.

**The fix.** With more than 24 cards in hand, plays and discards are offered for the sets of 1 to 5 of the first 24 cards in the hand's
own order (the order on screen); with 24 or fewer, exactly as before, so no recorded run changes. Every move offered is still a move the
game allows, and a replay builds the same list. The limit is in `harness/env.lua`, beside the subsets it limits, and the observation says
nothing new. Not changed: the `controls` action set (one toggle a card), consumable targets (at most 3 cards), Balatro's code.

**Checks** (`tests/hand_limit_check.py`, launch check `hand-limit`): a game given 30 cards in hand builds its legal moves and observation
with the Lua heap under a set bound and with exactly the plays and discards of the first 24 cards (before the fix, it fails); hands of
5 to 24 cards give exactly C(n, 1..5) plays and discards as before; the unl-001 copy plays run 1127 past copy 2967.

## Added 2026-12-21 (the cplus3-save task): the smoke run, jokerless-search's answer, the timing, N = 900 and the search on in Jokerless; committed before the run

Claude's, reviewed by chud. Everything here was done before any run of the form; nothing below reads a cplus3 outcome.

**The memory crash fix on unl-001.** A copy of unl-001 (the original untouched), played with the fix and the same flags, rebuilt its
1,126 runs and played run 1127 to the end (Anaglyph, won at ante 11), with no rehearsal dying. That is the third check the fix's
section named. Two details of that section, as built: the smallest hand the check tries is 8 cards (a new hand holds 8, not 5), and the
heap bound is 400 MB with add7's Sim options, every play scored (279 MB at the peak with 30 cards in hand, against the 800 MB it reached
before the fix when it died).

**The smoke run** (base-012 copied, as the only save, into a scratch folder; seeds `cpp3smoke`; the form's command with 1 unlock run,
2 challenge runs and 4, then 6, runs past C+; one worker):
- One command played every phase in order: the unlock run (run 660, `phase: unlocks`, unlocked Wee Joker), two challenge runs
  (`phase: challenges`, City won, Knife lost, both with add7: only Jokerless gets the Jokerless weights), then the sticker runs on Blue at
  Gold with the last boss rehearsed. Every record holds `weights`, `search_used` and `phase`.
- A stopped run goes on: Claude Code stopped the first try in its last sticker run; the same command again rebuilt the 662 runs, played
  no phase twice and played the one sticker run left.
- `--past-cplus` can be raised: the same command with 6 played two more sticker runs and stopped. In the form, the measure's
  `--past-cplus` is part of the fingerprint, and a finished play step isn't run again; so raising it after the run ends is play_saves.py
  by hand, then `experiment.py run` to measure again, with a new section saying so.
- measure_saves.py: 665 runs, 0 mismatches, 0 unselectable, finished; every metric P1 to P7 read is in its output.
No code was missing for step 2B: play_saves.py already passed every flag, and resuming and raising work as built.

**jokerless-search's answer** (finished 19:00, read after it ended): v7xs-jokerless with the shop search won 1 of 1,000 Jokerless games,
and the win replays; without search 0 of 1,000. The search gives no gain in the hardest blind beaten (paired 95% interval -0.11 to
0.23). The design said the search goes on in Jokerless if its arm wins a game that replays, so the form now has
`--challenge-search c_jokerless_1` (the same search, horizon "end", as jokerless-search). Said plainly: one win in 1,000 is all there is
on file; its rate's 95% interval is about 0.00003 to 0.006.

What that means for C+++, as Claude's estimate from the pick-rule simulation (challenge-baseline's rates, Jokerless at 0.001): a save
spends a median of about 185 challenge runs on Jokerless (10th to 90th percentile about 40 to 280), and about 1 save in 5 wins it.
A save that does goes past 15. C+++ also needs all 150 stickers, which P1 holds at 0.97 will not happen; this attempt is very unlikely
to reach C+++. P5 (no save wins more than 15 challenges, 0.85) was registered before jokerless-search ended. Claude now gives it about
0.25: at a rate of 0.001, no save of 12 wins Jokerless with chance 0.11; a lower true rate raises it. P5 is scored as registered.

**The timing** (seeds `cpp3-timing`, 12 saves from saves/base side by side, the form's flags with 4 unlock, 20 challenge and 20 sticker
runs; only seconds read, from the gaps between runs): rebuilding a save takes 19 to 30 minutes; an unlock run 293 s on average (median
217, 90th percentile 608); a challenge run without search 3 s; a sticker run 66 s on average (median 3, 90th percentile 187, longest
4,662). A Jokerless game with the search takes 353 s with 12 side by side (jokerless-search: 8.18 h for 1,000).

**N = 900 runs past C+** (100 unlock, up to 400 challenge, then sticker runs). A simulation that draws each save's phases from those times
and its challenges from the pick rule gives, for the slowest of 12 saves: median 45 h, 90th percentile 49 h, 97.5th percentile 51 h
(a median save 34 h). Launched by 2026-12-22 14:45 it ends by 2026-12-24 18:00 at the 97.5th percentile. Most of a save's time is
the Jokerless search (about 18 h at the median), then the unlock runs (about 8 h).

**P8 (hours, Claude's).** The play step (experiment.py's own time for it, in its report) takes between 38 and 52 hours: 0.8. It is not in
the form, since the measure reads hours of play (the seconds runs record), not the time a step takes.

## Added 2026-12-22, after chud's message (the cplus3-finish task): cplus3-save stopped, and the parts already built connected for its 12 saves, with no new training: the design; committed before the code

The task is chud's (2026-12-22), reviewed by Claude: use what exists, no new method, no training. The details below and every prediction
are Claude's, reviewed by chud; chud gave none.

**cplus3-save was stopped by chud on 2026-12-22 after 9.2 h, with its play step unfinished.** Its P1 to P8 aren't scored from it: they
were about the finished set. Its 12 saves (`saves/cplus3`) are kept as they are and are what this task is for.

**Already seen** (the 12 saves' run lists and logs, read before this was written)
- 10 saves have their 100 unlock runs, cpp3-007 has 97 and cpp3-012 has 98. Throwback, Astronomer and Stuntman are unlocked on none of the
  12; Hit the Road is locked on 9. Merry Andy and Wee Joker are unlocked on 12 of 12. An unlock run took about 300 s, 12 side by side.
- Challenges: at most 15 of 20 on a save; Jokerless 0 wins in 13 runs, with the shop search. Gold stickers: at most 55 (cpp3-011).
  cpp3-002, -003, -004 and -011 have played all 400 challenge runs of cplus3-save's cap, with 13, 9, 13 and 13 won.
- unlock-run unlocked Throwback on its first run with `play_save.py --continue-run`; `play_saves.py` never passes it.
- cplus2 discovered 10 of 12 Planets; the best hand on record is about 6 million of Stuntman's 100 million chips.
- v7xs-jokerless best.pt at temperature 0 won 0 of 2,000 Jokerless games (jokerless-test and jokerless-search's policy arm); in training its
  2 wins on fresh seeds were at temperature 1, in rounds 969 and 974 (best.pt is round 980). Temperature 1 was never tested after training.

**1. Jokerless at three temperatures** (the form jokerless-temp, next section). It runs first.
What its result means for the saves, fixed now: a save's chance of winning Jokerless within n runs is 1 - (1 - p)^n. **A sane number is at
most 2,000 Jokerless runs for a 90% chance, so p must be at least 0.00115** (35 wins in 30,000), by the best arm's own rate. Below that,
Jokerless is left out of what a resumed save is expected to win, and chud is told; the next step on record is training, which is his to decide.

**2. What is built** (each with a check that fails before it and passes after it)
- **A. Throwback.** `play_save.py --continue-locked`: while a joker whose unlock condition is the game's `continue_game` is locked, the run
  makes the save-and-continue that `--continue-run` makes (boot.lua `H.save_continue`). Once it unlocks, no more are made. `play_saves.py` passes
  it to every save. The condition is read from the game; no joker is named.
- **B. The unlock cap.** `unlocking` counts the runs past Completionist+ whose `phase` is "unlocks", as the challenge cap counts challenge
  runs, instead of the position in the list. A replay doesn't read either, so runs on file replay the same.
  `--unlocks-only` stops a save when its unlock runs are done, so the test of C plays nothing else.
- **C. The shop, scored by unlocks.** `ShopSearch` can take the unlock search's worth: jokers unlocked in the copy, plus `H.unlock_worth`.
  In place of the hardest blind only; the choices (the policy's move and up to 2 others at 3% or more), the 8 re-dealt futures and the rule
  (mean gain above one standard error) stay. It uses the horizon it already has, "boss" (the end of the next ante's boss), because at the end
  of a run `H.unlock_worth` keeps only discoveries, and a stronger hand (Stuntman) would count for nothing. A copy that reaches the win counts as
  alive: Endless Mode is open to it. A copy already in Endless Mode plays on (the sim's `game_won` stays true there).
  **In an open pack only the unlock search decides; the shop search acts in the shop only.** The unlock search weighs every card of the pack,
  the shop search only those the policy gives 3%, and packs then stay as they were in the 100 unlock runs on file, so the shop is what
  the test changes. In the shop the shop search is asked first, then the unlock search, whose one act there is using a held Tarot.
  `play_save.py --unlock-shop` turns it on in unlock runs.
- **D. A temperature by challenge.** `--challenge-temp CHALLENGE=T`, beside `--challenge-weights`; each run records the temperature it was
  played at. A challenge with a temperature above 0 can't also have `--challenge-search`.
- **E. The pick rule.** `saves.next_challenge` takes the offered, unwon challenge with the fewest runs so far on the save, ties by id. Before:
  the first by id, so one never won held back those after it. This is Claude's call, for chud to overrule in review.

**3. The test of C** (the form unlock-shop, below) is on copies of the 12 saves, launched by chud. Its number of runs is set from a timing and
written into the form in a dated section before its data. It is compared with the 100 unlock runs each save has on file; no baseline is
replayed, so it isn't paired. Seeds come from a new name, so a resumed save doesn't meet the test's games.
First, free: `tools/unlock_reach.py` on cpp3-009 and cpp3-010, for the Planets missing and the best hand.

**4. The saves go on** under a third form, registered after jokerless-temp's result and before any of its data, launched by chud after the test.

## Added 2026-12-22, after chud's message (the cplus3-finish task): jokerless-temp, registered before its data

The task is chud's (2026-12-22), reviewed by Claude. T1 to T5 are Claude's, reviewed by chud; chud gave none. Form: `experiments/jokerless-temp.toml`.

**Question.** How often does the frozen Jokerless specialist (v7xs-jokerless best.pt) win Jokerless at temperature 0, 0.5 and 1, on the same new seeds?

**Why.** A save needs Jokerless for all 20 challenges. Without search a game takes seconds, so a small win rate can be enough if it is known. At least 35 wins in 30,000 (0.00115) in the best arm: a save wins it with a 90% chance within 2,000 runs, and the saves play it at that temperature. Fewer: Jokerless isn't reachable with these weights in a sane number of runs, and the next step on record is training, which is chud's decision.

**Steps**
1. v7xs-jokerless best.pt, frozen, no search, at temperature 0, plays Jokerless on the first 30,000 seeds of the new seed set jokerless-temp.
2. v7xs-jokerless best.pt, frozen, no search, at temperature 0.5, plays Jokerless on the first 30,000 seeds of the new seed set jokerless-temp.
3. v7xs-jokerless best.pt, frozen, no search, at temperature 1, plays Jokerless on the first 30,000 seeds of the new seed set jokerless-temp.

**Measured by** `{python} tools/eval_ladder.py --src {src} --workers 12 --compare t0={out}/t0.jsonl t05={out}/t05.jsonl t1={out}/t1.jsonl --pairs t1_vs_t0=t1:t0 t05_vs_t0=t05:t0 --verify-wins`

**Already seen, so not predictions**
- best.pt at temperature 0: 0 wins in 2,000 games (jokerless-test 1,000, jokerless-search's policy arm 1,000), 8.12 blinds a game.
- In training at temperature 1: 23 replay-verified wins in 106,464 games, 21 of them on retried seeds; the 2 on fresh seeds (of 53,356 fresh games) came in rounds 969 and 974, and best.pt is round 980.
- With the shop search at temperature 0: 1 of 1,000, at 340 s a game against 1.3 s without. On the 12 cplus3 saves: 0 of 13.

**Predictions**
- T1: At temperature 1 it wins at least 1 of 30,000: 85%. Decided by `arms.t1.won >= 1`.
- T2: No arm wins 35 or more (0.00115, the rate a save needs): 80%. Decided by `arms.t0.won < 35` and `arms.t05.won < 35` and `arms.t1.won < 35`.
- T3: Temperature 1 gets less far than temperature 0: the 95% interval of the paired difference in the hardest blind beaten is below 0: 80%. Decided by `pairs.t1_vs_t0.hardest_high95 < 0`.
- T4: Temperature 0 wins at least 1 of 30,000: 75%. Decided by `arms.t0.won >= 1`.
- T5: Every win replays on the untouched game to a win: 95%. Decided by `arms.t0.wins_replayed.bad == []` and `arms.t05.wins_replayed.bad == []` and `arms.t1.wins_replayed.bad == []`.

**Limits**
- best.pt only; the rate of other rounds isn't measured.
- Outside a save: every card is unlocked here, and some jokers are locked on the saves. Jokerless has no jokers, but locked vouchers and other cards could change the rate.
- At 30,000 games a rate under about 0.0001 can't be told from 0.

## Added 2026-12-22, after chud's message (the cplus3-finish task): unlock-shop, registered before its data

The task is chud's (2026-12-22), reviewed by Claude. The design's details and U1 to U5 are Claude's, reviewed by chud; chud gave none. Form: `experiments/unlock-shop.toml`.

**Question.** With the shop search scored by unlocks added to the unlock runs, does Astronomer or Stuntman unlock on any copy of the 12 cplus3 saves?

**Why.** A Gold sticker on all 150 jokers needs every joker unlocked, and these two haven't unlocked on any of the 12 saves. The unlock search never bought in the shop. If either unlocks, the resumed saves play their unlock runs with it. If neither does, buying within the policy's own choices doesn't reach them, and more unlock runs of this kind aren't worth their hours.

**Steps**
1. Copy the 12 saves of saves/cplus3 into this experiment's folder. The originals are only read.
2. Each copy plays unlock runs until it has N in all, 100 or so of them on file (N is a placeholder, 120, until the timing sets it, so that the test ends within 8 hours with 12 side by side), as in cplus3-save (White, the 15 decks in turn, losses allowed, the feat check, choices rehearsed for unlocks), and now also the shop search scored by unlocks, and one save-and-continue while a joker needs it. Seeds from the new name cpp3shop. No challenge or sticker runs.

**Measured by** `{python} tools/measure_saves.py --src {src} --dir {out}/saves --name cpp3 --saves 12 --workers 12 --past-cplus 1`

**Already seen, so not predictions**
- The 12 saves' 1,195 unlock runs on file, with the unlock search and no shop search: Throwback, Astronomer and Stuntman 0 of 12 saves; Hit the Road unlocked on 3 of 12.
- cplus2 discovered 10 of 12 Planets; the last are the secret ones, offered only after their hand has been played in that run. The best hand on record is about 6 million of Stuntman's 100 million chips.
- unlock-run: one save-and-continue unlocked Throwback on its first run.
- jokerless-search: the shop search scored by the hardest blind gave no gain in it (+0.06, 95% interval -0.11 to 0.23).

**Predictions**
- U1: Astronomer unlocks on no save: 88%. Decided by `unlocks.by_joker.j_astronomer.unlocked == 0`.
- U2: Stuntman unlocks on no save: 95%. Decided by `unlocks.by_joker.j_stuntman.unlocked == 0`.
- U3: Throwback is unlocked on all 12: 95%. Decided by `unlocks.by_joker.j_throwback.unlocked == 12`.
- U4: Hit the Road unlocks on none of the 9 saves where it is locked (3 unlocked it before): 60%. Decided by `unlocks.by_joker.j_hit_the_road.unlocked <= 3`.
- U5: All 12 replay on new profiles, every run the same and selectable: 93%. Decided by `mismatches == 0` and `unselectable == 0`.

**Limits**
- Not paired and no baseline arm: these runs come after the 100 on file, on saves where the easier jokers are already unlocked, with other seeds.
- The search only weighs moves the policy gives at least 3%. A joker no such move helps can't be reached by it.
- Copies: what unlocks here doesn't count on the saves.

## Added 2026-12-22 (the cplus3-finish task): jokerless-temp's result: 7, 6 and 5 wins in 30,000, too few for a save

Claude's, reviewed by chud. Form: `experiments/jokerless-temp.toml`, fixed at 5e4db21. 90,000 games, 0 errors, 37.8 hours of play summed over
the workers, about 3.7 hours on the clock.

| Temperature | Wins of 30,000 | Rate | 95% interval | Runs for a 90% chance (from the interval) | Seconds a game |
|---|---|---|---|---|---|
| 0 | 7 | 0.00023 | 0.00011 to 0.00048 | 9,900 (4,800 to 20,400) | 1.70 |
| 0.5 | 6 | 0.00020 | 0.00009 to 0.00044 | 11,500 (5,300 to 25,000) | 1.68 |
| 1 | 5 | 0.00017 | 0.00007 to 0.00039 | 13,800 (5,900 to 32,400) | 1.16 |

All 18 wins replay to a win on the untouched game. The arms can't be told apart by wins. Temperature 1 gets less far than 0: hardest blind
-0.62 [-0.67, -0.58]; 0.5 too, by less: -0.13 [-0.17, -0.09]. So nothing here is a reason to play Jokerless at a temperature other than 0.

T1 to T5 all hit (Brier score 0.033).

**What it means for the saves.** The line registered before the data was at least 35 wins in 30,000 (90% within 2,000 runs). The best arm has
7, and the top of its interval, 0.00048, is also under the line (0.00115). By that rule Jokerless isn't reachable with these weights, and the
task stops there on Jokerless: whether to train further, or to pay for about 9,900 runs a save, is chud's decision. The line was set in
runs, by Claude. In hours, seen only after the data: 9,900 runs at 1.7 s are about 4.7 hours a save, 12 side by side, plus their replay at
every later rebuild. This doesn't change the outcome under the registered rule. The rate was also measured with every card unlocked, not on a save.

**How the run went, against the form.** 1,000 games at temperatures 0 and 1 were timed first (233 s and 220 s, side by side, 6 workers each;
their outcomes weren't read): about 2.8 hours for 90,000, under 4, so the games weren't cut. Claude Code stopped the run twice because Windows ran low on
memory; each time it went on from the games on file. The last 15,652 games at temperature 1 were played by the form's own command run by hand
with 4 workers in place of 12, to use less memory. Each game depends only on its own seed, not on the workers. The report's 2.04 hours leaves out
the stopped parts and those 15,652 games.

## Added 2026-12-22, after chud's message (the cplus3-finish task): the Jokerless limit judged by hours, not runs; unlock-shop not run; what the reach replays and the timing showed; committed before the resume's data

**1. The Jokerless limit is judged by hours (chud's decision, 2026-12-22; it changes a rule after its data was seen).** The design section set
a sane number of tries at 2,000 for a 90% chance, a line in runs that was Claude's. chud's rule replaces it for what the saves do: the line is
the time those tries take. Claude's reading, for chud to overrule: at most one night, 9 hours with 12 saves side by side. By jokerless-temp's
best arm, temperature 0, that is 9,900 tries at 1.70 s, about 4.7 hours a save (4,800 to 20,400 tries over the rate's 95% interval, 2.3 to 9.6
hours), so Jokerless is worth trying on the saves. jokerless-temp's grades stay as scored: T2 (no arm wins 35) is a hit, and the result's
section stands. Because the new line was drawn with the rate known, passing it is no evidence about the weights.

**2. unlock-shop isn't run (chud's decision, 2026-12-22).** U1 to U5 stay registered and ungraded. What was measured before the decision:
- The timing, on copies, 12 side by side, seeds `cpp3time`: one unlock run with the shop search took 3,056 s on average over the 12 saves' first
  runs (55 s to 5,033 s), against 301 s for the 1,195 on file without it. Eight hours would hold about 8 runs a save. One process
  (cpp3-009's) died without a message while it rebuilt and was started again by play_saves.py; no log says why.
- All 12 copies unlocked Throwback in that first run, by the save-and-continue. This was a timing on copies: it isn't scored.
- Replays of cpp3-009 and cpp3-010 (1,294 and 1,075 runs, all reproduced). cpp3-009 has discovered 11 of 12 Planets and lacks Eris (Flush
  Five); cpp3-010 has 10 and lacks Eris and Planet X (Five of a Kind). Neither ever played a Flush Five; Five of a Kind 6 and 4 times,
  Flush House 3 and 2 times. A secret hand's Planet is offered only after the hand was played in that run, so buying in the shop alone can't
  bring Eris, nor Astronomer, to either save. Best hands: 30,250,000 (run 912) and 3,735,360 (run 1021) of Stuntman's 100,000,000. The
  first is above the "about 6 million on record" that unlock-shop's form quotes.

**3. The smoke run** on a copy of cpp3-010 (seeds `cpp3smoke2`): one unlock run with the shop search and a save-and-continue, 10 challenge runs by the
new pick rule and one sticker run; 1,087 runs replay with 0 mismatches, 0 unselectable. Jokerless played with its own weights and temperature.

**4. What the resume needed.** The game's check_for_unlock and unlock_card return at once in a challenge, so a save-and-continue there
unlocks nothing. With `--continue-locked` and Throwback still locked, every challenge run would make a useless one. So the resume asks for 101
unlock runs, and each save plays at least one deck run first. And `--past-cplus` counts all runs, so a save that wins Jokerless early would
go on with thousands of sticker runs (32 s each on average): the night is limited by the clock. `tools/for_hours.sh` stops the run after 9 hours,
leaves no process behind after a stop, and refuses a second start beside a running one (`tests/for_hours_check.sh`).

## Added 2026-12-22, after chud's message (the cplus3-finish task): cplus3-resume, registered before its data

The run and its settings are chud's (2026-12-22), reviewed by Claude. The time limit, the unlock run first, the numbers of runs and R1 to R6 are Claude's, reviewed by chud; chud gave no predictions. Form: `experiments/cplus3-resume.toml`.

**Question.** Played on for one night with about 10,000 tries at Jokerless a save, how many of the 12 cplus3 saves win all 20 challenges?

**Why.** C+++ is a Gold sticker on all 150 jokers and all 20 challenges won on one save. No save has won Jokerless, and until 2026-12-22 the pick rule held back the challenges after it. jokerless-temp measured the frozen specialist at 7 wins in 30,000 at temperature 0, 1.7 s a game: about 9,900 tries, 4.7 hours, for a 90% chance. If saves win all 20, what is left for C+++ is stickers and the locked jokers. If none does in thousands of tries, the rate on a save is lower than the one measured with every card unlocked.

**Steps**
1. Copy the 12 saves and their logs to saves/cplus3-before-resume, and compare every save with its copy byte by byte. Nothing else starts if one differs.
2. Play the 12 saves on for at most 9 hours, 12 side by side. Each first plays unlock runs until it has 101 (one more than on file for ten of them), without the shop search: a save-and-continue unlocks nothing inside a challenge, so Throwback needs one deck run first. Then challenge runs, up to 11,000 a save with those on file (at most 400), each the unwon challenge offered with the fewest runs so far: Jokerless with v7xs-jokerless best.pt at temperature 0 and no search, every other with add7. Then the sticker runs on Blue Deck at Gold, as in cplus3-save. Seeds go on from the name cpp3.

**Measured by** `{python} tools/measure_saves.py --src {src} --dir {work}/saves/cplus3 --name cpp3 --saves 12 --workers 12 --past-cplus 1`

**Already seen, so not predictions**
- jokerless-temp: 7 wins in 30,000 at temperature 0 (0.00023, 95% interval 0.00011 to 0.00048), with every card unlocked. On the 12 saves: 0 wins in 13 runs, with the shop search.
- The 12 saves before this run: at most 15 of 20 challenges won (001, 006, 008, 009, 010), 13 on three, 9 on two, none played on two; 2,877 challenge runs in all.
- On a copy of cpp3-010 the new pick rule won Omelette, Rich, X-ray and Typecast in 10 challenge runs: 19 of 20, all but Jokerless (0 of 5, at temperature 1).
- In the timing of unlock-shop, all 12 copies unlocked Throwback in their first run, by the save-and-continue.
- The hardest other challenges on the saves: Fragile 8 wins in 1,430 runs, Golden Needle 5 in 417, Luxury 10 in 477.

**Predictions**
- R1: At least one save wins Jokerless: 93%. Decided by `challenges.by_challenge.c_jokerless_1.saves_won >= 1`.
- R2: At least 6 of the 12 saves win all 20 challenges: 65%. Decided by `challenges.saves_all_won >= 6`.
- R3: Not every save wins all 20: 80%. Decided by `challenges.saves_all_won < 12`.
- R4: No save reaches 150 of 150 Gold stickers, so no C+++: 98%. Decided by `past_cplus.stickers_at_end.most < 150`.
- R5: Throwback is unlocked on all 12: 96%. Decided by `unlocks.by_joker.j_throwback.unlocked == 12`.
- R6: All 12 replay on new profiles, every run the same and selectable: 90%. Decided by `mismatches == 0` and `unselectable == 0`.

**Limits**
- One night, not a fixed number of runs: the 9 hours start with the rebuild of each save (about 40 minutes), and a save that wins Jokerless early plays slower sticker runs for the rest. All 12 go side by side from the start, so the limit cuts off no save for being slow, but runs per save differ.
- While another challenge is still unwon, the pick rule splits the tries between it and Jokerless.
- The rate at Jokerless was measured outside a save; locked vouchers and cards could change it.
- No baseline arm. Not cplus3-save's run: other settings, so P1 to P8 aren't scored from it.

## Added 2026-12-22, after chud's message (the cplus3-finish task): a correction of who decided the hours limit, unlock-shop and the resume's settings

The two sections above call these chud's decisions: judging the Jokerless limit by hours, not running unlock-shop, and cplus3-resume's settings. Claude
proposed all three in the project chat, after jokerless-temp's result and the timing, and chud adopted them. Nothing else in those sections changes:
the limit was still moved after its data was seen, and R1 to R6 stand as registered. Details: TC-147 in `docs/transparent-changes.md`.
