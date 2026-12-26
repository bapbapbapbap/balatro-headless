# balatro-headless

[![seeds proven beatable](https://img.shields.io/endpoint?url=https%3A%2F%2Fraw.githubusercontent.com%2Fbapbapbapbap%2Fbalatro-headless%2Fmain%2Fwins%2Fbadge.json&cacheSeconds=3600)](wins/README.md)
[![highest stake beaten](https://img.shields.io/endpoint?url=https%3A%2F%2Fraw.githubusercontent.com%2Fbapbapbapbap%2Fbalatro-headless%2Fmain%2Fwins%2Fbadge_stake.json&cacheSeconds=3600)](wins/README.md)

Balatro's own game code, run headless; a learned bot that plays it seeing only what a player sees; and its wins and whole
saves, kept as moves that replay on the untouched game.

**C+++: a bot takes a new save to 100% of Balatro.** One save, from its first run, ticks all 525 boxes of the game's own
profile bar: the whole collection (340), Gold Stake on all 15 decks, a Gold sticker on all 150 jokers, and all 20
challenges. `fresh-003` did it in **7,365 runs and 2.88 hours of play** (2026-12-24), against 10,487 runs and 18.6 hours
for the first C+++ the day before. Nothing was trained along the way: the frozen policy plays, and a fixed list decides
what each run is for ([`docs/hypotheses-cplusplus.md`](docs/hypotheses-cplusplus.md#results-2026-12-24-fresh-003-reaches-c-from-run-1-7365-runs-288-h-of-play-p3-and-p4-hit-p1-and-p2-missed-p5-not-decided)).

**Status: reached, proof pending.** A save counts as proven when its runs, replayed in order on a new profile with the
game's code untouched, give 0 mismatches and the full bar. The first C+++ passed that replay with visuals stripped
(10,487 of 10,487 runs); the untouched replays of fresh-003 and of the first C+++ (copies c07 and c08) run on 2026-12-24/25 ([`docs/cplus3-first.md`](docs/cplus3-first.md)).

Not affiliated with LocalThunk or Playstack. This repository contains none of the game; it reads the game from your
own purchased copy. Our [MIT license](LICENSE) covers our tooling only.

## The C+++ save, step by step

`fresh-003`, played by add7 (below) at temperature 0, with the Jokerless challenge played by `v7xs-jokerless`. Commit
e5bcd9c, `tools/play_save.py --priced --gold-steer`. The steps run in a fixed order (`train/savelist.py`).

| Step | Runs | Hours of play | Wins |
|---|---|---|---|
| Climb (open the decks and stakes) | 466 | 0.31 | 105 |
| Locks (what unlocks only by a feat, each by its own program) | 1,602 | 0.33 | 195 |
| Gold Stake on every deck | 1,124 | 0.48 | 15 |
| 19 challenges | 255 | 0.09 | 19 |
| Jokerless | 1,442 | 0.36 | 1 |
| Collection | 35 | 0.03 | 25 |
| A Gold sticker on every joker | 2,441 | 1.27 | 102 |
| **All** | **7,365** | **2.88** | **462** |

Hours of play are the sum of each run's own seconds, on one laptop. Runs don't depend on what else the machine was
doing; hours do. Every prediction made for this save before it was played, hits and misses, is graded in the record.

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
| 2026-12-23 | First C+++ on one save: 10,487 runs, 18.6 h; fast replay passed | add7 and v7xs-jokerless |
| 2026-12-24 | C+++ from run 1 by the final algorithm: 7,365 runs, 2.88 h | add7 and v7xs-jokerless |

Since 2026-11-01, every design and prediction was committed before its code or data
([`docs/hypotheses.md`](docs/hypotheses.md)). The ledger of calls, hits and misses: [`docs/ledger.md`](docs/ledger.md).
Earlier results, v6g's per-deck Gold table among them: [`gold/README.md`](gold/README.md),
[`docs/system_card_v6g.md`](docs/system_card_v6g.md).

## Limits

- **The C+++ evidence isn't public yet.** The save files and add7's weights are on chud's machine, so only he can run
  the replay until they're released ([`docs/REPRODUCE.md`](docs/REPRODUCE.md#4-the-evidence-what-is-published-and-where)).
- **Not competitive on win rate.** add7 wins 6.77% at Gold over 15 decks; AnteZero reports about 12%. C+++ is a
  different measure: how fast a whole save gets to 100%, in runs and hours.
- **add7 learned from AnteZero.** It was trained from random weights on AnteZero v0.2.0's Gold games (MIT), then on
  with more decks. The C+++ machinery around it (the list, its order, the programs for each goal) is this project's.
- Simulator runs of the game's own code, replayed. Saves are simulated profiles, not a Steam profile, so no Steam
  achievement.
- One save so far reached C+++ from run 1 by the final algorithm. Two earlier fresh saves stopped at 522 and 524 of 525.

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

## More

- [`docs/REPRODUCE.md`](docs/REPRODUCE.md): the one guide: setup, the evidence, one command per result.
- [`docs/cplus3-first.md`](docs/cplus3-first.md): the first C+++, its fingerprints and its replays.
- [`wins/`](wins/README.md): every beaten seed (all models, all stakes) and the route format.
- [`docs/hypotheses.md`](docs/hypotheses.md): every design and prediction since 2026-11-01, committed before its data.
- [`docs/decisions/`](docs/decisions/README.md): how the repo is organized, and why.
- [`reproduce/`](reproduce/balatro_lab/README.md): the teachers, Balatro Lab and AnteZero, reproduced on the game's own code.
- [`ARCHIVE.md`](ARCHIVE.md): everything past (code, configs, weights, run outputs), in one index.

Made by chud ([bapbapbapbap](https://github.com/bapbapbapbap)) with Claude (Anthropic), which wrote the code. chud is the
author and answers for errors. Who decided, asked, designed, predicted and reviewed each test: [`docs/ledger.md`](docs/ledger.md)
(to 2026-12-24). Contact: jacobhadji05@gmail.com
