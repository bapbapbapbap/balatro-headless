# v7xs-finisher: model v7 paid for the C+++ list

**What it is.** PPO from v7xs-jokerless's `best.pt` (fresh optimizer, round 0), to play both long steps of a save's finish, the stickers and
Jokerless. The run and its reward are chud's, reviewed by Claude.
- **Games:** Blue Deck at Gold, and Jokerless in 7.2% of them (its share of the two steps' hours). Each game draws its open list from its seed
  (`--lists practice`): 1 to 111 jokers open, each number as likely, from cpp3-006's 39 stickers.
- **Reward `save`:** 1 for each box ticked. A blind pays 1/24 of what a win is worth: 1/24 in Jokerless, 0.5174/24 at Gold (`win_boxes`). Both
  shapings are multiplied by the same.
- **Input:** a 33rd feature, 1 on a visible card that would tick an open box. Its weights start at 0.
- **Critics:** their values start multiplied by 0.023, the mean blind pay, and they train alone until they explain the returns.
- **Length:** 200 rounds of 96 games, about 3.3 h on 12 workers or 4 h on 10. 200 more only if `tools/still_learning.py` says it still improved.
- No best.pt: `final.pt` is tested.

Registered in [docs/hypotheses-cplusplus.md](../hypotheses-cplusplus.md) (2026-12-23, the cplus3-list task's second PR), with predictions L1-L3.

**Smoke (2026-12-23, the config as it stands, 3 rounds on 10 workers beside two replays, resumed after the second):** 63 to 76 s a round, so
200 rounds take about 4 h with the evals. The critics explained 0.63 (table) and 0.43 (shop) of the returns before any update, so the policy
trained from round 0; afterwards they explained 0.05 to 0.08. 11 wins and 3 boxes in 288 games, every win replayed. Two faults showed and
were fixed: weights trained with this reward crashed `eval_ladder.py` and `play_save.py`, and `--compare` filed a pair under the wrong name.

**Status:** not trained. Launched 2026-12-23 14:43 and replaced before its first round by [v7xs-stickers](v7xs-stickers.md), which starts from
add7 and leaves Jokerless to v7xs-jokerless.

**Test (registered):** `experiments/finisher-test.toml`, after the run stops: stickers against add7 with `Stake` on real lists, Jokerless against
v7xs-jokerless, paired by seed.

Output: `balatro-work/runs/v7xs-finisher/`, `balatro-work/experiments/finisher-test/`.
