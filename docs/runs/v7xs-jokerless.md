# v7xs-jokerless: model v7 on the Jokerless challenge

**What it is.** PPO from v7xs-add7's `best.pt` (fresh optimizer, round 0). The run is chud's, reviewed by Claude.
- **Games:** Jokerless only (`c_jokerless_1`, `challenge_share = 1.0`): every training and eval game is
  ("b_challenge", 1, "c_jokerless_1"), the challenge's own deck and rules at White. No joker is ever on offer.
- **Reward:** blinds beaten, plus potential-based shaping inside a blind and `build_shaping = 1` (phi_build: pays for a
  stronger build before the next blind shows it). Both are potential-based, so what it maximizes stays blinds beaten.
- **Self-imitation:** `sil_buffer = 64`, the run's 64 best games replayed into each update. This needed a fix: with the
  phase split, `replay_games` gave no `member` and the update crashed (check `sil-phase`).
- **Length and settings:** 10 hours, 12 workers, lr 5e-5, 10 critic rounds, `overlap = 0`. Rerolls are neither blocked
  nor penalised. best.pt is picked by blinds beaten in the run's evals (120 games every 20 rounds).

Registered in [docs/hypotheses-v7.md](../hypotheses-v7.md) (2026-12-20, the v7xs-jokerless task), with predictions J1-J10.

**Smoke run (2026-12-20, `--smoke`, 3 rounds):** pre-flight all PASS, `sil-phase` included. Every saved game, 72 training and 24
eval, is ("b_challenge", 1, "c_jokerless_1"); so is `game_config` on 2,000 other seeds and the 120 eval seeds. The observation
carries `challenge:c_jokerless_1` at encoding 4, and best.pt's config says `best_by = "blinds"`. Rounds 0-1 were critic rounds.
Round 2's update used the self-imitation buffer: 8 of its 48 games replayed (540 decisions), sil_pi 0.0043.

**Status:** registered, not launched. Launch, from Windows:
`wsl bash -lc "cd ~/balatro/balatro-headless && bash train/launch.sh v7xs-jokerless --work ~/balatro-work"`

**Test (registered):** `experiments/jokerless-test.toml`, after the run stops. Jokerless at temperature 0 on 1,000 new seeds:
best.pt, latest.pt and add7, paired by seed (wins, blinds beaten, games beating 12 blinds or more, and what the game logs
show: rerolls, planets used, vouchers and Observatory, the best hand level, the share of plays on the most-played hand).
Then 1,000 Blue Deck Gold games, best.pt against add7, with no prediction.

Output: `balatro-work/runs/v7xs-jokerless/`, `balatro-work/experiments/jokerless-test/`.
