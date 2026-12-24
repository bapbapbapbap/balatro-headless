# Archive

The one index of everything past (decision record [0002](docs/decisions/0002-one-archive.md)): every tag, commit,
release and folder that holds something no longer in use, wherever it is stored. Nothing past is listed anywhere else.
The record (registrations, results, closures) is never archived: all of it is on main in `docs/` (index:
[`docs/hypotheses.md`](docs/hypotheses.md)). What is archived is code, configs, run pages, system cards, old weights and
the outputs of finished runs.

**Fetch one file:** `git show <tag>:<path>` (e.g. `git show archive-2026-11-25:docs/system_card_moe2.md`).
**Re-run an old run exactly:** `git worktree add /tmp/old <tag>`, then launch as that run's page (at the tag) says.
Each checkpoint also records its commit, the game exe's hash and its full settings in `provenance.json`.

## The cleanup of 2026-11-25
`archive-2026-11-25` is main with every open branch merged (v6-win-attempts, PR #130's Gold wins, PR #131's
BalatroBench comparison), just before the cleanup removed what the current lineage doesn't use: per-run docs and
registrations of v1-v5 and moe/moe2 (`docs/hypotheses-*.md`, `docs/runs/*.md`, `docs/closed_hypotheses.md`, the
moe2 system card, model and evaluation pages), the configs of v4b, v5, v6, v6c450, v6c900, v6d, v6eb, v6m2, the
v4/v4b analysis scripts, the stage scripts (`train/step1-3.sh`, `dagger_round.sh`), the Immolate seed check
(`tools/immolate/`), released weights 0.1-1.0 and moe2-pins0, and the
CHANGELOG to 2026-11-25. The pre-2026-11-09 hypotheses file in one piece is at commit e3778d0. The hypotheses files and
`closed_hypotheses.md` returned to main on 2026-12-20, unedited (decision record 0002).

## Runs (tag = the commit the run launched from, from its `runs/<run>/provenance.json`)
| Tag | Commit | Run | Dates (CST) | Result | Page (at the tag) |
|---|---|---|---|---|---|
| `run-v1` | fac476b | v1, model 0.1 | 2026-11-01 → 11-02 | first PPO bot; 24 published wins | `docs/runs/v1.md` |
| `run-v2` | 95480b9 | v2, model 0.2 | 2026-11-02 | 179 published wins | `docs/runs/v2.md` |
| `run-v2b` | 34bb1f4 | v2b, models 0.3 and 1.0 | 2026-11-02 → 11-03 | 232 published wins; 1.0 released | `docs/runs/v2b.md` |
| `run-moe` | 17c1602 | moe | 2026-11-03 → 11-04 | stopped on the stall rule | `docs/runs/moe.md` |
| `run-moe2` | 3d5b12f | moe2, moe2-pins0 | 2026-11-04 → 11-05 | 790 published wins; pins0 released | `docs/runs/moe2.md` |
| `run-v4` | fd02b0d | v4 | 2026-11-09 → 11-10 | best eval 4.68; learned to sell its jokers | `docs/runs/v4.md` |
| `run-v4b` | 8a186ae | v4b | 2026-11-10 → | best eval 8.31 (round 240); continued on 809e40c with the sell stop off | `docs/runs/v4b.md` |
| `run-v4c` | e16a63d | v4c | 2026-11-14 → | swap move, offer values for swaps and packs; best 12/600 wins | `docs/runs/v4c.md` (branch `v4c`) |
| `run-v5` | e1504ad | v5 | 2026-11-15 → 11-16 | stopped by chud at round 278; best eval stayed round 0's | `docs/runs/v5.md` |
| `run-v6` | 8a11d21 | v6 stage 1 | 2026-11-19 → 11-20 | 78/600; agreement 68.0% | `docs/runs/v6.md` |
| `run-v6c` | fee0e8b | v6c450, v6c900, v6m2 | 2026-11-20 | step 1 scaling and continuation arms | `docs/runs/v6c450.md` |
| `run-v6e` | ed75c1d | v6e, v6eb | 2026-11-21 | v6e 254/600 t0 (current lineage); v6eb 245 | `docs/runs/v6e.md` (on main) |
| `run-v6d` | e0ff1f5 | v6d round 1, v6dt | 2026-11-22 | DAgger 244 t0; its twin v6dt 273 (current lineage) | `docs/runs/v6dt.md` (on main) |
| `run-v6g` | 74eeab7 | v6g | 2026-11-22 → 11-23 | best.pt r660; Gold on 15/15 decks zero-shot | `docs/runs/v6g.md` (on main) |
| `run-v6gd` | 9553f0f | v6gd | 2026-11-25 → 11-27 | v6g with the deck mixed; below v6g on 14 of 15 decks at Gold | `docs/runs/v6gd.md` (on main) |
| `run-v7m`, `run-v7s`, `run-v7xs` | 94ba722 | v7 size pilot | 2026-12-02 → | students of AnteZero v0.2.0; results in `docs/hypotheses-v7.md` | `docs/runs/v7*.md` (on main) |
| `run-v7xs-ctl`, `run-v7xs-add7` | 4d56b13 | v7xs-ctl, v7xs-add7 | → 2026-12-07 | Gold, 15 decks: ctl 6.25%, add7 6.77% (add7 is the policy every save uses) | `docs/runs/v7xs-ctl.md`, `v7xs-add7.md` (on main) |
| `run-v7xs-unlock` | f4e348d | v7xs-unlock | 2026-12-14 → 12-15 | PPO for unlocks; no gain over add7 | `docs/runs/v7xs-unlock.md` (on main) |
| `run-v7xs-fresh` | 74be4a3 | v7xs-fresh | 2026-12-15 | stale-data test, 35 rounds | `docs/runs/v7xs-fresh.md` (on main) |
| `run-v7xs-noent`, `run-v7xs-winonly` | 20c619f | v7xs-noent, v7xs-winonly | 2026-12-15 → 12-16 | entropy and reward tests; none beat add7 | `docs/runs/v7xs-noent.md`, `v7xs-winonly.md` (on main) |
| `run-v7xs-jokerless` | 4b8cee9 | v7xs-jokerless | 2026-12-20 → 12-21 | PPO on Jokerless alone: 8.12 blinds a game against add7's 4.27, 0 Jokerless wins in 1,000 | `docs/runs/v7xs-jokerless.md` (on main) |
| `run-v7xs-stickers` (tag not made yet) | ad59bc8 | v7xs-stickers | 2026-12-23 | PPO from add7 paid for boxes ticked; got worse, stopped at round 77 of 200 | `docs/runs/v7xs-stickers.md` (on main) |

