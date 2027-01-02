# Beaten seeds

<!-- tally:start -->
**Seeds proven beatable: 19,503** (24 by model 0.1, 179 by model 0.2, 232 by model 0.3, 1,016 by model add7, 113 by model moe, 790 by model moe2, 51 by model resolve, 2 by model v4, 1,616 by model v4b, 1 by model v4c, 263 by model v5, 47 by model v6, 3 by model v6c900, 93 by model v6d-r1, 158 by model v6dt, 22 by model v6e, 11 by model v6eb, 181 by model v6g, 73 by model v6gd, 9 by model v6m2, 7 by model v7m, 2 by model v7s, 3 by model v7xs, 1 by model v7xs-add7, 2 by model v7xs-ctl, 1,413 by model v7xs-fresh, 23 by model v7xs-jokerless, 1,862 by model v7xs-noent, 485 by model v7xs-stickers, 9,627 by model v7xs-unlock, 1,194 by model v7xs-winonly; 60 on Abandoned Deck, Gold Stake, 46 on Anaglyph Deck, Gold Stake, 27 on Black Deck, Gold Stake, 673 on Blue Deck, Gold Stake, 3,190 on Blue Deck, White Stake, 68 on Checkered Deck, Gold Stake, 2,819 on Checkered Deck, White Stake, 61 on Erratic Deck, Gold Stake, 2,584 on Erratic Deck, White Stake, 82 on Ghost Deck, Gold Stake, 127 on Green Deck, Gold Stake, 23 on Jokerless, challenge, 95 on Magic Deck, Gold Stake, 65 on Nebula Deck, Gold Stake, 25 on Painted Deck, Gold Stake, 46 on Plasma Deck, Gold Stake, 30 on Red Deck, Black Stake, 18 on Red Deck, Blue Stake, 127 on Red Deck, Gold Stake, 46 on Red Deck, Green Stake, 4 on Red Deck, Purple Stake, 6,062 on Red Deck, White Stake, 168 on Yellow Deck, Gold Stake, 2,957 on Yellow Deck, White Stake, 100 on Zodiac Deck, Gold Stake). Each one is a route in [`routes.jsonl`](routes.jsonl) or, won from a set profile, in [`setups/`](setups/) (14,197 on the cplus2 profile; a seed won both ways counts once) that was replayed move for move to the same win before it was listed. This is the project's production count, updated each time wins are published.

**naneinf seeds proven: 0.** A seed counts once its route in [`../naneinf/proven.jsonl`](../naneinf/proven.jsonl) replays move for move to a played hand with non-finite chips (see `naneinf/README.md`).

**Highest stake beaten: 8 of 8 (Gold Stake).**

**Final-boss near misses: 1,491.** Seeds where the bot reached the Ante 8 boss and lost it, kept with their routes in [`near_misses.jsonl`](near_misses.jsonl): median 61% of the boss's target scored, 209 at 90% or more. Until 2026-11-03 these were counted as wins (see the CHANGELOG at the tag archive-2026-11-25, 0.13.2).
<!-- tally:end -->

The proof that Balatro can be beaten, from the first of these seeds, and the first seed for each
part of a full save: [`../docs/proof.md`](../docs/proof.md).

Each line of `routes.jsonl` is a run of Balatro won by the bot, with everything needed to replay it:
the seed, the deck and stake, and every move it made. `beaten_seeds.csv` lists the same seeds.

A seed listed here is proven winnable: the route is the proof. The game is deterministic, so the
same moves from the same seed produce the same run, ending in a win, however the moves were chosen.

**What the bot saw (corrected 2027-01-01).** This page used to say every seed here was won by fair
play, the bot seeing only what a player sees. That isn't shown. Every win here was played in training
or an eval, where the bot's inputs are read from the real game; the fairness audit of 2026-12-24 found
that a play involving a face-down card was encoded from the card's real face there (leak A1,
`docs/hypotheses-cplusplus.md`, on The House, The Wheel, The Mark and The Fish). The bot never saw the
draw order or the game's random state. The fair-play results are the judged C+++ attempts, where the bot
plays only from worlds dealt from the player view (`docs/cplus3-judge.md`).

## Setup the seeds were won on
- Balatro **1.0.1o-FULL**, `Balatro.exe` SHA-256
  `0D75FE164ACCF3312734D4B37AC98788DD15F0B8E4F9BB8B7F90C4E59DE93F47`, **unmodded**.
- A profile with **everything unlocked** (which jokers, tags and vouchers can appear depends on
  unlocks, so a fresh profile plays the same seed differently).
- The deck and stake on each line (Red Deck at White, Green, Black, Blue, Purple and Gold Stake; all 15 decks at Gold Stake).
- Or a challenge (`challenge` on the line; the Jokerless wins of v7xs-jokerless): the challenge's own deck and rules at White Stake,
  started as the game's challenge menu starts it.

### Setups
Some wins were played from a set profile instead of everything unlocked (`docs/hypotheses-cplusplus.md`, 2027-01-01, the wins-profiles
task). A route like that has a `setup` field naming `setups/<name>.json`, and it is stored in `setups/<name>.routes.jsonl.gz`, never in
`routes.jsonl`. Every game replays from the same setup, whatever was played before it.
- **`cplus2`**: save cplus2's profile (15 jokers and 4 vouchers locked, everything else unlocked) with every card, blind and tag discovered,
  in save mode. The v7xs-unlock, -fresh, -noent and -winonly runs trained from it, at White Stake on Checkered, Red, Blue, Erratic and Yellow.
  Those runs kept what a worker's earlier games had discovered (the leak fixed 2026-12-18, `docs/hypotheses-v7.md`), so their games were
  played with everything discovered. From the profile's own discoveries some routes end in a different final state.
