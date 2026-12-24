# v7xs-stickers: model v7 paid for the C+++ list, from add7

**What it is.** PPO from v7xs-add7's `best.pt` (fresh optimizer, round 0), to play the longest step of a save's finish, the Gold stickers.
[v7xs-finisher](v7xs-finisher.md)'s run with another start; it replaces that run. The run and its reward are chud's, reviewed by Claude.
- **Games:** Blue Deck at Gold only. Each draws its open list from its seed (`--lists practice`): 1 to 111 jokers open, each number as
  likely, from cpp3-006's 39 stickers. Jokerless stays with its own network, v7xs-jokerless.
- **Reward `save`:** 1 for each box ticked. A blind pays 0.510/24, 1/24 of the boxes a Gold win of add7 ticks (`win_boxes`). Both shapings
  are multiplied by the same.
- **Input:** a 33rd feature, 1 on a visible card that would tick an open box. Its weights start at 0.
- **Critics:** their values start multiplied by 0.0213, the blind pay, and they train alone until they explain the returns.
- **Length:** 200 rounds of 96 games, about 4 h on 10 workers. 200 more only if `tools/still_learning.py` says it still improved.
- No best.pt: `final.pt` is tested.

Registered in [docs/hypotheses-cplusplus.md](../hypotheses-cplusplus.md) (2026-12-23, after chud's 14:43 message), with predictions S1 and S2.

**Why add7:** it wins 12.7% on Blue at Gold where v7xs-jokerless wins 3.9%, so it has about three times the boxes to learn from (about 650 in 200 rounds).

**Status:** stopped by chud at round 77 of 200 (2026-12-23, 1.67 h): it got worse. Evals 14, 9, 7 and 5 wins of 120 at rounds 0, 20, 40 and 60; table entropy 0.78 to 2.50.
Result: [docs/hypotheses-cplusplus.md](../hypotheses-cplusplus.md), "Results 2026-12-23". add7 stays as it is.

**Test (registered, not run):** `experiments/stickers-test.toml`, after the run stops: with `Stake` on top and alone, against add7 with `Stake`, on real
lists, paired by seed.

Output: `balatro-work/runs/v7xs-stickers/`, `balatro-work/experiments/stickers-test/`.
