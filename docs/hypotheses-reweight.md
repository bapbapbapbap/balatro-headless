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
