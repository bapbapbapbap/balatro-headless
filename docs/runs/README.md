# Training runs: the current lineage

One page per run on main: what it was, what was registered and scored for it, and what it left behind. The record
itself stays where it is (`docs/hypotheses-v6.md`, `wins/`), unedited. Every earlier run's page is at its tag in
[`ARCHIVE.md`](../../ARCHIVE.md).

| Run | Dates (CST) | What it was | Result |
|---|---|---|---|
| [v6e](v6e.md) | 2026-11-21 | imitation of Balatro Lab's bot from random weights, all 3,599 teacher games, up to 16 passes | 254/600 at White, t0; agreement 74.1% |
| [v6dt](v6dt.md) | 2026-11-22 | v6e's imitation continued (DAgger round 1's twin, without the DAgger games) | 273/600 at White, t0 (best student); agreement 75.4% |
| [v6g](v6g.md) | 2026-11-22 → 11-23 | PPO on our reward alone at Gold Stake, Red Deck, from v6dt; 10 critic-only rounds first; no teacher | best.pt = round 660; Gold wins on all 15 decks zero-shot ([`gold/`](../../gold/README.md)); 174/600 at White |
| [v6gd](v6gd.md) | 2026-11-26 → 11-27 (766 rounds, stopped by chud) | v6g with one change: every game's deck drawn uniformly from all 15 | at round 660, Gold, 15 decks × 600: 9.73 blinds vs v6g's 10.03 (z -7.45), lower on 14 of 15 decks; wins 4 vs 4 |
| [v7s](v7s.md) | 2026-12-02 → 12-03 | v7 size pilot: imitation of AnteZero's bot from random weights, 18,000 Gold games (Blue, Green, Yellow), 1.22M parameters | done: Gold 9.07% (Blue, Green, Yellow pooled); not picked |
| [v7m](v7m.md) | 2026-12-02 → 12-03 | the same at v6's size, 3.23M parameters | done: Gold 9.10% (Blue, Green, Yellow pooled); not picked |
| [v7xs](v7xs.md) | 2026-12-02 → 12-03 | the same at 0.56M parameters | done: Gold 9.47% (Blue, Green, Yellow pooled); the size rule picked it |
| [v7xs-ctl](v7xs-ctl.md) | 2026-12-06 → 12-06 | v7xs + 12 passes on the same B/G/Y data: the control for extra passes | done: Gold 6.25% (15 decks) |
| [v7xs-add7](v7xs-add7.md) | 2026-12-06 → 12-07 | v7xs + 12 passes on B/G/Y plus the 7 flagged decks' teacher data | done: Gold 6.77% (15 decks), best v7 |
| [v7xs-unlock](v7xs-unlock.md) | 2026-12-14 to 12-15 | stage 2 practice: PPO from add7 to unlock the 15 jokers still locked on save cplus2 | stopped (10 h); no gain, updates cut short; add7 stays in use |
| [v7xs-fresh](v7xs-fresh.md) | 2026-12-15 | the stale-data test: v7xs-unlock from round 20 with `--overlap 0` | stopped (2 h); updates ran whole, wins still fell |
| [v7xs-noent](v7xs-noent.md) | 2026-12-15 → | v7xs-fresh with no entropy bonus | done: 789/1,000 at White, t0; no measurable change from its start |
| [v7xs-winonly](v7xs-winonly.md) | 2026-12-15 → | v7xs-fresh paid for winning only | done: 808/1,000 at White, t0; no measurable change from its start |
| [v7xs-finisher](v7xs-finisher.md) | not trained | PPO from v7xs-jokerless on Blue Gold and 7% Jokerless, paid for boxes ticked on the C+++ list | replaced by v7xs-stickers before its first round |
| [v7xs-stickers](v7xs-stickers.md) | 2026-12-23 (77 rounds, stopped by chud) | PPO from add7 on Blue Gold, paid for boxes ticked on the C+++ list | got worse: 14 to 5 eval wins of 120 by round 60; not tested |
| [v7xs-jokerless](v7xs-jokerless.md) | 2026-12-20 → 12-21 | PPO from add7 on the Jokerless challenge alone, paid for blinds beaten (build shaping on, self-imitation) | finished: 8.12 blinds a game against add7's 4.27, 0 wins in 1,000 |

All: unmodded 1.0.1o. v6: Red Deck for training, except v6gd (all 15); v7: AnteZero's Gold games on Blue, Green, Yellow. Run folders on chud's machine: `balatro-work/runs/<run>/`.

## Getting one run's routes

`wins/routes.jsonl` stays one file (the trainer, the checks and the tally read it). To take out one run's routes:

```
python3 -c "import json,sys; [print(l,end='') for l in open('wins/routes.jsonl') if json.loads(l)['source'].split('/')[0]==sys.argv[1]]" v6g > v6g_routes.jsonl
```
