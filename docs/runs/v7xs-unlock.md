# v7xs-unlock: model v7, stage 2 practice (unlocking the save's locked jokers)

**What it is.** PPO from v7xs-add7's `best.pt` (fresh optimizer, round 0).
- **Games:** every game starts from save `cplus2`'s unlock state (15 jokers and 4 vouchers locked, `saves/cplus2_
  profile.json`), in save mode so the game's own unlock checks fire. White, on Checkered, Red, Blue, Erratic and
  Yellow.
- **Reward:** win, plus +1 per joker unlocked in the game, plus potential-based shaping toward each locked joker
  (`H.unlock_progress`).
- **Length and settings:** 10 hours, 12 workers, lr 5e-5, 10 critic rounds.

Registered in [docs/hypotheses-v7.md](../hypotheses-v7.md) (2026-12-14, after chud's 16:53 CST message), with
predictions U1-U3.

**Status:** stopped at its 10-hour limit, 2026-12-15 03:11 (170 rounds, 16,320 games). It did not learn to unlock:
U1 miss, U2 hit, U3 hit, and it wins 5.7 points less often than add7. Results and the cause in
[docs/hypotheses-v7.md](../hypotheses-v7.md) (2026-12-15). add7 stays in use.

**Test (registered):** `tools/unlock_test.py`, the run's `latest.pt` and add7 at temperature 0 on the same 200 seeds per
deck at White on `cplus2`'s profile. It counts the games each joker unlocks in, and wins.

Started by `train/v7_unlock.sh` (the run, then the test). Output: `balatro-work/runs/v7xs-unlock/`, `balatro-work/v7_unlock/`.
