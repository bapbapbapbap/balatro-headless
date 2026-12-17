# Hypotheses: Completionist++ (a Gold Stake win holding every one of the 150 jokers)

Goal: fewest games from a new save to Completionist++. Committed sections are never edited; results and corrections are new sections.

## Added 2026-12-17, after chud's 13:15 and 13:24 CST messages: two algorithms that need no training, registered before their code

chud's hypothesis (13:15): gains can be made in how many games it takes the bot to reach C++. Reviewed by Claude. The sticker goal, paying for
each joker's first Gold win without forcing it, is chud's (2026-12-13). The two algorithms are Claude's, reviewed by chud.

**What is known.**
- A sticker goes to the jokers held when a Gold run is won (the game's `set_joker_win`), whatever won it.
- 310 of 315 Gold wins passed up a joker at ante 8 they could have taken. Swapped in at the last shop for a joker picked at random, 16.8% still won. With the
  best sale, known afterwards, 34.6% of wins could have held one more (2026-12-15 results, `docs/hypotheses-v7.md`).
- So the offers are there, and what is missing is knowing which joker the build can spare.

**Algorithm 1: play on past C+.** Once every deck has its Gold win, the next run is always on one deck (Blue, add7's best) at Gold, until every joker the
save has unlocked has a sticker or a set number of runs is played. Nothing else about play changes. This alone is the baseline.

**Algorithm 2: rehearse the last boss.** It acts only at Gold, in the shop before the ante 8 boss, when the policy chooses to leave.
1. *Value.* Every run costs one game, whatever happens in it. So the choice that needs the fewest games is the one with the most stickers expected from this
   run: the average, over futures, of the number of new stickers if the run is won, and 0 if it is lost.
2. *Choices.* Leave as it is, or take one joker on display that still needs a sticker, into a free slot or for one joker sold.
3. *Rehearsal.* Each choice is played out in copies of the game with the same policy, to the end of the boss. In a copy, every random stream of the game is
   dealt again from a made-up seed, so the copy knows what a player knows and not what this seed holds. All choices face the same futures.
4. *Picking.* 4 futures for every choice, then 20 new ones for the best 4 and for leaving. The most stickers wins; a tie goes to leaving.
5. *Rerolls.* If leaving is best and a reroll can be paid for, 8 futures compare leaving with paying for the reroll and leaving. If paying costs no stickers, it
   rerolls and the policy has the shop again. At most 8 rerolls.
The moves it picks are ordinary moves in the recorded run, so a save replays as before.

**It adds no strategy of ours.** It searches for the reward already registered (a joker's first Gold win), with the bot's own play. No joker is named, ranked or
forced. It is search at play time, and any result from it has to say so.

**Checks before any result counts**
- C1: the real game is the same, in complete state, before and after a rehearsal.
- C2, no peeking: with the real game's hidden streams replaced, the choice is the same.
- C3: a run with these moves replays move for move.

**Test (cloud, small).** add7, temperature 0, Blue at Gold, with `cplus2u`'s locked jokers locked and its 30 stickers already held. The same fresh seeds with
algorithm 2 and without. Each game starts from that same record, so this measures the rate at the start of the sticker phase, not a whole save.

**Predictions (Claude's)**
- S1: more new stickers per 100 games with it than without, on the same seeds: 85%.
- S2: at least 1.25 times as many: 60%.
- S3: the Gold win rate drops by no more than 2 points: 75%.

**Not claimed.** Nothing about a whole C++ save, or the ten jokers still locked. chud's own numbers are asked for before the run on full saves is registered.
