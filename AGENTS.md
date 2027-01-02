# balatro-headless: map for agents

Read this first; open other files only when the task needs them. Public overview: `llms.txt`.
Everything earlier than the current lineage is at tags in `ARCHIVE.md`; don't open tagged history unless asked.

## What this is
Balatro's own Lua (pinned 1.0.1o, from the owner's install; none of the game is in the repo) run headless in
LuaJIT 2.0.5 via lupa with LÖVE stubbed out; a policy trained on it that sees only what a player sees; and a record
of beaten seeds whose routes replay exactly. chud's goals, in order: the strongest bot; one win per deck per stake;
100% of a fresh save in few seeds; the bot becomes his (removing his parts costs more than removing Balatro Lab's).

## Now
- **Current policy: v7xs-add7 best.pt ("add7").** A student of AnteZero v0.2.0 (MIT, credited as its teacher), trained
  from random weights on AnteZero's Gold games, then 12 more passes with 7 more decks. Gold on all 15 decks:
  1,016/15,000 = 6.77% (`docs/hypotheses-v7.md`, 2026-12-13). Released with v7xs-jokerless as `add7-judged-005` (MIT; `docs/system_card_add7.md`).
- **C+++ is proven, by judged-005** (`docs/cplus3-judge.md`, "Result 2026-12-26"). C+++ is all 525 boxes (collection, Gold on every
  deck, a Gold sticker on every joker, every challenge); add7 plays a fresh profile to it through a fixed list (`train/savelist.py`).
  - judged-005: 4,935 runs to 525/525, 6.809 wall hours, 665,164 sim steps, judge release `cplus3-judge-v1.2` (untouched game,
    judge-drawn seeds, player view only, the judge writes the log).
  - Self-judged: chud ran the judge. Cplus3 entry 003, listed, not ranked.
  - `verify`: valid, 0 mismatches. Deal sweep: 271,020 dealt worlds, 0 mismatches.
  - Clean-room reproduction from public artifacts (2026-12-30/31): L1 `verify` on entry 003 passed; L2, the released weights through the
    judge on fresh seeds, 5,053 runs to 525, `verify` valid (`docs/hypotheses-cplusplus.md`, Results 2027-01-01). Not independent.
  - judged-006 (2027-01-02): agent `0fb9266`, the order's turns counted in games; 4,682 runs to 525, 6.183 wall hours, `verify` valid,
    deal sweep 0 mismatches; T1 missed low (`docs/hypotheses-cplusplus.md`, Results 2027-01-02). Self-judged; Cplus3 entry 005 on PR #14.
  - The earlier, unjudged run: `fresh-003`, 7,365 runs (commit e5bcd9c, `--priced --gold-steer`; `docs/hypotheses-cplusplus.md`,
    2026-12-24). Its untouched replay and c07/c08's (`docs/cplus3-first.md`) passed on 2026-12-24/25, and 15 of 18 overnight
    saves reached C+++ in 4,508 to 17,432 runs (`docs/hypotheses-cplusplus.md`, Results 2026-12-29).
  Tests are experiment forms (`experiments/*.toml`); current registrations: `docs/hypotheses-cplusplus.md` (and `docs/hypotheses-v7.md`).
- **Saves not to write to** (work folder `saves/`): `fresh/fresh-001` to `fresh-003` (fresh-001 stopped at 522, fresh-002 at 524), the
  cplus3 saves and copies behind the first C+++, and the overnight saves of 2026-12-24/25 (`saves/night/`). The judged attempts' folders (`judged/`)
  are read only.
- **v6g** (round 660): the earlier lineage. Its Gold routes stand (`gold/README.md`) and its weights are released
  (`v6g-r660`); it isn't built on (it learned on inputs the 11-27 fixes changed).
- Prior art to cite wherever results are stated: Balatro Lab, AnteZero, Atol8/balatro-ai. See README "Related work".
- **Don't push to the branch a run trains from** while it trains: a watcher restart runs `git pull`.

## Where things are
| Need | Open |
|---|---|
| Launch or resume a run | `configs/<run>.toml`, `train/launch.py` (pre-flight, train, publish; checks in `CHECKS`) |
| Ask and answer a question (any test with predictions) | `docs/experiments.md`, `experiments/<name>.toml`, `tools/experiment.py` (new, register, run, score) |
| Play, prove, profile or measure a save | `tools/play_save.py`, `train/verify_games.py --save`, `tools/save_profile.py`, `tools/measure_save.py`; all replay through `train/saves.py` |
| Play save after save, and measure what one takes | `tools/play_saves.py`, `tools/measure_saves.py` |
| Play on to C+++ in its fixed order, and see what is open | `train/savelist.py`, `tools/play_save.py`, `docs/hypotheses-cplusplus.md` |
| C+++ (100% of the game) and the algorithm for each of its goals | `docs/hypotheses-cplusplus.md` (2026-12-22, the cplus3-machine task), `train/goals.py`, `tests/goals_check.py`; tried on copies of saves: `tools/goal_programs.py` |
| The first full C+++ (replayed untouched, PASS): record, fingerprints, scripts, what is next | `docs/cplus3-first.md`, `analysis/cplus3_first/` |
| C+++ as a benchmark: the attempt log, its plain moves, the verifier, a run list to a log; the fairness audit's test | `docs/cplus3-log.md`, `train/cplus3log.py`, `tools/cplus3_verify.py`, `tools/cplus3_log.py`, `tests/cplus3_verify_check.py`, `tests/fairness_check.py` |
| A judged C+++ attempt: the judge owns the game and deals the seeds, the agent plays in a sandbox through the protocol; chud's bot as the agent; judged-005, the proven C+++ | `docs/cplus3-judge.md`, `tools/cplus3_judge.py`, `tools/sandbox.py`, `train/agent_main.py`, `tests/cplus3_judge_check.py` |
| The trainer | `train/train.py` = main loop; its docstring maps the parts (`options.py` = every setting, `rollout.py`, `ppo.py`, `credit.py`, `rewards.py`, `model.py`, `sim.py`, `imitate.py`, ...) |
| The game runtime | `harness/`: `boot.lua`, `env.lua` (legal actions), `view.lua` (the player view: observations, the dealer from it, every read play makes; `tools/check_repo.py` check 7), `encode.lua`, `replay.py`, `diff_check.py` |
| Eval any deck and stake | `tools/eval_ladder.py` (resumes; larger `--games` extends the eval seed list); wins to routes: `tools/ladder_to_routes.py` |
| Gold results | `gold/README.md` (`verify_gold.py`, `gold_table.py`, `seed_pool.py`, `results/`) |
| The teacher | `reproduce/balatro_lab/README.md`; registrations `docs/hypotheses-reproduce.md` |
| Hypotheses / results | `docs/hypotheses.md` (index); current files `docs/hypotheses-v7.md`, `docs/hypotheses-cplusplus.md` |
| Every call made and how it came out; deviations | `docs/ledger.csv` (summary `docs/ledger.md`, check `tools/ledger_check.py`), `docs/transparent-changes.md` |
| Findings so far | `docs/system_card_add7.md` (add7, v7xs-jokerless, judged-005); `docs/system_card_v6g.md` (v6g); the results sections of the current files |
| How the repo is organized, and why | `docs/decisions/` |
| Reproduce anything | `docs/REPRODUCE.md` (the one guide: setup, evidence, one command per result) |
| Everything past | `ARCHIVE.md` |
| Run pages | `docs/runs/README.md` |
| Beaten seeds | `wins/README.md` (`wins/routes.jsonl` is large: query it, don't read it) |
| Checks | `tests/` (pre-flight ones named in `launch.py`'s `CHECKS`); `python3 tools/check_repo.py` must print ALL PASS |
| Windows side | `tools/balatro.ps1`, `tools/watch.ps1` |

Don't read unless asked: `wins/*.jsonl`, `analysis/results/`, `reproduce/balatro_lab/results/`.

## A new experiment
One form, not new scripts: `python3 tools/experiment.py new <name>`, fill in `experiments/<name>.toml`, `register` it, commit
both, then `run` it on chud's laptop. Report runs and hours every time (chud, 2026-12-16). Don't copy a save-replay loop,
a log setup or a scoring script: add what's missing to `train/saves.py`, `tools/experiment.py` or `tools/measure_save.py`.

## A new run
1. Register it first: a dated section at the end of `docs/hypotheses-<run>.md` (+ a row in `docs/hypotheses.md`),
   committed before any of its code.
2. `configs/<run>.toml`: copy the last run's, change what the registration says.
3. `docs/runs/<run>.md` + a row in `docs/runs/README.md`; the "Current" line in `llms.txt`.
4. `python3 tools/check_repo.py` ALL PASS.
5. When a run stops: tag its launch commit `run-<run>` (from chud's clone) and add its row to `ARCHIVE.md`.

## How chud runs things
- Windows laptop, training in WSL (Ubuntu-24.04); setup as in `docs/REPRODUCE.md`. Repo `~/balatro/balatro-headless`,
  venv `~/balatro/venv`, game source `~/balatro/local/source`. The work folder is reached in WSL as `~/balatro-work`
  (a link to the Windows folder, made once in setup) and `BALATRO_WORK` names it; it holds `runs/<run>/`, `saves/`,
  `experiments/<name>/`, `gold/`. Never write a username, host name or full local path in the repo (`check_repo.py`
  fails on one).
- Commands for him: `wsl bash -lc "..."` in **double quotes** with **no `$`** inside; for output you need to read,
  put the chain in a `.sh` in `balatro-work/gold/` that tees its own log.
- Times come from chud's message timestamps; never run a command to check the time.

## Handing a task to Claude Code (chud, 2026-12-20)
- **Where it runs:** Claude Code is installed on Windows, not in WSL. chud starts it from PowerShell with `claude`; it reaches
  the repo with `wsl bash -lc "..."` (setup: `docs/REPRODUCE.md`, section 2, step 6). `claude` inside a `wsl` command fails with
  "command not found".
- **It may not load this file by itself,** because it isn't started in the WSL clone. Every task says to read it first.
- **The task is a file, never a pasted block.** The chat writes `balatro-work/<task>/PROMPT.md`, with any data beside it, and
  gives chud one line to paste into Claude Code:
  `Read C:\Users\<you>\balatro-work\<task>\PROMPT.md and do the task in it.`
  A multi-line prompt pasted into PowerShell runs line by line as commands.
- One task has one current PROMPT.md. A new version replaces the file and says so in its first lines; STATUS names it.
- **Long runs go back to chud (chud, 2026-12-22).** A Claude Code session writes code and reads results; chud's own window runs things.
  - Over 5 minutes expected, or unknown: the session doesn't run it, in the foreground or the background. That covers evals, smoke runs,
    timings, save rebuilds, replays and slow checks. A check that hit its timeout counts as over 5 minutes.
  - It hands the run over: one script that logs to the task's folder and resumes if stopped, tried for under a minute; then one
    `wsl bash -lc "..."` line (no dollar sign inside), the expected time, and what to say when it's done. Then it ends its turn, without
    polling or waiting. If other work is left that doesn't touch the code being run, it says what and chud chooses.
  - The script uses the machine: 12 workers when the work splits, separate checks side by side when it doesn't; fewer only if free memory
    minus 2 GB won't hold them (measure one worker first), and it says so.
  - Everything ready to run goes into one handover, not one at a time.

PROMPT.md's parts, in order:

    # Task: <name>, <the result in one sentence>
    <Which earlier prompt this replaces, if any.>
    Read AGENTS.md first. Repo: ~/balatro/balatro-headless in WSL, from an up-to-date main; run everything there.
    List open PRs, and name any file another open session owns.
    ## What is already known     each result with where it came from; these go under "Already seen"
    ## 1. Register first         design, predictions and whose they are; committed before any code
    ## 2. Build                  each change with the check that fails before it and passes after it
    ## 3. Test                   seed set (new), what it is compared with, what is measured
    ## 4. Finish                 one branch, one PR, check_repo ALL PASS, chud's commands
    ## Don't                     launches chud makes himself, files and results to leave alone

## Git hygiene (chud, 2026-11-25)
- `main` is the only long-lived branch. One branch per task, named for it; open its PR in the same session.
- Before starting a branch, list open PRs and unmerged branches (`gh api repos/bapbapbapbap/balatro-headless/pulls`).
  If one of yours is open, finish or close it first, or tell chud it is still open and why.
- Stack nothing on an unmerged branch unless chud asks; never leave work only on a branch at the end of a session.
- End every session that touched the repo by telling chud which PRs await his merge. STATUS lists open PRs at the top.
- After a merge the branch is deleted (GitHub setting "Automatically delete head branches"); a run's code is kept by
  its `run-<run>` tag, not by a branch.

## Rules of the record
- A hypothesis or design change is committed **before** its code or data exists. Committed sections are never
  edited; results and corrections are new sections. A prediction made only in chat is reported as such.
- Authorship: chud's ideas are "chud's, reviewed by Claude"; Claude's are "Claude's, reviewed by chud".
- Others' code stays in their repos (imported from a pinned clone) and is attributed in every file that uses it.
- Don't move or reorder `wins/routes.jsonl`. A seed counts as beaten only if its route replays move for move to
  the game's own win.
- Cloud sessions push branches and open PRs; tags and branch deletion are done from chud's clone.
