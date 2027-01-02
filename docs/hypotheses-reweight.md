# Hypotheses: reweight (judged-006's agent with another network in its slot)

Goal: measure a better network in the reference agent with nothing else changed. Committed sections are never edited; results and corrections
are new sections.

## Added 2027-01-01, after chud's message (the reweight task): judged-006's agent with Run95 in its network slot, registered before its code

**Whose.** The task and its framing are chud's (chat, 2027-01-01 ~21:30 to ~22:15 CST), reviewed by Claude. The design below is Claude's,
reviewed by chud, with one decision of chud's made on 2027-01-02 in the Claude Code session, before this section was committed: the adapter builds
AnteZero's state dump from the player view, and the resample gate (G0). The predictions are Claude's, made in chat 2027-01-01 ~21:30 CST. It
replaces the run95-teacher task: no student is trained, because the better network plays itself.

**chud's framing.** The agent was built to need no training and little from its network: goals are conditions compiled to programs on the frozen
policy (`train/goals.py`); the order is chud's and hardcoded (`train/savelist.py`); the numbers were taken once from the record by a stated statistic
(the turns; `train/prices.json`). Putting a better network in the slot is the whole change. The turns bind only for boxes nothing needs, and a
stronger network finishes inside them. `priced` works on ratios and is "a one-step improvement" by its own registration, so add7's numbers stand as
they are. The new network's own attempts become the record for any later refit, the way add7's did. **No calibration stage, no refit, no change to
the order, the goal programs, the turns, `priced`, `prices.json` or the judge.**

### Already seen, so not predictions

- **The reference agent is judged-006's** (`hypotheses-cplusplus.md`, Results 2027-01-02; the log header of
  `judged/judged-006/log.cplus3.jsonl`): agent `0fb9266`, the order's turns counted in games (the turns-in-games task), judge `cplus3-judge-v1.2`
  (`8437844`), started as `python3 train/agent_main.py --weights <v7xs-add7 best.pt> --temp 0 --priced --challenge-weights
  c_jokerless_1=<v7xs-jokerless best.pt>`. judged-005 ran the older agent with its turns in hours. judged-006 is add7's row on this agent, and
  judged-007 is to be Run95's on the same one, with only the loader added. Precedent: SWE-bench's Bash Only board runs every model through one
  fixed agent (mini-SWE-agent, pinned to a commit, the same settings for every model); fishtest names every network by its hash.
- **judged-005's agent** (`docs/system_card_add7.md`, section 1): add7 plays every move of every run that isn't Jokerless; v7xs-jokerless plays
  Jokerless through `--challenge-weights c_jokerless_1=...`. `--finish-weights` (Jokerless and the stickers, `savelist.FINISH`) was not used.
  `by_challenge` wins over `finish` (`train/agent_main.py` ~482), so `--finish-weights` with the Jokerless challenge weights set plays the sticker
  step only. That is the slot a sticker specialist would use later.
- **Where judged-005's runs went** (card, section 5): stickers 2,923 of 4,935 (59%), all Blue at Gold, 3.0% won. Then Jokerless 585, Gold turns
  621, climb 359, challenges 286.
- **The turns** (`docs/hypotheses-cplusplus.md`, 2026-12-29): Gold 552 and stickers 15,088. Their own registration notes that priced attempts used
  621 to 1,124 Gold games and 2,441 to 2,923 sticker games.
- **The network is hardwired.** The harness runs only this repository's own checkpoint format (`train/agent_main.py` `load`, `tools/play_save.py`
  `checkpoint`).
