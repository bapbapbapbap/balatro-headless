# The C+++ attempt log, format 1.0

What a C+++ entry submits (the Cplus3 repository's SPEC): every run started on one profile, in order, from a fresh profile, each with its seed and its moves.
`tools/cplus3_verify.py` replays it on the game's own code and reads the game's own profile bar. Registered 2026-12-24 in
[hypotheses-cplusplus.md](hypotheses-cplusplus.md) (the cplus3-bench task); code: `train/cplus3log.py`.

Moves are named as a player names them, by what is on screen (play these hand positions, buy shop slot 2), never as an index into a harness's list of
legal moves, so a solver built on another simulator, or a language model playing the real game, can write one.

## The file

JSON Lines, UTF-8. Line 1 is the header; every other line is one run, in the order the runs were started.

**Header:**

| Field | What |
|---|---|
| `cplus3_log` | `"1.0"` |
| `start` | `"fresh profile"`: C+++ starts from a profile as the game makes a new one |
| `game_build` | the build hash of the game the runs were played on (below); `verify` refuses a log whose hash isn't the copy it runs on |
| `game_version` | `"1.0.1o-FULL"` |
| `harness` | what the agent ran on, e.g. a balatro-headless release tag; free text for other solvers |
| `replay_set` | `"ordered"`: the action set the log's moves are replayed in (below) |
| `agent` | `{"name": ..., "link": ...}` |
| `hardware` | CPU, memory, GPU, as text |
| `workers` | processes that played the attempt |
| `attempts_on_machine` | attempts that shared the machine while this one played, this one included |
| `sim_steps` | every game move the solver made, its search copies' included |
| `wall_hours` | from the first run's start to the last run's end |
| `judged` | optional: `true` when the judge (`tools/cplus3_judge.py`, [cplus3-judge.md](cplus3-judge.md)) played the attempt and wrote this log; with
`judge`: its commit, the game it ran, the sandbox, the agent's command, restarts. `false` for a judge's test run with injected seeds |

A field that wasn't recorded is the string `"not recorded"`, never an estimate.

**A run:**

| Field | What |
|---|---|
| `run` | its number, from 1 |
| `seed` | the seed the game drew for it |
| `deck`, `stake` | the deck's key (`b_red`, ...) and the stake, 1 (White) to 8 (Gold); a challenge is started on its own deck at stake 1 |
| `challenge` | the challenge's id (`c_omelette_1`, ...) or `null` |
| `reopen_before` | the game was closed and opened again before this run |
| `endless` | Endless Mode was pressed at this run's win screen; the run goes on, the same run |
| `continue` | at the run's first autosave the player quit to the main menu and pressed Continue; the same run |
| `menu_after` | the player went to the main menu after the run (where the game checks career unlocks) |
| `moves` | the run's moves, in order, as plain moves (below) |
| `ticked` | optional: the boxes the solver says this run ticked; `verify` then checks the game ticked exactly those |

A run whose moves stop before the game ends it (given up, cut short) is a run like any other: the next line starts a new one.

## The build hash

The game's files as unzipped from `Balatro.exe` (the zip appended to the LÖVE runtime), everything but `resources/`: for each file the line
`<SHA-256 of the file>  <path>`, paths relative to the folder with `/`, sorted by path; the build hash is the SHA-256 of those lines joined.
The same files give the same hash on any machine. 1.0.1o-FULL's (Windows, Steam): `7d4896cbb715478c823bdaad99dbcfa8e4153f713c92d5407d05bb93a8c463ae`.

## Plain moves

Positions count from 1, left to right as on screen. `C` is a list of hand positions joined by commas, left to right unless said.

| Harness move (`harness/env.lua`) | Harness text (`H.action_desc`) | Plain move | What the player does |
|---|---|---|---|
| `select_blind` | `select_blind` | `select blind` | Select on the blind on deck |
| `skip_blind` | `skip_blind` | `skip blind` | Skip Blind (Small or Big), taking its tag |
| `reroll_boss` | `reroll_boss` | `reroll boss` | Reroll Boss (Director's Cut, Retcon) |
| `play` | `play C` | `play C` | select those cards, press Play |
| `play` | `play C lead L` | `play L,C-without-L` | select them, drag card L to the leftmost selected slot, Play: cards score in the order written |
| `discard` | `discard C` | `discard C` | select, press Discard |
| `cash_out` | `cash_out` | `cash out` | Cash Out |
| `end_shop` | `end_shop` | `next round` | Next Round (leave the shop) |
| `reroll` | `reroll` | `reroll` | Reroll the shop |
| `buy` | `buy i` | `buy i` | Buy shop card i (a joker, consumable or playing card) |
| `buy_and_use` | `buy_and_use i` | `buy and use i` | Buy and Use shop card i |
| `redeem` | `redeem i` | `redeem i` | Redeem voucher i |
| `open_pack` | `open_pack i` | `open pack i` | Open booster i |
| `pick` | `pick i` | `pick i` | take card i of the open pack |
| `pick` | `pick i C` | `pick i on C` | select hand cards C, take (use) card i of the pack on them |
| `pick` | `pick i C src S` | `pick i on C copy S` | Death from a pack: card S is the one copied (dragged to the right of the two) |
| `skip_pack` | `skip_pack` | `skip pack` | Skip the pack |
| `use_consumable` | `use_consumable i` | `use i` | Use held consumable i |
| `use_consumable` | `use_consumable i C` | `use i on C` | select hand cards C, use consumable i |
| `use_consumable` | `use_consumable i C src S` | `use i on C copy S` | Death: card S is the one copied |
| `sell_joker` | `sell_joker i` | `sell joker i` | Sell joker i |
| `sell_consumable` | `sell_consumable i` | `sell consumable i` | Sell consumable i |
| `move_joker` | `move_joker i>j` | `move joker i to j` | drag joker i to slot j |
| `toggle` (controls set) | `toggle i` | `toggle card i` | click hand card i (select or deselect) |
| `move_hand` (controls set) | `move_hand i>j` | `move card i to j` | drag hand card i to slot j |
| `sort_rank` (controls set) | `sort_rank` | `sort by rank` | Sort Hand: Rank |
| `sort_suit` (controls set) | `sort_suit` | `sort by suit` | Sort Hand: Suit |
| `play` (controls set) | `play` | `play selected` | Play with what is selected |
| `discard` (controls set) | `discard` | `discard selected` | Discard what is selected |

Every harness move has a plain move and every plain move one harness move (a play in hand order is `play C`, or `play C lead <first card>` where the
harness offers order variants: the same move). Moves outside play are the run's fields above. Tags have no move of their own: a tag's effect, a pack
it opens included, comes with the move that triggered it, and the pack's moves follow. Joker order, consumable targets, pack and blind skips are in
the table.

**What v1 replays.** `verify` replays in the "ordered" set without its drag cap (`harness/env.lua`): every move of the table but the five of the
controls set, plays in hand order or with one card led. A log needing a play order the set doesn't offer (two cards moved), a lead card that doesn't
score, or the controls set's moves, is reported at that move as not offered. The controls set (the game's own click-and-drag) is the way to lift
that and is pending.

## Verifying

    python3 tools/cplus3_verify.py --src <the game's files from your Balatro.exe> --log <attempt log>

`valid` is true when every run could be started on the profile as it stood (deck and stake, or challenge, unlocked), every move was offered when
it was made, no run ended before its moves did, and every `ticked` matched. Otherwise `first_mismatch` says where: `{run, move, reason}`, move 0 =
before the run's first move, run 0 = the header. The output also has the boxes each run ticked, the game's own bar at the end, the build hash, and
`runs_to_525`; when `runs_to_525` is set the game's bar must read 100%, or the verdict is invalid. The untouched game replays about **50 moves a
second** on one core (measured 2026-12-25 by `tests/cplus3_judge_check.py` J4: 20 runs, 4,580 moves, 91 s), so fresh-003's log (7,365 runs, 796,243
moves) takes about 4.4 hours. `--fast` (visuals stripped, checked against the untouched game by the `diff` launch check) is faster.

**What replay proves and what it can't:** that every move was legal and that the game's own bar is at 100% after the log's runs. Not that the solver
saw only what a player sees, and not that the log holds every run played: a log with a losing run taken out still replays (`tests/cplus3_verify_check.py`
L1). The run count, the seeds and what the solver saw are verified only when the judge played the attempt and someone other than the entrant ran it
([cplus3-judge.md](cplus3-judge.md); Cplus3's rerun table).

**From a run list:** `python3 tools/cplus3_log.py --src ... --save saves/fresh/fresh-003.jsonl --out fresh-003.cplus3.jsonl --agent ... --link ...
--harness ...` (each run's `ticked` is copied in; `sim_steps` is summed from the runs' own counts, written by `tools/play_save.py` from 2026-12-24).