- **`practice-lists`** (`{"lists": "practice"}`): everything unlocked, with each game's open C+++ list drawn from its seed and put on the
  profile (`train/savelist.py`; the v7xs-stickers run). No setup file holds them: all 496 kept also won with no setup (the wins-profiles P3
  test, 496 of 496), so they are in `routes.jsonl` as everything-unlocked routes (485 new; 11 were already there). Their `source` is the P3
  test's chunk (`p3/`), and the tally names them v7xs-stickers.

A route's key is its seed, deck, stake, challenge and setup: a seed won from a setup and the same seed won unlocked are two games, and both
routes are kept. The tally counts each seed once, however many ways it was won.

**Published 2027-01-01: 2,402 more.** Every training win on the laptop's record that fits this page (everything unlocked, a
whole run, never published before), picked by `tools/wins_backlog.py` and replayed on the untouched game with the corrected
win check (`train/publish_wins.py --replay --full`): 2,690 tried, 2,402 kept. Not kept: 153 of v4c's, whose moves don't match
today's action list (the saved move isn't the one offered at that step), and 135 of the pre-2026-11-03 `resolve` lines, which
replay exactly but lose to the Ante 8 boss. 110 near misses left `near_misses.jsonl` because their seeds are now won. Not on
this page yet: about 15,000 wins played from a save's profile (the v7xs unlock, fresh, noent, winonly and stickers runs), the
judged attempts and saves, since a route here assumes everything unlocked.

**Published 2027-01-01: add7's 15-deck Gold eval, 1,016 more.** Every win of add7's eval of 2026-12-06/07 (1,000 Gold seeds on
each of the 15 decks, everything unlocked, temperature 0; `docs/hypotheses-v7.md`, Results 2026-12-13), turned into routes by
`tools/add7_wins.sh` (`tools/ladder_to_routes.py`: the fast sim and the untouched game both win with the same final state): 1,016
of 1,016 kept, 0 mismatches. Played before the 2026-12-24 player-view fix, so the A1 note above applies.

A win is the game's own: the Ante 8 Boss Blind beaten, so the game runs `win_game()` and records
the win. In code, `G.GAME.won` and not `GAME_OVER`. `G.GAME.won` alone is not enough: the game sets
it at the end of the Ante 8 boss round whether or not the boss was beaten.

## Final-boss near misses: `near_misses.jsonl`
Until 2026-11-03 the harness read `G.GAME.won` alone, so 1,114 runs that reached the Ante 8 boss and
ran out of hands were published here as wins. `tools/recount_wins.py` (at tag `pre-launcher`, `ARCHIVE.md`) replayed all 1,549 published
routes with the corrected check: 435 are wins and stay in `routes.jsonl`; the 1,114 losses moved to
`near_misses.jsonl`. They stay posted. Each line is the full route, which replays exactly, plus
`recount.end`: the final state (`GAME_OVER`), the boss, the chips scored and the boss's target.
They are the project's record of runs that got to the last fight, and its data on that fight.

## Independent check on the untouched game (2026-11-03)

> **Correction (2026-11-03, later).** These checks confirmed that each route reproduces its run
> exactly. They read the outcome from `G.GAME.won` alone, so they also passed the 1,114 routes that
> lost to the Ante 8 boss; "the same win" below means the same run. See "Final-boss near misses".
The 850 seeds published on 2026-11-02 (every seed after the first 121) were published as
training-verified: each win had been replayed exactly in the training sim, which strips visuals.
They were then all replayed again on the **untouched** game (`--full`, nothing stripped), move by
move, in the cloud. **850 of 850 reproduced the same win: the same moves, the same number of moves,
and the same final state.** The first 121 were replayed on the untouched game when they were
published.

The 578 seeds published on 2026-11-03 (all model 0.3's) were checked the same way, on chud's
machine (`tools/verify_new.sh c22251e 12`): **578 of 578 reproduced the same win.** Every one of
the 1,549 published seeds has now been replayed on the untouched game.

## Checking a route
With the game source extracted from your own copy (see [`../docs/REPRODUCE.md`](../docs/REPRODUCE.md); no game code is in
this repository):

    python3 train/verify_games.py --src <game source> wins/routes.jsonl --wins-only --full

replays every route on the untouched game and checks every move, the number of moves, the final
state and the win. `--full` runs the game with nothing stripped. Pass a setup's file (`wins/setups/cplus2.routes.jsonl.gz`) the same way:
each route replays from the setup it names.

## Route format
- `seed`, `back`, `stake`: the run to start.
- `actions` / `enc`: which action list the moves index (absent means `subsets` / `1`, the v1 setup) (`subsets`: one move per play/discard with
  the selected hand positions; `ordered`: the same plus the lead card, Death's direction and boss
  rerolls; `ordered-capped`: `ordered` with chains of joker drags capped) and the encoding version.
- `acts`: every move as an index into the legal moves at that point; `desc`: the same moves as text,
  e.g. `select_blind`, `play 1,3,5` (hand positions, left to right), `buy 2`, `use_consumable 1 2,4`.
  The replay checks both, so a route can't silently drift.
- `n` (moves), `final` (hash of the final state), `progress` (blinds, bosses, won).
- `setup`: the setup every game of it starts from (`setups/<name>.json`, see "Setups"); absent means everything unlocked, as on every line
  of `routes.jsonl`.
- How it was found: `mode` (training or eval game), `iteration` (training round), `retry` (a seed
  retried after an earlier loss), `source` (`v1/wins.jsonl` = the main v1 run; `low`/`high` and
  `off`/`on` = the arms of the learning-rate and self-imitation A/B tests, which played from v1's
  weights), `commit` (the trainer's code version).

Multiple wins on one seed: the shortest is kept.

Released model weights are in [`../weights/`](../weights/README.md).
