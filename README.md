# balatro-headless

**A bot took a brand-new Balatro save to 100% of the game in 4,935 runs, on one laptop.** The project simulated about 2.5 million
games to get here. Every move of that attempt replays on the game's own, untouched code.

[![C+++](https://img.shields.io/badge/C%2B%2B%2B-525%2F525_in_4%2C935_runs-brightgreen)](docs/cplus3-judge.md)
[![verify](https://img.shields.io/badge/verify-passed-brightgreen)](https://github.com/bapbapbapbap/Cplus3/blob/main/LEADERBOARD.md)
[![clean-room reproduction](https://img.shields.io/badge/clean--room_reproduction-passed-brightgreen)](docs/hypotheses-cplusplus.md)
[![games simulated](https://img.shields.io/endpoint?url=https%3A%2F%2Fraw.githubusercontent.com%2Fbapbapbapbap%2Fbalatro-headless%2Fmain%2Fdocs%2Fcensus%2Fbadge.json&cacheSeconds=3600)](docs/census/README.md)
[![seeds proven beatable](https://img.shields.io/endpoint?url=https%3A%2F%2Fraw.githubusercontent.com%2Fbapbapbapbap%2Fbalatro-headless%2Fmain%2Fwins%2Fbadge.json&cacheSeconds=3600)](wins/README.md)
[![weights](https://img.shields.io/badge/weights-MIT-blue)](https://github.com/bapbapbapbap/balatro-headless/releases/tag/add7-judged-005)
[![C+++ rules](https://img.shields.io/badge/C%2B%2B%2B_rules-10.5281%2Fzenodo.25642114-blue)](https://doi.org/10.5281/zenodo.25642114)

## What 100% means

Balatro's profile screen has a completion bar of **525 boxes**: the whole collection (340), a win at Gold Stake, the hardest
difficulty, on each of the 15 decks, a Gold sticker on each of the 150 jokers, and all 20 challenges. A joker's sticker needs a
Gold Stake win while holding that joker, and this bot wins at Gold about 7% of the time. We call the full bar **C&#8288;+&#8288;+&#8288;+** and made it
a benchmark, [Cplus3](https://github.com/bapbapbapbap/Cplus3): the fewest runs from a fresh save to all 525.

## The result

- **4,935 runs** from a fresh profile to 525 of 525 (`judged-005`, 2026-12-25/26): 665,164 decisions, 6.809 wall hours.
- **A judge played it** (release `cplus3-judge-v1.2`): the untouched game, seeds drawn by the judge, the bot sees only what a
  player sees, the judge writes the log. `verify` replayed all 4,935 runs on the untouched game: valid, 0 mismatches, bar 100%.
  A deal sweep found every world the bot deals from the player view offers the real game's moves (271,020 worlds, 0 mismatches).
- **Self-judged, not ranked:** chud ran the judge and is the entrant (Cplus3 entry 003, listed). Ranked needs a rerun by someone else;
  the weights are public.
- **Reproduced from public files (2026-12-30/31):** a fresh Linux, only Steam, GitHub and the release downloads: `verify` passed, and the
  released weights took a new save to 525 in 5,053 runs. Not independent: same person, same laptop
  ([results](docs/hypotheses-cplusplus.md)).
- Nothing was trained during the attempt: the frozen policy plays, and a fixed list decides what each run is for (`train/savelist.py`).

## Next

- **judged-006** (done, 2027-01-02): the same bot through the same judge, with the list's turns counted in games instead of wall
  seconds, so the run count belongs to the bot and not the machine. 525 boxes in 4,682 runs, `verify` valid, deal sweep 0 mismatches.
  Registered before it started: 7,179 runs, 80% interval 4,752 to 16,840, so it came in under the interval
  ([`docs/hypotheses-cplusplus.md`](docs/hypotheses-cplusplus.md), Results 2027-01-02).
- **judged-007**: the agent is a pipeline, so a better network goes into its slot and nothing else changes. AnteZero's Run95
  network (MIT) goes in, and its predicted runs are registered before the attempt.
- **Cplus3 v1.1**: rules with a Networks board, where anyone's network plays inside this pinned agent and is certified and ranked
  by runs to 525. It is released as a new version of the rules' Zenodo DOI, with judged-005, the clean-room rerun, judged-006 and
  judged-007 on the board, each with its boxes-against-runs curve.

## Check it yourself

1. **Verify the log** (no weights, about 3.5 hours on one core): Cplus3's
   [`REPRODUCE.md`](https://github.com/bapbapbapbap/Cplus3/blob/main/REPRODUCE.md), from owning Balatro on Steam to `verify`'s verdict.
2. **Rerun the bot through the judge** on fresh seeds: the same guide, with the released weights.
3. **Replay one win** in a minute: [below](#replay-a-win).

## Bests

| Best | Value | Source |
|---|---|---|
| Fewest runs to 100%, judged | 4,935 | [`docs/cplus3-judge.md`](docs/cplus3-judge.md) |
| Fewest decisions to 100%, judged | 665,164 | the same |
| Wall time to 100%, judged | 6.809 h | the same |
| Fresh saves taken to 100% | 18: judged-005, the clean-room rerun, fresh-003 and 15 overnight saves; the 16 played before 2026-12-25 gave up some Erratic deals | [`docs/hypotheses-cplusplus.md`](docs/hypotheses-cplusplus.md) |
| Training behind the policies that played | 24.0 h on one laptop (5.70 + 8.32 + 10.0) | [`docs/system_card_add7.md`](docs/system_card_add7.md), section 2 |
| First commit to judged 100% | 55 days (2026-11-01 to 12-26) | [How it got here](#how-it-got-here) |
| Games simulated | about 2.5 million, a lower bound | [`docs/census/`](docs/census/README.md) |
| Seeds proven beatable | the badge: every route replays to the game's own win | [`wins/`](wins/README.md) |
| Gold win rate, 15 decks | 6.77%, measured before the 2026-12-24 player-view fix; AnteZero reports about 12% | [`docs/hypotheses-v7.md`](docs/hypotheses-v7.md) |
| Bugs found in Balatro's own code | 2, reproduced on the untouched game: Cerulean Bell with an empty hand crashes; an unlock check can skip a locked item until the game is reopened | [`docs/hypotheses-cplusplus.md`](docs/hypotheses-cplusplus.md) (2026-12-29), [`docs/hypotheses-v7.md`](docs/hypotheses-v7.md) (2026-12-17) |
| Predictions registered before their data | 372 to 2026-12-24: 173 hit, 64 missed, the rest ungraded | [`docs/ledger.md`](docs/ledger.md) |

The seed badge counts [`wins/`](wins/README.md): training and eval wins, most on profiles with everything unlocked and 14,197 from a set
profile (`wins/setups/`: the save profile they were played from), each replayed on the untouched game from where it was played. They aren't fair-play results ([Limits](#limits)).

## Built on

Everything here stands on the pieces below. Versions are pinned in [`docs/REPRODUCE.md`](docs/REPRODUCE.md), in the table of versions.

| What | Why it's needed | Who made it, license |
|---|---|---|
| **Balatro 1.0.1o** (Windows Steam build) | The game itself: its own Lua code is what runs, read from your purchased copy. None of it is in this repo | LocalThunk and Playstack; not licensed here |
| **lupa 2.8** | Lets Python run Lua and read its tables. It is how every script here sees inside the game: legal moves, the player's view, the save | Stefan Behnel; MIT |
| **LuaJIT 2.0.5** (git `0bf80b07`) | The Lua runtime inside Balatro's Windows build. lupa ships a newer LuaJIT that hashes strings differently every run, which changes some of the game's picks, so `harness/build_lupa_luajit.sh` rebuilds lupa against 2.0.5 ([why](docs/REPRODUCE.md#why-luajit-205)) | Mike Pall; MIT. It includes code from Lua 5.1 (Lua.org, PUC-Rio; MIT) and dlmalloc (Doug Lea; public domain) |
| **LÖVE** (not used) | The engine Balatro ships in. It's replaced by `harness/love_stub.lua`, which turns graphics, audio and input into no-ops so the game's logic runs headless and unchanged | our stub; LÖVE itself is not included |
| **PyTorch 2.15, NumPy 2.5** | Training and running the policies | PyTorch contributors, NumPy developers; BSD-style and others |
| **Cython 3.3** | Builds lupa | Cython developers; Apache-2.0 |

The bots it learned from or borrowed from are listed in [Related work](#related-work).

Not affiliated with LocalThunk or Playstack. This repository contains none of the game; it reads the game from your own purchased
copy. Our [MIT license](LICENSE) covers our tooling and our released weights. Balatro (its code, art, audio, text and name) belongs
to LocalThunk and Playstack and is not included or licensed here.

## The C+++ save, step by step

<details>
<summary>judged-005 run by run: 8 steps, 4,935 runs, 310 wins</summary>

`judged-005`, through the judge (release `cplus3-judge-v1.2`). Played by add7 (below) at temperature 0 with `--priced`,
with the Jokerless challenge played by `v7xs-jokerless`. The steps run in a fixed order (`train/savelist.py`); Gold took two
turns. From the system card, [section 5](docs/system_card_add7.md#5-inside-the-attempt), counted from the judge files.

| Step (turn) | Runs | Run numbers | Won | Hours of play | Boxes ticked |
|---|---|---|---|---|---|
| Climb: open the decks and stakes (1) | 359 | 1-359 | 106 (29.5%) | 0.725 | 269 |
| Locks: what unlocks only by a feat, each by its own program (1) | 119 | 360-478 | 47 (39.5%) | 0.266 | 40 |
| Gold Stake on every deck (1) | 425 | 479-903 | 6 | 0.532 | 39 |
| Challenges (1) | 286 | 904-1,189 | 19 (6.6%) | 0.374 | 19 |
| Jokerless (1) | 585 | 1,190-1,774 | 1 (0.2%) | 0.427 | 1 |
| Collection (1) | 42 | 1,775-1,816 | 33 (78.6%) | 0.115 | 19 |
| A Gold sticker on every joker (1) | 2,923 | 1,817-4,739 | 89 (3.0%) | 4.055 | 127 |
| Gold Stake on every deck (2) | 196 | 4,740-4,935 | 9 | 0.243 | 9 |
| **All** | **4,935** | | **310** | **6.737** | **523** |

The other 2 of the 525 boxes are on every fresh profile. Hours of play are the sum of each run's own seconds; the attempt's
wall time was 6.809 h. In judged-005 the order ended some turns by those seconds, so the run count depended on the machine
(Limits). No predictions were registered for judged-005 ([`docs/cplus3-judge.md`](docs/cplus3-judge.md#result-2026-12-26-judged-005-reaches-c-in-4935-runs-verify-and-the-deal-sweep-pass)).

`fresh-003`, the earlier unjudged save (7,365 runs, played by the bot's own script before the judge; its steps and graded
predictions are in [`docs/hypotheses-cplusplus.md`](docs/hypotheses-cplusplus.md#results-2026-12-24-fresh-003-reaches-c-from-run-1-7365-runs-288-h-of-play-p3-and-p4-hit-p1-and-p2-missed-p5-not-decided)),
replayed whole on the untouched game on 2026-12-24/25: 0 mismatches, `SAVE 100% PROVEN`. The spread, unjudged: that night 15
of 18 new saves played by fresh-003's code reached C&#8288;+&#8288;+&#8288;+ in 4,508 to 17,432 runs as played, and 3 stopped on crashes
([`docs/hypotheses-cplusplus.md`](docs/hypotheses-cplusplus.md#results-2026-12-29-the-overnight-saves-of-2026-122425-18-new-saves-from-run-1-and-three-untouched-replays-15-saves-reached-c-3-stopped-on-crashes)).
Those counts include 268 to 1,981 runs per save given up at the deal. With the give-ups taken out, judged-005 added, and the crashed
saves counted as cut short, the median is 7,179 runs and 80% fall between 4,752 and 16,840 (prediction T1 for judged-006, in the
turns-in-games section of the same file).

</details>

## Replay a win

Anyone with Balatro 1.0.1o on Steam can check any won run here without our weights: the game is deterministic, so a
seed and its moves are the whole run. HTBDF155 at Gold Stake, won on 7 decks:

```bash
# one-time setup from your Steam copy (Windows + WSL): docs/REPRODUCE.md
python3 -c "import json; [print(l, end='') for l in open('wins/routes.jsonl') if json.loads(l)['seed'] == 'HTBDF155']" > htbdf155.jsonl
python3 train/verify_games.py --src ~/balatro/local/source htbdf155.jsonl --full
```

`--full` runs the game with nothing stripped and checks every move, the move count, the final state and the win. A
whole save replays the same way, in order from a new profile: `train/verify_games.py --save <save>.jsonl --full`.

## How it got here

| Date | Result | Policy |
|---|---|---|
| 2026-11-01 | First PPO bot; first wins at Red Deck, White Stake | 0.1 |
| 2026-11-22 | First Gold Stake win (seed QLZFCTL8) | v6g, taught by Balatro Lab's bot, then PPO |
| 2026-11-24 | Gold Stake wins on all 15 decks from a policy trained on Red Deck alone; 114 routes replayed | v6g (`v6g-r660`, released) |
| 2026-12-13 | Gold Stake on all 15 decks at 1,016/15,000 = 6.77% | add7, a student of AnteZero v0.2.0 |
| 2026-12-14 | Completionist+ (Gold on every deck) from a new save, proven: 626 runs, 0 mismatches | add7 |
| 2026-12-21 | Every challenge won at least once, Jokerless by `v7xs-jokerless` in training (23 wins, replayed) | add7 and v7xs-jokerless |
| 2026-12-23 | First C&#8288;+&#8288;+&#8288;+ on one save: 10,487 runs, 18.6 h; fast replay passed | add7 and v7xs-jokerless |
| 2026-12-24 | C&#8288;+&#8288;+&#8288;+ from run 1 (fresh-003, unjudged, with give-ups at the deal): 7,365 runs, 2.88 h | add7 and v7xs-jokerless |
| 2026-12-25 | fresh-003, c07 and c08 replayed whole on the untouched game: 0 mismatches, bar 100% | add7 and v7xs-jokerless |
| 2026-12-26 | C&#8288;+&#8288;+&#8288;+ proven through the judge (judged-005, self-judged): 4,935 runs, 6.809 wall hours; verify passed on the untouched game | add7 and v7xs-jokerless |

Since 2026-11-01, designs and predictions have been committed before their code or data
([`docs/hypotheses.md`](docs/hypotheses.md)); every exception found, such as a call first made in chat or a rule changed after
its data, is logged in [`docs/transparent-changes.md`](docs/transparent-changes.md). The ledger of calls, hits and misses: [`docs/ledger.md`](docs/ledger.md).
Earlier results, v6g's per-deck Gold table among them: [`gold/README.md`](gold/README.md),
[`docs/system_card_v6g.md`](docs/system_card_v6g.md).

## Limits

The weakest point: 4,935 comes from one machine. Both finished attempts ran on the same laptop, with turns that depend on its
speed. Where a limit can be removed, it says how.

- **Turns in wall seconds.** judged-005's step order budgeted some turns by wall seconds, so the same bot on other hardware
  plays a different attempt: Gold's first turn ended at run 903 with 6 of 15 decks done, and the other 9 came in runs 4,740
  to 4,935 (system card, section 4). How much this moves the count isn't measured; the clean-room rerun used the same turns
  on the same laptop. The fix: since 2026-12-29 the turns are counted in games (`train/savelist.py`), and the next attempt
  uses them. judged-005 stays as played.
- **Self-judged, not ranked.** chud ran the judge and is the entrant, so judged-005 can't show it wasn't picked from
  several. It is his 5th attempt through the judge; the 4 before were stopped short of 525, 3 for judge faults and 1 for a
  bot change ([`docs/cplus3-judge.md`](docs/cplus3-judge.md#releases-and-judged-attempts)), so no finished attempt was set
  aside, and the one finished since, the clean-room rerun, is reported above. The fix: a rerun by someone else; the weights
  are public.
- **Two finished attempts.** judged-005 (4,935 runs) and the clean-room rerun (5,053 runs, its log not published yet) are
  the only attempts of this bot that reached 525, both on one laptop. The rerun came in under the 7,200 registered for it;
  none was registered for judged-005 ([`docs/hypotheses-cplusplus.md`](docs/hypotheses-cplusplus.md), Results 2027-01-01).
  The overnight saves ran older code and don't give this bot's spread. The fix: more attempts, with turns in games, judged
  by someone else.
- **The 6.77% predates the fairness fix.** add7's Gold win rate over 15 decks (2026-12-13) was measured before the audit
  of 2026-12-24 found plays with a face-down card encoded from the card's real face (leak A1,
  [`docs/hypotheses-cplusplus.md`](docs/hypotheses-cplusplus.md), Results 2026-12-24), so it may overstate the policy. It
  hasn't been measured since. AnteZero reports about 12%. The judged attempts are unaffected: the bot sees only the player
  view. The fix: a 15-deck Gold eval played through the player view.
- **The seed badge isn't fair play.** It counts training and eval wins, played with the same leak. Each replays to a win on
  the untouched game, so the seeds are beatable; the fair-play results are the judged attempts ([`wins/`](wins/README.md)).
- **A crash in the game's own code can end an attempt.** Balatro 1.0.1o crashes when the Cerulean Bell meets an empty
  hand. The judge journals each move before playing it, so a restart replays the crashing move and crashes again, though
  C&#8288;+&#8288;+&#8288;+ says an attempt resumes after a crash (read from the judge's code, not tried). 2 of the 1,526 Fragile runs on record
  crashed and an attempt plays about 76, so about 1 attempt in 10 would meet it; neither finished attempt did
  ([`docs/hypotheses-cplusplus.md`](docs/hypotheses-cplusplus.md), "The `settle` crash"). The fix: a rule for crashes in
  the game itself, in a new version of the C&#8288;+&#8288;+&#8288;+ rules.
- **The joker rule's prices come from earlier play** of the same bot on 12 copies of an earlier save. No seed carries over,
  but the bot didn't start knowing nothing.
- **add7 is a student of AnteZero.** Trained from random weights on AnteZero v0.2.0's Gold games (MIT), then on more decks.
  The C&#8288;+&#8288;+&#8288;+ machinery around it (the list, its order, a program for each goal) is this project's.
- **Simulated profiles.** The game's own code runs headless and every run replays on the untouched game, but the saves are
  simulated profiles, not a Steam profile, so no Steam achievements.
- **Earlier saves gave up deals.** fresh-003 (Cplus3 entry 001) and the overnight saves ran code that gave up Erratic deals
  (1,303 of fresh-003's runs), removed in #210 (2026-12-25). Two earlier fresh saves stopped at 522 and 524 of 525. Only
  judged-005 and the clean-room rerun reached 525 from run 1 with no deal given up.

## Related work

- **AnteZero** ([namecallfilter/antezero](https://github.com/namecallfilter/antezero)): a PPO policy on a Rust
  reimplementation; add7's teacher. Its v0.1.0 (2026-11-12), trained on Red Deck White Stake only, already reported
  1-2% at Gold on six decks; its v0.2.0 (2026-11-20), trained on every deck and stake, reports about 12% at Gold over
  all 15. Both came before our 15-deck result (2026-11-24). Its simulator can hide face-down cards from the policy (`obs_hide_face_down`, off by default, on in its training recipe).
- **Balatro Lab** ([KvashaIhor/balatro-lab](https://github.com/KvashaIhor/balatro-lab)): the hand-built bot v6g was
  taught by. Its `scripts/probe_leaks.py` tested for hidden-information leaks before our fairness audit did, and
  its record has the draw-pile-order leak we found again on 2026-12-21 (`docs/hypotheses-cplusplus.md`, "prior art for the fairness audit's leaks").
- **Atol8/balatro-ai** ([Attol8/balatro-ai](https://github.com/Attol8/balatro-ai)): an LLM with exact scoring
  tools; two Black Deck Gold Stake wins in the real game.
- **Periasami, Gupta, Cheng and Rosales (2026)**, "Reinforcement Learning for the Game of Balatro: A Fast Simulator and
  Two-Policy Training Approach" ([arXiv 2610.39049](https://arxiv.org/abs/2610.39049), posted 2026-10-30, before this
  repo's first commit): separate policies for the round and the shop, with the round's cash and round-won rewards credited
  to the shop, and a shop entropy schedule. v4 took the routed credit and the entropy schedule from it (2026-11-09,
  `docs/hypotheses-v4.md`), and the round/shop split (`phase_split`) is in every policy since, v6g and add7 included. Its
  own agent never won a run (mean max ante about 3).

## More

- [`docs/REPRODUCE.md`](docs/REPRODUCE.md): the one guide: setup, the evidence, one command per result.
- [`docs/cplus3-judge.md`](docs/cplus3-judge.md): the judge and every attempt played through it, judged-005 included.
- [`docs/cplus3-first.md`](docs/cplus3-first.md): the first C&#8288;+&#8288;+&#8288;+, its fingerprints and its replays.
- [`wins/`](wins/README.md): every beaten seed (all models, all stakes) and the route format.
- [`docs/hypotheses.md`](docs/hypotheses.md): every registration since 2026-11-01, with its results; the exceptions are in
  [`docs/transparent-changes.md`](docs/transparent-changes.md).
- [`docs/decisions/`](docs/decisions/README.md): how the repo is organized, and why.
- [`reproduce/`](reproduce/balatro_lab/README.md): the teachers, Balatro Lab and AnteZero, reproduced on the game's own code.
- [`weights/README.md`](weights/README.md#the-weights-archive-every-checkpoint-and-eval-file-a-recorded-result-was-measured-on): the released weights, and the weights archive: every recorded result traced to the checkpoint and eval files it was measured on, and those files published.
- [`ARCHIVE.md`](ARCHIVE.md): everything past (code, configs, weights, run outputs), in one index.

Made by Jacob Hadjiyanis (chud, [bapbapbapbap](https://github.com/bapbapbapbap)) with Claude (Anthropic), which wrote the code.
chud is the author and answers for errors. Who decided, asked, designed, predicted and reviewed each test: [`docs/ledger.md`](docs/ledger.md)
(to 2026-12-24). Contact: jacobhadji05@gmail.com
