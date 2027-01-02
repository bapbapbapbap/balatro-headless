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

## Added 2026-12-17, after chud's 13:24 CST message: rehearsal-test, registered before its data

The sticker goal and the hypothesis are chud's; the algorithm, the test and these predictions are Claude's, reviewed by chud. Form: `experiments/rehearsal-test.toml`.

**Question.** At Gold on Blue Deck, does v7xs-add7 earn more new stickers per 100 games when it rehearses the last boss to choose its final jokers?

**Why.** This is algorithm 2's registered test (S1-S3, 2026-12-17), moved from the cloud to chud's laptop because it needs more games than two cores can play. If S1 holds, the same thing is tried on whole saves past Completionist+. If it doesn't, the search is dropped.

**Steps**
1. Play 600 fresh seeds on Blue Deck at Gold at temperature 0, each twice: as add7 plays, and with the final jokers rehearsed. cplus2u's 10 locked jokers are locked and its 30 Gold stickers count as already earned. No seed is chosen or skipped.

**Measured by** `{python} tools/rehearsal_test.py --src {src} --weights {work}/runs/v7xs-add7/best.pt --profile {work}/saves/cplus2u_profile.json --games 600 --workers 1 --seed-set s2-2026-12-17 --out {out}/games.jsonl`

**Already seen, so not predictions**
- 48 games in the cloud, 29 used while writing the code and 19 of a 200-game test stopped for time (no setting was changed after seeing them): 7 new stickers without, 14 with; 7 wins each. Extra per 100 games 14.6 [0.3, 28.9].
- S1-S3 and their confidences were registered before the code and before any of those games, and stay as they were.

**Predictions**
- S1: More new stickers per 100 games with rehearsal than without, on the same seeds: 85%. Decided by `extra_stickers_per_100_games.mean > 0`.
- S2: At least 1.25 times as many new stickers: 60%. Decided by `times_as_many >= 1.25`.
- S3: The Gold win rate drops by no more than 2 points: 75%. Decided by `win_rate_change_points.mean >= -2`.

**Limits**
- Every game starts from the same 30 stickers, so this is the rate at the start of the sticker phase. It falls as a save fills up.
- Everything is discovered here, unlike on a real save, so a few skip tags differ.
- It costs time: about 40 s a game more in the cloud. Fewer games is the aim; hours are reported beside it.

## Results 2026-12-17: rehearsal-test (S1, S2, S3 all hit)

Claude's, reviewed by chud. For the section registered after chud's 13:24 message. Run on chud's laptop, finished 17:07 CST, 0.67 h in all.

- 600 seeds, Blue Deck at Gold, `cplus2u`'s record; 596 scored. New stickers: 93 without rehearsal, 138 with (1.48 times). Extra per 100 games +7.55
  [4.69, 10.41]. Different jokers stickered: 30 without, 57 with.
- Gold wins 68 without, 64 with: -0.67 points [-1.6, +0.26].
- S1 hit, S2 hit, S3 hit; Brier score 0.082.
- Cost: 37.2 s a game with rehearsal, 4.1 s without.
- **4 games failed, all in the rehearsed arm** (GKVPHQP6, NH6K1SAI, R5J55Z5C, G2TIY3YE): a rehearsal copy ran with garbage collection stopped and hit
  LuaJIT 2.0's memory ceiling. The tool drops a failed seed from both arms. Even the worst case for those 4 leaves S1 and S3 as hits; S2 would fall below
  1.25 only if plain won all 4 with 5 new stickers each and rehearsal lost all 4. Fixed after the run: the copies collect garbage as usual.
- **The 4 replayed with the fix, in the cloud (not part of the scored result):** all finish. Plain won 4 with 4 new stickers; rehearsal won 2 with 4.
  Counted in, the totals would be 97 and 142 new stickers (1.46 times) and 72 and 66 wins (-1.0 points): the same three outcomes.

## Added 2026-12-17, after chud's 20:38 CST message: cplusplus-baseline, registered before its data

The hypothesis that C++ can take fewer games is chud's (13:15), reviewed by Claude. The schedule past C+, rehearsal, this test and these predictions are Claude's, reviewed by chud. chud gave no numbers of his own. Form: `experiments/cplusplus-baseline.toml`.

**Question.** From the same 12 saves at Completionist+ and on the same seeds, how many new Gold stickers does add7 earn in 500 runs on Blue Deck at Gold, as it plays and with the last boss rehearsed?

**Why.** The paper's claim is C++ from a new save in as few runs as possible (chud, 2026-12-17). This is the number a faster way has to beat, and the first test of rehearsal on real saves, where the stickers already earned grow as the save goes on.

**Steps**
1. Copy base-001 to base-012 up to their Completionist+ run, and play each on 500 runs on Blue Deck at Gold at temperature 0, as add7 plays. Seeds come from the name past, the same for both steps.
2. The same 12 saves and seeds, with the final jokers of each Gold run chosen by rehearsing the last boss (train/rehearse.py).

**Measured by** `{python} tools/measure_saves.py --src {src} --dir {work}/saves/past-reh --name reh --saves 12 --workers 12 --past-cplus 500 --against {work}/saves/past-plain plain`

**Already seen, so not predictions**
- rehearsal-test (600 seeds, every game from cplus2u's 30 stickers): new stickers 93 without, 138 with; Gold wins 68 and 64; 37.2 s a game with rehearsal, 4.1 s without.
- The same 596 games put in random order, as one save playing 500 of them with its stickers growing (400 orders): about 28 new stickers without (25 to 30), about 52 with (47 to 55), 1.83 times as many (1.67 to 2.07). Plain play keeps winning with the same jokers, so it runs out sooner. In that test the rehearsal aimed at a fixed list; here it aims at what the save still lacks.
- save-baseline's 33 saves that finished first: 756 runs to C+ on average. Their stickers at C+ are not counted yet.

**Predictions**
- C1: Rehearsal earns more new stickers than plain play, save for save: 92%. Decided by `paired.extra_new_stickers.mean > 0`.
- C2: At least 1.5 times as many new stickers with rehearsal: 70%. Decided by `paired.times_as_many >= 1.5`.
- C3: Plain play earns 18 to 40 new stickers a save in the 500 runs: 70%. Decided by `against.past_cplus.new_stickers.mean >= 18` and `against.past_cplus.new_stickers.mean <= 40`.
- C4: Rehearsal earns 38 to 70 new stickers a save in the 500 runs: 65%. Decided by `past_cplus.new_stickers.mean >= 38` and `past_cplus.new_stickers.mean <= 70`.
- C5: Rehearsal costs no more than 2 points of Gold win rate: 75%. Decided by `paired.win_rate_change_points.mean >= -2`.
- C6: All 24 saves replay on new profiles, every run the same: 90%. Decided by `mismatches == 0` and `against.mismatches == 0` and `unselectable == 0` and `against.unselectable == 0`.

**Limits**
- 12 of the 36 saves: base-001 to base-012, picked by number before any was played on.
- A fixed 500 runs past C+, not to C++. The ten jokers still locked on these saves are not attempted.
- One deck, Blue. Hours include the time rehearsals take, with 12 saves side by side on chud's laptop.

## Correction 2026-12-21: rehearsals could see the deck's real order

Claude's, reviewed by chud. Written after chud's message of 2026-12-21 (the jokerless-search task), before the fix's code. It edits no
section above; Transparent Changes TC-145 points here.

**What was claimed.** Algorithm 2 (the first section of this file) and the unlock search's parts 3 and 4 (`docs/hypotheses-v7.md`,
2026-12-18) play their choices out "in copies of this process whose random streams are dealt again from made-up seeds: a copy knows
what a player knows, not what this seed holds."

**What is true.** `H.redeal` in `train/rehearse.py` deals every random stream again but leaves the deck in its real order. A copy
therefore draws the real hidden cards until the game next shuffles. Found 2026-12-21 in a cloud chat (exploratory, unregistered):
- In the shop: 26 of 26 packs that deal a hand (Arcana, Spectral) dealt the copy the real hand. With the deck shuffled too, 0 of 26.
- In a blind: 217 of 217 discards drew the real cards. With the deck shuffled too, 0 of 217.
- Check C2 of `tests/rehearse_check.py` (and U2 and B1 of `tests/unlock_search_check.py`) couldn't see it: they replace the streams, not
  the deck.
- The game shuffles at cash_out and at the start of each round, and `pseudoshuffle` sorts by `sort_id` first, so a copy is clean again
  from the next round on.
- The runs themselves are real: their moves replay exactly on the untouched game. What is in doubt is the claim that the choices used
  only what a player sees.

**What it reaches, result by result.**
- **rehearsal-test** (Results 2026-12-17 above: S1, S2, S3 hit; 138 new stickers against 93, 1.48 times; 64 wins against 68). Only the
  rehearsed arm, and only where the policy, in a copy of the last shop, opens an Arcana or Spectral pack before the boss: that pack's hand
  is the real one. The boss itself starts with a shuffle. The plain arm uses no copy and is untouched.
- **cplusplus-baseline** (C1 to C6 hit; 66.2 new stickers a save with rehearsal, 33.4 without, 1.98 times; scored on the laptop,
  TC-002). The same reach as above, in the rehearsed arm only.
- **unlock-search** (not finished, not scored: TC-009). `UnlockRehearser` (part 3) wherever a copy draws before the next shuffle: a
  pack opened in the shop, or a choice made in a blind (a Tarot used there) and the blind played on. `BossSells` (part 4) fully, since it rehearses inside the boss, where every draw is from the real order. 91
  boss-sale decisions are on file in `saves/past-unlock` (65 sell, 26 keep).
- Nothing else: save-baseline, unlock-run, challenge-loop, challenge-baseline, jokerless-test and every Gold result use no copy.

**What follows.** The fix (`H.redeal` also shuffles the deck from the made-up seed) is its own commit, with checks that fail before it.
rehearsal-test is played again with it (rehearsal-fair, registered below), and it decides whether cplusplus-baseline's rehearsed arm has
to be played again before the paper uses its 1.98. unlock-search is left as it is: whoever scores it reads this section first. The
grades above stand as scored.

## Added 2026-12-21, after chud's message (the jokerless-search task): rehearsal-fair, registered before its data

Claude's, reviewed by chud. R1 and R2 are Claude's; chud gave none. Form: `experiments/rehearsal-fair.toml`.

**Question.** With rehearsals that can no longer see the deck's real order, does rehearsing the last boss still earn at least 1.25 times as many new Gold stickers, and about as many more as before?

**Why.** Both hit: cplusplus-baseline stands, with the correction beside it. Either misses: cplusplus-baseline's rehearsed arm is played again before the paper uses its 1.98. The plain arm uses no copy, so it must come out game for game as in rehearsal-test: the measure compares it with rehearsal-test's games, and if any plain game differs the test is void, not scored.

**Steps**
1. Play the 600 seeds of rehearsal-test (seed set s2-2026-12-17) on Blue Deck at Gold at temperature 0, each twice: as add7 plays, and with the final jokers rehearsed in copies whose streams and deck are dealt again. cplus2u's 10 locked jokers are locked and its 30 Gold stickers count as already earned. No seed is chosen or skipped.

**Measured by** `{python} tools/rehearsal_test.py --src {src} --weights {work}/runs/v7xs-add7/best.pt --profile {work}/saves/cplus2u_profile.json --games 600 --workers 1 --seed-set s2-2026-12-17 --out {out}/games.jsonl --before {work}/experiments/rehearsal-test/games.jsonl`

**Already seen, so not predictions**
- rehearsal-test (2026-12-17, the same 600 seeds, s2-2026-12-17): 596 scored; new stickers 93 without rehearsal, 138 with (1.48 times); Gold wins 68 and 64; 37.2 s a game with rehearsal, 4.1 s without. 4 games failed in the rehearsed arm on LuaJIT's memory ceiling (fixed since: the copies collect garbage).
- The peek (2026-12-21, a cloud chat, exploratory): with streams re-dealt only, 26 of 26 packs that deal a hand dealt a shop copy the real hand; with the deck shuffled too, 0 of 26. It reaches rehearsal-test only where the policy opens such a pack in a copy of the last shop.
- cplusplus-baseline: 66.2 new stickers a save with rehearsal, 33.4 without, 1.98 times.

**Predictions**
- R1: At least 1.25 times as many new stickers with rehearsal as without: 85%. Decided by `times_as_many >= 1.25`.
- R2: The new ratio is within 0.15 of rehearsal-test's 1.48: 75%. Decided by `times_as_many >= 1.33` and `times_as_many <= 1.63`.

**Limits**
- The same seeds as rehearsal-test, so a change is the fix's, not the seeds'; but these seeds have been seen, and their numbers are known.
- It reaches only the last shop of a Gold run; it says nothing direct about unlock-search's parts 3 and 4.
- The 4 seeds that failed in rehearsal-test can finish now; the totals are over the seeds both runs scored and over all of this run's, side by side.

## Added 2026-12-22, after chud's messages (the cplus3-machine task): what C+++ is, and every goal compiled into an algorithm: the design

The idea is chud's, reviewed by Claude: a pipeline is idea to code, so every goal the bot has never reached is a condition in the game, and a condition
becomes an algorithm. That a joker's Gold sticker is an unlock like any other, and that nothing rewards going for it, is chud's too. The code and
the details are Claude's, reviewed by chud.

**This section was written after a draft of the code and after the exploratory games listed below.** It registers no prediction. The tests that
will be scored get their own sections, before their data.

**C+++, by chud (2026-12-22):** 100% of the game on one save. Pick everything up once, Gold Stake on every deck, Gold Stake on every joker, all the
challenges. These are the four parts of the game's own profile bar (`functions/UI_definitions.lua`, `create_progress_box`): the collection (340: 150 jokers, 52
consumables, 32 boosters, 32 vouchers, 24 tags, 30 blinds, 15 decks, 5 editions), deck stakes, joker stickers, challenges. Earlier sections and
documents define C+++ as C++ and the 20 challenges, which leaves out the collection. This definition replaces that one. The game's 31
achievements aren't part of it; they come after C+++ (chud, 2026-12-22).

**Design** (`train/goals.py`). Search at play time on the frozen policy, no training. Each goal's condition is read from the game's own table and compiled to
a program: which deck, stake and mode to play, and which moves to add to the policy's own.
- The 45 joker locks (`compile_goals`), from seven moves: take the play or discard the game's own check says unlocks it; dig for a set of
  cards; get the cards that make what the goal counts; use them on cards that don't count yet; avoid a hand type; cap the jokers held; play on in Endless
  Mode or skip blinds. What each consumable makes is read from the game.
- The 150 stickers (`compile_stakes`, `Stake`): get the joker, hold it, win at Gold. One Gold run serves every open sticker. In shops and packs a move's score is
  the policy's log-probability plus a reward for each missing joker it adds to what is held. No joker is forced. The size of the reward isn't set yet.
- The collection (`compile_collection`, `Collect`): in White runs, take whatever is offered that the save lacks; skip a blind for its tag.
- A run whose deck wasn't dealt what the goal needs is given up at the deal and counts as a run.
- The programs read what a player can see: the hand, the shop, an open pack, and which cards the deck holds (the deck view), never their order.

**Already seen, exploratory** (add7 at temperature 0, in the cloud, on practice profiles made from `cplus2u`'s; every game starts from the same profile)
- Astronomer, with only Eris undiscovered: 22 unlocks in 260 runs, 75 s; 222 of the runs were given up at the deal. Brainstorm: 2 in 4 runs, 15 s. Hit the Road:
  1 in 14, 6 given up, 35 s. Onyx Agate: 0 in 5, 40 s. One Astronomer run and one Brainstorm run replay move for move with `fast=False`, locked before
  and unlocked after.
- `Stake`: at reward 0, 3 of 3 games are the policy's own. At 2, 10 games took 2 missing jokers the policy would have passed; 1 win, no new sticker.
- `Collect`: of the 59 things `cplus2u` lacks, 42 were picked up at least once over 43 runs, 70 s.

**Not done.** Stuntman and Satellite have no moves of their own yet, only the deck and Endless Mode. The 16 locked vouchers' conditions, the 20 challenges and the
15 decks aren't compiled. Nothing here is connected to `tools/play_save.py`, and no save has been played with it.

## Added 2026-12-22, after chud's messages (the cplus3-machine task, part 1): the programs that were still words, decks chosen by computing, and the test's design

Claude's, reviewed by chud; the task and its order are chud's. **Written before this code, but after reading PR #189's code and one scratch simulation of deals (below).** The
scored test is registered in a section of its own, before its data.

**What was wrong in the draft** (`train/goals.py`, found by reading it)
- Programs that say Endless Mode never pressed it: `Runner` had no `after_win`.
- For a goal that is fired by a discard (Hit the Road, Brainstorm) the dig spent every discard on digging, so none was left for the target.
- `g_cards` gave the faces of cards that lie face down in the hand (The House, The Wheel, The Fish, The Mark). A player doesn't see those. They now count as
  cards of the deck, at no known place. An unlocking move that contains a face-down card isn't taken either.
- A run was given up only when the target couldn't be made at all, only on Erratic, and one move into the run.

**Decks by computing** (`train/goal_odds.py`). A dig goal costs, per unlock, (seconds a deal / share of deals played + seconds a blind) / chance to dig it out in one blind. The
module simulates that for the game's 15 decks (cards, hands, discards and hand size from the game's table) and for every count of the target at which a deal is worth playing, and
the program takes the cheapest. A deal below that count is given up at the blind select and kept in the run list as abandoned. For a suit goal it is the deck that starts with
the most cards of the suit, where Erratic may be dealt again for as long as one run takes. For "win without a Pair" (and the like) it is the deck whose
opening hand holds a Flush most often.

**Programs that were words**
- Satellite ($400): FIRE sells everything once dollars and sale prices together reach $400. LEAN: in shops a move's score is the policy's log-probability minus a price for
  each dollar of wealth (dollars plus sale prices) it gives up. Endless Mode.
- Stuntman (100 million): Plasma, Endless Mode, and the shop search (`train/shop_search.py`) with a new value: the log of the run's best hand.
- Throwback: one save-and-continue in the first run.