The ten tags from `run-v6gd` down are created by the command in PR #179 (chud's clone); until then, use the commit.

v3 never trained: its code is at `pre-launcher`.

## Code retired from main earlier
| Tag | Commit | What |
|---|---|---|
| `pre-launcher` | 26061d7 | every per-run script before the launcher (`train/run_*.sh`, `tools/start_v2b.sh`), `tools/watch_v1.ps1`, `tools/recount_wins.py` |
| `archive-hand-focus-bots` | 4a401f6 | one bot per poker hand; became the hand experts of moe |
| `archive-known-winnable-seeds` | 23f1105 | training on known-winnable seeds |

## Releases
`0.03` (7552ae6): the 0.3-beta weights commit. Weights 0.1, 0.2, 0.3-beta, 1.0 and moe2-pins0 are in `weights/` at
`archive-2026-11-25` (`git show archive-2026-11-25:weights/balatro-bot-1.0.pt > balatro-bot-1.0.pt`).

## Branches
`tools/archive_branches.sh` (run from chud's clone, once this cleanup is merged) creates the tags above, tags any
branch whose head is not already inside `archive-2026-11-25` as `archive-branch-<name>`, then deletes every remote
branch but `main`. Nothing is lost: each deleted branch's head is reachable from a tag listed by the script.

## Other tags
| Tag | Commit | What |
|---|---|---|
| `archive-2026-11-25` | ef3c0de | main with every open branch merged, just before the 11-25 cleanup |
| `archive-branch-cleanup-2026-11-25` | 6ea5a47 | the cleanup branch's last head |
| `archive-branch-v4b-sell-followup` | bc11e75 | v4b's stop: every replay output and two corrections to the diagnosis |
| `archive-branch-growth-options`, `archive-branch-readme-front-page` | 9f3d400, c2d062b | one commit each that main doesn't have: phi validity results; BalatroBench lines for the README (created with the run tags above) |

Commit `e3778d0` (in main's history): `docs/hypotheses.md` in one piece, before the 2026-11-09 split.

## Outside git
| Where | What |
|---|---|
| Release `v6g-r660` | weights v6g best.pt r660 and v6dt, SHA256SUMS |
| Release `0.03` | the 0.3-beta weights commit (no files attached; the weights are at `archive-2026-11-25`) |
| Work folder `archive/` (chud's laptop, not public) | outputs of finished runs nothing on main names: `runs/` of moe, moe2, v2, v2b, v4, v4c, v5, v6c450, v6c900, v6m2 and smoke runs; early experiments (`ab`, `ab2`, `bench`, `resolve`, the v4b/v4c/v5 loose files); `teach_az_gold_byg` (the pre-e4a labels); the build files of the v6 release |
| Second drive, `balatro data` (chud's laptop, not public) | `v7_entropy`'s later games and checkpoints (the C: drive was under 50 GB free) |
