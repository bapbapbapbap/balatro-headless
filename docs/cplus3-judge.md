# The C+++ judge and its agent protocol, version 1

The judge (`tools/cplus3_judge.py`) owns the game. It starts a fresh profile, draws every seed, counts every run and every sim step (search copies
included), times the wall hours and writes the attempt's C+++ log ([cplus3-log.md](cplus3-log.md)). The agent is another process, in a sandbox, that
gets only the player's view and sends only moves. Registered 2026-12-25 in [hypotheses-cplusplus.md](hypotheses-cplusplus.md) (the cplus3-judge task).
The design is Claude's, from the prior-art search chud asked for, reviewed by chud.

Every benchmark in the prior art does it this way: the NetHack Challenge 2021 (the agent and the game in two containers that exchange only
observations and actions), ACPC (a dealer server, agents on sockets), Kaggle environments, MineRL (the organizers ran the entries to count samples),
and the Hearthstone AI competition for search (the visible state plus a forward model). A log the entrant writes can show only that the moves were
legal. It can't show the run count (a deleted run still replays), the seeds (chosen seeds still replay) or what the agent saw (a plan found with the
seed still replays: Machado et al., JAIR 2018, sec. 5).

## What it proves, and when

The judge proves the run count, the seeds and "only what a player sees" **only when someone other than the entrant runs it.** An entrant running it
on their own machine could edit it, or play many attempts and submit the luckiest (resets are allowed). So Cplus3 ranks only **rerun** attempts: the
agent's code, weights and start command are public, and someone else runs one attempt through the pinned judge from a fresh profile. An attempt the
entrant judged is **self-judged**: listed, not ranked, with the number of attempts the entrant played. For an honest entrant the judge still catches
accidental leaks by construction (the fairness audit's A1 to A3 were that kind).

## Running it

    python3 tools/cplus3_judge.py --src <game source> --agent "<command>" --attempt <name> [--dir DIR] [--runs N]

- `--agent`: the agent's one start command. It runs in the sandbox, from `--agent-dir` (default: this repository). Files and folders the command
  names (its weights) are made visible read-only at the same paths. The judge refuses a command or folder that holds the attempt's files or the game.
- **The judge plays the untouched game**, the game `verify` proves the log on. `--fast` (the sim with visuals stripped) is refused outside the
  checks (`CPLUS3_JUDGE_TEST=1`). The game picks the art of three boxes by `math.random(1, 2)`, unseeded: a Charm Tag's Mega Arcana Pack
  (`p_arcana_mega_1` or `_2`, `tag.lua` 211), a Meteor Tag's Mega Celestial Pack (226), the first shop's Buffoon Pack (`common_events.lua` 1947). The
  stream it draws from has just had draws by particles and text pop-ins, which follow the game's frame clock. The stripped sim has no such draws and
  reaches the same moment on other frames, so it can tick the other box of a pair. Each art key is a box, so that is a different log.
- `--runs N`: stop after N runs (checks). Otherwise the attempt goes on until all 525 boxes are ticked or the agent stops.
- Files, in `DIR/<name>/` (default `$BALATRO_WORK/judged`). The agent is given none of them:
  - `log.cplus3.jsonl`: the C+++ log. A run's line is written only after the run has ended.
  - `runs.jsonl`: the judge's run list, in `tools/play_save.py`'s format.
  - `journal.jsonl`: each run's start and its moves as they are made.
  - `judge.json`: the counters.
  - `judge.log` and `agent.log`: the agent's stderr.
- **A stopped judge goes on** from its files when started again with the same line, whether it stopped between runs or in a run (killed, or the
  agent gone). The run it stopped in counts, with the moves its journal holds, and the header counts the restarts. The profile is put back from the
  snapshot after the last run, or rebuilt by replaying every run from run 1 while one of the six art boxes is still open (the art the game picks
  next follows every frame played since it started, as in `verify`'s one replay). J7 checks a kill in a run. (v1.1 went on only after a stop
  between runs: a stop in a run ended the restart with `KeyError: 'final'`.)
- chud's bot as an agent: `python3 train/agent_main.py --weights <add7 best.pt> --priced --challenge-weights c_jokerless_1=<weights>`.

**The log header**, filled by the judge: `harness` (balatro-headless and the judge's commit), `agent` (the agent's name and link), `hardware`
(read from the machine), `workers` 1, `attempts_on_machine` (1 plus the other saves, judges and replays running when it started), `sim_steps` (every move in
the game and in every copy), `wall_hours` (from the first run's start to the last run's end, summed over restarts), `judged: true`, and `judge`:
`{commit, game, sandbox, agent_command, settings, restarts, started_utc, runs_limit, stopped}`. The agent command is written without the home
folder.

## Seeds

- **The judge draws every seed from its own entropy** (`os.urandom`), as the game's `random_string(8, ...)` draws each character
  (`functions/misc_functions.lua` 270): with odds 0.3 a digit 1-9, else with odds 0.55 a letter A-N, else P-Z. There is no 0 and no O.
- The real game builds an unseeded seed from the cursor's position and hover time at the click (238, 245). A bot driving the cursor could steer
  that, so the judge's entropy takes the cursor's place.
- **At Gold Stake** the judge redraws exactly as `generate_starting_seed` does (219-243): when some Legendaries have a Gold sticker and some don't,
  it draws again until the seed's first Legendary is one without. It uses the game's own test.
- The seed is never sent to the agent. The judge treats the tutorial as skipped (a new profile's first run would otherwise be the seed `TUTORIAL`).
- **The seed in the pause menu is not part of the view.**
- `--test-seeds FILE` exists for the checks only. The judge refuses it unless `CPLUS3_JUDGE_TEST=1`, and such a log says `"judged": false`.
- This replaces `tools/play_save.py`'s dealer (seeds from the save's name, `--gold-steer`) for new attempts. Saves started before 2026-12-25 still
  launch as they were.

## The sandbox (`tools/sandbox.py`)

Docker, bubblewrap and sudo aren't on chud's WSL. Unprivileged user namespaces are, so the sandbox is built from them with util-linux (`unshare`,
`pivot_root`, `setpriv`):

- **Namespaces:**
  - user: the agent is root there and nobody outside;
  - network: only a loopback that is down;
  - PID: with its own /proc, so the judge and every other process are invisible;
  - mount.
- **A new root on a private tmpfs** holds only these, read-only:
  - /usr (/bin, /lib, /lib64 and /sbin link into it);
  - the loader's files from /etc;
  - the Python environment;
  - the agent's folder and the files its command names.

  /tmp and /dev/shm are private. /dev has null, zero, random and urandom only.
- **pivot_root** into the new root, with the old root unmounted, so no path leads back. A chroot alone can be escaped by root.
- **Every capability dropped** (bounding, inheritable and ambient sets) and no_new_privs set before the agent runs, so it can't mount, remount the
  read-only folders writable, or unshare again.
- **A clean environment:** PATH, HOME=/tmp, LANG, one thread for the maths libraries.
- **stdin and stdout are the protocol. stderr is a pipe** the judge copies into `agent.log`. A file there would show the agent the attempt's folder:
  J1 found that through /proc/self/fd/2.

**What it leaves open:**
- No limit on CPU, memory, time or the number of copies.
- Timing channels, and kernel bugs.
- The system's programs and the Python environment are readable (public software).
- The agent may write to its own /tmp.
- The attempt's name is sent in `hello`.
- It needs unprivileged user namespaces (`python3 tools/sandbox.py --check`).

A judge run by a third party should use their own isolation on top (a container or a VM) if they don't trust the agent with those.

## The protocol

JSON objects, one per line, UTF-8, on the agent's stdin (from the judge) and stdout (to it). Strictly one answer per request. Positions count from 1,
as in plain moves. A message the protocol doesn't allow ends the attempt: the judge sends `{"type": "error", "error": ...}` and stops.

**Start.**

| Judge → agent | Agent → judge |
|---|---|
| `{"type": "hello", "protocol": 1, "attempt": name, "game_version": "1.0.1o-FULL", "action_sets": ["ordered", "ordered-capped"]}` | `{"protocol": 1, "agent": {"name", "link"}, "settings": {...}}` |
| `{"type": "ready", "vocab": [...], "act_width": n, "settings": {...}, "runs_played": n, "notes": [...]}` | (nothing; the menu follows) |

`settings` choose the harness the copies' readers use. All are optional:
- `actions`: `ordered` (default) or `ordered-capped` (no more than a few joker drags in a row);
- `enc`: 1 to 4 (default 4);
- `offer_values`, `play_values`: booleans;
- `growth`: `az-gold-a` or null;
- `sticker_input`: boolean.

The real game's legal moves come from the same action set. `notes` gives back, on a restart, what the agent sent with each run's end (its own
memory; `null` for a run it never ended).

**The menu, between runs.**

| Judge → agent | Agent → judge |
|---|---|
| `{"type": "menu", "run": n, "options": {"decks": {deck: highest stake}, "challenges": [...]}}` | any number of `{"read": {"id": "menu", "fn", "args"}}`, each answered `{"type": "read", "value"}` |
| | `{"reopen": true}`: close the game and open it again (answered `{"type": "reopened", "options"}`) |
| | `{"start": {"deck", "stake"}}` or `{"start": {"challenge"}}`, with `"endless"` (press Endless Mode at a win) and `"continue"` (one save-and-continue) |
| | `{"stop": why}` |

Menu reads, the profile as the collection and stake screens show it:
- `env.discovered_keys`, `env.progress_record`, `env.locked_keys`, `env.save_options`, `env.decks_due`, `env.challenge_ids`, `env.deck_keys`,
  `env.joker_keys`, `env.collection_keys`;
- `view_center` (a card's definition and unlock state), `view_kind`, `view_set_keys`, `legendary`, `g_seen`, `g_makers`, `locked_joker_keys`,
  `profile_bar`.

**A run.**

| Judge → agent | Agent → judge |
|---|---|
| `{"type": "decision", "run", "step", "view", "moves": [plain moves], "progress"}` | `{"move": plain move}`, `{"abandon": why}`, or copy requests (below) |
| `{"type": "win", "run", "view", "progress"}` (at the win screen, unless Endless Mode was set at the start) | `{"endless": true}` (the run goes on) or `{"endless": false}` |
| `{"type": "run_end", "run", "view", "progress", "abandoned"}` | `{"notes": anything}` (kept in the run list, given back on a restart) |
| `{"type": "done", "why"}` (all 525 boxes, `--runs`, or the agent stopped) | (the agent exits) |

- **`view`** is the player view ([harness/view.lua](../harness/view.lua)) and nothing else:
  - `observe`: the screen (`H.observe`). Face-down cards and jokers carry no identity. Its `deck` is the deck screen's "remaining" set.
  - `remaining`: the draw pile and every card drawn face down, as one set.
  - `hidden`: `"<cards face down> <jokers face down>"`.
  - `memory`: the view's memory of the run, kept from what the screen showed (`legendary` seen, the `jokers` last seen face up, `odd`).
- **`moves`** are the legal moves as plain moves ([cplus3-log.md](cplus3-log.md#plain-moves)). With a card face down in hand, each play and each
  Death is listed once, without its lead card or copied card: which variants the game offers depends on the cards, face-down ones too. The agent may
  name any variant back. The judge plays it as named if the game offers it, else the same cards without the variant, else the variant with the lowest
  lead card.
- **`progress`** holds the run's outcome marks as the screen shows them: ante, blinds beaten, won, the final boss.
- `abandon` quits the run to the main menu, as a player can. The run counts, and its log line just stops.

**Search copies.** A copy is a world dealt from the view by the player view's copy rule (`H.deal`). The unseen pool is dealt to the draw pile and the
face-down slots, face-down jokers are reordered, and the random streams are a fresh table seeded from the copy's name (the agent's own randomness). A
copy holds nothing a player can't see. The agent never holds the game.

| Agent → judge | Judge → agent |
|---|---|
| `{"copy": {"of": 0 or a copy's id, "name": text}}` (0: the real game at this decision) | `{"type": "copy", "id": n}` |
| `{"read": {"id": n, "fn": name, "args": [strings and numbers]}}` | `{"type": "read", "value": ...}` |
| `{"step": {"id": n, "move": plain move}}` or `{"step": {"id": n, "index": i}}` (i: 0-based into the copy's last `observe`) | `{"type": "stepped", "prev", "progress", "done"}` |
| `{"drop": n}` (and every copy dealt from it) | `{"type": "dropped", "dropped": [ids]}` |

Copy reads:
- `observe` (the harness's encoding: `kind`, `vocab`, `feat`, `act`), `view`, `moves`, `progress`, `view_mem`, `view_center`;
- the fields `game_won`, `endless_entered`, `dealt`;
- the `env.*` reads above;
- the harness readers of the view module and of the evaluators that run only in a dealt world: `action_desc state_name view_hidden view_jokers
  view_actions view_action_texts view_kind view_set_keys legendary view_legendary_seen final_shop shop_jokers_now joker_room sales_now money_now
  reroll_cost shop_prices sale_catches pack_jokers shop_ante pack_souls legendary_pool legendary_ahead soul_rolls soul_packs skip_pack g_cards g_find
  g_uses g_face_up g_sell_up_to g_offers g_turns g_played g_seen g_makers g_shelf feat_moves locked_joker_keys ante_now in_last_boss dead_end
  survive_flags sticker_flags blind_marks encode offer_values play_values build_power profile_bar`.

Nothing else in the runtime is reachable. Every step in a copy is a sim step, counted.

**How copies are served.** A copy of the real game is dealt in place, as the in-process bot dealt its decision's worlds. Dealing saves the legal-move
list and putting the copy back restores it. Anything that would change a world is done in a forked process: a copy of a copy is dealt in a child
forked at its parent, and the first step in a copy dealt in place forks it out first. So the real game goes through exactly the deals and reads of the
bot in one process. The judge drops every copy before it plays a move. J3 checks that the result is the same moves.

## Releases and judged attempts

**Releases.** Cplus3 lists the judge releases it accepts (its `JUDGES.md`); `verify` replays a log with the release named in its header
(`judge.commit`). A fix to a fault in the judge is a new release, not a new rule. Tags are made from chud's clone.

| Release | Commit | What changed |
|---|---|---|
| `cplus3-judge-v1` | `ee940cc10aaa33648a25636091c34b6b4ee2d299` | the first judge |
| `cplus3-judge-v1.1` | `81252ee8ecf0b6baaea19115812393bb9b137b25` | dealt copies keep what a player sees at each slot: a face-down joker's sell button and price (acorn-deal, #207); a hand card's forced selection and highlight (deal-sweep, #208). The agent masks moves the player isn't offered (#208) and its lock programs no longer give runs up at the deal (erratic-no-reroll, #210). |
| `cplus3-judge-v1.2` | `8437844e1512d5e0f20d473d1c5032d590247b2d` | v1.1's two faults. **1:** a judge stopped in a run couldn't go on (`KeyError: 'final'` in `saves.replay_run`). Now the run cut short replays and ends where its moves leave it (J7). **2:** with `--fast`, the stripped sim could tick the other art box of a pair than the game (Charm Tag, Meteor Tag, first Buffoon Pack). Now the judge plays the untouched game and refuses `--fast` outside the checks, and a restart rebuilds from run 1 while an art box is open (J8, J7). Moves and the view are unchanged. |

**Every attempt chud's bot has played through the judge,** in order. Each started from a fresh profile; a stopped attempt's files are kept as they
stopped and it is never resumed on other code. The exact judge commit of each is in its log header.

| Attempt | Judge | How it ended | Why |
|---|---|---|---|
| judged-001 | `cplus3-judge-v1` | stopped at run 127, move 283 | **judge fault**: a dealt copy offered the sell of an eternal joker under Amber Acorn, the agent sent it, the judge refused it. Fixed in acorn-deal (#207); record in `docs/hypotheses-cplusplus.md`. |
| judged-002 | after #207 | stopped at run 1,630 (Cerulean Bell), after 258 moves of that run | **judge fault**: a dealt copy moved the forced card out of the hand, the agent sent `play 2,8`, the judge refused it. Fixed in deal-sweep (#208); record in `docs/hypotheses-cplusplus.md`. |
| judged-003 | after #208 | stopped by chud at run 1,371 | **agent changed**: 995 of its 1,371 runs were Erratic deals given up at the deal, which chud doesn't want the bot to do. Changed in erratic-no-reroll (#210); record in `docs/hypotheses-cplusplus.md`. |
| judged-004 | `cplus3-judge-v1.1`, `--fast` | stopped by chud in run 3,326 (3,325 runs logged, 378 boxes) | **judge fault**: its release (v1.1, `--fast`) has fault 2, the art box (fixed in v1.2). Its log was not verified. |
| judged-005 | `cplus3-judge-v1.2` | **C+++: all 525 boxes in 4,935 runs**; `verify` valid | the first attempt on v1.2: the untouched game, no `--fast`. [Its result](#result-2026-12-26-judged-005-reaches-c-in-4935-runs-verify-and-the-deal-sweep-pass). |
| L2 | `cplus3-judge-v1.2` | C+++: all 525 boxes in 5,053 runs; `verify` valid | the clean-room rerun: the released weights, the judge cloned at its tag, on a fresh Linux, walked from `docs/REPRODUCE.md` (2026-12-30/31). Record in `docs/hypotheses-cplusplus.md`, Results 2027-01-01. |
| judged-006 | `cplus3-judge-v1.2`, agent `0fb9266` | C+++: all 525 boxes in 4,682 runs; `verify` valid; deal sweep 0 mismatches | the order's turns counted in games (2027-01-01/02). Record in `docs/hypotheses-cplusplus.md`, Results 2027-01-02. |

So the attempts played through the judge are 7, judged-006 included. Cplus3's entry for the bot gives that number and links here.

## Checks (`tests/cplus3_judge_check.py`, launch check `cplus3-judge`)

| | What it checks |
|---|---|
| J1 | A hostile agent (`tests/hostile_agent.py`) that searches its environment, /proc, the filesystem and the network finds neither the current run's seed nor the log in the sandbox, and has no network. Without the sandbox it finds both. |
| J2 | Two games equal in the view and different in everything hidden send byte-identical messages: the decision and a fixed conversation of copies. With `H.view_hides` off they differ. |
| J3 | On 20 runs with test-injected seeds, the agent through the judge makes the in-process bot's moves. |
| J4 | The judge's log of those runs verifies on the untouched game, with matching boxes. |
| J5 | Seeds: alphabet and length; the game's own `generate_starting_seed` keeps every Gold seed; injection, `--no-sandbox` and `--fast` are refused outside tests. |
| J6 | Time per run through the judge against in-process. |
| J7 | A judge killed by its PID in run 5 of J8's attempt and started again goes on: restarts 1, the run counts, the profile rebuilt from run 1, all 10 runs played, and the log verifies on the untouched game. |
| J8 | The art case (`tests/fixtures/judge_art_case.jsonl`: 10 runs, a Charm Tag in run 10), played through the judge by `tests/script_agent.py`: verifies on the untouched game, run 10 ticking `p_arcana_mega_2`. With `--fast` it doesn't verify, at run 10's boxes. |

## Result 2026-12-26: judged-005 reaches C+++ in 4,935 runs; verify and the deal sweep pass

judged-005 is the 5th attempt of chud's bot through the judge, and the first to reach 525. chud ran the judge and is the entrant, so it is
self-judged: Cplus3 lists it (entry 003) and doesn't rank it. Written by Claude, reviewed by chud.

**The attempt.** From the log header and `judge.json` (work folder `judged/judged-005/`), the launch script `cplus3-judge/judged-005.sh` and its
progress `cplus3-judge/judged-005.out`.

| Field | Value |
|---|---|
| Judge | `cplus3-judge-v1.2` (8437844), listed in Cplus3's `judges.txt` |
| Game | untouched, no `--fast`; 1.0.1o-FULL, build `7d4896cbb715478c823bdaad99dbcfa8e4153f713c92d5407d05bb93a8c463ae` |
| Seeds | drawn by the judge, never sent to the agent |
| What the agent saw | the player view only, in the sandbox |
| Log | written by the judge |
| Agent | add7 at `--temp 0 --priced`; `v7xs-jokerless` for `c_jokerless_1` (the header's `agent_command`) |
| Started, ended | 2026-12-25 18:47:24 CST, 2026-12-26 01:36:20 CST |
| Restarts | 0 |
| Attempts on the machine | 1 |
| Runs | 4,935; runs to 525: 4,935 |
| Boxes | 525 of 525 |
| Sim steps | 665,164 |
| Wall hours | 6.809 |
| Hardware | Intel(R) Core(TM) Ultra 9 285H, 16 logical CPUs, 13.6 GB RAM (Linux 6.6.87.2-microsoft-standard-WSL2) |
| Workers | 1 |

**verify** (`cplus3-judge/judged-005.verify.json`: `tools/cplus3_verify.py` at v1.2, the untouched game, one core, 3 h 23 min):
- valid: true; first mismatch: none;
- runs 4,935, runs to 525 4,935, bar 100.0;
- game untouched, version 1.0.1o-FULL, build `7d4896cb...`.

**Deal sweep** (`deal-sweep/j005/sweep.out` and `summary.json`; `tests/deal_sweep.py`, 20 dealt worlds at every decision with something hidden,
12 workers):
- 4,935 runs replayed, 0 replay problems;
- 13,551 decisions with something hidden, 271,020 dealt worlds;
- 0 mismatches, 6,382.5 s.

What it shows: every world the agent deals from the player view offers the real game's move list. It is not a check that decisions don't depend
on hidden cards.

**Erratic give-ups (#210): 0.** judged-005's `judge.log` has 9 runs cut short, all "its lock opened", none "given up at the deal". Control:
judged-003's `judge.log` has 995 "given up at the deal", all `b_erratic`, as the erratic-no-reroll record says. A give-up doesn't show in the log's
moves as `abandon`; it is a run "cut short" in `judge.log`. Counted in the project chat. E3 is graded in `docs/hypotheses-cplusplus.md`.

**Against fresh-003.** 4,935 runs against 7,365: 33% fewer. Hours aren't compared: fresh-003's are hours of play (the sum of its runs' own seconds),
judged-005's are wall time. fresh-003 is unjudged and its untouched replay was never recorded, so it isn't proven. (Corrected 2026-12-29:
that replay had passed on 2026-12-25, `SAVE 100% PROVEN`, and was recorded late: `docs/hypotheses-cplusplus.md`, Results 2026-12-29. fresh-003
is proven as a save; it is still unjudged.)

**Predictions.** None were registered for judged-005. E3 (erratic-no-reroll) named judged-004 and is graded on judged-005.