**The rest of C+++, compiled the same way:** the 16 voucher locks from their own conditions (career counts: do what the counter counts; Liquidation: the deck that starts
with the most vouchers, redeem every voucher; Money Tree: never spend below the interest cap; Antimatter: redeem Blank; Illusion: Magic Trick, then buy playing cards; Palette: take what
lowers the hand size; Glow Up: jokers with an edition), the 15 decks (a Gold win, after the deck's own lock) and the 20 challenges (a win, after the menu offers it).
`tools/measure_save.py` reports the four parts of the game's bar.

**The test** (`tools/goal_programs.py`). Every joker still locked on each of the 12 saves of `saves/cplus3-before-resume`, one copy of the save's profile a joker. A copy is
played like a save: what one run discovers or counts stays for the next, and the main menu is visited after each run. It ends at the unlock or after 30 minutes. Every run is kept,
the deals given up too, and every copy that unlocked is replayed from its profile with the fast paths off. Not tested on the saves: the vouchers, decks, challenges and stickers.

**Already seen, exploratory** (a scratch simulation, 1,500 decks each, before this section; 0.15 s a deal and 1.2 s a blind are guesses): chance to dig the target out in one blind.
Five Jacks on Erratic 9% over all deals, 57% when 7 or more were dealt (9% of deals); four 7 of Clubs on Erratic 1% over all, 46% when 4 or more were dealt (1.6% of deals), and no other
deck holds four; Royal Flush 49% on Checkered, 25% on Red and Blue; five identical cards on Erratic 24% when 5 were dealt (17% of deals).
On `saves/cplus3-before-resume`, Satellite unlocked on 10 of 12 saves in ordinary play and the best hand on file is 30 million.

## Added 2026-12-22, after chud's message (the cplus3-machine task, part 1: "u overcomplicating?"): the design above, cut down before its code

This replaces the parts of the section above that it names. Claude's, reviewed by chud.
- No `train/goal_odds.py`. The scratch simulation's answers go into the programs as numbers: Hit the Road on Erratic when 7 or more Jacks were dealt, Seeing Double on
  Erratic when 4 or more 7 of Clubs were, Brainstorm on Checkered. The suit goals and "win without a Pair" (and the like) keep a deck chosen by its cards.
- Satellite has no price on dollars: Endless Mode, and sell everything once dollars and sale prices together reach $400.
- Of the 16 voucher locks only the three `cplus2u` still lacks get moves (Antimatter, Illusion, Liquidation). The others come with play.

## Added 2026-12-22, after chud's messages (the cplus3-machine task, part 1): goal-programs, registered before its data

The test is chud's (the cplus3-machine task, 2026-12-22), reviewed by Claude. Its details and G1 to G5 are Claude's, reviewed by chud; chud gave none. Form: `experiments/goal-programs.toml`.

**Question.** Does each still-locked joker's program unlock it on a copy of the save within 30 minutes, for all 12 saves?

**Why.** If it does, the machine (part 3) can open every lock in minutes, where 100 unlock runs a save (8.3 hours) left 90 locks closed. A program that doesn't unlock its joker is fixed before the scheduler counts on it.

**Steps**
1. Rebuild the profile of each of the 12 saves in saves/cplus3-before-resume by replaying it. Then, for every joker locked on a save, play its program with add7 at temperature 0 on a copy of that profile, run after run as on a save, until the joker unlocks or 30 minutes are up. Seeds come from the save's and joker's names.

**Measured by** `{python} tools/goal_programs.py measure --src {src} --weights {work}/runs/v7xs-add7/best.pt --saves {work}/saves/cplus3-before-resume/cpp3-0*.jsonl --workers 12 --out {out}`

**Already seen, so not predictions**
- On copies of cplus2u's profile, one copy a joker, a minute or so each, 12 side by side, with the code as registered or a step before it: Throwback 0.1 s, Brainstorm 0.2 s, Hit the Road 0.4 s (12 runs), Bloodstone 2 s, Arrowhead 5 s, Seeing Double 7 s (288 runs, 284 given up at the deal), Rough Gem 8 s, The Duo 9 s, Onyx Agate 17 s, Astronomer 20 s, Golden Ticket 53 s, Satellite 53 s (16 runs). Each of those copies replays with the fast paths off, 0 mismatches.
- Stuntman: 1 of 6 copies in 84 s each (83 runs; best hand 134 million, replayed); the other five had 2.5 to 52 million. The shop search scored by the best hand reached no more than 0.5 million in 6 copies, one unfinished run each, so it was dropped.
- Earlier versions failed and were fixed on the same profile: Satellite holding its money from ante 4 or 8, or never (one copy each), and The Duo before AVOID recognised the hands' names.
- The locks on the 12 saves, from their run lists: 90 (Throwback, Astronomer and Stuntman on all 12; Hit the Road 9, Rough Gem 9, Onyx Agate 8, Seeing Double 7, The Duo 7, Bloodstone 4, Arrowhead 4, Brainstorm 2, Golden Ticket 2, Satellite 2).

**Predictions**
- G1: At least 90% of the copies unlock their joker within 30 minutes: 85%. Decided by `unlocked_share >= 0.9`.
- G2: All 13 jokers unlock on at least one save: 93%. Decided by `jokers_unlocked_somewhere >= 13`.
- G3: Stuntman unlocks on at least 6 of the 12: 80%. Decided by `by_joker.j_stuntman.unlocked >= 6`.
- G4: Astronomer unlocks on all 12: 85%. Decided by `by_joker.j_astronomer.unlocked >= 12`.
- G5: Every copy that unlocked replays, move for move, with the fast paths off: 90%. Decided by `mismatches == 0`.

**Limits**
- The programs were tried on one other profile (cplus2u), with one copy a joker. The 12 saves' profiles have not been played with them.
- Copies, not saves: nothing here changes a save, and what a program's runs cost or earn a save besides its joker isn't measured.
- Seconds are with 12 copies side by side on chud's laptop.
- Vouchers, decks, challenges and stickers aren't in it.

## Added 2026-12-23, after chud's messages (the cplus3-list task): C+++ as one list, a reward that wants the list done, and v7xs-finisher, registered before its code

The idea is chud's: C+++ is a single list of requirements, the reward wants the list done, and the Jokerless network carries on into the stickers. The mechanics below are
Claude's, reviewed by chud. L1 to L3 are Claude's; chud gave none. This replaces the gap test's fix to `Stake` and any separate sticker expert.

**The list.** 525 boxes on one save: 340 to collect, 15 decks at Gold, 150 jokers at Gold, 20 challenges. `train/savelist.py` names them and reads which are ticked from the
game's own record. Nothing of ours counts them.

**The reward, `save`:** 1 for each box a step ticks, whatever kind, plus 0.01 for each blind beaten (Jokerless is won too rarely to learn from its win alone). `shaping` and
`build_shaping` go down to 0.01 with it. The critic starts from blinds, about 100 times too big: only it trains until its explained variance is above 0 for both networks on games
it hasn't trained on, 3 rounds in a row, measured against the discounted returns themselves. No policy update before that, however many rounds it takes.

**The input:** 1 on a visible card that would tick an open box in this game: a joker without Gold in a run at Gold, or anything not collected yet where the game collects (it collects nothing in a
challenge). 0 elsewhere.

**Practice lists.** Each game's list is drawn from its seed and put on the game's own profile, so reward and input read the same record they read on a save. Start: cpp3-006 past C+
(39 Gold stickers), everything unlocked, the decks ticked, every challenge ticked but Jokerless in Jokerless games. Half the games have 1 to 20 jokers open, the other half 21 to all 111.
The collection is one of the real leftovers under "Already seen", drawn at random.

**The run, v7xs-finisher.** From v7xs-jokerless best.pt; Blue at Gold, a quarter of the games Jokerless; everything else as v7xs-jokerless. No best.pt: checkpoints every 10,000 games.
- First 90 minutes, then the test: 2,000 new Gold games with 1 to 20 jokers open, the start weights against the 90-minute weights on the same seeds and lists, temperature 0. It passes if the 95% interval
  of the paired difference in boxes ticked a game is above 0. If not, the run stops there.
- If it passes, 10 more hours, then the checkpoints are compared on 2,000 other games.

**The test of L1 to L3** (its form is registered on its own before its data). New seeds, temperature 0, runs and hours both reported. Games are independent: each starts from the same kind of list, none carries over.
- L1: after the run, the network ticks more boxes per hour than add7 with `Stake`, both starting from cpp3-006's 39 Gold stickers (the other 111 open): 55%.
- L2: it does so when only the last 10 stickers are open (which 10 is drawn by seed): 60%.
- L3: Jokerless stays at 7 blinds a game or more: 65%.

**Already seen, so not predictions**
- v7xs-jokerless best.pt: 8.12 Jokerless blinds a game (add7 4.27); Blue Gold 3.9% (add7 11.3%).
- PPO from add7 lost wins or gained nothing in every unlock run (v7xs-unlock -5.7 points; -fresh, -noent, -winonly no gain). It did work for Jokerless.
- On 40 of c12's games (a cloud chat, not in the repo): this reward is 0.15 a game while the two shapings at 1.0 move 24, and the move that beats a blind nets -0.65 instead of +0.34.
- `Stake` on 430 of c12's runs with only DNA missing: offered in 42, taken in 4, sold in all 4. "Always take it, never sell it": 0 stickers in 188 runs.
- What the 12 cplus3 copies still had to collect when their first sticker run began, from their logs and from replaying the runs that found it (exploratory, today): nothing on four (c08, c09, c10, c11), else Ankh (c02, c04),
  Black Hole (c01), Medium (c05), Wraith (c06), Ankh and Cryptid (c12), Ankh, Medium and Wraith (c03). c07 had one, not identified, so it is left out. A few of the replayed runs differed from the record, because the profile put on was the
  copy's last one, not the one at that run.

**Limits**
- Boxes are rare: at about 4% Gold wins and 1 to 20 open jokers, something like 0.01 to 0.02 a game. With 2,000 pairs the 90-minute test sees a gain of about half or more; a smaller real gain fails it.
- One run, one training seed. L1 and L2 compare policies on lists, not whole saves; a new save from run 1 to 525 boxes is its own registration.

## Added 2026-12-23, after chud's 13:36 message (the cplus3-list task, "hardcoding is fine if it's for the list. the ordering!"): the order of the list, registered before its code

The fixed order is chud's. The steps, what must come before each, and the details below are Claude's, reviewed by chud. It changes one thing in the section above: on a save, add7 plays steps 1 to 5 and
the new network steps 6 and 7, not everything from C+ on.

One table in `train/savelist.py`. The next run is the first step with an open box that can be played on the profile as it stands. It replaces `next_run`'s order, the unlock phase and the counts of runs per phase.

| Step | Boxes | Deck, stake | Must come after |
|---|---|---|---|
| 1. climb | opens the 15 decks and their stakes | the unlocked deck furthest behind, up to stake 7 | nothing |
| 2. locks | none itself: 45 jokers, the locked vouchers | each program's own deck | step 1 |
| 3. collection | 340 | Ghost while a Spectral is open (its shops sell them; chud's), else Blue; White | step 2 |
| 4. gold | 15 decks, and stickers | each deck at Gold | step 2 |
| 5. challenges | 19 | the offered challenge with the fewest runs | 5 decks won |
| 6. jokerless | 1 | the challenge | 15 challenges won |
| 7. stickers | the rest of the 150 | Blue at Gold | steps 2 and 4 |

- A lock with moves of its own (`train/goals.py`) holds up the later steps, Stuntman last among them. One that only comes with play (a career count, or a Legendary, which The Soul has to make) never does: the save
  goes on, and the table comes back to what it opens. While only such boxes are left, step 7's runs go on, since play is what opens them.
- A program's run ends when its lock opens, and is kept as a run cut short, as in goal-programs. The old unlock search (`UnlockRehearser`, 100 runs) goes.
- Checked on real profiles from different points of saves: the table names the right step. No prediction: hours a step are measured on the new save, under its own registration.

**Already seen, so not predictions.** Mean hours a step now, from the 12 cplus3 saves (steps 1, 4, 5, 6; some never won Jokerless) and the 12 copies (3, 7; 8 of 12 unfinished): 0.5; about 0.3 with the programs (8.5 with the
old search; an estimate); 0.1; 0.3; 0.3; 0.5; about 10.

## Added 2026-12-23, after chud's 13:39 message (the cplus3-list task): the order corrected before its code: when a step is done, and turns

This replaces the table and the first bullet of the section above; no code for the order was committed before it. The order is chud's; the turns and details are Claude's, reviewed by chud.
The next run belongs to the first step that isn't done, can be played, and hasn't used up its turn. When every open step has had its turn, it starts again from the top.

| Step | Done when | Deck, stake | Can be played when | Turn | Hours now (mean) |
|---|---|---|---|---|---|
| 1. climb | all 15 decks can be picked at Gold | the deck with the lowest record, at its highest open stake | always | none | 0.5 |
| 2. locks | nothing with a program is locked | the program's own | its deck is open | 10 min a lock | about 0.3; 8.5 with the old search |
| 3. gold | 15 deck boxes | each deck, Gold | nothing left to climb | 2 h | 0.3 |
| 4. challenges | the first 19 | the challenge | 5 decks won | 2 h | 0.3 |
| 5. jokerless | its box | the challenge | 15 challenges won | 1 h | 1.3 to 2.0 a win |
| 6. collection | 340 | Ghost while a Spectral is open, else Blue; White | always | 5 min | 0.1 |
| 7. stickers | 150 | Blue, Gold | nothing left to climb | 40 min | about 10 |

- The new network plays steps 5 and 7, add7 the others. Sticker pay (`goals.Stake`, reward 4, as on the copies) is on in every Gold run played by weights that don't read the list: step 3, and step 7 without the new network.
- Steps 3 and 4 had no turn in the task. They get 2 hours (Claude's), because without one a single deck or challenge that is never won would hold up every later step. In both, the box with the fewest runs is next.
- A turn is play time, read from the save's own run list, so a stopped save goes on where it was. A lock that comes with play, and a Legendary (The Soul has to make it), has no program here and holds up nothing.
- Checks: a new profile starts at 1; on real profiles from different points the table names the right step; with any one box made impossible, every other box still gets its turns.

**Already seen, so not predictions.** About 15 jokers were still locked at the 12 saves' first Gold run, and the climb after it opened fewer than one a save. Jokerless: 5 wins in 10,986 runs and 6.5 h over the 12 saves, 7 of which
never won it; 7 in 30,000 in jokerless-temp. 338 boxes of the collection are open on a new save, 22 were left on cpp3-006 after 2,166 runs. Nobody has counted stickers an hour by deck.

## Added 2026-12-23, before any training of v7xs-finisher: the critics start on the new reward's scale (Claude's, reviewed by chud)

The value heads' last layer is multiplied by 0.01 at the warm start (`--critic-scale 0.01`), as the reward and both shapings went down about 100 times. The policy's weights don't change. The gate of the first section stays: explained variance above 0
for both networks, 3 rounds in a row, on games not trained on yet, after 10 critic rounds.

**Already seen.** 320 games of v7xs-jokerless's best.pt under this config (6 boxes ticked, 2 of them stickers), the critics alone trained on them, 80 games a round. Unscaled, explained variance was -1,944 (table) and -521 (shop) before the first
update and -31 and -6 after nine. Scaled, it was 0.22 and 0.10 before any update; after that the table's stayed above 0 and the shop's went from -0.25 to 0.14. The four rounds were reused, so only the first four readings are on new games.

## Added 2026-12-23, after chud's 13:43 message ("gotta be nonarbitrary numbers"): the turns of the order from the record, registered before its code is committed

This replaces the turns of the table above (10 min, 2 h, 1 h, 5 min, 40 min). The rest of that section stands. chud also asked for two PRs: the list and the order first, the reward and the training second, so the
sections above on the reward, practice lists, run and test (and the critics' scale) are registered again, corrected, with the second one.

A turn is the step's own mean time, so an impossible box can't hide the rest. The order and the turns don't change the total for steps that all have to finish.

| Step | Turn | From |
|---|---|---|
| 1. climb | none | 0.52 h on the 12 cplus3 saves (0.43 to 0.61) |
| 2. locks | each lock's mean, in minutes: Stuntman 10.67, Antimatter 2.45, Illusion 0.73, Onyx Agate 0.35, Rough Gem 0.33, Astronomer 0.15, Liquidation 0.13, Bloodstone 0.09, Arrowhead 0.06, Seeing Double 0.03 | the 12 copies |
| | Golden Ticket and Satellite 0.88, The Duo 0.15, Hit the Road 0.007, Brainstorm 0.003, Throwback 0.002; any other 1 | goal-programs' "Already seen": one copy each, and a minute or so at most |
| 3. gold | the longest any of the 12 saves took: 0.53 h | mean 0.31 h |
| 4. challenges | the longest any of the 12 saves took to win the first 19: 0.45 h | mean 0.26 h |
| 5. jokerless | 1.30 h | 6.48 h for 5 wins on the 12 saves |
| 6. collection | 6.75 min | the 12 copies |
| 7. stickers | 16.8 h | below |

- Steps 3 and 4 are "none" in chud's task. With none, one impossible deck or challenge would hide every later step, which the task's own check forbids. The longest time on record almost never cuts an ordinary save short, and still frees the rest (Claude's).
- A turn ends after the run that uses it up, so even the shortest gets one whole run a round.
- Stickers: from cpp3-006's 39, each joker's rate is its stickers earned per hour it was open, over the 12 copies, taken as constant. 20,000 simulated saves: mean 16.8 h, median 14.8. DNA is the slowest (8 earned, 9.8 h each).
- A lock still shut after its turn waits for a sticker turn. For Stuntman (37% of saves, if its time is exponential) that adds 0.1 h a save on average, in the same simulation.
- A save that is meant to finish is never reset.

## Found 2026-12-23 while building the order: on the cplus3 saves, some runs labelled add7 were played by the Jokerless weights

`tools/play_save.py` kept add7's weights as `model.state_dict()`, a view of the live model. The first run played with `--challenge-weights` overwrote them, so every later `--weights` run of the same launch was played by those other weights
while its record says add7. The networks and their training are not at fault.

- At most 1,736 runs of the 12 saves (`saves/cplus3`): those labelled add7 after a save's first Jokerless run (7 to 362 a save), mostly the last challenges, 62 of them won. Fewer in fact, since a relaunch loaded add7 again. Which ones wasn't worked out.
- Not touched: the Jokerless runs, `eval_ladder` tests and `finish_copy.py` (one network each), training, and every replay (the moves are recorded). cplus3-save's and cplus3-resume's hours and wins stand as played; only "add7 won these challenges" doesn't hold for those runs.
- Fixed with the order. `tests/challenge_weights_check.py` plays two runs in one launch and in two, and wants the same moves: it fails with the old line and passes now.

## Added 2026-12-23, after chud's 13:43 and later messages (the cplus3-list task, second PR): the reward, practice lists, v7xs-finisher and its test, registered again before any of it is run

This replaces what the first section of the task says on the reward, the practice lists, the run and the test, and the section on the critics' starting scale. The list, the input and the idea (chud's) stand. The numbers are the record's or a formula's; the
mechanics are Claude's, reviewed by chud. L1 to L3 are Claude's; chud gave none.

**The reward, `save`:** 1 for each box a step ticks. A blind pays 1/24 of what a win is worth, on `hardest` going up, which tops out at 24 (`blinds_beaten` grows when Hieroglyph replays antes).
- Jokerless: 1/24, as a win ticks its box.
- Gold games: 0.5174 / 24. v7xs-jokerless best.pt's 39 wins in 1,000 Blue Gold games (jokerless-test, temperature 0), replayed, held 5.15 jokers each, 1.03 of them among the 111 without a sticker on cpp3-006. A practice list has 56 of those 111 open on average, so
  a win ticks 0.517 boxes (standard error 0.06). The list input starts at 0, so the starting network plays the same whatever the list. The task expected about 2.
- `shaping` and `build_shaping` stay at 1 and are multiplied by the same blind pay.

**Practice lists:** the draw of #169 (`sticker_draw`): cpp3-006's 39 stickers plus others at random, so that 1 to 111 are open, each number as likely. The decks are ticked. In 5.5% of games something is left to collect, as in 5.5% of the copies' sticker hours, and
it is what that copy had left (c01 Black Hole, c02 and c04 Ankh, c03 Ankh, Medium and Wraith, c05 Medium, c06 Wraith, c07 the boss Violet Vessel, c12 Ankh and Cryptid). Jokerless is open in Jokerless games.

**The run, v7xs-finisher.** From v7xs-jokerless best.pt, fresh optimizer. As v7xs-jokerless but for:
- Blue at Gold; Jokerless in 0.072 of the games, its share of the two steps' hours (1.30 of 1.30 + 16.8).
- Only the critics train until their explained variance is above 0 for both networks on a round they haven't trained on, however many rounds that takes. Their last layer starts multiplied by 0.0230, the mean blind pay over the mix (0.072/24 + 0.928 x 0.5174/24), as they were made for blinds worth 1.
- 96 games a round, v7xs-jokerless's (8 a worker, 12 workers), also on 10 workers beside the replay.
- 200 rounds: v7xs-jokerless did its learning by round 200. About 4 h on 10 workers (chud's task; a Gold game has 165 moves, a Jokerless one had 72).
- No best.pt. Round 200's `final.pt` is tested.
- Another 200 rounds only if it still improves from round 100 to 200: the return of its fresh training games, regressed on the round, has a slope whose 95% interval is above 0 (`tools/still_learning.py`).

**The test** (`experiments/finisher-test.toml`), against the best on record, all at temperature 0 on the same new seeds: stickers against add7 with `Stake` (reward 4, packs 0.25), Jokerless against v7xs-jokerless best.pt.
- Lists: a random moment of the 12 copies' sticker play, drawn evenly by hours, with that moment's open jokers and collection.
- Stickers: 2,000 games an arm first, then as many as make the test's own hours equal to what it can still miss: 2 N s / W = 16.8 h x 1.96 d / (m sqrt N), with s seconds a game, W workers, d the standard deviation of the paired difference, and m the boxes a game of add7. About 19,000 at m = 0.012.
- Jokerless: 1,000 games an arm (it gave +-0.25 blinds before).
- **It passes a step if the 95% interval of the paired difference (boxes a game; Jokerless blinds a game) doesn't lie wholly below 0.** If it passes both, it plays both steps; if one, that step; if none, the best on record keep theirs.

**Predictions**
- L1: it ticks more boxes per hour of play than add7 with `Stake` on the real lists: 45%.
- L2: it does so on the lists with 10 or fewer jokers open: 50%.
- L3: it passes on Jokerless: 50%.

**Already seen, so not predictions**
- Smoke of the test tool, 40 games an arm on other lists (1 to 20 open): add7 with `Stake` 4 wins and 3 boxes, 4.2 s a game; v7xs-jokerless 2 wins and 0 boxes, 2.8 s.
- 320 training games of v7xs-jokerless under an earlier form of this config (0.01 a blind, a quarter Jokerless, other lists): 9 wins in 242 Gold games, 6 boxes. There the critics' explained variance began at -1,944 and -521 unscaled, and at 0.22 and 0.10 with the last layer multiplied by 0.01.

**Limits**
- 200 rounds are about 17,800 Gold games. At the starting 3.9% wins and 0.517 boxes a win that is about 360 boxes to learn from, not the 1,400 the task expected.
- PPO from add7 gained nothing in every unlock run, so the test may well fail.
- One run, one training seed. Games are independent: the test compares networks on lists, not on whole saves. A new save from run 1 to 525 boxes is its own registration.
- A practice list has 56 jokers open on average; 67% of the copies' sticker hours had 10 or fewer. The run trains where boxes are common and is tested where the hours go.

## Added 2026-12-23, after chud's 14:43 message ("are you telling me I'm not running the right thing the right way?"): v7xs-stickers, the finisher's run started from add7, registered before its config

The mechanics are Claude's, reviewed by chud, who approved it at 14:44. The idea, one list and a reward that wants it done, is chud's. S1 and S2 are Claude's; chud gave none.

**What changes and why.** v7xs-finisher was launched at 14:43 and is to be stopped in its pre-flight checks, before its first round. chud had asked why the Jokerless network should be scrapped. Claude answered by making it the start of the
sticker training, which is what it plays worst. It isn't scrapped here: it keeps the Jokerless step, untouched, and the stickers are trained from add7.

| Start | Blue Gold wins | Boxes a win ticks on the practice lists | Boxes in 200 rounds (17,800 Gold games) |
|---|---|---|---|
| v7xs-jokerless | 3.9% (39 of 1,000, jokerless-test) | 0.517 | about 360 |
| add7 | 12.7% (295 of 2,323) | 0.510 | about 1,150 |

add7's row: copy c12's sticker runs from its run 9,000 on, where DNA was the only joker left to pay for, so it is close to add7's own play. Its wins held 5.42 jokers, 1.01 of them among cpp3-006's 111 open ones; a practice list has 56 of those open on
average.

**The run, v7xs-stickers.** As v7xs-finisher (the section above) but for:
- It starts from v7xs-add7 best.pt.
- Blue at Gold only. No Jokerless games: that step has its network.
- A blind pays 0.510 / 24, and the critics' last layer starts multiplied by 0.0213, that same pay.
- 200 rounds, and 200 more only by the same rule (`tools/still_learning.py`). `final.pt` is tested.

**The test** (`experiments/stickers-test.toml`): three ways of playing the same new seeds and real lists at temperature 0: v7xs-stickers with `Stake` on top (reward 4, packs 0.25), v7xs-stickers alone, and add7 with `Stake`, the best on record. The
number of games is set as in finisher-test, from the first 2,000 pairs of the two that play with `Stake`. The sticker step goes to whichever ticks the most boxes an hour; "better than the best on record" is said only if the 95% interval of the paired
difference in boxes a game is above 0. finisher-test is not run.

**Predictions**
- S1: with `Stake` on top, v7xs-stickers ticks more boxes an hour than add7 with `Stake`: 45%.
- S2: alone, it ticks more boxes an hour than add7 with `Stake`: 20%.

**Already seen, so not predictions**
- On the real lists `Stake` is worth about 2.6 times the boxes: add7 with it, about 0.012 a game (1,322 stickers in the copies' 110,825 or so games); add7 without, about 0.005 (c12's wins against c10's lists). So alone, the new network has to learn that much to draw level.
- PPO from add7 gained nothing in the four unlock runs (v7xs-unlock, -fresh, -noent, -winonly); v7xs-unlock lost 5.7 points at White. On Jokerless it gained 3.85 blinds a game.

**Limits**
- One run, one training seed; games on drawn lists, not whole saves.
- It trains where boxes are common (56 open on average) and is tested where the hours go (12 on average).

## Added 2026-12-23, before v7xs-stickers is launched: a trial of its settings, and the boxes to learn from corrected

Claude's, reviewed by chud. Two full rounds in the cloud (2 workers, thrown away) and every command of stickers-test on 8 games.

- The boxes in the table of the section above are at temperature 0. Training samples at temperature 1, where add7 won 15 of 176 games (8.5%) and ticked 6 boxes. At that rate 200 rounds hold about 650 boxes, not 1,150. v7xs-finisher's smoke, from
  v7xs-jokerless, ticked 3 in 288 games: about 200. So the ratio of about 3 stands, on counts of 6 and 3, and the totals don't.
- The gate worked: round 0 trained only the critics (they explained 0.04 of the returns at the table and -0.00 in the shop), round 1 (0.01 and 0.05) trained the policy too. That is barely above 0.
- v7xs-finisher was stopped in its pre-flight checks; it played no game.
- S1 and S2 stand as registered.

## Results 2026-12-23: v7xs-stickers got worse and was stopped by chud at round 77 of 200; stickers-test not run

From the run's own `metrics.jsonl`. Its evals are 120 games at Gold on practice lists, at temperature 1, on the same seeds each time.

| Round | Eval wins of 120 | Boxes | Blinds a game |
|---|---|---|---|
| 0 | 14 | 8 | 13.38 |
| 20 | 9 | 5 | 13.13 |
| 40 | 7 | 3 | 12.30 |
| 60 | 5 | 4 | 11.06 |

- Its training games fell too: 167 wins in 1,917 (8.7%) in rounds 0 to 19, 80 in 1,616 (5.0%) in rounds 60 to 76. All 77 rounds: 476 wins and 259 boxes in 7,361 games, 1.67 h.
- The table network's entropy rose from 0.78 in round 0 to 2.50 in round 76 (the shop's from 0.35 to 0.57).
- chud stopped it. chud's reading: the reward was directing it to die more. A sticker needs the win first; what counts is the chance of winning times the missing jokers held at the win. The numbers show the fall, not its cause.
- **stickers-test isn't run,** so S1 and S2 are not scored. add7 with `Stake` keeps the sticker step.

## Added 2026-12-23, after chud's message (the last-shop task): the last shop spent on finding a missing joker, its design and its test, registered before the code

The aim is chud's: win first, one list. The rule is Claude's, reviewed by chud, who set when it is on, the test's lists, size and arms, and what may be said of the result. P1 to P3 are Claude's; chud gave none. No training.

**Why.** `Rehearser` (algorithm 2) earned 1.47 times the stickers in rehearsal-fair with many jokers open. With few open, usually nothing needed is held or on display in the last shop. It then rehearses a reroll against leaving, 16 played-out bosses, when both
are worth 0, and stops after 8 rerolls with money left. The runs that finished the copies never used it.

**The rule, in `Rehearser`.** It is on only in runs that start with 10 or fewer jokers open (`FEW` in `tools/eval_ladder.py`); above that nothing changes. In the shop before the ante 8 boss of a Gold run, each time the play would leave:
1. *A needed joker is on sale and none is held:* rehearse the swaps with the constants there are (4 futures each, the best 4 again with 20). Leaving is worth 0 by definition and isn't rehearsed. The best swap is taken if its chance is above 0. If none is, go on to 2.
2. *None held, none worth taking:* reroll without rehearsing, for as long as the money left after it plus the best sale still pays for the cheapest needed joker. No fixed number of rerolls.
3. *One is held:* as now, with leaving rehearsed and at most 8 rehearsed rerolls.
4. *From the first time the play would leave that shop until the win:* the play never sells a needed joker, in the rehearsals too; it takes the policy's next best move. A rehearsed swap may still give one needed joker for another, as now.

Details fixed here:
- "Cheapest needed joker" is over the needed jokers the game's own pool can deal at that moment (`get_current_pool`), so not a Legendary or a locked one, at the game's price without an edition or a Rental sticker (`Card:set_cost`). With none of them
  in the pool it doesn't reroll.
- With a free slot, a swap now also covers selling a joker for the money, when the money alone doesn't pay. Case 2 counts on that sale.
- The play is `Stake` (reward 4, packs 0.25) before, in and after that shop, as now. The rehearsals play the policy alone, as now.

**Checks, each failing before its change and passing after,** on saved runs of the copies (read only):
- the moves before the first time it would leave the last shop are unchanged;
- case 2 plays no rehearsal;
- after that, no needed joker is sold, in the run or in a rehearsal, and one held when the last shop is left is held at the win. **A joker the game itself destroys is allowed** (Ceremonial Dagger destroys its neighbour); only selling is forbidden;
- runs replay move for move;
- with more than 10 open, nothing changes.

**The test, last-shop** (`experiments/last-shop.toml`):
- 10,000 pairs, fixed here; no sizing step. New seeds, Blue at Gold, temperature 0, add7.
- Real lists with 10 or fewer jokers open only: a random moment of the 12 copies' sticker play, drawn by hours as now, and kept if it has 10 or fewer. Those moments are 67% of the copies' sticker hours. No seed is dropped for any other reason.
- Two arms: `Stake` alone, and `Stake` with the rule. No `Rehearser` in the first.
- Both arms of a seed are played back to back in one worker, as `tools/rehearsal_test.py` does. Which goes first alternates by seed.
- Reported: boxes a game and an hour, Gold win rate, runs and hours, stickers by joker, how often a needed joker came up, how often a swap won; and all of it for 1 to 3 open and 4 to 10 open apart.
- **The rule plays the sticker step at 10 or fewer open if it ticks more boxes an hour.** It is called better only if the 95% interval of the paired difference in boxes a game is above 0.
- Checked from the game's source before the test: the chance that one look at the shop shows DNA. Expected about 0.36%: 2 cards, 20 of 28 a joker, 5% of those Rare, 1 of 20 Rare jokers.

**Predictions**
- P1: the rule ticks more boxes an hour, and the 95% interval of the paired difference in boxes a game is above 0: 85%.
- P2: at least twice the boxes an hour: 75%.
- P3: the Gold win rate falls by less than 1 point: 75%.

chud's task file had P1 at 75% and P2 at 50%, over all real lists. Claude changed them, before any code or data here, when the test was narrowed to 10 or fewer open.

**Already seen, so not predictions**
- Tried in the cloud (exploratory): 39 of copy c12's saved runs that reached the last shop, played on by this rule for DNA, Ceremonial Dagger, Troubadour, Baron and Turtle Bean. 2 stickers; as played, 0 (about 0.13 expected at c12's own rate). Wins 26 against 27.
  A needed joker came up in 3 of the 39, with 1.8 rerolls a run. Two swaps had rehearsed chances of 0.95 and 0.60 and both won; one had 0 and wasn't made. Two stickers are far too few for a rate.
- An earlier try bought Ceremonial Dagger, won, and had sold it before the end.

**Limits**
- Games on drawn lists, not whole saves. A run that never reaches the last shop is the same in both arms.
- P2 and P3 are decided on the measured value, with no interval.
- Seconds are wall-clock on a laptop that may be running the untouched replay; back to back, both arms carry the same load.

## Added 2026-12-23, before last-shop is run: the odds from the game's source, the measured time, and how the predictions are decided

Claude's, reviewed by chud. The design, the predictions and their odds stand as registered above; the form was committed before the timing.

**DNA in one look at the shop** (`tools/shop_odds.py`): **0.357%,** as expected (0.36%). From the game's code: 2 cards a look, 20 of 28 a joker, 5% of those Rare, 20 Rare jokers in the pool. The game's own reroll pressed 100,000 times showed it in 383 looks:
0.383% (95% 0.345 to 0.421), which agrees. Blue Deck at Gold, first shop, nothing held.

**Time** (300 pairs on other seeds, seed name last-shop-timing, 10 workers beside the untouched replay): **4.44 s a game with `Stake` alone, 5.00 s with the rule.** So 10,000 pairs take about 2.6 h, and a few minutes of checks. The extra time is in few games: one took
97 s, two others 33 and 40 s.

**Already seen in those 300 pairs, so not predictions.** 45 reached the last shop, with 176 rerolls by the rule. A needed joker came up in 3; one swap was made, and it won its sticker (The Family). Boxes: 1 with the rule, 0 without. Gold wins: 29 with the rule, 32 without (4 lost, 1
gained; -1.0 points, 95% -2.5 to 0.5). That is far too few to say, but P3 is decided at -1 point, so it looks closer than its 75%. Nothing is changed for it. The two arms played every game that didn't reach the last shop move for move alike.

**Decided by** (`experiments/last-shop.toml`): P1 `all.per_hour_diff > 0` and `all.boxes_low95 > 0`; P2 `all.per_hour_ratio >= 2`; P3 `all.won_points_diff > -1`. The rule's numbers for 1 to 3 and 4 to 10 open are under `open_1_3` and `open_4_10`.

**Built as registered, with three details:**
- With no free slot and nothing to sell that makes room, it doesn't reroll: nothing could be bought.
- The rerolls of case 2 don't count toward the 8 rehearsed ones of case 3.
- 10 workers, not 12, because the untouched replay may still be running.
The checks (`tests/last_shop_check.py`) failed in 22 places with the rule switched off and pass with it. The destroyed joker they play is Mr. Bones, gone at a win; no Ceremonial Dagger case was among the saved runs looked at.

## Added 2026-12-23, after chud's 18:41 message (the win-counts task): when a Gold win would tick no box, make it tick one; the rule and its test, registered before the code

The aim is chud's: one fresh save taken to C+++ as fast as it goes, played by the fixed bot from run 1. The rule is Claude's, reviewed by chud. W1 to W4 are Claude's; chud gave none. No training. It replaces the one-chooser task (not built).

**Why.** A Gold win ticks the deck's Gold box if it is open, and a sticker for every missing joker held. In the sticker step the deck boxes are done, so a win that holds no missing joker ticks nothing. That is nearly every add7 win in the tail: DNA was on sale in 42 of 430 of copy
c12's runs, was bought 4 times, and was sold all 4 times. Keeping the build for such a win is worth nothing.

**The rule** (`train/counts.py`, a chooser around `goals.Stake`; reward 4, packs 0.25). In a deck run at Gold with the deck's Gold box ticked and no missing joker held:
1. *Shop, any ante, a missing joker on sale:* buy it. If it can't be bought as things stand, first sell the joker `Stake` ranks highest among the sales that make the buy possible. With several missing jokers that can be bought, the one `Stake` ranks highest, ties by shop position. If no sale makes it
   possible, `Stake`'s own move (in the last shop: 3).
2. *Buffoon pack open, a missing joker in it:* pick it, the same way.
3. *The shop before the ante 8 boss, none held after 1:* reroll while the money left after it plus the best qualifying sale still pays for the cheapest missing joker the game's pool can deal now (`shop_prices`). Each new shop goes back to 1. No cap on rerolls.
4. *From the moment one is held to the end of the run:* never sell a missing joker; `Stake`'s next best move instead (`Keeping`). One the game destroys is allowed, and then 1 to 3 are on again.

Everything else is `Stake`'s own move. No rehearsal, no copies, no new constants. Not chased: Legendaries, The Soul, Wraith, Judgement, packs bought to look.

**Checked from the game's source first**
- *A debuffed joker gets its sticker.* `win_game` calls `set_joker_win` (`misc_functions.lua`), which counts every card in `G.jokers.cards` whose `ability.set` is Joker. It never looks at `debuff`, and a debuff doesn't change `ability.set`. So a Perishable joker whose rounds have run out still ticks its box, and step 1 takes a Perishable one at any ante.
- *Eternal* (at Gold 30% of the jokers in shops and packs, if the joker can be): it can't be sold (`Card:can_sell_card`). A missing one is as good as any other. One already held that isn't missing is never a sale in steps 1 to 3, so with every slot Eternal the rule can't act.
- *Rental* (30%): it costs $1, sells for $1, and takes $3 at the end of each round, also below $0. So step 1 gets it for $1. `shop_prices` gives prices without Rental or an edition, so step 3 stops when only a Rental one could still be paid for. That is as designed, not an oversight.

**Details fixed here**
- With a slot free but too little money, a sale may pay for the joker too (the task names the sale only for "no room"). Step 3's money test counts on such a sale.
- Two sales give less than `sales_now` says, so they are corrected: Credit Card's takes its $20 of credit with it, and that of an Invisible Joker that is ready puts a copy of another joker in the slot.
- Step 3 acts as soon as the last shop opens, before `Stake` spends the money. Once a missing joker is held or the money test fails, `Stake` plays the shop.
- A held missing Legendary counts: the win ticks its box, so 1 to 3 are off and it isn't sold. If only Legendaries are missing the rule is off altogether, 4 included, as the task says.
- With the deck's Gold box open, or after the win in Endless Mode, the rule is off, 4 included.
- If the Big Blind is skipped, the shop after the Small Blind was the last one and nothing told so at the time; step 3 doesn't run there.

**Checks, each failing before its change and passing after** (`tests/counts_check.py`, launch check `win-counts`), on saved runs and constructed cases:
- deck's Gold box open: `Stake`'s moves exactly; only Legendaries missing: `Stake`'s moves exactly;
- a missing joker held: `Stake`'s moves, except that none is sold;
- none held, one on sale, slots full, money enough with a sale: it sells `Stake`'s highest-ranked qualifying joker and buys it; not enough money: `Stake`'s move;
- last shop, none held: rerolls past 8 while the money test holds, and stops when it doesn't;
- no copy of the game is made, ever; runs replay move for move;
- a debuffed Perishable joker held at a Gold win gets its sticker.

**The test, win-counts** (`experiments/win-counts.toml`)
- New seeds (seed name win-counts), each with a real list drawn by hours (every count open), Blue at Gold, temperature 0, add7. Two arms: `Stake` alone, the best on record, and `Stake` with the rule. Both arms of a seed back to back in one worker, the first arm alternating.
- **Score of a game:** each box it ticked, priced at the hours the 12 copies spent per sticker at that game's number of open jokers (`train/copy_lists.json`), minus the game's hours. Neighbouring counts are pooled from 1 upward until a price rests on at least 10 stickers; what is left over at the top joins the last pool. Paired by seed.
- 2,000 pairs, then sized as stickers-test is, with the score's spread in place of the boxes': the pairs at which the test's own hours equal what it can still miss of a save's 16.8 sticker hours, that miss being the interval's half width over what `Stake`'s boxes are worth a game.
- **It passes if the 95% interval of the paired score is above 0;** then it plays the sticker step of the fresh save. Otherwise `Stake` does.
- *Estimated sticker-step hours of an arm:* the copies' hours at each pooled count, a copy's mean, times `Stake`'s boxes an hour there over the arm's. For this the pools are joined further, the same way, until each arm has at least 10 boxes in them, since a pool where an arm ticked nothing has no ratio.
- Reported: the score; boxes a game and an hour for 1-3, 4-10, 11-30 and 31+ open; those hours; seconds a game; Gold wins; how often the rule took a joker, at which ante, and how often that run won; rerolls in the last shop; stickers by joker.

**Predictions**
- W1: it passes: 75%.
- W2: with 1 to 10 jokers open, at least twice the boxes an hour of add7 with `Stake`: 60%.
- W3: its estimated sticker-step hours are at most half of add7 with `Stake`'s: 40%.
- W4: with 31 or more open, the 95% interval of the paired score covers 0: 70%.

**Decided by:** W1 `all.score_low95 > 0`; W2 `open_1_10.per_hour_ratio >= 2`; W3 `sticker_hours.ratio <= 0.5`, in the form as its opposite at 60%, since the form takes 50% and up; W4 `open_31_up.score_low95 <= 0` and `open_31_up.score_high95 >= 0`.

**Already seen, so not predictions**
- The prices: 2.7 h a sticker at 1 or 2 open, 1.0 h at 3, 0.13 h at 10, about 0.01 h at 100 (1,322 stickers in 121.6 h of the copies' sticker play). A third of those hours were at 1 or 2 open.
- add7 with `Stake` ticked about 0.012 boxes a game on real lists.
- last-shop, the test of the rule this one replaces, is being run while this is written. Its results haven't been looked at.

**Limits**
- Games on drawn lists, not whole saves. A run where the rule never acts is the same in both arms.
- The number of pairs is set from the first 2,000, which stay in the test, and the interval isn't corrected for that.
- W2 and W3 are decided on the measured value, with no interval. The prices are the copies' own, from 10 to 29 stickers each.
- Seconds are wall-clock; back to back, both arms carry the same load. The copies' hours were measured under their own load.

## Added 2026-12-23, before win-counts is run: what was built, the measured time, and a smoke

Claude's, reviewed by chud. The design, the predictions and their odds stand as registered. Built as registered (`train/counts.py`, `tools/counts_test.py`, `experiments/win-counts.toml`).

- `goals.Stake` gives its ranking as a function of its own now (`Stake.scores`); its moves are unchanged: a saved run of c12 plays move for move as it did, up to where the rule acts.
- **Checks** (`tests/counts_check.py`): 13 fail with the rule switched off, all pass with it. In run 9148 the last shop, $203 and up, took 16 rerolls, and the run replays.
- **Time** (16 pairs on other seeds, seed name win-counts-smoke, 2 workers beside the untouched replay and last-shop): **5.6 s a game with `Stake`, 5.2 s with the rule.** The first 2,000 pairs with 10 workers: about 36 minutes.
- **Size.** Worked out from the copies' prices, not measured: if `Stake` breaks even and the rule ticks twice its boxes, about 32,000 pairs, 9 to 10 hours. The first 2,000 pairs hold about 24 of `Stake`'s boxes, so the size they give can land well to either side of that.

**Already seen in those 16 pairs, so not predictions.** `Stake` won 3 and ticked 1 box; the rule won 1 and ticked 1 (Ceremonial Dagger, after 7 rerolls in the last shop). The rule took a joker in 10 games, in ante 1 or 2 in 8 of them, and 1 of the 10 won, 3 with `Stake` alone. Far too few
to say, but it shows where the rule could lose: it takes a missing joker as early as it can and never sells it, and the build pays for that.

## Results 2026-12-23: win-counts was stopped by chud, partial: W1, W2 and W4 hit, W3 missed; the rule plays the fresh save

**A stopped test.** chud stopped it at 2,284 of the 84,621 pairs its sizing rule asked for (33.4 h). It didn't end by its own rule, and `experiment.py score` was never run. The numbers below are `tools/counts_test.py`'s own `results()` on the 2,284 pairs in `games.jsonl` (4,568 games, 9.05 h of play, 0
errors), run again for this section. The interval isn't corrected for stopping early.

| | Decided by | Measured | |
|---|---|---|---|
| W1 (75%) | `all.score_low95 > 0` | paired score +0.0202 h a game, 95% 0.0119 to 0.0286 | hit |
| W2 (60%) | `open_1_10.per_hour_ratio >= 2` | 18.3: 36 boxes against 2 | hit |
| W3 (at most half: 40%) | `sticker_hours.ratio > 0.5`, the form's opposite at 60% | 0.33 | the form's W3 missed (at most half came true) |
| W4 (70%) | 31+ open: the interval covers 0 | -0.0012 to 0.0004 | hit |

| Open jokers | Pairs | Boxes, `Stake` / rule | Boxes an hour, `Stake` / rule | Gold wins, `Stake` / rule |
|---|---|---|---|---|
| 1-3 | 945 | 0 / 18 | 0 / 9.4 | 108 / 70 |
| 4-10 | 601 | 2 / 18 | 1.6 / 15.0 | 75 / 32 |
| 11-30 | 394 | 0 / 16 | 0 / 21.5 | 37 / 17 |
| 31+ | 344 | 19 / 8 | 26.7 / 14.4 | 28 / 5 |
| all | 2,284 | 21 / 60 | 4.5 / 13.6 | 248 / 124 |

- **W3's ratio misleads.** With 21 `Stake` boxes in all, its pooling joined every count into one pool (1 to 111 open). 19 of those 21 boxes were at 31+ open, so the ratio mixes the rule's loss there with its gain in the tail.
- **At 31 or more open the rule is probably slower:** 0.54 times the boxes an hour, on 19 boxes against 8. The paired difference in boxes a game is -0.032 (95% -0.067 to 0.003). W4 hits because a box there is worth little time.
- **The rule plays the fresh save's Gold runs** (chud), at every number open, as its test was registered.

## Added 2026-12-23, after chud's messages (the fresh-save task): fresh-save, one new save from run 1 to C+++, registered before its data

The project's deliverable. The aim (one save from a new profile to 100% of the game, as fast as it goes, counted in runs and hours) and the order are chud's; the settings are Claude's, reviewed by chud. F1 to F4 are Claude's; chud gave none. No training.

**What plays**
- `tools/play_save.py` from a new profile, by the merged order (`train/savelist.py` ORDER) to all 525 boxes: climb, locks, Gold on every deck, challenges, Jokerless, the collection, stickers on Blue at Gold.
- add7 (`runs/v7xs-add7/best.pt`) at temperature 0. Jokerless with v7xs-jokerless best.pt at temperature 0 without the shop search, as the resumed cplus3 saves did.
- `--win-counts` from run 1. The rule acts only in a Gold run on a deck whose Gold box is ticked, so in this order in the sticker step; the Gold step is `goals.Stake` (reward 4, packs 0.25).
- Not `--last-shop` or `--rehearse`: `train/counts.py` spends the last shop itself.
- One save, `saves/fresh/fresh-001.jsonl`. Seeds as `play_save.py` deals them, from the file's name and the run's number. No run is chosen, skipped or replayed by its outcome. A stopped save replays its file and goes on.

**Added to `tools/play_save.py` for it; none of it changes a move**
- Each run records the git commit it was played with, and whether the code differed from it. A fix made mid-save shows in the proof, run by run.
- The rule's code is read when the program starts, not at the first Gold run, so a pull while it plays can't mix two commits.
- A last line cut off by a crash is dropped before the replay. That run is dealt the same seed again.
- A line every 100 runs, and DONE with the game's own profile bar.

**F2 to F4 were set again after win-counts, before the save starts.** The copies' mean sticker hours are 4.23 at 1-3 open, 2.57 at 4-10, 1.77 at 11-30 and 1.55 at 31+, and they ticked 0.5, 2.7, 11 and 52 stickers an hour there. The rule ticked 9.4, 15.0, 21.5 and 14.4 boxes an hour in the test:

| Open | Stickers to earn | Hours at the rule's rate |
|---|---|---|
| 1-3 | 3 | 0.3 |
| 4-10 | 7 | 0.5 |
| 11-30 | 20 | 0.9 |
| 31+ | about 80 | 2.9 (the copies' 1.55 h over 0.54) to 5.6 (80 over 14.4) |

- That is about 5 to 7 h. Simulated joker by joker from the copies' own rates (as the 16.8 h was), with the rule's gain on all but the Legendaries, which it doesn't chase: mean 8 h, 10 to 14 h if the gain is much smaller than measured.
- The steps before: about 2.8 h (climb 0.5, locks 0.3, Gold 0.3, challenges 0.3, Jokerless 1.3, the collection 0.1). **So about 11 h in all, likely 8 to 17.** The task file's 20 h was for `Stake`.
- **The tail estimate rests on 52 of the rule's boxes** (30 or fewer open), and on drawn lists, not a save.
- Runs: about 4,300 in the sticker step at the rule's boxes a game, and about 5,500 before it, of which Jokerless 2,200 to 3,400 (5 wins in 10,986 on the saves, 7 in 30,000 in jokerless-temp). Close to c08's 10,487, so F4 is even.

**Predictions**
- F1: the save reaches C+++, every box ticked, with 0 mismatches when replayed on the untouched game: 90%.
- F2: under 20 h of play: 75% (45% in the task file).
- F3: under 30 h of play: 85% (as in the task file; F1 bounds it).
- F4: fewer runs than c08's 10,487: 50% (30% in the task file).

**Decided by:** F1 `train/verify_games.py --save --full` on the whole file printing SAVE 100% PROVEN, and the profile bar at 340, 120, 1,200 and 20; F2 and F3 the sum of the runs' `seconds`; F4 the number of lines. A save that doesn't finish misses all four.

**Already seen, so not predictions**
- c08: 10,487 runs and 18.6 h; c07: 11,563 and 19.4 h: the best 2 of 12 copies forked from one save, whose 2,166 first runs came from the old order.
- The win-counts numbers above.

**Limits**
- One save, one seed stream: it shows that it can be done and what it took once, not what a save takes on average.
- Hours are per-run seconds added up, on chud's laptop. Any hours spent beside other work are reported apart; they make the total an upper bound for this code. The moves, and so the number of runs, don't depend on load.
- The merged order has never played a whole save.

## Added 2026-12-23, before fresh-save is run: what was built, and the smoke

Claude's, reviewed by chud. The design, the predictions and their odds stand as registered above.

**Built** as registered (`tools/play_save.py`), and two things for the proof and the smoke:
- `train/verify_games.py --save` also prints whether all 525 boxes are ticked (Completionist+++) and the game's own profile bar. Its SAVE 100% line counts decks, jokers and challenges only, not the collection, so F1 is decided by the new line and the bar.
- `tests/step_smoke.py` plays one step of the order through the real `play_save.py` from a saved profile, with the save's own settings, then replays the runs on the same starting profile.

**The smoke** (at most 2 processes, on the committed code). Every step 0 mismatches when replayed, the same boxes open after it, and the right weights:

| Step | Starting profile | Runs |
|---|---|---|
| climb | a new profile | 4, all won; replayed with the game's code untouched |
| locks | cplus2u (891 runs) and cpp3-006 (2,166 runs) | 2 and 2 |
| gold | cpp3-006 with Red Deck's Gold win taken off | 2 |
| challenges | cplus2u | 2, one won |
| Jokerless | cpp3-006 with its Jokerless win taken off; v7xs-jokerless | 2 |
| collection | cpp3-006, 31 open | 1 |
| stickers | cpp3-006 (111 jokers open) and copy c09 (2 open) | 3 and 3; the rule took, sold, rerolled and kept |

- Two starting profiles had one win taken off, because no recorded profile stands exactly at those steps. Rebuilding one from a save's first 358 runs was stopped at its time limit (5 minutes).
- For the steps after locks on these profiles, the steps before counted as having had their turn, so **the order's own passage from one step to the next, on one save, is still untried.**
- A new save whose last line was cut off, started again, dropped it and played the same run.
- Too few runs to say anything about rates; none is used.

## Added 2026-12-24, after chud's 08:53 message (fresh-save, mid-save): a step whose open boxes are all locked yields its turn, registered before the code

Claude's, reviewed by chud. **What happened** (`fresh-save/run.log`, read at 08:53): 522 of 525 at run 25,500 and 11.87 h. Open: Jokerless, one collection
box and one sticker, Seeing Double. The last sticker before it was Perkeo at run 12,481, 4.47 h; since then about 13,000 runs and 7.4 h of sticker play ticked
nothing. **Seeing Double is still locked** (its program, four 7 of Clubs on Erratic, had its 0.03-minute turn: 46 deals, each given up), so no run can ever
offer it. The sticker step keeps its turn (16.8 h) all the same, and the next round, where the lock gets another turn, comes only after it: about 7 h more.

**The issue:** the turns were made so that a box that can't be had hides no other (the 12-23 order), but a step can't tell an open box from one the game has
locked. A locked joker can't be held at a win, nor met for the collection.

**The change:** `stickers` and `collection` leave out every key the profile still marks locked; a step with nothing else open yields, as a finished one does,
so the order goes on to the next round (the lock's program again, Jokerless, the collection) and comes back to the stickers when it opens. No number is added.
Nothing changes while every open box is unlocked, so the runs already played replay as they were. The save goes on from its file with this code; each run
records its commit, so the change shows in the proof run by run. The 7.4 h stay in the save's hours.

**Check** (`tests/savelist_check.py`, part O, fails before and passes after): with only Seeing Double open and locked, and its lock's turn spent, the order
names the lock again in round 2, not the stickers; with it unlocked, the stickers.

## Added 2026-12-24, after chud's messages (the lock-turns task): the order knows what each box needs, and fresh-002 from run 1, registered before its code and data

Claude's design; the call to restart is chud's, who also named the failure. It corrects the order registered on 2026-12-23 and widens this morning's
locked-yields section.

**What failed in fresh-001** (stopped by chud at 522 of 525: 25,653 runs, 11.97 h of play; read from its file and log, nothing replayed)
- Seeing Double's lock program (four 7 of Clubs on Erratic) had a turn of 0.03 minutes, the copies' mean. Runs 548 to 593: 44 deals given up, 2 accepted
  (553, 575), both lost at ante 1. It never opened. Every other lock opened in its turn, but Petroglyph, which opened later inside Stuntman's program.
- Its collection box and its sticker could then never be had, and the order didn't know it. Runs 12,482 to 25,653, 7.4 h, ticked nothing.
- By fresh-save's own terms a save that doesn't finish misses F1 to F4: **fresh-001 misses all four.**
- Not a failure: Jokerless, 0 wins in 5,825 games (1.4 expected at 7 in 30,000; none has a chance of 26%).

**The issue:** turns exist so that a box nothing else needs can't hide the rest. A lock is the opposite: other boxes need it. A search without memory that is
stopped at its mean time falls short about 37% of the time (e^-1), and what needed it goes to the end of the save.

**The rule** (`train/savelist.py`; one `needs` function, read from the game's state):
1. A locked card's collection box and sticker need its lock. A sticker needs Blue's Gold win. A Gold deck needs its deck and stake open. A challenge the menu
   doesn't offer yet needs a win in one that it does (each new win opens the next).
2. A box is playable only when what it needs is done. This replaces `playable` of the locked-yields section.
3. Inside a step, what an open box still needs goes first, and has no turn. Once only boxes that nothing needs are left, the step's turn holds as before,
   counted over the whole step. So a lock runs until it opens and Blue goes first at Gold; another hard deck still yields at 0.53 h, Jokerless at 1.3 h.
   No number is added, and the locks' turns are gone.

**Two readings of it, said here because they aren't forced:**
- "Needs its lock" holds for a lock that a program opens. The other locks open in ordinary play: the career counts, and the Legendaries, which the game
  unlocks as they are picked up (card.lua) and deals while locked. If they counted as a need, a save with only such a box left would have nothing to play and stop.
- The game lets Blue be played at Gold after the climb, without its Gold win. The win is made a need because the win-counts rule acts only on a deck
  whose Gold box is ticked, and the stickers are all played on Blue.

**On fresh-001 it would have changed** only this, from its lock runs: Seeing Double (after run 593) and Petroglyph (after run 630) play on. The Gold step
plays Blue first (its win came at run 1,274, inside the step's 0.29 h). The 19 challenges took 0.06 h, inside their turn.

**Resuming without the replay** (`tools/play_save.py`): after each run the profile is written beside the save, with the number of runs and a hash of the file up
to there. A start loads it if the hash matches the file and replays only the runs after it; otherwise it replays everything, as now. It changes no move. The
proof stays the full replay of the whole file at the end.

**The save:** `saves/fresh/fresh-002.jsonl`, a new profile from run 1, because fresh-001's hours carry the 7.4 h. Everything else as registered for fresh-save on
2026-12-23: add7 at temperature 0, `--win-counts`, v7xs-jokerless in Jokerless, seeds from the file's name and the run's number.

**Predictions** (Claude's; chud gave none; the same questions, decided the same way)
- G1: fresh-002 reaches C+++, every box ticked, with 0 mismatches when replayed on the untouched game: 90%.
- G2: under 20 h of play: 88%.
- G3: under 30 h of play: 89%.
- G4: fewer runs than c08's 10,487: 55%.

**Already seen:** fresh-001 had all but its last 3 boxes at run 12,481 and 4.47 h, of which 5,825 runs and 1.3 h were Jokerless. The odds rest on that.

**Checks**, each failing on main and passing on the branch (`tests/savelist_check.py`): a lock past its old turn still gets the next run; a box whose need isn't
met isn't offered; a needed box goes first in its step; a step whose open boxes nothing needs yields at its turn. For the snapshot: restored at fresh-001's step
changes (runs 336, 778, 1,605, 1,789), the next 20 runs are the same as without it; snapshot, restore, snapshot gives the same bytes; one run more in the file than in
the snapshot is replayed alone.

## Added 2026-12-24, before fresh-002 is run: what was built for the lock-turns task, and its checks

Claude's, reviewed by chud. The rule, the predictions and their odds stand as registered above.

**Built** as registered. `needs`, `next_run` and the steps are in `train/savelist.py`; `playable` and `LOCK_TURNS` are gone. The snapshot is `saves.write_snapshot`
and `saves.resume` (`H.kept` and `H.put_kept` in `harness/boot.lua`).

**The order's checks** (`tests/savelist_check.py`, new part N): all pass on the branch. Of its 11, 7 fail on main. The other 4 pass on both, because they hold what
stays as it was: a step whose open boxes nothing needs yields at its turn (Gold, a challenge, Jokerless), and Blue isn't first when no sticker is open. So
"each failing on main" above was wrong for that one check.
- Two of the 7 are a stop in main's order that fresh-001 didn't reach: with only a Legendary, or a joker a career count unlocks, open and still locked,
  it had nothing to play and would have ended the save.
- The locked-yields check still passes with one change: the lock is named in round 1, not in round 2, since it no longer uses up a turn.
- Two older checks assumed the locks' turns, or an impossible Blue; they now test the locks opening one after another, and an impossible Black Deck.

**The snapshot's checks** (`tests/snapshot_check.py`): pass on the fixture `ghost_dropped.jsonl` at runs 4 and 13, where Ghost Deck is locked but missing from the game's
unlock list, and at run 2 of fresh-001. The next 2 or 3 runs are move for move the same, and so is the profile after them, byte for byte.
- The first version differed: Lua walked the restored profile table in another order, and the menu checks the career counts in that order. The snapshot now
  keeps the order and the check compares it.
- **Not yet run: the registered check at fresh-001's runs 336, 778, 1,605 and 1,789, 20 runs each**, about 20 minutes, so chud's. `fresh-save/run.sh` runs it before
  the save's first run and doesn't start the save unless it passes. There Seeing Double's lock counts as open on both sides, or its program would be
  every run played.
- A snapshot costs 4.7 ms a run (median of 30, 34 KB, c10's profile), about 2 minutes over a save of 25,000 runs. It isn't in the runs' seconds.

## Added 2026-12-24, after chud's messages (the priced task): one price for every missing joker in a Gold run, and fresh-003 from run 1, registered before its code and data

The aim (one fresh save to C+++, 525 boxes, as fast as it goes, in runs and hours) and the call to restart are chud's; the design and the odds are Claude's,
reviewed by chud. It replaces `goals.Stake`'s flat bonus and the win-counts rule (`train/counts.py`) in Gold deck runs. No training.

**What's wrong** (read from the record; nothing replayed). `Stake` pays 4 for any missing joker, and the rule, when a win would tick nothing, takes the first one on
sale at any ante and never sells it. Both price every box the same.
- The win-counts test by jokers open, Gold wins `Stake` / rule and boxes: 1-10 open 11.8% / 6.6%, 2 / 36; 11-30 9.4% / 4.3%, 0 / 16; **31-70 10.7% / 1.4%, 13 / 3**;
  71+ 3.8% / 1.5%, 6 / 5. Its priced score passed because it weighted the tail.
- fresh-002's sticker step, runs 2,354 to 4,530 (110 to 75 missing): 18 Gold wins in 2,183 (0.82%), 37 boxes, about 60 runs a box. fresh-001's first 30 sticker
  boxes: about 1.1%; its last stretch, after the rule stopped firing: 12.5% over 13,172 runs.
- What caps a save, from the 12 copies: DNA and Troubadour (10 Gold wins each), Baron (13). 9 of the 12 copies ended missing one of these three.

**The issue:** the price of a box doesn't depend on how long its joker would otherwise take, and the wins lost by taking it aren't priced at all. The save ends
when its slowest joker is done, so a common joker's box is worth almost nothing while rarer ones are open.

**The change** (`train/priced.py`; `--priced` in `tools/play_save.py`): one formula at every shop and pack decision of a Gold deck run.
1. **Rates.** r_k = (w_k + 0.5) / n: w_k the copies' Gold wins holding k (`joker_usage[k].wins[8]`, cpp3-006's own counts taken off each copy's), n their Gold
   deck runs. **n = 110,693, 13,206 of them won**, every joker at least 10. Fixed for the save. Not the save being played (its forced takes would lower a price because it was
   forced), nor fresh-001 (no snapshot holds its profile).
2. **Value of a box**, in runs: v_k = E[T(S)] - E[T(S without k)], S the open jokers, E[T(S)] = the integral over t of 1 - prod over S of (1 - exp(-r_k t)). The waits are taken as
   independent, but one win ticks several, so it is an approximation. The rates are add7's under `Stake`; the takes will raise the rare ones', so v is a one-step
   improvement, not the optimum. Legendaries are in S; they are never bought or looked for. The Soul in an open pack counts as a take worth the mean v of the
   Legendaries it can still make (0 for a ticked one).
3. **The choice.** add7's own move (not `Stake`'s) unless a deviation pays: taking a missing joker, with a sale if needed; keeping one add7 would sell; or a last-shop reroll. At
   ante a it pays when (p(a) / p0(a)) x (v_k + V) > V. V = the values of the missing jokers held + v_nat, the boxes a win ticks on its own: sum over the other open jokers of
   v_j x q_j, q_j the share of add7's Gold wins that hold j (the copies' wins and the `Stake` arm's wins on lists with j open). While the deck's Gold box is open, V also holds
   1 / p_deck.
   - V leaves out k itself on both sides, so with one joker missing and the deck done V = 0, and it is taken and kept at any ante.
   - If add7's own move takes or loses a missing joker, the right side counts it. Several candidates: the largest gain. A sale that loses a missing joker costs its value;
     among sales that gain the same, add7's own ranking decides.
   - The last shop, holding nothing that passes: reroll while some k in the shop's pool would pass at ante 8 and the money, after the reroll and the best qualifying sale, pays for it.
4. Hands, discards and blinds are add7's. Challenges and Jokerless don't change. No copy of the game, no new constant.
5. A Perishable joker that is debuffed at the win still gets its sticker (`set_joker_win` in the game's `misc_functions.lua` has no such test; `tests/counts_check.py` shows it), so
   Perishable ones are priced like the rest.

**The win rates by ante**, from `experiments/win-counts/games.jsonl` (2,284 pairs, same seeds and code). p0: the `Stake` arm's wins among games that reached the ante. p: the rule
arm's wins among games whose first forced take (`moves`, why "take", own false) was there, the keeps after it included. Neighbouring antes are pooled until
10 wins, p0 weighted by the forced games at each ante. Both are conditional on reaching the ante, so the deck's own rate cancels and one table serves every deck.

| Ante | p0 | forced, won / games | pooled p0 / p | v_k must exceed |
|---|---|---|---|---|
| 1, 2 | 10.9%, 11.4% | 8 / 361, 6 / 178 | 4.26 | 3.26 V |
| 3, 4, 5 | 12.9%, 15.2%, 18.7% | 6 / 129, 3 / 109, 8 / 80 | 2.84 | 1.84 V |
| 6, 7, 8 | 26.8%, 42.1%, 57.0% | 4 / 34, 3 / 22, 5 / 15 | 2.24 | 1.24 V |

**The decks' Gold boxes:** p_deck = 14 / the Gold runs up to and including the first Gold win, over 14 saves (the 12 cplus3 saves, fresh-001 and fresh-002). Runs a win: Yellow 9.3, Green 11.3,
Zodiac 12.1, Checkered 15.6, Ghost 15.6, Blue 18.9, Magic 21.3, Abandoned 25.4, Plasma 25.4, Red 25.6, Nebula 25.9, Erratic 35.4, Anaglyph 38.5, Painted 56.0, Black 108.7.

**The values on fresh-002 at run 4,951** (57 open), against the table computed in chat with n = 123,448 (all the copies' runs): the same to the run. DNA and Troubadour 1,677,
Baron 754, Pareidolia and Perkeo 369, Burnt and Turtle Bean 295, Glass 58. E[T] 27,428 against 27,433. One difference: 15 jokers are under 1 run, not 20. With n = 110,693 every
value is 0.897 times that: E[T] 24,594, DNA 1,504, Baron 676, Glass 52.

**w_k, the copies' Gold wins holding each joker** (wins: jokers):

10: dna, troubadour; 12: ceremonial, madness; 13: baron; 16: pareidolia, perkeo; 17: burnt, turtle_bean; 18: diet_cola, family, invisible, ticket; 19: hack,
smeared, vagabond; 20: tribe; 21: devious, idol, order, seance, selzer, triboulet; 22: hit_the_road, luchador, trio; 23: ring_master; 25: glass; 26: trading;
27: bloodstone, droll, erosion, merry_andy; 28: matador, sixth_sense; 29: campfire, crafty; 30: ancient, four_fingers, stencil, throwback; 33: dusk, mail,
mime, superposition, yorick; 35: faceless; 36: 8_ball, crazy, shortcut; 37: caino, greedy_joker, midas_mask; 38: credit_card, zany; 39: sock_and_buskin; 41:
oops, wily; 45: satellite, wee; 48: scholar, stone; 49: castle, drunkard; 55: juggler; 61: todo_list; 62: hiker, photograph; 64: loyalty_card, onyx_agate; 65:
arrowhead, gluttenous_joker; 67: wrathful_joker; 68: popcorn; 69: lusty_joker, obelisk; 71: fibonacci, rough_gem; 72: flower_pot; 74: hallucination, marble,
walkie_talkie; 75: astronomer; 76: reserved_parking; 77: red_card; 84: drivers_license; 88: mad; 90: lucky_cat; 96: ride_the_bus; 99: splash; 101: clever;
109: even_steven; 113: odd_todd; 126: hologram; 128: cartomancer, shoot_the_moon; 131: steel_joker; 137: gros_michel; 140: ice_cream; 146: chicot; 149:
scary_face; 150: joker, to_the_moon; 154: smiley; 162: certificate; 180: cloud_9; 185: business; 188: jolly; 207: hanging_chad; 236: banner; 250:
delayed_grat; 254: mystic_summit; 294: gift; 318: chaos; 339: misprint; 344: sly; 354: golden; 409: rocket; 411: runner; 417: riff_raff; 446: half; 469: egg;
627: space; 642: vampire; 893: trousers; 911: swashbuckler; 965: abstract; 1007: mr_bones; 1052: blue_joker; 1104: seeing_double; 1157: fortune_teller; 1197:
acrobat; 1219: bootstraps; 1228: brainstorm; 1312: raised_fist; 1493: square; 1696: bull; 1935: duo; 2088: blueprint; 2122: flash; 2244: stuntman; 2291:
baseball; 2500: cavendish; 2512: supernova; 2872: burglar; 3393: ramen; 3719: card_sharp; 4964: constellation; 5412: blackboard; 7305: green_joker

**The save:** `saves/fresh/fresh-003.jsonl`, a new profile from run 1. Everything else as registered for fresh-002: add7 at temperature 0, v7xs-jokerless in Jokerless, the
lock-turns order, seeds from the file's name and the run's number. fresh-002 is stopped by chud; its file stays as the comparison.

**Predictions** (Claude's, from the chat, before this session; chud gave none)
- P1: fresh-003's Gold win rate in the sticker step while 31 or more jokers are open is at least 8% (fresh-002: 0.82%): 75%.
- P2: its runs per sticker box at 31 or more open are under half of fresh-002's at the same counts: 70%.
- P3: its sticker step takes fewer runs than fresh-001's productive sticker runs (4,739 for 100 boxes): 55%.
- P4: it reaches 525 boxes in under 20 h of play: 45%.

**Decided by:** the save's own lines. Jokers open before a run = 150 less the `new_stickers` of the runs before it. P1: won / runs over the `stickers` runs with 31 or more open. P2: runs
over boxes ticked there, both saves over the counts both played. P3: the number of `stickers` runs, once all 150 are ticked. P4: the runs' `seconds`. A save that doesn't finish misses P3 and P4.

**Against P1, seen while writing this and before any code.** v_nat comes out at 8.1 runs from 150 open down to 51, because it is about 1 over add7's win rate. So at
antes 1 and 2 a joker passes from about 26 runs up, and 24 to 29 open jokers do at every count on fresh-002's path. If most runs meet one of them early, the table's own p
(2.6% at antes 1 and 2, 5.3% at 3 to 5) puts the win rate well under 8%. The formula takes that trade knowingly; P1 as worded doesn't. The odds stay as given.

**Limits**
- One table for every joker: a dead slot (Glass with no Glass Cards) costs more than the mean, a useful one less. Each pooled p rests on 12 to 17 wins.
- p was measured on the rule's forced games: it took whatever `Stake` ranked first, on Blue, and never sold it.
- Taking one joker now can close the slot to a rarer one later in the run; that isn't priced.
- No paired test (chud: no long ones when the record already gives the verdict): one save, read against fresh-001 and fresh-002 by open count.

**Checks** (`tests/priced_check.py`, launch check `priced`), each failing with the choice switched off or on the old rule: no deviation passing, add7's moves exactly; a rare joker open among
commons, the rare one is taken at ante 1 and the commons aren't; only commons on sale while a rare one is open, add7's moves; one missing joker left, V = 0, taken and kept at any
ante; a take that passes at ante 8 fails at ante 1 for the same v_k and V; E[T] within 1% of a Monte Carlo; no copy of the game; runs replay move for move.

## Added 2026-12-24, before fresh-003 is run: what was built for the priced task, its checks, and a smoke that speaks against P1

Claude's, reviewed by chud. The design, the predictions and their odds stand as registered above.

**Built** as registered: `train/priced.py`; `tools/prices.py`, which reads the counts from the work folder into `train/prices.json`; `--priced` in `tools/play_save.py`, refused
together with `--win-counts`, `--rehearse`, `--last-shop` or a temperature. `goals.Stake` and `train/counts.py` stay until after the save. Each deviation is in the run's line
(`search.priced`): ante, joker, add7's own move, v, V and the gain.

**One thing the registration left open.** When add7 would sell a missing joker worth keeping, it is kept first, and a take then has to pay by itself over add7's best move that
keeps it. The first version gave the take the kept joker's value as well, so with DNA held a worthless common came along whenever add7 wanted to sell DNA. Found by reading
the smoke's log before anything was committed; it has its own check now.

**Checks** (`tests/priced_check.py`, about a minute with 2 workers): all pass. With the choice switched off 15 fail; with the win-counts rule in its place 14 do. The ones that pass there too are
those where doing nothing, or what the old rule did, is right. The numbers (the table by ante, the values, E[T] against a million simulated saves) and the wiring
had nothing to fail against. `tests/counts_check.py` still passes.

**The smoke** (`tests/step_smoke.py`, through the real `play_save.py`): the Gold step on cpp3-006 with Black Deck's win taken off, 8 runs, and the stickers on copy c09 (2 open), 8 runs: 0 mismatches
when replayed, the same boxes open after.

**Already seen, so not predictions: 90 sticker runs from cpp3-006's profile (111 open), seeds of their own.**
- **4 Gold wins (4.4%, 95% 1.7 to 10.9), 6 boxes**, 2.0 s a run. 75 of the 90 runs took a joker add7 wouldn't have, 56 of them in ante 1 or 2.
- So P1 (8%) is now less likely than not, and the reason is the one given above: at V = 8 runs, about 28 of the 111 open jokers pass at ante 1, and most runs meet one.
- The boxes are nearly all ones the values ask for: Troubadour, Ceremonial Dagger twice (each run started from the profile as the one before left it, in two series),
  Pareidolia, Madness; and Runner. 6 boxes in 90 runs is 15 runs a box (fresh-002: about 60), on far too few to hold P2 to.
- 134 runs of the first version, with the fault above: 2 wins, 2 boxes.

## Added 2026-12-24, after chud's message (the priced task, before fresh-003): with only Legendaries open, look for The Soul, registered before its code

The design is chud's, reviewed by Claude; the reading of the game's source and the prediction are Claude's, reviewed by chud. The section above stands; this adds to it.

**Why.** fresh-002 sat at 524 of 525 on Perkeo alone. fresh-001 and fresh-002 put a Perkeo sticker at about 1 in 6,700 Gold runs. With only Legendaries open, V is about 0
(no missing joker held, none that a win holds anyway, the deck's box ticked), so priced's own gain, after / (p0 / p) - now with now about 0, says any chance of The Soul
pays. But `offers()` sees only jokers on sale, jokers in a Buffoon pack and The Soul once it is in an open pack: never a pack bought to look, never a blind skipped for a tag.

**First, from the game's source (1.0.1o): the Gold Stake steer doesn't happen on the harness's runs.** The steer is `generate_starting_seed` (functions/misc_functions.lua):
at stake 8, with some Legendaries Gold and some not, it draws seeds until `get_first_legendary` (the first draw of the `Joker4` pool) is one without a Gold sticker.
`Game:start_run` calls it only when no seed is given (`args.seed or ... or generate_starting_seed()`, game.lua). The harness always gives one: `tools/play_save.py` deals
each run's seed from its own stream (`rand_seed`), and `boot.lua`'s `H.start_run` passes it to `start_run`, then clears `G.GAME.seeded` in a save so the run counts. So on
a save's runs The Soul draws from the whole Legendary pool (`get_current_pool`: all five, less those held, unless Showman), ticked or not: with Perkeo the only one open
and no Legendary held, about 1 in 5. **So The Soul keeps the whole pool's mean** (as now: the mean of v over the pool, 0 for a ticked one), not the mean over the open ones.

**The change, only while every open box is a Legendary** (the jokers the chooser is given are all of rarity 4, and the deck's own Gold box is ticked). There V is about 0
and `ratio(ante)`, measured on forced joker takes, can't decide anything; pricing money earlier would need a measured $ to win-rate cost and is out of scope. New offers in
`offers()`, each worth P(Soul) x v(Soul), with v(Soul) the pool mean above and P(Soul) = 1 - 0.997^cards, and decided by the same gain as every other offer:
- **SHOP:** opening an Arcana or a Spectral pack, only where add7's own move is `end_shop`, with the money left (the move must be legal: `G.FUNCS.can_open`). After the
  pack the shop is add7's again, and at its next `end_shop` another pack can be bought while the money lasts. Before the shop's end, add7's moves are untouched.
- **BLIND_SELECT:** skipping the Small or Big Blind when the tag the skip gives (the Tag object in that blind's box, the one `G.FUNCS.skip_blind` adds) is a Charm Tag or an
  Ethereal Tag.
- **The Soul with no joker room:** the sale that frees a slot, as for jokers (add7's favourite among those that make room). This was already priced's; it is checked here
  as the end of the chain.

From the game's source, read live rather than copied: a pack's cards are its `ability.extra` (Arcana 3, Jumbo 5, Mega 5; Spectral 2, Jumbo 4, Mega 4), its price the shop
card's `cost` ($4, $6, $8 before vouchers); the Charm Tag opens a free Mega Arcana pack (`p_arcana_mega_1` or `_2`, 5 cards) and the Ethereal Tag a free Spectral pack
(`p_spectral_normal_1`, 2 cards), tag.lua. `create_card` rolls each Tarot or Spectral card of a pack for The Soul at 0.003 (`pseudorandom(...) > 0.997`), but only while
`c_soul` isn't banned and no Soul card exists (`used_jokers.c_soul` is set when one is made, cleared when it is removed) unless Showman is held: otherwise P(Soul) = 0.
- Limits, said now: the money a pack costs and the blind a skip gives up (its reward and its shop) are not priced, by chud's call above. In a Spectral card the Black Hole
  roll comes after The Soul's and replaces it 0.3% of the time; the formula leaves that out (P overstated by 0.3%). With an open Legendary held, now is its v and the
  hunt gives way (the gain prices the pack as a forced take): the cautious side.

**Checks** (`tests/priced_check.py`), each failing on the branch as it is: with only Legendaries open, at add7's `end_shop` it opens an affordable Arcana pack, skips for a
Charm Tag, and in the pack picks The Soul after a sale when no slot is free; with any non-Legendary open, no pack bought and no skip, add7's moves exactly; before the
shop's end, add7's own shop moves unchanged. A smoke through the real `tools/play_save.py` on a profile with only Legendaries open: 0 mismatches when replayed.

**Prediction (Claude's), P5:** with only Legendaries open, fresh-003 takes under 1,000 runs per Legendary sticker: **70%**. Decided by the save's `stickers` runs that
start with only Legendaries open: their number over the Legendary stickers they tick (none ticked counts as a miss once there are 1,000 such runs).

## Added 2026-12-24, before fresh-003 is run: what was built to look for The Soul, its checks and the smoke

Claude's, reviewed by chud. The design and P5 stand as registered just above.

**Built** as registered, in `train/priced.py`: `Priced.hunting` (the deck's box ticked and every open joker of rarity 4), `Priced.soul` (the pool's mean, as before), and in
`offers()` `open_pack i` at add7's `end_shop` and `skip_blind` for a Charm or an Ethereal Tag, each worth `soul_chance(cards)` x that mean. The Lua reads the shop pack's
`ability.extra` and `cost`, the Tag in the blind's box, and `create_card`'s own condition for rolling The Soul. A pack or a skip is made only with the money there is,
never with a sale for it. Each is noted in the run's line as `look`. `tests/step_smoke.py` takes `--only JOKERS`: every other joker and every deck given its Gold win first.

**Checks** (`tests/priced_check.py`, about 80 s with 2 workers): all pass. On the branch before this change, 6 fail: the pack at the shop's end, the pack open, The Soul in it
after a sale, the skips for Charm and for Ethereal, and packs opened in whole runs. The ones that pass there too are those where doing nothing is right: DNA or the deck's box
open, a dollar short, an Economy Tag, a Soul card already made, and add7's moves before the shop's end. In three whole runs of copy c12 with only Legendaries open: 3, 5 and 2
looks, each replaying move for move.

**The smoke** (`tests/step_smoke.py --only j_perkeo` on cpp3-006, the stickers step, through the real `play_save.py --priced`): 8 runs, 0 mismatches when replayed, the same
boxes open after. 19 looks: 9 packs at add7's end of the shop, 10 skips, V = 0 at each. One Gold win, with no Soul. Far too few runs to say anything about P5.

## Added 2026-12-24, after chud's message (the priced task, before fresh-003): fresh-003 deals its Gold seeds as the game does, with the Gold Stake's steer to a Legendary without a sticker, registered before its code

The design is chud's, reviewed by Claude. The section on The Soul above stands; this changes how fresh-003 deals its seeds and, under it, what The Soul is worth.

**Why.** The harness gives every run its seed, so `generate_starting_seed` never runs (above). A player who starts an unseeded run at Gold always gets it: at stake 8, with
some Legendaries Gold and some not, the game draws seeds until the first Legendary of the run (`get_first_legendary`, the first draw of the `Joker4` pool) is one without a
Gold sticker. Fresh-003 plays the game as such a player would.

**The change: `tools/play_save.py --gold-steer`, used by fresh-003 only.**
- At stake 8 the run's seed is dealt by `generate_starting_seed`'s own test, run in the game on the save's profile as it stands before the run: candidates are drawn one
  after another from the stream the save deals from now (`random.Random("save-<file name>-<run number>")`), and the first that passes is the run's. With no Legendary
  Gold, or all five, the test passes the first candidate, as the game's does. Stakes 1 to 7 and challenge runs take the first candidate, the seed they take now.
- The seed dealt is the run's `seed` in its line, with `steered` (how many candidates were drawn). A replay reads `seed` as it does now, so nothing in replay changes.
- Without the flag (fresh-001, fresh-002, the copies, the fixtures) seeds are dealt and replayed exactly as now. The flag refuses to go on with a save that has runs dealt
  without it, so fresh-002 can't be continued under it. `fresh-save/run.sh` passes it.
- Under the flag, `Priced.soul()` divides the open Legendaries' values in the pool by their number, not by the pool's size, while the run's first Legendary draw is still to
  come (`G.GAME.pseudorandom.Joker4` not yet made). After it, a second Soul in the same run isn't steered, and the whole pool's mean stands as before.
- Said now: the test uses `math.randomseed` (in `pseudorandom_element`) before the run, as the game's own does, and a replay doesn't run it; the smoke's replay checks this.

**Checks** (`tests/priced_check.py`): under the flag at stake 8 with only Perkeo open, each run's first Soul makes Perkeo (without it, about 1 in 5); stakes 1 to 7 under the
flag, and every stake without it, deal the seed `rand_seed` deals now, and every recorded seed of fresh-001 and fresh-002 is the one the unflagged deal gives; under the
flag The Soul is worth Perkeo's whole value with only Perkeo open. Replays: fresh-002 and copy c12 (their first runs, in this session), and a flagged smoke through the
real `play_save.py`, 0 mismatches.

**P5's note** (its odds stay 70%): fresh-003 now gets the steer, so with only Perkeo open its first Soul of each Gold run makes Perkeo, not 1 in 5. P5 is decided as
registered.

## Added 2026-12-24, before fresh-003 is run: what was built for the Gold Stake's steer, its checks and the replays

Claude's, reviewed by chud. The design and P5's note stand as registered just above.

**Built** as registered: `play_save.deal` (the seed of a run, and how many candidates were drawn) with `--gold-steer`, whose test is `generate_starting_seed`'s own, run in the
game on the save's profile (`H.steer_keeps`: the Legendaries split by a Gold sticker, then `get_first_legendary`). The run's line has `seed` and, under the flag, `steered`.
The flag refuses a save with runs dealt without it. `Priced(..., steered=)` from `sticker_pay`; `Priced.soul` takes the open Legendaries' mean while
`G.GAME.pseudorandom.Joker4` isn't made yet. `fresh-save/run.sh` passes `--gold-steer` and checks that main has it.

**Checks** (`tests/priced_check.py`, all pass): under the flag at Gold with only Perkeo open, the first Soul of each of 20 runs makes Perkeo (17 of them needed more than one
candidate); with the seeds dealt now, 3 of the same 20. With every Legendary Gold the first candidate is kept, as in the game. Stakes 1 to 7 under the flag and stakes 1 to
8 without it deal `rand_seed`'s seed, and every recorded seed of fresh-001 (25,653 runs) and of fresh-002 (8,068 so far) is the one the deal gives unflagged. The Soul with
only Perkeo open: Perkeo's whole value under the flag, a fifth without it or once the run's first Legendary is drawn. The flag reaches priced. On the branch before this
change the case fails (no `deal`); the seed checks are ones where nothing changing is what is checked.

**Replays** (in this session, 0 mismatches each): fresh-002's first 40 runs from a new profile; copy c12's first 40 from cpp3-006's profile (how the copies are replayed);
and a flagged smoke, `tests/step_smoke.py --only j_perkeo` on cpp3-006 through the real `play_save.py --priced --gold-steer`, 8 runs replayed, 20 looks. Replay code is
unchanged: it reads each run's `seed` as before.

## Results 2026-12-24: fresh-003 reaches C+++ from run 1: 7,365 runs, 2.88 h of play. P3 and P4 hit, P1 and P2 missed, P5 not decided

**The save:** `saves/fresh/fresh-003.jsonl`, played by commit e5bcd9c (#200) with `--priced --gold-steer`, add7 at temperature 0, v7xs-jokerless in Jokerless.
Ended on its own (`STOP: C+++: all 525 boxes of the list are ticked`). The game's own profile bar: collection 340/340, deck stakes 120/120, joker stickers
1,200/1,200, challenges 20/20, 100.0%. fresh-002 was stopped before it started; whatever else ran on the laptop isn't recorded. Last box: Glass Joker's sticker, run 7,365.
SHA-256 of the file, taken 2026-12-24 before any replay: `5718e452bda0112eb41791308a27fd37051c8ba64b627f9982c78294784db656`.

**Not proven yet.** As for c07 and c08 (`docs/cplus3-first.md`), it counts as proven only after the replay with the game's code untouched passes
(0 mismatches, full bar), from run 1 on a new profile.

**By step** (from the runs' `phase` and `seconds`):

| Step | First run | Runs | Hours of play | Wins |
|---|---|---|---|---|
| climb | 1 | 466 | 0.31 | 105 |
| locks | 467 | 1,602 | 0.33 | 195 |
| Gold decks | 2,069 | 1,124 | 0.48 | 15 |
| challenges | 3,193 | 255 | 0.09 | 19 |
| Jokerless | 3,448 | 1,442 | 0.36 | 1 |
| collection | 4,890 | 35 | 0.03 | 25 |
| stickers | 4,925 | 2,441 | 1.27 | 102 |
| all | | 7,365 | 2.88 | 462 |

All 1,318 runs cut short were in the locks step, where the count stood at 295 boxes from about run 500 to about run 1,800.

**Against the record.** c08, the first C+++ (cpp3-006 then its copy): 10,487 runs, 18.6 h, played 12 side by side. fresh-003: 30% fewer runs and 6.5 times fewer
hours; hours depend on what else the laptop runs, runs don't.

**The predictions**, decided as registered (open jokers before a run = 150 less the `new_stickers` of the runs before it):

| | Decided by | Measured | |
|---|---|---|---|
| P1 (75%) | Gold win rate over `stickers` runs with 31+ open is at least 8% | 46 of 1,709, 2.69% | miss |
| P2 (70%) | runs a box at 31+ open, over the counts both saves played (31 to 104), under half of fresh-002's | 22.5 against 30.9, 0.73 | miss |
| P3 (55%) | `stickers` runs once all 150 are ticked, under 4,739 | 2,441 | hit |
| P4 (45%) | under 20 h of play | 2.88 h | hit |
| P5 (70%) | under 1,000 runs per Legendary sticker with only Legendaries open | no run had only Legendaries open: they were ticked before the rest ran out | not decided |

Brier score over P1 to P4: 0.389.

- **P1 missed as the smoke said it would:** the rule trades win rate for boxes on purpose. Under 31 open the win rate was 7.65% (56 of 732), 24.4 runs a box.
- **P2's comparison was weaker than written:** "about 60 runs a box" (the registration) was fresh-002's whole sticker step to run 4,530. At the counts both saves
  played, fresh-002 took 30.9 runs a box. fresh-003 was faster there, not twice as fast.
- **Where the gain is:** the sticker step took 2,441 runs against fresh-001's 4,739 productive ones and ended, where fresh-002 stopped at 1 open after 4.74 h.

## Results 2026-12-24: fresh-002 (the lock-turns save) was stopped by chud at 524 of 525; G1 to G4 missed

`saves/fresh/fresh-002.jsonl`: 8,897 runs, 4.74 h of play, Perkeo's sticker the only box open at its last run. chud stopped it so fresh-003 could start
(the priced task). By fresh-save's terms a save that doesn't finish misses its predictions: **G1, G2, G3, G4 miss.** The `needs` order worked: no step stuck on a
lock, unlike fresh-001. SHA-256 of the file as stopped: `ca079db6d68cc710c62e4b65643a0d671e4c82b2676886f8bd292af84e633d35`.

## Status 2026-12-24: two runs that ended without results

- **last-shop** (the 2026-12-23 sections above) stopped at 6,345 pairs when chud restarted the laptop at 20:30 on 12-23. Not scored; its rule was replaced by win-counts and then priced.
- **The untouched replays of c07 and c08** were lost in the same restart, at 3,900 and 2,800 runs with 0 mismatches. Not rerun yet. See `docs/cplus3-first.md`.

## Added 2026-12-24, the cplus3-bench task: C+++ as a public benchmark, its attempt log and verifier, and a fairness audit of the bot, committed before their code

**The goal (chud's):** C+++ as a public benchmark: the fewest runs for a solver to take a fresh Balatro save to 100%, proven by a log replayed on the game's
own code. The benchmark lives in its own repository, Cplus3; balatro-headless is the reference agent and entry #1, and is the judge inside Cplus3's `verify`.
This section was written in the same session as the code it describes and committed before it.

**Decided in chat, 2026-12-24 19:33 to 19:46.** chud's, reviewed by Claude, unless marked:
- Cplus3 is its own repository; it pins a tagged release of balatro-headless and calls its replayer, never a copy of the harness (Claude's, reviewed by chud).
- C+++ is the 525 boxes of the game's own profile bar, from a fresh profile: 340 collection, 15 decks at Gold, 150 jokers with a Gold sticker, 20 challenges
  (`train/savelist.py`, the list of #192). Nothing else counts. Cplus3's list is generated from the game's source by `tools/cplus3_verify.py --boxes`.
- The score is the runs of one attempt to 525. Unfinished attempts rank by most boxes, ties by fewer runs; each box is stamped with the run that ticked it. Search
  at play time is allowed. A run is every run started on the profile, whatever its end; a continued run (save-and-continue, Endless) is the same run; search
  copies are not runs. A reset (a new attempt from a fresh profile) is allowed; only the submitted attempt's runs count. Every entry also reports sim steps
  including search copies, wall hours, the hardware and how many attempts shared the machine; a field not recorded is written "not recorded".
- Seeds are random, as a human gets them: the game holds the seed and draws it, the agent sees only what a player sees (rule B, Claude's, reviewed by chud),
  and the log records each seed after the run. No other seed rule: the real game counts a seeded run toward nothing.
- Proof: the attempt's log of every run's seed and moves, replayed by `verify` on the entrant's own untouched copy of the game, which then reads the game's bar.
- Two tiers: replayed (the entrant runs `verify`, submits the log by PR) and rerun (open code and weights; anyone reruns the solver on fresh seeds). Replay proves
  legal moves and 100%; it can't prove no peeking, nor that the log is complete (a deleted losing run still replays). Only the rerun tier verifies the run
  count (Claude's, reviewed by chud). The rerun interface is the next task.
- The game build is pinned (1.0.1o-FULL); 1.1 gets its own board. No game files in either repository; code MIT; no usernames, host names or local paths.

**What this task builds** (branch `cplus3-verify`):
- `train/cplus3log.py`: the plain moves (each harness move named as a player names it, and back), the log's lines, and the game build hash (SHA-256 over the
  game's files as unzipped from `Balatro.exe`, each file's SHA-256 and path, sorted). `docs/cplus3-log.md`: the format and the table from every harness move
  to its plain move.
- `tools/cplus3_log.py`: a run list (`tools/play_save.py`) to a log. fresh-003's must convert.
- `tools/cplus3_verify.py --src --log`: the replay from a fresh profile on the untouched game, each move found among the moves the game offers there (v1
  replays in the "ordered" action set without the drag cap, a superset of what add7 plays in), then the game's own bar. Prints JSON: valid, the first
  mismatch (run, move), the boxes each run ticked, the bar, the build hash, runs to 525.
- A sim step counter including search copies (`train/sim.py` SIM_STEPS; `rehearse.in_a_copy` adds a copy's moves back), written to each run's line by
  `tools/play_save.py` as `sim_steps` from now on. fresh-003's runs don't have it: "not recorded".
- Checks: `tests/cplus3_verify_check.py` (launch check `cplus3-verify`) on fresh-003's real runs: the first 20 verify with the boxes of the run list; four tampers
  fail at the right first mismatch (one action changed, a seed swapped, a log from a non-fresh profile, another game build hash); a run removed from the middle
  passes, documented as the SPEC's limit; the round trip over the earliest run of every kind of move. `tests/fairness_check.py` (launch check `fairness`).

**The fairness audit (the task's step 1, Claude's reading):** whether any part of play (add7's inputs, `priced`, `--gold-steer`, `Rehearser`, `UnlockRehearser`,
`BossSells`, the lock programs, the challenge weights) reads the run's seed, the game's random state or the deck's hidden order; whether every copy deals
fresh randomness for everything hidden. Backed by one test: the choosers' own randomness fixed, only the real deck order and seed changed, the bot's moves up
to the next draw must not change. A verdict per component goes in a results section; fresh-003 becomes entry #1 only if all are clean and its untouched
proof passes. The bot isn't changed in this task.

## Results 2026-12-24: the fairness audit (cplus3-bench): nothing in play reads the seed's future or the deck's hidden order; add7's play rows read face-down cards, and priced reads one key of the random state

Claude's reading of the code at this branch, backed by `tests/fairness_check.py` (ALL PASS, 57 s, one worker). The test plays three real games (Blue Deck, two at
Gold, one at White) with add7 and fresh-003's chooser (Priced, steered) beside Rehearser, BossSells, ShopSearch and FeatCheck. At 157 decisions it forks the game
twice and, in one fork only, replaces the real seed and every random stream and reorders the draw pile; the choosers' own randomness is the same in both. Same
observation, offer and play values at 157 of 157 (F1); the same moves up to the next reveal at 183 of 183 (F2); the same worths, and the same moves inside
every copy, for Rehearser.value, ShopSearch.worth and BossSells.worth (F3, 5 of 5, 83 copy moves); priced's random-state read agrees with what the player
saw at 348 of 348 states (F4). With `H.redeal`'s deck shuffle taken out (the 12-21 peek put back), F3 fails, at BossSells (mid-round, before the game's own
shuffle at the next blind), so the test sees that bug.

| Component | In fresh-003 | Reads the seed? | The random state? | The deck's order? | Other hidden information | Verdict |
|---|---|---|---|---|---|---|
| add7's inputs (`harness/encode.lua`, `action_values.lua`, `build_phi.lua`); v7xs-jokerless has the same | yes | no | no: chance at its midpoint (`what_if.lua`), phi_build's deals from its own generator over the sorted deck | no: the deck as sets | **face-down hand cards.** A play's action row (hand type, scoring cards, HUD chips x mult, card chips; `encode.lua` 299-318) and its play value (`action_values.lua` 81-110) are worked out from the real cards; the game shows "????" (`cardarea.lua` 173-181). A player knows face-down cards as a set (the full deck less the draw pile less the face-up hand), not which slot holds which. The House, The Wheel, The Mark, The Fish. The test's D1 shows it. | **A1: not clean** |
| priced (`train/priced.py`) | yes | no | **yes, one key:** `G.GAME.pseudorandom["Joker4"] == nil` (line 50, read at 295), whether a Legendary has been drawn this run. Public history (F4), but a read of the random state | no | **face-down jokers:** when add7 sells a joker, the keys of the jokers held (line 179; `boot.lua` 673 ignores facing), face down under Amber Acorn | **A2, A3: not clean** |
| `--gold-steer` (`tools/play_save.py` 191-215) | yes | the dealer does, not the agent: the game's own `generate_starting_seed` test (`misc_functions.lua` 219) on each candidate; only the seed and the count `steered` leave it | no | no | none | clean (the game's dealer; in Cplus3 the game deals) |
| Rehearser and its last-shop rule (`train/rehearse.py`) | no | the seed string, as the name of its made-up futures (`rollout.py` 202, `rehearse.py` 207) | no: each copy redeals (180) | no: the redeal shuffles the draw pile (F3) | Keeping reads the held jokers' keys (120), face down in an Amber Acorn boss | A3, A4 |
| UnlockRehearser | no | | | | | removed at 455123a (2026-12-23); not in the code |
| BossSells (`train/unlock_search.py`) | no | as a name (150) | no: redeal (111) | no (F3) | the held jokers' keys (118, 136), Amber Acorn | A3, A4 |
| ShopSearch (`train/shop_search.py`) | no | as a name (99) | no: redeal (57) | no (F3) | none | A4 |
| FeatCheck (`harness/unlock_search.lua`) | no | no | no | no | the game's unlock check on a play's real cards, face-down ones too (48) | A1 |
| lock programs (`goals.Runner`, `goals.Collect`) | yes | no | no | no: the deck view as a set (`goals.py` 24); a deal is given up from the deck view before anything is drawn (236) | face-down cards masked (24); unlock moves only with face-up cards (322); `avoid` reads a play's hand type from the action row (341) | A1, inherited |
| challenge weights | yes (Jokerless) | no: weights by challenge id (`play_save.py` 380) | no | no | the inputs, as add7's | A1, inherited |
| sampling at temperature above 0 (`rollout.py` 172) | no (temperature 0) | its generator is seeded from the seed string | no | no | none | A4 |

**Copies.** Every path that plays in a copy (Rehearser.future, BossSells.worth, ShopSearch.worth) calls `H.redeal` first: every stream dealt again from a
made-up seed and the draw pile shuffled, so the 12-21 fix covers every path. What a copy doesn't deal again is what is already on the table: face-down hand
cards and face-down jokers stay the real ones (A1, A3).

**Findings.** A1: plays with a face-down card are encoded and valued from its real face. A2: priced reads whether the `Joker4` stream exists. A3: choosers
read face-down jokers' keys. A4: choosers' made-up futures, and sampling at temperature above 0, are named by the run's seed string (not its randomness; a name
like the run's number does the same). In fresh-003: A1 (add7, Jokerless, the lock programs' `avoid`), A2 and A3 (priced). A4 not.

**Verdict:** not all clean. By the task's terms fresh-003 doesn't become Cplus3's entry #1 on its untouched proof alone; it stays drafted, marked pending. The
fixes (none made here; the bot is unchanged in this task): A1, a play with a face-down card encoded as the game shows it (no hand type, no score); A2, "a
Legendary has been made this run" from `G.GAME.used_jokers` (F4 shows the two agree); A3, face-down jokers' keys hidden from the choosers; A4, futures named by
run number. A1 changes add7's inputs, so a save played after it is a new attempt. chud's call.

**Also for the SPEC:** the game's pause menu shows the run's seed in every run (`UI_definitions.lua` 2236). Rule B ("what a player sees") would let an agent
read it, and with the game's code the seed gives the run's whole future. Claude's recommendation: the SPEC says plainly that the agent never reads the seed.

## Added 2026-12-24, the player-view task: play reads only the player view, and whatever it lacks is dealt from the view; registered before the code

**The goal (chud's):** one fresh save taken to C+++ as fast as it goes, by a bot that sees only what a player sees, so it can stand as Cplus3's entry #1.
fresh-003 can't (A1 to A3 of the audit above). The save played after this merge is the candidate. **The single-issue framing is chud's; the design below is
Claude's, reviewed by chud.**

**The issue.** Play code reads the live game state, so "only what a player sees" is enforced nowhere and only checked afterwards. The audit found four leaks
(A1 to A4) and the copies' gap (a copy redeals the streams and the deck but keeps what lies face down). Fixing them one by one leaves the next one possible.

**The rule.** Play reads only the player view. Whatever the view doesn't hold that a decision or a copy needs is dealt from the view, sampled from what the
player knows is possible, never read from the game. Decisions and copies follow the same rule.

**Design (Claude's):**
- **One module, `harness/view.lua`,** loaded into every runtime after `env.lua`. It has two halves:
  - *The view:* what the screen shows (the observation `H.observe`, moved here from `env.lua` unchanged), the deck screen's "remaining" list as
    `G.UIDEF.view_deck(true)` lists it (`UI_definitions.lua` 3264, 3295: cards in the draw pile **and** every card drawn face down, `ability.wheel_flipped`,
    which `cardarea.lua` 41 sets for The House, The Wheel, The Mark and The Fish alike), and the view's memory of the run, kept from what each decision showed
    (a Legendary has been on screen; the jokers last seen face up, which are the ones Amber Acorn turns over and shuffles, `blind.lua` 190). Every read a
    chooser makes of the game (priced's, the last-shop rule's, the lock programs', the win-counts rule's, FeatCheck's) is a function of this module.
  - *The dealer from the view, `H.deal(name)` / `H.undeal()`:* the unseen pool (the deck screen's remaining list) is dealt again at random to its slots:
    face-down hand cards, the draw pile, face-down discards; face-down jokers are put in a random order among their slots; the random streams are replaced by
    a fresh table holding only a made-up seed (so not even which streams exist is left, the A2 read). `H.undeal` puts everything back exactly.
- **A decision is made in a dealt world.** At each decision of a save's play, `H.deal` runs first; add7's encoder and action values, Jokerless's, and every
  chooser read that world, never the real one; then `H.undeal`, and the chosen move (a position, as now) is played in the real game. A runtime check
  (`Sim.observe` with `fair` set) refuses an observation outside a dealt world. With nothing face down, the dealt world differs from the real one only in the
  deck's order and the streams, which the audit showed no reader uses, so add7's moves don't change there.
- **Face-down cards are sampled, not shown as unknown.** add7 never trained on an unknown face (its play rows always carried the real faces), so where
  something lies face down, the decision is dealt K times, each sample encoded as an ordinary state (face-down tokens masked as in training), and add7's move
  probabilities averaged over the K samples (perfect-information sampling; its known bias is optimism). Choosers read sample 1, and add7's averaged
  probabilities where they ask the policy about this decision. K is chosen by measurement on fresh-003's face-down states: the K past which the chosen move
  stops changing, against K = 64.
- **A copy is a sample from the view.** `H.redeal` is replaced by `H.deal` in every copy (Rehearser, BossSells, ShopSearch): face-down hand cards and
  face-down jokers' order are dealt too.
- **The agent's own randomness** (samples, copies, temperature) is named by the attempt, the run's number and the decision count, never the seed string (A4).
- **Enforced:** a check in `tools/check_repo.py`: no play code reads `G`, `pseudorandom`, the seed or the deck's cards, outside one allowed list, each file
  with a one-line reason. `tests/fairness_check.py`: in the changed fork, face-down cards' identities are also swapped within the unseen pool and face-down
  jokers reordered. D1 must pass; with the view's face-down handling taken out of the deal, it must fail.
- **One bot per save:** each run line carries `view` (this design's version); `tools/play_save.py` refuses to continue a save with any run without it.

**Predictions (Claude's, made before the code):**
- V1. Old saves still verify: V2 (fresh-003's first 20 runs) passes on the untouched game and the fast sim on this branch.
- V2. The share of fresh-003's decisions with something face down is under 5%, and fewer than 1 run in 3 meets a boss that turns cards over.
- V3. K = 8 or fewer: past it, the move chosen agrees with K = 64's at 95% or more of face-down decisions.
- V4. The view costs under 10% of a run's time on 1 worker, and the view with the samples under 25% in all (same 20 seeds, before and after).
- V5. Every move fresh-003 used is still reachable; the unlock moves stay on face-up cards only, as before, so none of them needs a sample.

**No paired test:** the next save is the result. The bound on how far the fixed bot can differ from priced is the share of decisions sampled (V2).

## Results 2026-12-24: the player view is built; every reader moved; K = 12; 1.9% of decisions sampled; V1, V5 hit, V2 half, V3 missed, V4 hit by direct timing

**What was built** (design above; the single-issue framing is chud's, the view's design Claude's, reviewed by chud):
- `harness/view.lua`, the one player view: the observation (moved from `env.lua` unchanged), the deck screen's unseen pool, the view's memory of the run
  (Legendary seen; jokers last seen face up), the dealer (`H.deal` / `H.undeal`), and every read a chooser made of the game (moved from
  `harness/unlock_search.lua`, now removed, and from Lua strings in `train/rehearse.py`, `train/shop_search.py`, `train/unlock_search.py`, `train/counts.py`,
  `train/priced.py`, `train/goals.py`).
- **Readers moved to it:** add7's encoder and action values and v7xs-jokerless's (they run only in a dealt world: `train/rollout.py` `Decision`; `Sim.observe`
  refuses the real game in fair play); priced (A2: "the run's first Legendary is still to come" from the view's memory, not the streams; A3: jokers from
  the view, so a face-down joker isn't read); the lock programs (`train/goals.py`, through `H.view_center`, `H.view_kind`, `H.view_set_keys`; they fire only on
  face-up cards, `H.g_face_up`); FeatCheck, Rehearser and its last-shop rule, BossSells, ShopSearch (copies dealt from the view with `H.deal`); the
  challenge weights (the same `Decision`); the agent's sampling (temperature draws from `Random("eval-<save>-<run>")`, worlds from
  `view-<save>-<run>-<decision>-<sample>`, never the seed string: A4).
- **The copy rule:** a copy is a world dealt from the view (`H.deal`): the unseen pool dealt to the draw pile, the face-down hand cards and discards, face-down
  jokers reordered, the streams a new table seeded from the copy's name.
- **Enforcement:** `tools/check_repo.py` check 7. Play code (every repo module `tools/play_save.py` and `tools/play_saves.py` import, followed through
  imports inside functions, and `harness/*.lua`) may not read Lua `G`, `pseudorandom`, `pseudoseed`, `hashed_seed`, `deck.cards` or `jokers_held()`
  outside `VIEW_ALLOWED`: view.lua (the view and the dealer); the harness (boot.lua, love_stub.lua, modded_boot.lua, env.lua, env.py, run.py); the
  evaluators that run only in a dealt world (encode.lua, action_values.lua, build_phi.lua, score.lua, what_if.lua); train/sim.py (outcome marks and reward
  terms; observe() guarded); train/saves.py (replay and verify); train/savelist.py (the profile's boxes between runs); tools/play_save.py (the dealer of
  each run's seed and the save's records). Planting `"G.GAME.pseudorandom"` in train/priced.py fails it; two readers it found were fixed, not listed
  (`rollout.py`'s `jokers_held()` now reads the view; play no longer imports `tools/eval_ladder.py`, whose ladder code reads `G`).
- `tests/fairness_check.py` rewritten for fair play (below). `tools/play_saves.py --first` (a set that starts at save 4 never opens saves 1 to 3).

**K, by measurement (V3 missed):** fresh-003's first 10 runs replayed; at each of the 61 decisions with something face down, 64 worlds dealt (the samples
nest, so one pass gives every K) and add7's move from the probabilities averaged over the first K, against K = 64:

| K | 1 | 2 | 3 | 4 | 6 | 8 | 12 | 16 | 24 | 32 | 48 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| all 61 | 88.5% | 90.2% | 88.5% | 96.7% | 95.1% | 96.7% | 98.4% | 98.4% | 98.4% | 98.4% | 98.4% |
| 26 with cards face down | 21 | 21 | | 24 | | 24 | 25 | 25 | | 25 | 25 |
| 35 with jokers face down only | 33 | 34 | | 35 | | 35 | 35 | 35 | | 35 | 35 |

The move stops changing at K = 12, so `VIEW_SAMPLES = 12`. The one state that never agrees (fresh-003 run 2, The Wheel, one card face down) flips between
near-tied plays (`play 1,4,5,6,7` at K = 48, `play 1,5,6,7` at 64). V3 said K = 8 or fewer reaches 95%: K = 4 and K = 8 do (96.7%), but the move keeps
changing past 8, so the plateau is 12 and V3's "past it, stable" is missed. On the 20 speed seeds K = 12 played the same moves as K = 8 at all 80 sampled
decisions.

**The share (V2: first half hit, second missed):** fresh-003's first 101 runs replayed whole (1.4% of its 7,365; a count over the whole list is 4+ h on
1 worker, not run): 21,723 decisions, **409 with something face down (1.88%)**. Rounds with something face down, by boss (decisions / rounds): Amber Acorn
133 / 7, The Fish 60 / 19, The House 99 / 23, The Mark 66 / 23, The Wheel 51 / 17; no other blind turned anything over. 89 such rounds, about 13% of the
~707 boss blinds reached; **64 of the 102 runs met one** (V2 said under 1 in 3: missed). On the 20 seeds played by the fixed bot: 80 of 4,031 decisions
sampled (1.98%). 24 hand cards lay face down without the game's mark, all after a Tarot used on a face-down card (the game turns it up, changes it and
turns it back; `Card:flip` clears the mark): the player has seen them, so they stay as they are and are counted (`view_stats.odd`).

**Old saves (V1 hit):** `tests/cplus3_verify_check.py` on this branch: V1 (all 796,243 moves of fresh-003's 7,365 runs convert and map back) and V2
(fresh-003's first 20 runs verify on the fast sim, 206 boxes), T1 to T4, L1 and C1 pass; R1 fails as on main (its fixtures are chud's ~2 h job, never made).
A save played by the fixed bot (the 20 speed runs) replays with no mismatch and verifies (20 runs, 204 boxes). main reproduces fresh-003's first 20 runs
move for move; the fixed bot first differs at fresh-003 run 1 move 152, its first face-down decision (The Wheel), and from there the profiles part.

**Every move still reachable (V5 hit):** the legal moves are the game's own (`env.lua` unchanged but for the observation moved out); a move chosen in a
dealt world is played in the real game by its text, or where a lead variant is offered only in one of them, as the same cards in the form the real game
offers. The unlock moves fire only on face-up cards.

**Speed, 1 worker, fresh-003's first 20 seeds (V4 hit by direct timing; the wall clock mixes in different play):** on the same states (fresh-003's first 5
runs replayed, 1,309 decisions) the plain observation takes 8.62 ms and the dealt one 9.19 ms: **the view costs 0.58 ms a decision, about 2% of a run**.
A sample costs about 12 ms (a deal, an observation and add7's forward pass, 2.83 ms), 11 more at 2% of decisions: about 10% of a run. Played whole: main
110.3 s of play (wall 1:52.6, 679 MB); the branch at K = 1 109.8 s (wall 1:52.2); at K = 12 139.5 s (+26.5%, wall 2:21.7, 678 MB). The runs differ from
the first sampled decision on (different jokers, more copies made), so the whole-run difference isn't the view's cost alone.

**`tests/fairness_check.py` (ALL PASS, 88 s):** three Blue Deck games (two at Gold, one at White) played in fair play with Priced, Rehearser, BossSells and
FeatCheck; at each probe two forks, one with everything a player can't see changed (seed, every stream, the draw pile, which unseen cards lie face down,
face-down jokers' order). F1: the decision's observation and averaged scores the same at 177 of 177 probes (17 with something face down); F2: 203 of 203
moves the same up to the next reveal; F3: Rehearser.value (1), ShopSearch.worth (2) and BossSells.worth (2) the same, worth and every move their copies
played (130 moves); F4: the view's memory agrees with the game's record of Legendaries at 355 of 355 decisions. **D1:** three hand cards turned face down as
the game does it and other unseen cards dealt into their slots: the same decision 8 of 8; **with the view's face-down handling taken out
(`H.view_hides = false`) the decision changes 8 of 8**. D2: jokers turned face down and reordered: the same decision 4 of 4.

**The 18 night saves** (saves/night/night-001 to night-018, overnight/run.sh) were played before this fix: they are **pre-audit priced**, and are written up
under that name wherever they are reported. fresh-001 to fresh-003 likewise. The candidate for Cplus3's entry #1 is the first of fresh-004 onward to reach
C+++ (`fresh-saves/run.sh` in the work folder: 9 side by side, refuses to start while overnight/run.sh runs, writes the log header's hardware, workers and
attempts on the machine; each run line carries `sim_steps`).

## Added 2026-12-25, the cplus3-judge task: the judge owns the game and the agent is another process that gets only the player view; registered before the code

**The goal (chud's):** C+++, the benchmark for 100%ing Balatro (the 525 boxes, fewest runs in one attempt from a fresh profile). The 525 and the score are
chud's and settled. This task is the fairness part only: the run count, the seeds and "only what a player sees" verified for any entrant, by construction,
not audited after the fact for one. **The redesign is Claude's, from the prior-art search chud asked for (NetHack Challenge 2021, ACPC, Kaggle environments,
MineRL, the Hearthstone AI competition); chud merges it or not.**

**The issue.** A C+++ log is written by the entrant, so replaying it shows only that the moves were legal. A log with a run deleted still replays, chosen
seeds still replay, and an open-loop plan found with the seed still replays (Machado et al., JAIR 2018, sec. 5). player-view fixed the last one inside
chud's bot, by a rule checked in the repo. Every benchmark in the prior art fixes all three the same way: **the judge owns the game process; the agent is
another process that gets only the player's view and sends only moves.**

**Design (Claude's, reviewed by chud):**
- **The judge, `tools/cplus3_judge.py`,** starts a fresh profile, draws every seed, counts every run and every sim step (copies included), times the wall
  hours and writes the attempt's C+++ log (`docs/cplus3-log.md`, header filled by the judge, `judged: true` with its commit). It plays on the fast sim as
  saves do; the log is proven afterwards on the untouched game by `verify`.
- **The agent is a separate process in a sandbox.** Its only channel is JSON lines on stdin/stdout. No network, no read access to the judge's files, the
  profile, the log or the judge's process. Docker, bubblewrap and sudo are not on chud's WSL; unprivileged user namespaces are (measured 2026-12-25:
  `unshare -Urnmpf` gives a new user, network, mount and PID namespace). So the sandbox is built from them: an empty network namespace, its own PID
  namespace and /proc, and a new root holding only the system's programs and libraries, the venv and the agent's own folder, all read-only, with a private
  /tmp. What it leaves open is written in `docs/cplus3-judge.md`.
- **The protocol (`docs/cplus3-judge.md`).** To the agent: the player view (player-view's module, serialized), the legal moves as plain moves
  (`train/cplus3log.py`'s vocabulary), the run's outcome marks as the screen shows them, and between runs the menu (deck and stake, or challenge, among those
  the profile can start; reopen; save-and-continue; Endless Mode) with the profile as the collection and stake screens show it. From the agent: one plain
  move, `abandon` (quit the run to the main menu, as a player can), or search copies: `copy` (a world dealt from the view by player-view's copy rule,
  `H.deal`), `read` (a fixed list of harness readers in a copy: add7's encoder and values, the chooser reads), `step`, `drop`. Every step in a copy is a
  sim step, counted by the judge. A copy is served by the judge (dealt in place, forked into its own process the first time it is stepped), so the agent
  never holds the game.
- **Seeds come from the judge's entropy** (`os.urandom`), drawn as the game's `random_string(8, ...)` draws each character (`functions/misc_functions.lua`
  270: 1-9 with odds 0.3, A-N 0.385, P-Z 0.315; no 0, no O), never from the cursor, which a bot driving the real game could steer. At Gold the judge redraws
  exactly as `generate_starting_seed` does (219: until the seed's first Legendary has no Gold sticker, when some do and some don't), with the game's own test.
  The seed is never sent to the agent; each run's log line is written only after the run ends, at a path the agent isn't given. Test-injected seeds exist
  for the checks only and the production judge refuses them. This replaces play_save's dealer (`--gold-steer`, seeds from save names) for new attempts;
  saves started before this merge stay launchable as they were.
- **The seed in the pause menu is not part of the view** (closes Cplus3 SPEC's open question as Claude recommended).
- **chud's bot as an agent, `train/agent_main.py`:** the same code as `tools/play_save.py` (add7, v7xs-jokerless, priced, the lock programs, FeatCheck, the
  C+++ order) on a stand-in for the Sim whose every read goes through the protocol: the real game only through the decision message, everything else in a
  copy, the profile through menu reads. A read with no protocol form raises; no side channel is added.
- **Three tables on Cplus3:** ranked = rerun attempts (someone other than the agent's author runs the pinned judge), listed = self-judged attempts (with the
  attempts the entrant played) and logged attempts (the entrant's own log; legal moves and a full bar only).

**Checks (`tests/cplus3_judge_check.py`, launch check `cplus3-judge`; 1 worker, under 5 minutes each):** J1 a hostile agent that searches files,
environment, /proc and the network for the current run's seed or the log finds neither in the sandbox, and finds them outside it (sensitivity). J2 two games
equal in the view and different in everything hidden send byte-identical messages to the agent; with `H.view_hides` off it fails (sensitivity). J3 on 20 runs
with test-injected seeds the agent through the judge makes the same moves as the bot in-process. J4 the judge's log of those runs passes `verify` on the
untouched game with matching boxes. J5 10,000 judge seeds use the game's alphabet and length, every Gold seed passes the game's own test, injection is refused
outside tests. J6 time per run through the judge against in-process on the same 20 seeds.

**Measured before the code** (`balatro-work/cplus3-judge/measure/rpc_cost.py`, 1 worker, 2026-12-25): a round trip of an observation-sized message (4.7 KB)
through a child's pipes 0.07 ms, a small one 0.03 to 0.05 ms; the view as one JSON message 0.36 ms (11.3 KB); a fork of the game process with an answer
back 1.3 ms; a deal and undeal in place 0.03 ms. player-view's speed report: 20 runs of fresh-003's seeds at K = 12 took 139.5 s of play over 4,031
decisions, 34.6 ms a decision.

**Predictions (Claude's, each from the measurement named):**
- **J1 hits: 90%.** The namespaces were tried by hand above; the risk is a path the root leaves readable that holds a seed (none should).
- **J2 hits on the first try: 70%.** player-view's fairness check F1 found the observation equal at 177 of 177 probes; the messages add serialized view
  fields the observation didn't carry (the deck screen's remaining list, the view's memory), each a new place for a difference.
- **J3 hits: 70%.** The copies are the same Lua state forked at the same point as the in-process deal; the risk is a read play makes of the real game that
  no test has seen (player-view's check 7 is a text check).
- **J4 hits: 90%**, as player-view's own 20-run save did (204 boxes).
- **J5 hits: 97%.**
- **J6: the judge takes 1.04 times the in-process time per run (70% between 1.00 and 1.10).** Per decision about 1.3 ms more: the view message 0.36 ms,
  about eight round trips at 0.05 to 0.08 ms, an observation's JSON both ways about 0.3 ms; against 34.6 ms a decision that is 3.8%. Forks in searches
  add 1.3 ms per stepped copy on top of the agent's own fork; priced steps none.

## Results 2026-12-25: the judge is built; J1 to J5 hit (J1 and J2 after one fix each, both leaks the checks were written to find); J6 missed at x1.14

All six checks pass: `tests/cplus3_judge_check.py`, one worker, each part under 5 minutes, 2026-12-25. Launch check `cplus3-judge`.

| | Predicted | Measured | |
|---|---|---|---|
| J1 | hits, 90% | Hit on the second try. The first try found the attempt's folder in the sandbox: the agent's stderr was a file in that folder, so `/proc/1/fd/2` named it. stderr is now a pipe the judge copies into `agent.log`. After that: no hits over 30,600 files, the environment and /proc, and no network (unreachable, no DNS). Outside the sandbox it finds both the run's seed and the log (an earlier run's seed). | hit |
| J2 | hits on the first try, 70% | **Missed on the first try.** The message's `observe.deck` was `H.observe`'s draw pile alone, and the deck screen's "remaining" list minus it names the cards drawn face down. The view message now gives the remaining set as the deck (what the deck screen shows). After that: 49 messages, 423,857 bytes, byte-identical. With the face-down mask out, 19 of 49 differ. The encoder never saw this field from the real game (it encodes dealt worlds only), so the bot's play didn't change. | missed (first try), hit after |
| J3 | hits, 70% | 20 runs, 4,580 moves: the same deck, stake and moves in every run, in-process against through the judge and the sandbox. | hit |
| J4 | hits, 90% | The judge's log verifies on the untouched game: 20 runs, 206 boxes (each run's boxes matching), bar 18.94%, 91 s. | hit |
| J5 | hits, 97% | 10,000 seeds distinct, digits 0.300 (game 0.300), A-N 0.384 (game 0.385). 300 of 300 Gold seeds kept by the game's own `generate_starting_seed`; it keeps 292 of 500 plain draws. Injection and `--no-sandbox` refused outside tests. | hit |
| J6 | x1.04 (70% in 1.00 to 1.10) | **x1.141**: 4.53 s against 3.96 s a run. That is 0.57 s a run, about 2.5 ms a decision (229 decisions a run), twice the 1.3 ms the measurements summed to. Not broken down further. A guess, not measured: the agent's in-place deals cost a round trip each, and every read in a copy is a message where in-process it was a Lua call. | missed |

**A leak found in design, before any check ran.** The game's legal list varies a play's lead card (and Death's copied card) by the cards in hand,
face-down ones too. So the list itself said something about a face-down card. With a card face down in hand, the judge now lists each play once
without its variant and maps the agent's choice by Decision.close's rule. J3 shows the bot plays the same either way.

**Also changed:**
- `train/cplus3log.py` `build_hash` now skips only the top-level `resources/`, as Cplus3's SUBMIT is to state it. Nothing else in 1.0.1o is called
  `resources`, and the hash is unchanged: `7d4896cb…a8c463ae`.
- `tools/cplus3_verify.py`: `runs_to_525` set and the game's bar not at 100 is a mismatch.
- `tools/check_repo.py` check 7 covers `train/agent_main.py`.
- `train/savelist.py`'s `collection` reads the Spectral keys through the view (`H.view_set_keys`), not `G.P_CENTERS`. That read was the one thing
  stopping the agent from running on the view alone.
- `docs/cplus3-log.md`: about 8 runs a minute (which didn't match fresh-003's 6 to 7 hours) is replaced by about 50 moves a second (J4), about 4.4 hours
  for fresh-003's 796,243 moves.

**Not done here (chud's):** judged-001 itself, an overnight run, and its verify. Scripts in `balatro-work/cplus3-judge/`.

**Seen while working:** the c07 replay (`replay_full.py c07 full`) running in WSL is gone. WSL's journal shows the VM powered off at 09:11:41 and again at
09:18:17 (CST, 2026-12-25; "The system will power off now!", after a p9io AcceptAsync cancel). Nothing in this task shuts WSL down, and the cause
isn't in the journal. The replay was not restarted (over 5 minutes, chud's).

## Fixed 2026-12-25, the acorn-deal task: dealt worlds show what a face-down joker shows; judged-001 stopped by this
judged-001 stopped at run 127, move 283 (Amber Acorn, 3 jokers face down): the agent sent `sell joker 2`, the eternal Blueprint's slot, and the judge refused
it. `H.deal` shuffled face-down jokers over all their slots, but a face-down joker still shows its sell button and price (card.lua 1640, ~4587), so 2 of 3
dealt worlds offered a sell the player can see isn't there. Fixed in acorn-deal: each face-down joker is dealt only among the face-down slots showing the
same (eternal, sell price). Found in the project chat and reproduced in the cloud (the cause, and the draft, are the chat's); built and checked by Claude
Code. `tests/acorn_deal_check.py` (launch check `acorn-deal`): on judged-001's stopped state 300 of 300 dealt worlds offer the real sells (main: 110 of
300); with the jokers turned face down at 259 decisions of that run, 5,180 of 5,180 dealt worlds offer the real moves (main: 3,643).
`tests/fairness_check.py` (ALL PASS, 46 s): its other world moves face-down jokers by the same rule, and D2 now gives the jokers it turns over one
sell price, else it moves none (it did, in 0 of 4, at first). Sell prices often
differ, so under Amber Acorn a player, and now the bot, can usually tell every joker apart: that is what the game shows. judged-001's files stay as
the stopped attempt; judged-002 starts again from a fresh profile.

## Fixed 2026-12-25, the deal-sweep task: a dealt slot keeps what is shown on it, and the agent never names a move it isn't offered; judged-002 stopped by this
judged-002 stopped at run 1630 (c_xray_1, seed U5G4XS93) after 258 moves: ante 8, Cerulean Bell, 2 cards drawn face down (view_hidden `2 0`), the
face-down card in slot 3 forced and highlighted. The agent sent `play 2,8`; the judge refused it (the game offers only moves holding card 3). `H.deal`
dealt an unseen card into each slot and the slot kept its facing, but `ability.forced_selection` and `highlighted` stayed on the card object, which went
wherever the deal sent it, often the deck. Same issue as acorn-deal (a deal that doesn't keep what the player sees at a slot), second instance:
acorn-deal's test compared move lists only with jokers face down, so it was too narrow to catch this. Found in the project chat and reproduced in the
cloud (the cause and the drafts are the chat's); built and checked by Claude Code.

Fixed in deal-sweep, one change per side:
- The deal (`harness/view.lua`): a hand slot keeps its forced selection and highlight, the hand's highlighted list is rebuilt from the dealt hand, and
  undeal restores both. Checked for other things the game stores on a card but shows on its slot: Cerulean Bell's `forced_selection` (blind.lua 584)
  and `highlighted` are the ones; `ability.discarded` (state_events.lua 419, the discard pile's mark of a discard; read only by
  `CardArea:remove_card(_, true)`, which nothing in 1.0.1o calls) is carried the same way. `debuff`, `played_this_ante` (The Pillar) and
  `perma_debuff` belong to the card and aren't drawn on a face-down one (card.lua 4539: a back shows only a joker's sticker), so they go with the
  card, as before. `wheel_flipped` and the facing were already the slot's.
- The agent (`train/rollout.py`, `train/agent_main.py`): with something hidden, `Decision.open` masks every move whose base form isn't on the player's
  list before the argmax and the ranking, in process (env.lua's list of the real game, read before dealing) and remote (the judge's moves). No move
  left raises with the state. Not a guard for this bug: the rule the decision always should have had.

`tests/deal_sweep_check.py` (launch check `deal-sweep`, 5 s, no weights): on judged-002's stopped state, 300 of 300 dealt worlds offer the real move list
with slot 3 forced, and undeal puts the game back exactly (main: 9 of 300; in process main's decision raises "move play 1 has no form in the real
game"). With main's deal put back on purpose and a model that wants plays without card 3, the decision still picks and ranks only offered moves; without
the mask it picks `play 1`. `tests/acorn_deal_check.py`, `tests/fairness_check.py` (49 s), `tests/cplus3_judge_check.py --only J2,J5` and
`tools/check_repo.py` pass. `tests/deal_sweep.py` (the sweep over judged-001's 127 and judged-002's 1,630 runs, 20 worlds at every decision with
something hidden) runs on chud's machine; its counts, branch and main, go in a results section. judged-002's files stay as the stopped attempt;
judged-003 starts again from a fresh profile.

## Results 2026-12-25, the deal-sweep task: the sweep finds 0 mismatches on the fix, 18 on main, all at judged-002's stop
`tests/deal_sweep.py` on chud's machine (12 workers, 20 dealt worlds at every decision with something hidden, move lists compared by base form):
judged-001's 127 runs and judged-002's 1,630 (the cut run included) all replay. Of those runs, 877 and 4,089 decisions had something hidden:
99,320 worlds in all. The fix (765c9cd): **0 mismatches**, 39 min. Main before the fix (6e091cb): 18 mismatches, all at one decision, run 1630 move
259, the stopped state itself (Cerulean Bell, `2 0`; the dealt worlds offered plays without card 3, such as `play 1,2`). The judged attempts held only
two Cerulean Bell decisions with a card face down (the other, `1 0`, matched on main); that is why it took 1,630 runs to show up. Every other
blind and challenge in them matched on both, Amber Acorn's 1,339 decisions included. `tests/cplus3_judge_check.py --only J3` on the fix: PASS (20 and 20
runs, 4,580 moves, the same through the judge as in process). #208 was merged before the sweep ended; this is its result, as the PR said it would be.

## Added 2026-12-25, the erratic-no-reroll task: the lock programs play every Erratic deal they get, and make the cards they need; registered before the code
**What and why (chud's, reviewed by Claude).** The lock programs on Erratic Deck gave a run up before its first move unless the deal held enough of
their target (train/goals.py: `deal` 22 Diamonds or Clubs for Rough Gem and Onyx Agate, four 7 of Clubs for Seeing Double, 7 Jacks for Hit the Road;
and for every Erratic program with DIG targets, none reachable). That rerolls the Erratic deck until it comes up lucky: 1,303 of fresh-003's 7,365 runs,
276 of judged-002's 1,629 and 995 of judged-003's 1,371 were such give-ups. chud doesn't want the bot to reroll Erratic (2026-12-25): it is a way of
working the game, not playing it. judged-003 is stopped at run 1,371 by chud for this; its files stay as they are.

**The change (the design is Claude's, reviewed by chud).** Stake stays 1 and the decks stay as they are.
- `deal` = 0 for every program, and no give-up at the deal: the check at the first move (goals.py `Runner.dig`, `sim.steps == 0`) is gone, so
  `GiveUp` is never raised by a lock program.
- Seeing Double (play four 7 of Clubs) and Hit the Road (discard 5 Jacks at once) get GET and USE for the cards that make their target, so they don't
  depend on the deal: The Moon (to Clubs), Strength (rank up one), Death (the other card becomes a copy of the source), Cryptid (two copies), bought
  and picked from Arcana and Spectral packs. USE plays a held one when its result has more of the target (or cards one step from it) than before;
  a pick from a pack counts the same way. Without them those two locks would play run after run and never open.
- Rough Gem and Onyx Agate already GET and USE the suit Tarots; they now start from whatever the deck holds (about 13 of the suit).

**Predictions (Claude's, made before the code).**
- E1. A short try on a practice profile (`saves/cplus2u_profile.json`, a copy, with the goal locked; `tools/goal_programs.py`, 2 copies a goal,
  4 minutes): each of Rough Gem, Onyx Agate, Seeing Double, Hit the Road and Astronomer opens in at least one copy, with 0 runs given up at the deal.
  The least sure: Rough Gem and Onyx Agate (17 or so suit changes in one run, in Endless).
- E2. The checks that touch the programs (`tests/goals_check.py`, `tools/check_repo.py`) pass.
- E3. A new save from run 1 (judged-004, chud's) has 0 runs given up at the deal.

## Results 2026-12-25, the erratic-no-reroll task: no deal given up; all five Erratic locks open on a practice profile in 1 to 18 runs; E1, E2 hit
`tools/goal_programs.py play` on 2 copies of `saves/cplus2u_profile.json` a goal (Rough Gem, Onyx Agate, Seeing Double, Hit the Road, Astronomer),
3.5 minutes a copy, 10 workers, 82 s wall: **10 of 10 copies unlocked, 0 runs given up at the deal.** Runs to the unlock, the two copies: Hit the Road
1 and 2 (the first a deal with five Jacks in the first hand: dealt, not rerolled for), Seeing Double 3 and 3 (each with one USE before FIRE), Rough Gem
4 and 15, Onyx Agate 6 and 8, Astronomer 3 and 18; 63 runs, 0.08 h in all. `goal_programs.py measure` replays every unlock with the fast paths off: 0
mismatches. For comparison, the reroll gave up 552 runs for Rough Gem and 360 for Seeing Double in judged-003. That is two copies a goal, a short try
and not a rate; the profile is a later one than a fresh save's at those goals. E1 hit (Rough Gem and Onyx Agate, the least sure, both opened in each
copy). E2 hit: `tests/goals_check.py` ALL PASS (26 s; its give-up check now asks that no Erratic program gives a deal up, and three new checks: Strength
on two Tens and Death from a Jack for Hit the Road, The Moon on 7s for Seeing Double), `tools/check_repo.py` ALL PASS. E3 waits on judged-004.

## Added 2026-12-25: prior art for the fairness audit's leaks (A1 to A4) and the 12-21 peek
chud asked for this link; the reading of the other projects' code is Claude's, reviewed by chud. Nothing here changes a result above.

The leaks the audit found (Results 2026-12-24) were found here independently: the audit was run under chud's rule B ("only what a player sees")
and the judge's design, not from these sources. They are not new in Balatro bots, and are reported as the same class of leak:

- **Balatro Lab** ([KvashaIhor/balatro-lab](https://github.com/KvashaIhor/balatro-lab), read at 3e09d47, MIT). `scripts/probe_leaks.py`
  re-makes every decision on a twin game with the run's random streams reseeded, the game seed's streams reseeded, and each face-down card swapped
  with a draw-pile card; any change in the decision is a leak (README "How it's measured", CONTRIBUTING). Its BACKLOG (replay review, 29 Oct,
  item m6) records that the discard sampler read the draw pile in its true order (16% of discards changed when only the pile was shuffled), which
  the probe had missed because it didn't shuffle the pile; fixed by sorting the pool by uid and shuffling the pile in the probe. That is the same
  leak as the 12-21 peek (`H.redeal` kept the deck order). The probe covers the classes of A1 (face-down cards), A2 (the random state) and the
  peek; `tests/fairness_check.py` (F1 to F3, D1, D2) is the same kind of twin test.
- **AnteZero** ([namecallfilter/antezero](https://github.com/namecallfilter/antezero), read at 4475dad, MIT). `obs_hide_face_down` defaults to
  False in `agent/src/antezero_agent/config.py` and `sim/src/balatro/bal_config.rs`, so with defaults a face-down card's identity reaches the
  policy (A1's class); its run95/0098 preset and `agent/configs/baseline_1024x64.yaml` turn it on. Piles are tokenized sorted so their order
  stays hidden (`sim/src/obs/encode.rs`), `sim/src/run/hidden.rs` re-deals what a player can't know, and move previews use their own untraced
  random streams (`sim/src/obs/candidates.rs`).

What this project adds over them: the structural fix (play code reads only `harness/view.lua`, enforced by `tools/check_repo.py` check 7, and the
judge owns the game: `docs/cplus3-judge.md`), and the observation that the step-level checks against the game's own code passed while A1 to A3 were
in play. Fidelity checks show the moves were the game's; they don't show what play code read.

## Results 2026-12-26: E3 on judged-005: no run given up at the deal; E3 hit
E3 (erratic-no-reroll, Claude's): "A new save from run 1 (judged-004, chud's) has 0 runs given up at the deal." judged-004 was stopped by chud in
run 3,326 for judge v1.1's faults, so E3 is graded on the next new save from run 1, judged-005 (`cplus3-judge-v1.2`, the same lock programs).

- judged-005's `judge.log`: 9 runs cut short, all "its lock opened", none "given up at the deal".
- Control: judged-003's `judge.log` has 995 "given up at the deal", all `b_erratic`.
- Counted in the project chat. A give-up is a run "cut short" in `judge.log`; it doesn't show in the log's moves as `abandon`.

**E3 hit, on judged-005, not the judged-004 it named.** judged-005 reached all 525 boxes in 4,935 runs; its other results are in
`docs/cplus3-judge.md`, "Result 2026-12-26".

## Results 2026-12-29: the overnight saves of 2026-12-24/25, 18 new saves from run 1 and three untouched replays; 15 saves reached C+++, 3 stopped on crashes

Not in the record until now. Run by chud from 2026-12-24 19:11 to 12-25 about 08:00 (`balatro-work/overnight/run.sh`, commit e5bcd9c, fresh-003's
code, `tools/play_saves.py --priced --gold-steer --challenge-weights c_jokerless_1=<v7xs-jokerless>`, 9 saves side by side, unjudged), beside two
untouched replays. Counted from `overnight/saves.out` and each save's run list (`tools/turns_in_games.py`, section 3).

- **18 saves (`saves/night/night-001` to `-018`): 15 reached all 525 boxes** in 4,508, 5,337, 5,859, 6,031, 6,373, 6,767, 7,447, 7,671, 9,316,
  9,708, 9,919, 14,677, 16,237, 17,183 and 17,432 runs (median 7,671). 268 to 1,981 runs of each were given up at the deal (the Erratic
  reroll, removed on 12-25 by the erratic-no-reroll task); without them, 3,601 to 17,064.
- **3 stopped on a crash, cut short and not low.** night-004 (2,351 runs) and night-018 (2,545) on a Lua error in the game's own code, both in
  run 1 of the challenge step's Fragile (`c_fragile_1`, the only challenge left but Jokerless) at the Cerulean Bell:
  `Blind:drawn_to_hand` (`blind.lua` 583) picks a card from an empty hand (`pseudorandom_element`, `misc_functions.lua` 266) when the hand
  is drawn with no cards left, inside the harness's `settle` after a move. night-014 (6,309) on a `StopIteration` in `train/priced.py`
  (`deviation`, line 214 at e5bcd9c, the same line at 171 on main at 882e22c), where every move add7 ranks would sell a joker the rule keeps. Each crashed again
  on each of the loop's restarts, which replay the same seed.
- **The untouched replays passed.** fresh-003: `SAVE 100% PROVEN`, all 525 boxes, the game's profile bar at 100%
  (`overnight/proof-fresh-003.out`, ended 12-25 01:51). c07 and c08 (`overnight/replay-c07-c08.out`): 11,563 and 10,487 runs, 0 mismatches,
  bar 100%, `PASS`. The README, the system card and other pages still say these were never replayed untouched; correcting them is the
  record-current task, not this one.
- These saves aren't the judged bot: they had the give-ups at the deal, turns in wall seconds under a 9-way load, and the harness dealt the seeds.
  They are the only spread of the final algorithm on record, which is why the next section rests on them.

## Added 2026-12-29, the turns-in-games task: the order's turns counted in games, not wall seconds, so the C+++ game count belongs to the bot and not to the machine; registered before the code

**Whose.** chud's design: the turns are in games, because the score is games. The rest (the numbers below, the resume count, the check, the
`StopIteration` fallback and the predictions) is Claude's, reviewed by chud.

**Already seen, so not predictions.**
- **The single issue.** `train/savelist.py` `next_run` spends a step's turn by summing each run's wall `seconds` and comparing it with
  `3600 * turn`; every turn in `ORDER` is in hours (gold 0.53, challenges 0.45, jokerless 1.30, collection 6.75/60, stickers 16.8). C+++ scores
  games (Cplus3 `SPEC.md` section 2), so the order budgeted in a unit the benchmark doesn't score. The design was Claude's.
- **The benchmark's unit never changed.** The hour turns were registered on 2026-12-23 (ed98740, 13:56, "the turns of the order from the
  record", after chud's 13:43 "gotta be nonarbitrary numbers"; code 455123a, 14:10), while the goal was still worded "runs and hours". chud fixed
  the score as games in one attempt on 2026-12-24, 19:33 to 19:46 in chat (Cplus3 9f3c206 at 19:37, 9c4dccb at 20:44); the rules were frozen as
  v1.0 on 12-25 (6bc89f4 at 15:58, tag `v1.0`), and that commit's SUBMIT says "Budget any search in sim steps, not seconds". Claude never
  carried the unit into the bot's own turns, and the reference bot didn't do what SUBMIT asks of entrants. That gap is Claude's.
  judged-006 changes the bot, not the benchmark.
- **What it did to judged-005** (`docs/system_card_add7.md` section 4): Gold's first turn passed 0.53 h in run 901 and ended after run 903 with 6 of
  15 decks at Gold; the other 9 came in a second Gold turn, runs 4,740 to 4,935, after all the stickers. Collection's turn (405 s) ran out at run
  1,816. The same bot on other hardware plays a different attempt. How much this moved 4,935 isn't measured.
- **On resume** (`train/agent_main.py` line 429), a run the judge has no note for (the one a stopped judge was in) is rebuilt with
  `"phase": None, "seconds": 0.0`, so it counts toward no step's turn, in seconds or in games. judged-005 had 0 restarts.
- **Where the hour turns came from:** the 12-23 section above. Each step's turn is its own mean over the record; Gold and the challenges take the
  longest any of the 12 cplus3 saves took. The locks have had no turn since 12-24 (`needs` and `fewest`, the lock-turns task), so nothing about
  them changes. The sticker turn was an estimate from the 12 copies, not a measured mean.
- **Give-ups in the old record.** Saves played before #210 (2026-12-25) gave runs up at the deal. In the runs these turns are computed from there
  are none: 0 in the 12 saves' Gold, challenge and Jokerless runs, 0 in the copies' collection and sticker runs (the copies' give-ups, 222 to 1,556
  each, are all lock runs). The working leaves give-ups out anyway.
- **judged-005's games a step:** climb 359, locks 119, gold 425 + 196, challenges 286, jokerless 585, collection 42, stickers 2,923; 4,935.
  fresh-003's: climb 466, locks 299 (and 1,303 given up), gold 1,124, challenges 255, jokerless 1,442, collection 35, stickers 2,441.
- **The overnight spread**, in the results section above.
- **Nothing else in the play path reads the clock** (checked in the chat and again in this task's PR).

**The new turns: the same record and the same statistic, in games.** `tools/turns_in_games.py` prints the working from the run lists; it gives
back every registered hour turn (0.527, 0.451, 1.295 h; 6.75 min; 16.78 h, median 14.8, DNA slowest), which shows it is the same method.

| Step | Turn in games | The same statistic in hours | From | judged-005 | fresh-003 |
|---|---|---|---|---|---|
| gold | **552** | 0.527 h | the most any of the 12 saves took to win all 15 decks (mean 379) | 621 (425 + 196) | 1,124 |
| challenges | **776** | 0.451 h | the most any took to win the first 19 (mean 372) | 286 | 255 |
| jokerless | **2,197** | 1.295 h | 10,986 games for 5 wins over the 12 saves | 585 | 1,442 |
| collection | **67** | 6.75 min | the mean of the 12 copies (27 to 153) | 42 | 35 |
| stickers | **15,088** | 16.78 h | the same simulation with each joker's rate per game it was open (median 13,256) | 2,923 | 2,441 |

**Flagged to chud, not picked: two turns disagree a lot with the final algorithm's own attempts.**
- **Gold: 552 is fewer games than every priced attempt took.** judged-005 needed 621, fresh-003 1,124, and each of the 18 overnight saves had
  615 to 817 Gold games in round 1. The record's 12 saves were played before priced, whose takes trade Gold wins for stickers. With 552, Gold will
  almost surely need a second turn, as judged-005's did.
- **Stickers: 15,088 is 5 to 6 times what the priced attempts used** (2,923, 2,441), for the same reason the other way. It binds only if stickers
  can't finish, and then the decks left at Gold wait that long.
- The registered method stands here, as the task asks; changing the statistic to the priced attempts' own counts is chud's call and a new section
  before its code.

**How the turns are counted.** A turn is the number of runs a step has played in the round, every run counted (won, lost or cut short), the
needed runs included as before. A step may play while its count is below its turn, so a turn of N is exactly N runs. `seconds` stays in
every run's record (the judge reports wall hours) and decides nothing.

**Resume.** A run with no note gets the step and round that the order names for it, `ps.pick` on the profile at the first menu after the
restart with the runs before it, and that attribution goes back to the judge in the next run's note (`"restored"`), so a later restart reads it
from the notes. It matches an unbroken attempt unless the cut run changed something the order reads (ticked a box, opened a lock, a stake or a
challenge). The agent then sees only the profile after the run, and the protocol gives it nothing else about that run (its deck or challenge
isn't in the notes, and the judge isn't changed here), so the run can be counted to the step that follows it in the same round: one run off in
two steps' counts, at most once a restart. That is why the resume count can't be exact in every case.

**`StopIteration` (`train/priced.py` line 171).** When every move add7 ranks would let go of a joker the rule keeps, the rule plays add7's own
move (no keep) instead of raising. A check builds that case and fails before the fix.

**The `settle` crash.** It is the game's own code (`blind.lua` 583, the Cerulean Bell with an empty hand) and the judge plays the untouched game, so
judged-006 can meet it in a Fragile run: 2 of the 1,526 Fragile runs on record crashed (18 overnight saves, fresh-003, judged-005), and an attempt
plays about 76 of them, so about a 10% chance an attempt meets it. Read from the code, not tried: the judge journals the move before it plays it,
the Lua error ends the judge with the move in the journal, and a restart replays that run's moves, the last one included, so it crashes again and
the attempt can't go on without a change to the judge or the agent. Not changed here (out of this task: the judge isn't touched, and avoiding it
would change the play).

**Machine independence, defined.** The sequence of (step, deck, stake, challenge) chosen for each run is a function of the profile and the played
runs' steps and outcomes only; changing any run's `seconds` changes nothing. Checked by `tests/turns_games_check.py`: with the profile held
fixed, played lists whose `seconds` are replaced (all 0, all 10^6, random) give the identical next run as the original at each point where a
turn is about to run out, one run before, at and after each step's turn. It fails on main and passes on the branch.

**Predictions (Claude's, before the code).** judged-006: chud's run, through the judge, release `cplus3-judge-v1.2` unchanged, a fresh profile,
judge-drawn seeds, 1 worker, alone on the machine, no run limit.
- **T1. Games to 525: point 7,179, 80% interval 4,752 to 16,840.** Method: the 18 overnight saves with their give-ups at the deal taken out
  (they were rerolls with 0 moves and 0 seconds; judged-006 has none), plus judged-005 (no give-ups); a product-limit estimate in which the 3
  crashed saves are censored at their last run, not counted low. The point is its median, the interval its 10% and 90% points. Turns in games:
  no shift. They change the order only when a turn runs out, every box still needs the same wins, and judged-005's second Gold turn shows the
  boxes come in a later round rather than being lost; what it does to the total isn't measured, and the interval is left as the spread gives it.
  It is conditional on reaching 525 (the crash above: about 10% that judged-006 stops before 525). The odds that judged-006 comes in above
  judged-005's 4,935: **69%** (the same estimate; 4,935 ranks 5th of these 16 finished attempts without give-ups, 2nd of 16 as played).
- **T2. Gold on all 15 decks within one Gold turn (552 games): 5%.** Every priced attempt on record took more.
- **T3. 0 runs given up at the deal (`judge.log`): 97%.** Only the lock programs could give up, and since 12-25 none does.
- **What would show the change didn't help, and what then.** The change is for machine independence, which the check decides, not for fewer games.
  On the attempt: a count above 16,840, or Gold coming back after the stickers as in judged-005, would show that counting the turns in games did
  nothing for the game count. Then the turns aren't retuned on this one attempt; chud decides whether the Gold and sticker turns get the priced
  attempts' own statistic, registered in a new section before its code.
- Graded only after `verify` (v1.2) and `tests/deal_sweep.py` over its log have finished.

## Added 2026-12-29: cleanroom, a clean-room reproduction from public artifacts: one guide from owning Balatro on Steam to a verified C+++ result, walked on a fresh Linux; registered before the guide

**Whose.** Asked for by chud (12-29, 13:36: the laptop can build another computer; a fresh Linux on it, given only Steam, GitHub and the release
downloads, follows the docs to the result, and every place the docs lean on chud's own setup shows up as a step that fails). The design below
(levels, pass rules, walk rules) and every prediction are Claude's, reviewed by chud. Nothing here is chud's number.

**What it is and isn't.** A **clean-room reproduction from public artifacts**: chud's laptop, a new Linux distro that holds nothing of his setup,
and only public inputs. It is not an independent replication: the same person runs it on the same machine. It doesn't make any entry ranked.

**Already seen, so not predictions** (the chat of 12-29, and this task's reading before any guide text):
- judged-006 had not started when the task was written (no `judged/judged-006/` in the work folder at 13:37, and still none when this section was
  written). The walk shares the machine with it.
- **Where a stranger's path is today.** `docs/REPRODUCE.md` is training-first (the PowerShell controller, a bundle with mods,
  `setup_linux.sh`); Cplus3's README "Verify a log" is the verifier's path; rerunning the agent is one row of REPRODUCE section 5. No one page
  goes from Steam to a verdict.
- **G1, the version.** If Steam has moved past 1.0.1o, the docs dead-end ("the routes won't replay"). The way back is Steam's depot download
  (`download_depot 2379780 <depot> <manifest>` in the Steam console). chud's `appmanifest_2379780.acf` (InstalledDepots): depot **2379781**,
  manifest **3512319404653808464**, build id 17459173; the installed `Balatro.exe` has the pinned SHA-256 `0D75FE16…DE93F47` (checked in this
  task). Whether Steam's current public build is still 1.0.1o isn't checked. The depot download is untested until chud tries it once.
- **G2, the sandbox.** The judge needs unprivileged user namespaces (`tools/sandbox.py --check`). WSL has them (its kernel has no
  `kernel.apparmor_restrict_unprivileged_userns`). Native Ubuntu 24.04 is believed to restrict them by default through AppArmor; unverified here,
  and a WSL walk doesn't test it.
- **G3, extraction without Windows.** `tools/bundle_balatro.ps1` is PowerShell and also packs mods and logs. The judge and `verify` need only
  the game's source: `Balatro.exe` unzipped (a zip appended to the LÖVE runtime) minus its top-level `resources/`, checked by the build hash
  `7d4896cb…a8c463ae`.
- **G4, the agent's paths.** Entry 003's `agent_command` names `~/balatro-work/runs/...` files, and the judge writes the command with the home
  folder shortened to `~`, so it can't be pasted: the judge binds a weight file into the sandbox only if `os.path.exists` finds it, and a literal
  `~` isn't expanded. A stranger has the release files instead (`add7-judged-005`: `balatro-bot-add7.pt`, `balatro-bot-v7xs-jokerless.pt`,
  `SHA256SUMS`). The judge's `--dir` defaults to `$BALATRO_WORK/judged`, a folder a stranger doesn't have.
- **G5, unpublished inputs.** Some REPRODUCE section 5 rows need files only in chud's work folder (judged-005's judge folder for the deal sweep;
  saves; Gold eval files; experiment outputs; overnight outputs). This task publishes none of them; the guide lists each with its size.
- `verify`'s own header lists python3, python3-venv, git, curl and a C compiler, but its LuaJIT/lupa build (`build_ext`) also needs the Python
  headers (`python3-dev`), read from `harness/build_lupa_luajit.sh`, not tried on a bare system.
- There is no release of judged-006's agent (the only weights release after v6g is `add7-judged-005`, tag at 8437844, the `cplus3-judge-v1.2`
  commit). So L2 runs v1.2's agent, whose turns end by wall seconds.
- chud's WSL is 2.6.3.0; its `wsl --help` lists `--install [Distro] ... --name <Name>` and `--import`. Not yet run.
- Free memory in the WSL VM when this was written: 13 GB available of 13.6 (judged-006 not running).

**Levels.**
- **L1, verify entry 003.** Steam → the game's source → Cplus3 `verify` on `entries/003-balatro-headless-judged-005/log.cplus3.jsonl.gz`.
  Pass: `valid` true, and `runs`, `runs_to_525`, `bar` and `first_mismatch` equal entry 003's `verify.json` (4,935; 4,935; collection 340/340,
  deck stakes 120/120, joker stickers 1,200/1,200, challenges 20/20, 100.0; null). About 3.4 h on one core (3 h 23 min for judged-005's log).
- **L2, rerun the released agent through the judge**: a new attempt (fresh seeds, its own count) with the release weights, at the newest release
  in Cplus3 `JUDGES.md` (`cplus3-judge-v1.2`). If judged-006's agent has a release by the time of the walk, that one is used instead, since its
  turns count games. v1.2's agent ends turns by wall seconds, so its count depends on machine load, and the result says so. Pass: the attempt
  ends (525, or the agent stops) and `verify` on its own log says valid. It is reported as a self-judged attempt by chud; judged-005 stays the
  headline.
- **L3, train from scratch.** Documented in the guide (a pointer to REPRODUCE section 3), not walked in this task.

**Walk rules (chud runs the walk).**
- A new WSL distro, `balatro-clean`, made by the command the guide gives (`wsl --install -d Ubuntu-24.04 --name balatro-clean`, or `wsl
  --import` of the official Ubuntu 24.04 image if that fails); removed at the end with `wsl --unregister balatro-clean`.
- Only public inputs: Steam, GitHub clones, the release downloads. Nothing is copied from the Ubuntu-24.04 distro, `~/balatro`, `vendor/`
  builds or the work folder, except the shared output folder `balatro-work/cleanroom/` (the walk's logs and results go there).
- Copy and paste from the guide only. The terminal is recorded (`script -f`) to `balatro-work/cleanroom/walk-<n>.log`.
- Any step that needs something the guide doesn't say is a doc bug. The guide is fixed, then the walk goes on from the step that broke. It starts
  over from zero (a new `walk-<n>`) only if the fix changes an earlier step.
- No change to the judge, `verify`, the benchmark's rules or SPEC. A fault found in them stops the walk and goes to chud.

**Predictions (Claude's, before the guide).** Graded after the walk, in a results section below.
- **C1. Doc fixes before L1 passes** (fixes found by chud's walk, after the guide's short steps have been run in a scratch folder on the
  Ubuntu-24.04 distro): point **2**, 80% interval 0 to 5. P(0 fixes) = **25%**. Most likely places: the apt package list on a bare image, the
  Steam console step (G1), and the first-launch user step of the new distro.
- **C2. L1 passes** (valid and the four fields equal entry 003's), on the walk in this task: **95%**. Given it finishes, the fields equal: **98%**
  (the replay is deterministic; a miss would be a finding about the replay, not the guide).
- **C3. L1's replay time on one core** beside judged-006: point **3.5 h**, 80% interval 3.1 to 4.5 h.
- **C4. Walks** (`walk-<n>` logs, counting the one that passes): point **1**; P(at least one start from zero) = **20%**.
- **C5. G1: Steam's depot download gives a `Balatro.exe` with the pinned SHA-256 and the source the pinned build hash: 85%.** The likely miss:
  the installed manifest is a later build whose exe is unchanged (the manifest shows a 6,464-byte update after install), which would still hash
  right; a real miss is a manifest Steam no longer serves.
- **C6. `sandbox.py --check` passes on `balatro-clean`: 95%** (a WSL kernel; says nothing about native Ubuntu, G2).
- **C7. L2 ends (525, or the agent stops): 80%.** The main miss is the `settle` crash in a Fragile run (about 10%, the turns-in-games section
  above), then setup faults (torch in the sandbox). **`verify` valid on its log, given it ends: 95%.** Both: **76%**.
- **C8. L2's runs to 525, given 525:** point **7,200**, 80% interval 4,750 to 16,800 (T1's estimate above, made for judged-006; L2 is v1.2's
  agent with wall-second turns, and the spread T1 used came from wall-second saves). P(above judged-005's 4,935) = **69%**. Load from judged-006
  can shorten a wall-second turn, which moves the count; which way isn't predicted.
- **C9. L2's wall time:** point **9 h**, 80% interval 6 to 25 h (judged-005 took 6.8 h for 4,935 runs; more runs, more hours).
- **What would show the guide fails, and what then.** A step no fix to the guide can mend without chud's setup (a file only he has, a tool not
  public) means the result isn't reproducible from public artifacts at that step; the guide then says so at that step, and the table of what is
  public (G5) gets the row.

## Changed 2026-12-29, cleanroom: an agent walks the guide for the person; registered before the change

**Whose.** chud's idea (12-29: "shouldn't there be a llmtxt to do the walk for a person?"), reviewed by Claude; the agent's rules below are
Claude's, reviewed by chud. The section above stands as committed; this changes only who types the commands.

**The change.** The guide (Cplus3 `REPRODUCE.md`) gets a section "For an agent": the rules an agent follows to walk the guide for a person, and
the one line the person gives it. The walk rules above become:
- chud makes `balatro-clean` (guide section 3), installs Claude Code inside it from its public installer, and gives it the one line. Claude Code
  in the new distro has none of chud's setup: no memory files, no AGENTS.md, no clone. A Claude Code session on Windows would carry chud's
  memory files, so it isn't used for the walk.
- The agent runs the guide's commands exactly as written, compares each output with what the guide says it prints, and stops at the first
  difference without working around it; that difference is the doc bug. It doesn't read the repositories to fill a gap the page leaves.
- It asks the person for what only the person can do: Steam (section 2), the sudo password.
- Its log, every command and its output, goes to `balatro-work/cleanroom/walk-<n>.log` (in place of `script -f`).
- The long steps (L1's full replay, L2's attempt and its verify) run in the background with their output in files; AGENTS.md's "long runs go back
  to chud" binds chud's own sessions, and this one is the walk itself, run at chud's request.

**Predictions.** C1 to C9 stand. One more: **C10. The agent stops at least once at a step where a person would have gone on without noticing**
(a difference in output that doesn't break the next step, such as a different stderr line): **50%**. Those stops are counted with C1's fixes,
marked as such.

## Changed 2026-12-29, cleanroom-walk: what counts toward C10, the page read from a curl copy, and the walk's set-up; registered before the walk

**Whose.** From the chat review of the two cleanroom PRs (12-29, 18:30) between chud and Claude; the wording below is Claude's, reviewed by chud.
The sections above stand as committed. Written before `balatro-clean` exists and before any walk.

**C10, made measurable.** A stop counts toward C10 when the difference the agent stopped at is only in stderr or in output formatting
(spacing, line wrapping, order of lines, a progress or warning line), and the next command's output, once the person tells the agent to go on,
still matches the page. Any other stop is a doc fix under C1. C10's 50% stands.

**The page is read from a local copy.** The agent fetches the guide with `curl` into `~/repro` and walks that file; it never reads the page
through a web-fetch tool. Seen 12-29: Claude's web fetch passes a page through a summarizing model, and one changed a claim in the paper. The
guide's "Let an agent walk it" line and its "For an agent" rule 1 say so (Cplus3 #10).

**The walk's set-up** (in place of the walk rules' "chud makes `balatro-clean`"):
- Claude Code on Windows makes `balatro-clean` with the guide's section 3 command plus `--no-launch`, creates the Linux user `walker` as root
  without a password prompt (the default user in `/etc/wsl.conf`), and mounts the Windows drives read-only in that distro, so the walk can read
  `Balatro.exe` but can't write to Windows.
- It runs section 3 exactly as the guide writes it: the apt line as root (so the walker never needs a password), then `mkdir -p ~/repro` as
  walker. Nothing from section 4 on, and nothing copied in from Ubuntu-24.04, `~/.claude` or Windows. It installs Claude Code inside the distro
  with the guide's install line; chud logs in himself.
- The walking agent runs L1 and L2 itself (AGENTS.md's 5-minute rule is for development sessions; running the page's long commands is what is
  under test).
- The log is `~/repro/walk-1.log` inside the distro (the drives are read-only), copied out to `balatro-work/cleanroom/walk-1/` after the walk with
  `l1-20.json`, `l1-verify.json`, `l2-verify.json` and `judged/l2/`; never `game/` or `Balatro.exe`.

## Results 2027-01-01, cleanroom-walk: L1 and L2 pass with no doc fixes; C2, C3, C4, C6, C7, C8, C9 hit; C10 missed; C1 hit but tests only sections 4 to 6; C5 not tested

**Source.** The walk's files, copied out by chud to the work folder's `cleanroom/walk-1/`: `walk-1.log`, `l1-20.json`, `l1-verify.json`,
`l2-verify.json`, `l2/` (the judge's folder of the attempt) and `transcript/` (the walking agent's session). Numbers below were read from those
files in the project chat on 2027-01-01; the files themselves are not in this repo. Graded against the registration of 2026-12-29 and its two
changes above, which stand as committed. Written by Claude, reviewed by chud.

**What was walked.** The agent started at the guide's section 4. Sections 2 and 3 (Steam, the distro and its packages) were done by the
set-up session of 12-29, which ran with chud's context, so they were not walked clean. They need no second walk: section 4's `sha256sum`
checks the `Balatro.exe` section 2 gives, and section 5's build exercises the packages section 3 installs. The page was read from the
`cleanroom` branch and `git clone` took Cplus3 main; the two differed in docs only (REPRODUCE, README, LEADERBOARD, llms.txt, entry 001), none
of them read by a command.

**L1: PASS.** `verify` on entry 003's log: valid, and runs, runs_to_525, bar and first_mismatch equal entry 003's `verify.json`. The replay took
13,863 s (3 h 51 min), run alone.

**L2: PASS.** The released weights (`add7-judged-005`) through judge `cplus3-judge-v1.2` on fresh seeds, started 2026-12-30 22:27 UTC after L1
ended: 525 of 525 boxes in **5,053 runs**, 734,998 sim steps, 7.539 wall hours, 0 restarts. `verify` on its log: valid True, 5,053 runs,
runs_to_525 5,053, bar 100.0, first mismatch none (13,717 s). judged-005, for comparison: 4,935 runs, 6.809 h. L2 is a self-judged attempt by
chud, the same person on the same machine; judged-005 stays the headline.

**Audit of the transcript, by hand** (the automatic check planned as F4 was never built). Every command in the log is verbatim on the page
except the launch line's `curl`. The transcript's other 15 tool calls only wrap, log or read outputs (`cat`, `tail`, `ls`, `sleep`, `uptime`).
No workaround.

**Graded.**
| | Prediction | Result | Grade |
|---|---|---|---|
| C1 | doc fixes before L1 passes: point 2, 80% [0, 5]; P(0) = 25% | 0 | HIT (inside the interval; the 25% case). Tests sections 4 to 6 only |
| C2 | L1 passes: 95% | passed | HIT |
| C3 | L1's replay: point 3.5 h, 80% [3.1, 4.5] | 3.85 h | HIT |
| C4 | walks: point 1; P(a restart from zero) = 20% | 1, no restart | HIT |
| C5 | Steam's depot download gives the pinned exe: 85% | not tried | not tested |
| C6 | `sandbox.py --check` passes on `balatro-clean`: 95% | passed | HIT |
| C7 | L2 ends: 80%; `verify` valid given it ends: 95%; both 76% | ended at 525; valid | HIT (both) |
| C8 | L2's runs given 525: point 7,200, 80% [4,750, 16,800]; P(above 4,935) = 69% | 5,053, above 4,935 | HIT |
| C9 | L2's wall time: point 9 h, 80% [6, 25] | 7.54 h | HIT |
| C10 | the agent stops at least once at a stderr or formatting difference: 50% | no stop | MISS |

**Gaps the walk showed in the guide, not counted as fixes** (it passed through them): section 3 printed nothing to check, the agent's line
started after it, and the depot branch (G1) didn't say it had never been walked. Fixed in Cplus3 `cleanroom` 1528887 (merged with Cplus3 #10):
a section 3 check (`python3 --version` and a `dpkg-query` count of 5; on Ubuntu 24.04.5 it prints 5, and 4 with a package missing), the agent's
line starts from it, and the depot branch says "Not walked yet".

**Caveat.** The log header's `attempts_on_machine` counts other play and replay processes in `/proc`, and a second WSL distro can't see the
default distro's processes, so on `balatro-clean` it could undercount.

**Owed.** L2 as a Cplus3 self-judged entry (its log and `verify.json` from `cleanroom/walk-1/`). C5 stays untested until someone downloads the
depot once.

## Added 2027-01-01, the wins-profiles task: the 15,016 training wins played from a set profile become routes that replay on the untouched game from that setup, and count; registered before the code

**Whose.** chud asked for these wins to be counted (2027-01-01). The design below (setups, storage, keys, tally) and P1 to P3 are Claude's,
reviewed by chud.

**Already seen, so not predictions** (the project chat of 2027-01-01, checked again in this task against main at 3afbff9 and the work folder):
- **The wins** (run files' lines with `win_check` 2, `verified` true, `progress.won`; recounted in this task, same numbers):

  | Run | Setup every game started from | Checked wins | Distinct (seed, deck, stake) |
  |---|---|---|---|
  | `runs/v7xs-unlock/wins.jsonl` | save cplus2's profile (`saves/cplus2_profile.json`), save mode, White Stake, decks Checkered, Red, Blue, Erratic, Yellow (`configs/v7xs-unlock.toml`: `unlock_profile`, `backs`) | 12,322 | 10,050 |
  | `runs/v7xs-fresh/wins.jsonl` | the same profile (`configs/v7xs-fresh.toml`) | 2,391 | 2,391 |
  | `runs/v7xs-noent/wins.jsonl` | the same | 2,240 | 2,240 |
  | `runs/v7xs-winonly/wins.jsonl` | the same | 2,347 | 2,347 |
  | `runs/v7xs-stickers/wins.jsonl` | `lists = "practice"`: each game's open list drawn from its seed and put on the profile, everything unlocked (`train/sim.py` docstring) | 514 | 496 |

  Distinct across all five with the setup in the key: **15,016** (also 15,016 without it: no seed, deck and stake is in both setups). 115 share
  seed, deck and stake with a route already in `wins/routes.jsonl` (played on an unlocked profile, so a different game). Every line is
  `ordered-capped`, encoding 4; one commit per run (unlock f4e348d, fresh 74be4a3, noent and winonly 20c619f, stickers ad59bc8).
- **Replay from a setup is deterministic per game:** `Sim(unlock_profile=...)` calls `env.set_profile(prof)` with `accrue=False`
  (`harness/env.py`), so every game starts from the same locks, discoveries and profile pack, whatever was played before. `set_profile` reads
  only `locked`, `discovered` and `profile_pack`; `saves/cplus2_profile.json` has `locked` only (written before 2026-12-18), so its games start
  from its locks and a new profile's discoveries.
- **`saves/cplus2_profile.json`'s `save` field is a local path with the username.** (The chat said it would fail `tools/check_repo.py` check 6;
  check 6 exempts `wins/` as data, so it wouldn't. It is cut anyway: it names the user.)
- **Size.** `wins/routes.jsonl` is 31.3 MB with 4,922 routes, about 6.4 KB a route; 15,016 more would make it about 127 MB, over GitHub's
  100 MB limit (warning at 50 MB). About 20 files read `routes.jsonl`, most as test fixtures; its format stays as it is.
- **Keys.** A route's key is (seed, back, stake, challenge) (`train/publish_wins.py`, `train/tally.py`). A profile route with an unlocked
  route's seed, deck and stake would be dropped as already published, though it's a different game.
- **Replay record of checked training wins** (`wins/README.md`, the backlog and add7 publishes of 2027-01-01): every batch played after the
  2026-11-27 fixes replayed 100% on the untouched game (v6 line, v7 runs, v7xs-jokerless, add7's 1,016 of 1,016). The one failing batch, v4c
  (153), predates them. These five runs were played 2026-12-14 to 12-23.
- **The practice lists replay the same today:** `savelist.draw`, `put`, `sticker_draw`, `moments` are byte-identical between the stickers run's
  commit (ad59bc8) and main, and `train/copy_lists.json` hasn't changed since bd931c4 (2026-12-23). `harness/env.py` and `boot.lua` have changed
  since the unlock runs (f4e348d, 2026-12-14): the replay is what tests them (P1).
- **Fairness:** all were played in training (fair mode off), so `wins/README.md`'s A1 note applies to them as to every route there.

**Design.**
- **Setups.** `wins/setups/<name>.json` defines one. `cplus2.json` is `saves/cplus2_profile.json` with `save` cut to `saves/cplus2.jsonl` (a
  profile: replayed with `Sim(unlock_profile=...)`). `practice-lists.json` is `{"lists": "practice"}` (replayed with `Sim(lists="practice")`),
  made only if some practice-lists route needs it (P3). A route gets a `setup` field naming one; no field means everything unlocked, as every
  route today.
- **Storage.** A setup's routes go in `wins/setups/<name>.routes.jsonl.gz` (gzip with a fixed header, so the same routes give the same bytes),
  each file under 50 MB. `wins/routes.jsonl` is untouched and gets no setup routes.
- **Keys** are (seed, back, stake, challenge, setup) wherever routes are merged or counted (`publish_wins.py`'s published and near-miss sets,
  `tally.py`).
- **Replay with the setup:** `publish_wins.py` and `train/verify_games.py` build one `Sim` per (action list, encoding, setup) and read
  `.jsonl.gz`.
- **Tally.** The headline "seeds proven beatable" counts distinct (seed, deck, stake, challenge) over `routes.jsonl` and every setup file (a seed
  won both ways counts once); the block names each setup with its route count. `beaten_seeds.csv` gets a `setup` column at the end.
- **Runner:** `tools/wins_profiles.py` (pick, dedupe by the key with the setup, keep the shortest win of a key, chunks of 150) and
  `tools/wins_profiles.sh` (`publish_wins.py --replay --full` 12 at a time into `$BALATRO_WORK/wins-profiles/`, resumable).

**Test.** No comparison arm: every route is replayed on the untouched game from its setup, move for move, and kept only if it reaches the same
win (every move's index and text, the move count, the final state, the game's own win). P2: 200 `cplus2` routes drawn with
`random.Random("wins-profiles-p2")` from the picked ones, replayed with no setup. P3: all picked `practice-lists` routes replayed with no setup.
chud runs it.

**Predictions (Claude's, before the code).** Graded in a results section below.
- **P1.** At least 99% of the 15,016 replay on the untouched game from their setup and are kept: **85%**.
- **P2.** With no setup (everything unlocked), at least 90% of the 200 `cplus2` routes fail to replay to their win: **80%** (locked jokers change
  the shop from ante 1, so moves diverge early). This is what shows the setup is needed.
- **P3.** At least 99% of the `practice-lists` routes replay to the same win with no setup (the open list changes stickers, not the deal): **60%**.
- **What follows from P3 (Claude's reading of the task).** A route that replays to its win with no setup is an ordinary unlocked route: each such
  practice-lists route goes into `wins/routes.jsonl` like any other (with a note in `wins/README.md`), unless its seed, deck and stake are there
  already. A practice-lists route that replays only with its list goes into `wins/setups/practice-lists.routes.jsonl.gz`.

## Correction 2027-01-01, wins-profiles: the cplus2 setup is its locks with everything discovered, since the runs trained with the discovery leak; written after a 52-replay probe, before the run

**Whose.** Claude's, found while building, before chud's run; for chud's review.

**What the section above missed.** `docs/hypotheses-v7.md` (Added 2026-12-18, part 1) says v7xs-unlock, -fresh, -noent and -winonly **trained
with the discovery leak**: a game on a profile got the profile's locks put back and nothing else, so it kept what the worker's earlier games had
discovered. "Replay from a setup is deterministic per game" is true of today's code (the 12-18 snapshot), not of how those games were played.

**Seen before this correction (fast sim, `balatro-work/wins-profiles/probe2.py`, `probe3.py`; not the registered test):**
- The fixture route (v7xs-unlock MSGUIDTN, Red, White), untouched game: from `saves/cplus2_profile.json` as is, every move and the win are the
  same but the final state's hash differs; with no setup it replays exactly.
- 20 cplus2 wins drawn with `random.Random("probe2")` (8 unlock, 4 each of fresh, noent, winonly), from the profile as is: **14 exact, 6 with
  every move and the win the same and the final hash different**, none diverging in moves. With no setup: 6 exact, 3 final differs, 11 diverge.
- The same 20 from cplus2's locks **with everything discovered** (every center, blind and tag, as `Sim()` has them): **20 of 20 exact.**
- 12 practice-lists wins (same draw): 12 of 12 exact with their list, and 12 of 12 with no setup.

**The change.** `wins/setups/cplus2.json` is `saves/cplus2_profile.json` (`save` cut to `saves/cplus2.jsonl`) plus a `discovered` field with
every center, blind and tag: what a worker's profile held after a few games, and where the probe says these games were played from. Nothing
else changes: same test, same keep rule (every move, the move count, the final state, the game's own win), P1 to P3 graded as registered above.
A route that replays only from the profile as is, not from this one, isn't kept; the run log counts them.

**An added prediction, made after the probe (so weaker than P1):**
- **P1b.** At least 99% of the 15,016 are kept with this setup: **90%**. The miss I'd expect: games played early in a worker's life, before it
  had discovered everything.
- The probe already speaks against **P2** (14 of 20 cplus2 routes fail with no setup, 70%, under its 90%): it is graded as registered anyway.

## Results 2027-01-02: judged-006 reaches C+++ in 4,682 runs; `verify` and the deal sweep pass; T1 missed low, T2 and T3 hit; Gold came back after the stickers

**Source.** The attempt's folder (`judged/judged-006/`: `log.cplus3.jsonl`, `runs.jsonl`, `judge.json`, `judge.log`) and its script's outputs
(`judged-006/judged-006.out`, `judged-006.verify.json`, `sweep.out`, `verify.err`), read in the project chat on 2027-01-02. Graded against the
turns-in-games registration of 2026-12-29 (T1 to T3 and its "what would show the change didn't help" line), which stands as committed. Written
by Claude, reviewed by chud.

**The attempt.** chud's run, alone on the laptop: agent `0fb9266` (turns counted in games), judge `cplus3-judge-v1.2` (`8437844`), the untouched
game, a fresh profile, judge-drawn seeds, 1 worker, no run limit, 0 restarts. Started 2027-01-01 20:23:55 CST, ended 2027-01-02 02:35:16:
**525 of 525 boxes in 4,682 runs**, 622,327 sim steps, 6.183 wall hours. The Cerulean Bell crash didn't come up.

**`verify` (v1.2), on its log:** valid True, first mismatch none, runs 4,682, runs_to_525 4,682, bar 100.0 (collection 340/340, deck stakes
120/120, joker stickers 1,200/1,200, challenges 20/20). 4 h 11 min, one process. **Deal sweep** (`tests/deal_sweep.py` at `0fb9266`, 12
workers): 12,524 decisions with something hidden, 250,480 dealt worlds, 0 mismatches, 0 replay problems (5,988 s).

**Runs per step** (`runs.jsonl`, each run's `phase` and `round` from the agent's notes):

| Step | judged-006 | judged-005 |
|---|---|---|
| climb | 377 | 359 |
| locks | 198 (11 cut short, all "its lock opened") | 119 (9 cut short, the same) |
| gold, round 1 | 552: 8 of 15 decks (Blue 599, Ghost 619, Anaglyph 655, Checkered 693, Magic 916, Zodiac 932, Black 979, Green 1,093) | 425: 6 of 15 |
| challenges | 252 | 286 |
| jokerless | 668 | 585 |
| collection | 17 | 42 |
| stickers | 2,481 | 2,923 |
| gold, round 2 | 137: the other 7 (Yellow 4,551, Erratic 4,583, Red 4,622, Painted 4,661, Abandoned 4,663, Nebula 4,668, Plasma 4,682) | 196: the other 9 |
| **total** | **4,682** | **4,935** |

**Graded.**

| | Prediction (Claude's) | Result | Grade |
|---|---|---|---|
| T1 | runs to 525: point 7,179, 80% interval 4,752 to 16,840 | 4,682: 70 runs under the interval's 10% point | **MISS** (low) |
| T1 | P(above judged-005's 4,935) = 69% | below it | **MISS** (Brier 0.4761) |
| T2 | Gold on all 15 decks within one Gold turn (552 runs): 5% | 8 of 15 in the turn | **HIT** (Brier 0.0025) |
| T3 | 0 runs given up at the deal in `judge.log`: 97% | 0 | **HIT** (Brier 0.0009) |

T1's 80% interval was drawn from the spread of earlier code's attempts; judged-006 came in under it, so the spread T1 used is wider on the low
side than it gave. Among the reference network's finished attempts without give-ups (the 15 overnight saves, judged-005, L2 and judged-006),
4,682 is the 2nd fewest of 18 (the fewest is one overnight save at 3,601).

**The registered line: "Gold coming back after the stickers as in judged-005 would show that counting the turns in games did nothing for the game
count."** It came back: 7 decks in a second Gold round, 137 runs after the stickers. By that line the change did nothing for the game count. The
registration's flag stands as written: 552 is fewer Gold runs than any priced attempt needed. As registered, the turns aren't retuned on this one
attempt; whether the Gold and sticker turns take the priced attempts' own statistic is chud's call, in a new section before its code. The change's
purpose was machine independence, which `tests/turns_games_check.py` decides and which passed before the attempt.

**4,682 against 4,935 is one attempt against one attempt.** Both fall inside the spread, and the step that moved the most (stickers, 442 fewer)
isn't one the change touches except through the order, so the 253 fewer runs aren't credited to the change.

**Cplus3:** judged-006 is filed as entry 005 (self-judged) on Cplus3 PR #14, beside L2 as entry 004; it is the reference network's attempt on
`cplus3-ref-v1`'s same-moves commit and goes into that version's spread.