- **The new network: AnteZero's Run95 checkpoint** (the AnteZero repository, read in the chat and in this session).
  - Source and license: namecallfilter/antezero, MIT. Branch `run95-gcp`, commit `31184da5315839aef26db86d3e49b90393e4899d` (ksprague,
    2026-11-26).
  - Files: `checkpoints/az_run95_d384_l8_u11900/`. Reassembled with `cat last.pt.xz.part* | xz -d > last.pt`; sha256 must be
    `06e896f762abe94dcbf8bad85b7185d5c6fdf93925c8b97548a7b44f7dd269a8`.
  - Code: `31184da`'s own tree (`agent/src/antezero_agent/models/run95_policy.py`, `runtime.py`, `sim/src/balatro/`). The master commits `487f025`
    and `d0cb9bb` are rebased copies, not its history.
  - Published strength, in AnteZero's sim, not measured by us: Gold over all 15 decks 35.5% (Barlo's 3B/500 panel, 7,500 games). AnteZero's TODO at
    `e54a080` gives 32.0% greedy on 8,010 games. By deck, its fine-tune Barlo v2 ranges from Black 14.5% to Blue 54.4%.
  - It trained with `obs_hide_face_down: true` (the checkpoint's `config.json`), so it only ever saw what a player sees.
  - It plays through `sim::balatro`, RLBalatro's 152-action layer over AnteZero's own `Game`, `Action` and `PseudoRandom`. Three of that layer's
    settings matter here: `disable_softlocks: true` lets it skip a pack the game refuses to skip (`exec_action`, `is_softlock_skip`);
    `auto_advance` plays forced and lone legal moves itself; selection verbs and declared-hand plays make one decision several steps.
  - AnteZero's live bot reaches the real game (`bridge/README.md`): "before every decision the agent rebuilds its simulator from the game's state
    dump (`az_state`, `sim::dump`)". The dump code is `mod/src/state.lua`; it guards every SMODS read and "also dumps the vanilla oracle's game".
  - At `31184da` the Python class over `sim::balatro` (`BalatroCoreEnv`, `sim/py/src/balatro.rs`) has no way to put a given `Game` in it (reset
    from a seed or a start script only); the Rust `BalEnv` has the `Game` as a public field `g`, and with `record` on it writes each game action a
    step plays to its public `script` (`sim/src/balatro/mod.rs` 222, 818, 961, 1102). (Seen in this session.)
- **Judge v1.2 doesn't run `state.lua` in a dealt world** (seen in this session, `tools/cplus3_judge.py` 226-278): an agent reads a copy only through
  a fixed list (`COPY_H`, `observe`, `view`, `view_mem`, `view_center`, the `env.` reads), none of which returns the copy's `G`. `state.lua` reads
  what the player view doesn't hold (the draw pile in order, `G.GAME.pseudorandom`, `used_jokers`, `bosses_used`, `sort_id`). So the path "a world
  dealt from the view, then `state.lua` on it" can't run inside the judge unchanged; hence chud's decision below.
- **Barlo is not used**, in any form (GPL-3.0 code, unlicensed weights). Barlo has no Blue specialist: Barlo Blue is its General v2 weights.
- **add7's 6.77% is an A1-era number** (STATUS 2027-01-01 14:15): `eval_ladder` plays with fair play off.

### Design

**1. Run95 ready to load.** A separate clone, `~/balatro/antezero-run95` at `31184da` (the clone at `4fe07f7` is left alone). `last.pt` is
reassembled in `balatro-work/antezero/run95/` and its sha256 checked by a script.

**2. The adapter: an AnteZero network behind the existing agent interface** (network kind `antezero-run95`). **chud's decision (2027-01-02):**
AnteZero's dump is built from the player view, with judge v1.2 unchanged, and AnteZero's own `Game.resample_hidden` fills the hidden parts, as part
of loading the kind `antezero-run95`. add7's path (kind `balatro-headless`) stays untouched.
- Path, at each decision: the player view the agent already reads (the decision message's view; the judge's `view_center` and menu reads for card
  definitions and the profile) → AnteZero's state dump, with `state.lua`'s field list as the target (built in the adapter; `state.lua` itself isn't
  run, since no runtime the agent reaches holds the dealt world's `G`) → `sim::dump` to a `Game` → `Game.resample_hidden` with a seed named as the
  agent names its other randomness (the run and the decision count, never the game's seed) → Run95's decision over `sim::balatro` → the harness
  move or moves. The same path runs in process (`tools/play_save.py`, the evals, lockstep) and in the judge's sandbox.
- A bridge of ours (Rust, pyo3) puts the `Game` into a `sim::balatro` `BalEnv` and reads back its observation, mask and the game actions each step
  plays (`record`). It depends on AnteZero's `sim` crate from the pinned clone by path; none of AnteZero's code is copied into this repository.
- `disable_softlocks = false`. Forced moves are played as the game requires. Multi-step decisions are stepped inside the `Game` copy until they
  produce one game action; a joker reorder can be several `move_joker` moves, all played.
- It runs inside the judge's sandbox through `train/agent_main.py`, seeing only the view.
- Every file that uses AnteZero's code says so (namecallfilter/antezero, MIT, commit `31184da`, checkpoint sha256).

**G0, the resample gate (chud's, 2027-01-02).** The fill must not reach Run95's choice. Every lockstep state is played twice through the adapter
with different `resample_hidden` seeds, and the move must be the same each time. **If any move differs, stop and report it; no workaround.** G0 runs
on the same states as R1 and before R1 is scored; R1 to R4 count only if G0 passes.

**3. Networks as a type, not a path.** `--weights`, `--challenge-weights` and `--finish-weights` accept this repository's checkpoints or an AnteZero
checkpoint; the kind is detected from the file and stated in the log (agent.log), which names each network by its sha256, as the entry does.

**4. One agent config file in place of the flags, format `cplus3-agent-1`** (Cplus3 SPEC v1.1 section 7 and SUBMIT.md "agent.toml"; this
commit's merge becomes `cplus3-ref-v1`). `format = "cplus3-agent-1"`; `[settings]` with every setting judged-006 passed as a flag and every other
setting at its default, written out, keys named as `agent_main`'s long flags with `_` for `-` (per-challenge settings included); one `[[network]]`
table per slot with `slot` (`main`, `challenge:<id>`, `finish`), `kind` (`balatro-headless` or `antezero-run95`), `path` and `sha256`; nothing
about a network outside its table. `train/agent_main.py` and `tools/play_save.py` take `--agent <file>`; the old flags keep working, and with them
the hello is byte for byte today's. With `--agent`, `agent_main` also takes `--commit <40-hex>` and `--network <file>` (repeatable), and before its
hello reply exits, naming the slot and both values, unless the `--network` files are exactly the config's paths (by real path) and each file's sha256
is the config's. The hello's `agent`: `{"name": "balatro-headless agent (<config file name>) sha256:<sha256 of the config's bytes>", "link":
"https://github.com/bapbapbapbap/balatro-headless/tree/<commit>"}` (without `--commit`, the repository's link). `agents/judged-006.toml` (add7 +
v7xs-jokerless, judged-006's flags and files) and `agents/run95.toml`, the same file with only the `[[network]]` tables changed; its Jokerless slot
is v7xs-jokerless until the paired test below decides.

**5. Lockstep** (`reproduce/antezero/lockstep.py` / `z3.py`) pointed at the adapter, as a script for chud.

**The attempt.** Run95 in `--weights`; the Jokerless slot as the paired test decides; then judged-007 through judge v1.2, unchanged, self-judged
by chud, its entry saying "AnteZero Run95 (MIT, commit `31184da`, sha256 `06e896f7…d269a8`) in chud's C+++ agent". Started as `python3
train/agent_main.py --agent agents/run95.toml --commit <cplus3-ref-v1's commit> --network <each network file>`.

### Checks (each fails before its change and passes after)

- `last.pt`'s sha256, in a script.
- The adapter: on 1,000 states from AnteZero-sim games, dump → `Game` → dump round-trips; on 200 harness states, the harness reaches the state the
  `Game` copy reached; J2 still holds; the time per decision is measured and reported.
- Networks as a type: judged-006's first 50 runs, replayed with add7 and v7xs-jokerless, give the same moves.
- The config: judged-006's first 50 runs replayed from `agents/judged-006.toml` give the same moves as from the flags (the evidence Cplus3 cites for
  `0fb9266`). `tests/agent_identity_check.py` (no game; a fake hello over a pipe): the name ends in the config's hash and the link holds the commit;
  a network file left off the command line, an extra one, and one with a byte changed each exit before the reply; the old flags give today's hello.
  `agents/run95.toml` with its `[[network]]` tables removed equals `agents/judged-006.toml` with its removed.
- The judge smoke: judge `cplus3-judge-v1.2` from a worktree at its tag, the agent at the branch's head via `--agent-dir`, `CPLUS3_JUDGE_TEST=1`,
  one test seed, `--runs 1`, once per config; each plays its run, and its log header's `agent.name` and `agent.link` are as item 4 says.

### Tests, in order (each a handover to chud)

0. The judge smoke, beside Z3.
1. **G0 and Z3 lockstep (R1).** Run95 plays 600 games in AnteZero's sim with its own `sim::balatro` loop (`disable_softlocks = false`): the 15
   decks at stakes 1 and 8, 20 seeds each (Z3's protocol). The same seeds are then played through the adapter in our harness (with the dealer, as
   the judge plays), and the moves compared. G0 and R1 gate everything after them.
2. **Gold eval** on `v7-add7`'s seeds, all 15 decks, 1,000 seeds each, Run95 and add7 paired (R2, R3). add7 plays with fair play off and Run95
   through the dealer, so the comparison leans against Run95; reported next to the numbers. **Jokerless:** Run95 against v7xs-jokerless, 1,000
   seeds paired. The decision is **blinds beaten per game** (paired difference, with its 95% interval), not wins: v7xs-jokerless wins about 1 in
   2,200 (5 in 10,986 on the 12 saves, `judged-006/turns_in_games.out`), so wins can't separate them; blinds beaten is how the record compared
   v7xs-jokerless with add7 (8.12 against 4.27). The one with more blinds beaten takes the `challenge:c_jokerless_1` slot; if the interval holds 0,
   v7xs-jokerless keeps it (no change without evidence). Wins reported too.
3. The R4 registration (a new section), then judged-007, `verify` and the deal sweep, after chud has tagged this task's merge commit
   `cplus3-ref-v1`.

The adapter is timed on 50 games first, and the estimates given from it. Runs and hours are reported at every stage.

### Predictions (Claude's, made in chat 2027-01-01 ~21:30 CST)

- **R1 (80%).** Through the adapter, Run95 plays at least 598 of 600 Z3-protocol games move for move on the game's code.
- **R2 (80%).** Run95 at Gold in our harness, all 15 decks, 1,000 seeds each on `v7-add7`: 28% to 40%.
- **R3 (80%).** Run95 on Blue at Gold, same seeds: 45% to 60%.
- **R4.** judged-007's games to 525 are predicted from R2 and R3's measured rates and registered before the attempt starts. That registration is a
  gate, not made here.

chud may add his own predictions in a new section before the tests run.

### What each outcome does

- **G0 fails** (any lockstep state where two resample seeds give different moves): stop and report each such state and its two moves; no
  workaround.
- **R1 fails:** stop and report the first divergence per failed game.
- **R2 at or below add7's rate** on the same seeds: the adapter is suspect, not the network. Find the cause before anything else.

### Don't

No Barlo, no training, no refit. The order, the goal programs, the turns, `priced`, `prices.json` and the judge stay as they are. The clone at
`4fe07f7`, `runs/v7xs-add7/`, the judged folders and the saves AGENTS.md lists aren't touched.

## Changed 2027-01-02, the reweight task version 2: moves picked among the game's legal moves, challenge states, AnteZero's sim has no Jokerless, Run95-jokerless trained in our harness; registered before the code

**Whose.** The task's version 2 (`balatro-work/reweight/PROMPT.md`, chat 2027-01-02 ~13:10, item D redesigned ~13:15 after chud's "I have a sim
tho") is Claude's in chat, reviewed by chud; it replaces the answers chud gave in the Claude Code session, so nothing depends on a session's
memory. The findings marked "seen in this session" are Claude Code's, read at AnteZero `31184da`. The section of 2027-01-01 above stands as
committed (5a56117); where this section and it disagree, this one holds.

### Already seen in this session, so not predictions

- **AnteZero's dump reader refuses challenge runs** (`sim/src/dump/read.rs` 262: any dump with a `challenge` field is "a challenge run"), and any
  rule beyond the deck's and stake's (`read_setup`, 288-295), and a deck the sim doesn't simulate (`Back::from_key(..).filter(is_simulated)`, 257).
- **At `31184da` AnteZero's sim has no Jokerless, and no challenge at all.** `rl_env.py` `BalatroEnv` and `BalatroVecEnv` check the challenge id
  against `CHALLENGES` and then set `deck = "b_red"`, dropping it; `set_challenge` is `return None`; the Rust sim has no Jokerless rule (no
  `jokerless` anywhere in `sim/src`); `Back::Challenge` is "not simulated … needs a challenge's rules" (`sim/src/data.rs` 794-799); `load_starts`
  answers "challenge {c} not supported" (`sim/src/balatro/mod.rs` 1410). So `train.py`'s `challenge = "jokerless"` trains plain Red Deck runs,
  jokers included, and the curriculum's `("jokerless", 1)` is the same. Run95 never played Jokerless either way (`stake_only: 8` drops it,
  `curriculum.py` 18-19).
- **Run95 is RLBalatro's `Policy`** (`agent/src/antezero_agent/models/rl_policy.py`, built as `train.py` 190 builds it from the checkpoint's
  `d_model 384, layers 8, heads 12`, `deck_emb` from `all_stakes`). Its `act` samples the action and each card pick (`torch.multinomial`); the
  agent's `temp 0` plays it greedy (argmax at each of those draws), `temp` 1 samples with the agent's named seeds.
- **`sim::balatro`'s observation carries state from earlier steps** outside the `Game` (`BalEnv.last_play_blind`, `joker_ordered_in_phase`,
  `skips_pending`; `sim/src/balatro/mod.rs` 222-243, 660-678), so the adapter keeps one `BalEnv` per run and puts each decision's `Game` in it.

### Changes

- **B. Every move is chosen among the real game's legal moves.** The copy's mask can allow moves the game forbids (most of all in challenge runs,
  whose rules the sim doesn't have), and an illegal move ends a C+++ attempt unfinished. The adapter takes Run95's best move among the legal moves
  the harness offers: the sim's mask AND the game's legal moves, for the action and for each card pick. It logs each decision where the sim's own
  best wasn't legal, counted per run type and reported with R1. Check: a built state where the sim's best move isn't legal in the game picks the
  next legal one.
- **C. Challenge states.** AnteZero's files aren't edited. AnteZero has no challenge API at `31184da` (above), so every challenge state is loaded
  as AnteZero's own convention loads Jokerless (`rl_env.py`: deck `b_red`): the dump is written with deck `b_red`, the challenge's stake, no
  `challenge` field and the deck's and stake's modifiers, and it holds what the view shows (no jokers in a Jokerless shop, the challenge's
  eternal jokers, its hand size and money). B keeps the moves legal. First, a report: every rule each of the 20 challenges sets (the game's
  `challenges.lua`) beside what the dump shows, and every rule that changes what is legal or shown and that the copy can't carry. Fresh-profile
  states (locked jokers, vouchers and decks; the climb and locks steps) are checked to load; **if they don't, stop and report it.**
- **D, as version 2 first wrote it, is withdrawn** (the recipe with AnteZero's trainer and sim, the Jokerless lockstep of their sim, J1 and J2),
  because their sim has no Jokerless (above). Nothing was run for it.
- **D, redesigned: Run95-jokerless is trained in this repository's harness** (the game's own code, Jokerless included), with the adapter (A to C)
  running Run95 on it. chud's reason: porting someone else's network into a C+++ agent includes making its Jokerless specialist, as
  v7xs-jokerless was made from add7.
  - Rollouts: Jokerless games in the harness, 12 workers, Run95 deciding through the adapter with the same view, dump, resample and legal-move
    picking as play, sampling (not argmax). **Each Run95 env step is one PPO timestep, stored exactly as their `RolloutBuffer.store_step` stores
    it** (`ppo.py` 27: obs, mask, action, log-prob with its card picks, value, picks, spec, pick mask). The mask stored is the one the move was
    sampled under: the copy's mask AND the game's legal moves (B).
  - Update: their `PPOTrainer.update` and `Policy.evaluate_actions` (`models/rl_policy.py` 484), imported from the pinned clone, unchanged, with
    Run95's `config.json` hyperparameters; 65,536 steps per update (their 512 envs x 128 steps), spread over the 12 workers. The start is their
    `init_from` path (`train.py` 219: weights loaded, a fresh optimizer, update 0, the lr schedule from its start). CPU settings: `bf16 = false`,
    `compile = false`, `fast_opt = false` (`torch.optim.Muon`, the same algorithm as their batched one).
  - Reward: Run95's own, `reward_mode = "blinds"` (their env's `reward_blind 1.0`, `reward_win 10.0`, `win_log`, `reward_lose_partial`,
    `reward_skip_deferred`), ported from their Rust to harness events with the source lines cited, and checked per step against their env on the
    Z3 lockstep games, where both play the same moves. Not v7xs-jokerless's shaping.
  - The Jokerless copy's deck is `b_red` in training and in play.
  - Budget: v7xs-jokerless's 106,464 games (`docs/runs/v7xs-jokerless.md`), in games, not hours. The checkpoint kept is the one with the most
    blinds beaten per game on a held-out Jokerless eval (v7xs-jokerless kept round 980 that way).
  - Checks before any long run: on one stored batch, `evaluate_actions` before any update gives the stored log-probs and values; one update on a
    tiny batch lowers their PPO loss; the ported reward equals their env's on the Z3 games; 20 training games play through the adapter with 0
    illegal moves.
  - The laptop's timing (F) decides the plan: the hours for 106,464 games from Run95's time per decision on its CPU. The game's files can't go to
    Kaggle, so it runs on the laptop; if that is too long to be worth it, the number goes to chud, who decides. The budget isn't shrunk silently.
  - License and credit: Run95-jokerless is chud's fine-tune of an MIT network; AnteZero / ksprague, commit `31184da` and Run95's sha256 are
    named wherever it appears.
- **E. The Jokerless slot test** (section 3) is Run95-jokerless against v7xs-jokerless, 1,000 paired seeds, blinds beaten per game (paired
  difference, 95% interval); if the interval holds 0, v7xs-jokerless keeps the slot. Untrained Run95 is reported beside it.
- **F. Timing before any plan.** Run95 is timed per decision through the adapter on the laptop (50 games), and the estimates for Z3, the Gold eval
  (15,000 games a network), the training, the Jokerless test and judged-007 are given in runs and hours from it.
- **Don't, changed:** nothing is trained but Run95-jokerless, as D says. No change to AnteZero's files, the judge, the order, the programs, the
  turns, `priced` or `prices.json`.

### Predictions (Claude's, chat 2027-01-02)

- **J2' (65%).** Run95-jokerless beats more blinds per game than v7xs-jokerless on the 1,000 paired seeds, with the 95% interval of the difference
  above 0.
- **J3 (60%).** Untrained Run95 beats more blinds per game than v7xs-jokerless on the same seeds (reported beside J2'; it decides nothing).

J1 and J2 of version 2 are withdrawn with the recipe they belonged to, before any code or run.

## Changed 2027-01-02 (later), chud's ruling on G0: G0 failed as written, the fill is noise and is seeded from the view; the raw-logit fallback; "saw what a player sees" narrowed; registered before the code

**Whose.** The ruling is chud's (chat, revised 2027-01-02 13:45; its full text is in chud's `claude/cplus3_networks_board.md`), given after
Claude Code's report of the G0 pre-test (PR #235). The wording here is Claude Code's. The sections above stand as committed (5a56117, c2e04e1);
where this section and they disagree, this one holds.

### Already seen, so not predictions

- **The G0 pre-test** (Claude Code, 2027-01-02, on the `reweight` branch at b53d777; not the registered lockstep states): Run95 through the
  adapter on the real game in process, no dealer, White stake, one seed per deck, 14 games (11 won), 5,601 decisions, 0 dump errors. Each
  decision was scored twice, with its resample seed and with another: **3 of 5,452 moves differed.** In all three only the `deck` group of
  Run95's observation differed (`sel`, mask, specs and hand context were equal). The cause is in AnteZero's observation code at `31184da`
  (`sim/src/balatro/obs.rs`: `write_deck_and_tail` 517-545, `playing_card_features` 118-160). The draw pile is written sorted by rank, suit and
  center only, so cards tied on that but with a different edition, seal or bonus keep their deck order, which the fill shuffles (2 cases). And the
  deck zone is never hidden, so under face-down draws the pile's contents depend on which unseen cards the fill puts face down in the hand (1
  case). The same pre-test counted 60 decisions where the copy's own best move wasn't a game move, and 2 where no action the copy's mask allowed
  gave a game move.

### Changes

- **G0 is graded as failed, as written.** Its result stands as the fill's measured effect: 3 of 5,452 moves. **The fill is noise, not a leak:**
  the dump is built from the player's view only, so the fill never touches the true hidden cards; what differs between two fills is a guess, and
  the guess reaches Run95 only through its own encoding of the deck.
- **The fill is seeded from the view.** The `resample_hidden` seed is a hash (sha256) of the dump as built from the view reads, before it is
  loaded, replacing "the run and the decision count" (design 2 of 2027-01-01). The dump holds only view reads and what the adapter carried from
  the same run's earlier views (the last hand played, the state before a pack, whether a joker reorder was played in this phase). So the agent is
  a deterministic function of the player's view: same view, same move, and the `same_moves` replay still holds. **G0 isn't rerun:** seeded this
  way it passes by construction.
- **No deck-view rebuild, and no change to tie ordering.** Run95's input stays in its own encoding, as AnteZero's `observe` writes it.
- **The fallback when no game move is one Run95's mask allows.** When no action the copy's mask allows (with its card picks) plays a move the
  game offers, the adapter plays the game move with the highest raw logit (Run95's action logit before the mask, for the action that game move
  is: play, discard, a shop or pack slot, a sell or use slot, a joker move), and logs the decision. It replaces "the game's first move". Before
  this rule is used, the 2 pre-test states where it would have applied are checked for a dump error; any dump error found is fixed in the
  dump, not covered by the fallback.
- **"It only ever saw what a player sees" is narrowed** (Already seen of 2027-01-01, the line on `obs_hide_face_down: true`). In training, Run95
  saw only player information in its hand. Its deck rows carried the relative draw order of tied cards and, under face-down draws, which cards
  were face down in the hand. This is a fact about AnteZero's training, not about the adapter: in play, the adapter's deck rows hold only the
  view's unseen pool and a fill seeded from the view.
- **The build carries on past G0**: the network kinds, the `--agent` config, the tests, the lockstep and timing scripts, handed over to chud as
  the earlier sections say. R1 is scored as registered; G0 no longer gates it.
