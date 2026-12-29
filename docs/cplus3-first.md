# The first full C+++ (2026-12-23): record and replays

**Status: proven, 2026-12-25** (the last section). Two copies continued from the save cpp3-006 show a full C+++ bar in the game's own
profile. Both replayed whole, from the save's first run on a new profile, first with visuals stripped and then with the game's code
untouched, with 0 mismatches and a full bar. Below as written at the time: what would be replayed, then each result.

## What the game's profile shows
| | c08 | c07 |
|---|---|---|
| Collection | 340 of 340 | 340 of 340 |
| Deck stakes | 120 of 120 | 120 of 120 |
| Joker stickers | 1,200 of 1,200 (Gold on all 150) | 1,200 of 1,200 |
| Challenges | 20 of 20 | 20 of 20 |
| Runs: the save's own, then the copy's | 2,166 + 8,321 = 10,487 | 2,166 + 9,397 = 11,563 |
| Hours: the save's own, then the copy's | 10.3 + 8.3 | 10.3 + 9.1 |
| Of the copy's runs, abandoned on purpose (deal given up, or goal reached) | 231 | 1,347 |

Hours are the sum of the runs' own seconds, with 12 saves or copies side by side on one laptop.

## Fingerprints (SHA-256, taken 2026-12-23, before any full replay)
| File | SHA-256 |
|---|---|
| cpp3-006.jsonl, the save's 2,166 runs | `f5e6fc1d969332d1a4dfb3d88d65579922e0e36682a450e1ab2dad18c6e4267c` |
| cpp3-006.json, the profile the copies started from | `2ad95f06cdbf73768747739a89fc3c1e3224bf526dcadf4393e288619e5cb479` |
| c08.jsonl | `bb8bdfabfcab0257127c0fda93e95bd23c9c4638399db0a4cf8935684328188a` |
| c08.json, its profile at the end | `61d9e33a8c635c72dd212ce2409f23790cc0234207cf698761a0ded95595d592` |
| c07.jsonl | `5e085ba6147ef682f5d7abc86da2056d3052701387eb105e014a9cade1ae4941` |
| c07.json, its profile at the end | `eb02976421b4b6394ff7a09cd58c7ceb81463e21fb86587762966d532322d194` |
| add7's best.pt, the policy | `4c40e3dca85404a103752d263ab74a28e48756f13a4c4075c87912931af98cbd` |

The run lists aren't published yet.

## How it was played
- cpp3-006 is one of the 12 cplus3 saves: a new profile, played by `tools/play_save.py`. It was chosen because it had all 20 challenges and,
  of the five saves that did, the most Gold stickers (39).
- 12 copies of its profile were played by `analysis/cplus3_first/finish_copy.py` with the programs at commit 4d41b5f (PR #190): open locks,
  then the collection, then Gold runs that pay for taking a missing joker (reward 4, packs 0.25). add7 is frozen; nothing was trained.
- chud's idea (finish one save, then work from the gaps); the script and settings are Claude's.

## Limits
- **Exploratory.** Not registered before its data. The reward was picked from tries of about a minute on this same profile.
- **The first two of 12 copies to finish**, all from one save. Their hours aren't a typical save's.
- **The algorithm changed along the way.** The save's own 2,166 runs came before these programs.
- The replays done so far are of three other copies' first 374 to 1,038 runs, from cpp3-006's profile: 0 mismatches, same bar.
- Real game code, run headless; not played in the game's window.

## What counts as proven
`analysis/cplus3_first/replay_full.py` plays the save's runs, then the copy's, in order on one new profile. PASS needs 0 mismatches and all four
parts full at the end. First with visuals stripped (`fast`), then with the game's code untouched (`full`), which is the reference.

## Next
1. The two replays, `fast` then `full`.
2. The gap: missing jokers are paid for when offered, but nothing pays for rerolling to find one or for winning with it. `gap_test.py` counts
   where they are lost (seen, taken, held at ante 8, won with), with and without paid rerolls. It hasn't been run.
3. Whether a fresh save gets there by the same algorithm start to finish: to be registered before its data.

## Result 2026-12-23: the fast replay passed for both copies; the untouched one is still running

From `cplus3-proof/replay_fast.log`: `replay_full.py` with visuals stripped (`fast`), each save's runs from its first, in order, on one new profile.

| | c08 | c07 |
|---|---|---|
| Runs replayed | 10,487 of 10,487 | 11,563 of 11,563 |
| Mismatches | 0 | 0 |
| Collection, deck stakes, joker stickers, challenges | 340 of 340, 120 of 120, 1,200 of 1,200, 20 of 20 | the same |
| Minutes | 169.9 | 176.4 |
| Verdict | PASS | PASS |

The reference is the replay with the game's code untouched (`full`), which is running. Until it passes too, the C+++ isn't called proven.

## Correction 2026-12-24: the untouched replay was lost, not finished

The untouched replay (`full`) that the section above says is running was lost when chud restarted the laptop at 20:30 on 2026-12-23. Its log ends at c07
3,900 of 11,563 and c08 2,800 of 10,487, 0 mismatches each. It hasn't been rerun, so this C+++ is still **not proven**; the fast replay's PASS stands.
At the log's rate (about 19 runs a minute for c07, 14 for c08, side by side) a rerun takes about 10 and 12 hours.

## Result 2026-12-24/25: the untouched replay passed for both copies (recorded 2026-12-29)

Rerun in chud's overnight run (work folder `overnight/run.sh`, started 2026-12-24 19:11 from the clone at e5bcd9c, beside fresh-003's untouched
replay and 18 new saves): `cplus3-proof/replay_full.sh full`, the same `replay_full.sh` and `replay_full.py` as `analysis/cplus3_first/`. From
`overnight/replay-c07-c08.out`, which ends `DONE` (file time 2026-12-25 09:11); recorded late, in `docs/hypotheses-cplusplus.md` (Results 2026-12-29)
and here.

| | c08 | c07 |
|---|---|---|
| Runs replayed | 10,487 of 10,487 | 11,563 of 11,563 |
| Mismatches | 0 | 0 |
| The game's profile bar | collection 340/340, deck stakes 120/120, joker stickers 1,200/1,200, challenges 20/20, 100% | the same |
| Minutes | 819.2 | 840.3 |
| Verdict | PASS | PASS |

So the first C+++ is proven on the untouched game. It stays exploratory (Limits above): not registered before its data, and played by programs
that changed along the way.
