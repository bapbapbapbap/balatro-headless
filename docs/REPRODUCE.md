# Reproduce: setup, the evidence, one command per result

The one guide to reproducing this repository (decision record [0003](decisions/0003-where-each-thing-lives.md)). Its
layout follows the ML Code Completeness Checklist (Papers with Code): what you need and how to set it up
(sections 1-2), how a policy is trained (3), what evidence is published and where (4), and every claimed result with
the command that checks it (5). Other READMEs link here for setup instead of repeating it.

It covers what chud's machine actually ran. Where a version wasn't pinned, it says so. Where evidence isn't published
yet, section 4 says so plainly.

## Checking a result, not training

To check the C+++ result from public files only (your own Balatro on Steam, GitHub, the release downloads), on a fresh Linux or WSL
distro, follow Cplus3's [`REPRODUCE.md`](https://github.com/bapbapbapbap/Cplus3/blob/main/REPRODUCE.md): getting 1.0.1o from Steam, the game's source and its build hash without Windows tools,
verifying entry 003 (judged-005's log), rerunning the released bot through the judge, and which results here need files that aren't public
yet. None of the controller below is needed for it.

## The short version: one controller

Get this repository onto Windows (GitHub's **Code → Download ZIP**, or `git clone`), open
PowerShell in its folder, and run the steps in order. `tools\balatro.ps1` is the controller;
each command is explained in the sections below.

```powershell
Set-ExecutionPolicy -Scope Process Bypass   # this window only: lets the scripts run
.\tools\balatro.ps1 check     # what's there and what's missing: game hash, mods, WSL, bundle, work folder
.\tools\balatro.ps1 lock      # stop Steam updating Balatro (keeps 1.0.1o)
.\tools\balatro.ps1 bundle    # game source + mods + logs -> balatro_bundle.zip in your work folder
.\tools\balatro.ps1 setup     # WSL: packages, repo, LuaJIT 2.0.5 + lupa, numpy + torch, every accuracy check
.\tools\balatro.ps1 train -Run v6g -Smoke   # pre-flight + 3 rounds; then without -Smoke for the run
.\tools\balatro.ps1 status    # one-screen status of a run
.\tools\balatro.ps1 watch     # keep the PC awake; restart training only if it crashes
.\tools\balatro.ps1 stop      # stop a run cleanly (it saves latest.pt)
.\tools\balatro.ps1 verify    # replay every route in wins\routes.jsonl on the untouched game
.\tools\balatro.ps1 publish   # add every new win from your runs to wins\, update the tally, commit and push
.\tools\balatro.ps1 help
```
Options: `-Work C:\Users\<you>\balatro-work` (default), `-Run <run>` (a config in `configs/`, default v6g; the v7 runs have their own configs),
`-Distro Ubuntu-24.04` (default), `-Workers 14`, `-Hours 168`. Before the first `setup`, install
WSL once from an admin PowerShell: `wsl --install -d Ubuntu-24.04`, then reboot and create your
Linux user.

## What you need

| | Used here | Needed |
|---|---|---|
| Game | Balatro on Steam (app 2379780), Windows | The Windows Steam build. Other platforms ship a different runtime (see [LuaJIT](#why-luajit-205)). |
| OS | Windows 11 Home 26H2 + WSL2 (Ubuntu 24.04.5) | Windows to extract the game; Linux or WSL2 for the harness |
| CPU | Intel Core Ultra 9 285H, 16 cores / 16 threads | Any x86_64. Training speed scales with cores (one sim per worker). |
| Memory | 24 GB (8 + 16 GB DDR5-5600; WSL capped at 14 GB) | About 0.45 GB per training worker plus about 1 GB of headroom. Training stops itself below 1 GB free. |
| GPU | NVIDIA GeForce RTX 4050 Laptop GPU, 6 GB | Optional. Model updates run on it if present. |
| Disk | — | A few GB for saved games (every training game is kept). |

## 1. The game (Windows)

1. **Own Balatro on Steam and install it.** This project is pinned to **1.0.1o-FULL**:
   `Balatro.exe` must have SHA-256
   `0D75FE164ACCF3312734D4B37AC98788DD15F0B8E4F9BB8B7F90C4E59DE93F47`. Check it in PowerShell:
   ```powershell
   Get-FileHash "C:\Program Files (x86)\Steam\steamapps\common\Balatro\Balatro.exe"
   ```
   If Steam has already moved you to a newer version, the routes in `wins/` won't replay
   on it. Everything else still works, but the results are for your version, not this one.
2. **Stop Steam from updating it.** Run [`tools/lock_balatro.ps1`](../tools/lock_balatro.ps1). It
   sets Balatro to update only on launch, makes the app manifest read-only, adds a Desktop
   shortcut that starts `Balatro.exe` directly, backs up the game and Mods folders once, and
   checks the exe against the hash above. `-Unlock` undoes it.
   ```powershell
   powershell -NoProfile -ExecutionPolicy Bypass -File tools\lock_balatro.ps1
   ```

### Mods (only for logging your own games and replaying them)

The bot trains and wins on the **unmodded** game, and `wins/` is all unmodded. Install the
three mods below only if you want to record your own runs (a dataset of human play, or more
replay checks). They are other people's work; none of them is part of this repository.

| Mod | Version used | What it is | Where |
|---|---|---|---|
| Lovely | 0.10.0 | Lua injector; mods load through it | [ethangreen-dev/lovely-injector releases](https://github.com/ethangreen-dev/lovely-injector/releases) (Windows: `lovely-x86_64-pc-windows-msvc.zip`) |
| Steamodded | 26.1002.0 (its `version.lua`) | Mod framework | [Steamodded/smods](https://github.com/Steamodded/smods) |
| Antelytics | 1.3.0~alpha (by Chrono) | Logs every decision of a run to a gzipped JSON file | [ChronoFinale/BalatroAntelytics](https://github.com/ChronoFinale/BalatroAntelytics) |

1. **Lovely:** extract `version.dll` from the release zip into the game folder, next to
   `Balatro.exe`.
2. **Mods folder:** create `%AppData%\Balatro\Mods` if it doesn't exist.
3. **Steamodded:** put its folder in `Mods` so the files sit at `Mods\smods\<files>`, not
   `Mods\smods\smods\<files>`.
4. **Antelytics:** same, in its own folder: `Mods\Antelytics\<files>`.
5. **Launch the game once** (the pinned Desktop shortcut works). Lovely then writes its dump
   of the patched game to `Mods\lovely\dump`; the harness needs it to run the modded game.
6. **Don't update any of them** while you collect runs. Steamodded changes the game's random
   streams (README, "What we found"), and Lovely's dump is specific to the Steamodded version.

Runs you play on the modded game are logged to `Mods\Antelytics\log\`.

### The bundle

Run [`tools/bundle_balatro.ps1`](../tools/bundle_balatro.ps1). It puts `balatro_bundle.zip` on your
Desktop: the game's Lua source pulled out of your `Balatro.exe`, your Mods folder's code and
Lovely's dump (if present), your newest Antelytics logs, and `info.txt` with the version and
hash. It reads only and changes nothing.
```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File tools\bundle_balatro.ps1
```
**The zip holds the game's code from your copy. Keep it on your machine; never upload, share
or commit it.**

Put the zip in a work folder, for example `C:\Users\<you>\balatro-work`.

## 2. The harness (WSL)

1. **WSL2 with Ubuntu 24.04** (`wsl --install -d Ubuntu-24.04` in an admin PowerShell, then
   reboot). This setup ran Python 3.12.3 there. `balatro.ps1 setup` does steps 2 and 3 for you.
2. **System packages:**
   ```bash
   sudo apt update && sudo apt install -y build-essential git curl python3-dev python3-venv python3-pip
   ```
   `build-essential` (gcc, make) and `git`/`curl` are for building LuaJIT 2.0.5 and lupa.
3. **One-shot setup:**
   ```bash
   curl -sSLO https://raw.githubusercontent.com/bapbapbapbap/balatro-headless/main/tools/setup_linux.sh
   bash setup_linux.sh /mnt/c/Users/<you>/balatro-work
   ```
   It works in `~/balatro` on the Linux filesystem (much faster than `/mnt/c` under WSL) and:
   - clones this repo and makes a venv in `~/balatro/venv`;
   - installs `numpy` and `torch` into it;
   - builds **LuaJIT 2.0.5** (git commit `0bf80b07`) and **lupa 2.8** against it
     (`harness/build_lupa_luajit.sh`). Neither is in this repository: the script downloads LuaJIT from its git and lupa from
     PyPI, and keeps their license files beside the build, `harness/vendor/lupa/COPYRIGHT-LuaJIT.txt` (Mike Pall, MIT; with
     Lua 5.1 code, Lua.org/PUC-Rio, MIT) and `harness/vendor/lupa/LICENSE-lupa.txt` (Stefan Behnel, MIT). A copy of
     `vendor/` keeps them;
   - unpacks the bundle into `~/balatro/local` and builds the modded game tree;
   - runs every accuracy check: logged-run replays on the modded game (if you have logs and
     mods), the environment checks and fuzzing on the unmodded game, and the differential
     check (fast sim vs the untouched game).

   The report goes to `setup_report.txt` next to the bundle. Every check should say PASS.
4. **Name the work folder once.** Every command in this repository reaches it as `~/balatro-work`:
   ```bash
   ln -sfn /mnt/c/Users/<you>/balatro-work ~/balatro-work
   echo 'export BALATRO_WORK=~/balatro-work' >> ~/.bashrc
   ```

5. **GPU (optional):** a current NVIDIA Windows driver exposes CUDA inside WSL2; nothing else
   is needed. `python3 -c "import torch; print(torch.cuda.is_available())"` in the venv
   should print `True`. This setup ran `torch 2.15.0+cu132`.
6. **Claude Code (optional):** how the code here gets written; nothing in section 5 needs it. This setup runs it on
   **Windows**, not in WSL. Install it from PowerShell ([its setup page](https://code.claude.com/docs/en/setup)), with
   [Git for Windows](https://git-scm.com/downloads/win) for its Bash tool:
   ```powershell
   irm https://claude.ai/install.ps1 | iex
   ```
   Then open a new PowerShell window and start it with `claude`. The repo stays in WSL, and Claude Code reaches it with
   `wsl bash -lc "cd ~/balatro/balatro-headless && ..."`. Tasks reach it as files in the work folder: `AGENTS.md`,
   "Handing a task to Claude Code". Its version isn't pinned or recorded.

### Why LuaJIT 2.0.5

It is the runtime inside Windows Steam Balatro (LÖVE 11.5). Newer LuaJIT randomizes string
hashing on every launch, which changes `pairs()` order, and with it the Orbital Tag's hand and
To Do List's picks. The same seed then plays differently from the real game. Stock lupa ships
a newer LuaJIT, so it is rebuilt here.

## 3. Training the bot

A run is a config, `configs/<run>.toml`: its settings (`train.py`'s, by name), how it starts, and its pre-flight
checks. One launcher runs any of them:
```bash
cd ~/balatro/balatro-headless
bash train/launch.sh <run> --work ~/balatro-work --smoke   # pre-flight, 3 rounds into runs/<run>-smoke
bash train/launch.sh <run> --work ~/balatro-work           # the run
```
- The launcher runs the config's pre-flight checks (e.g. a saved win replays exactly on the untouched game,
  ordered actions do what they say, the fast sim matches the untouched game, the v4 checks) and refuses to
  train if any fails. Their output is in `runs/<run>/preflight.log`.
- Results go to `balatro-work/runs/<run>/`: `train.log`, `health.json`, `metrics.jsonl`, `provenance.json`
  (commit, game hash, every setting), checkpoints, every game in `games/`, and every win in `wins.jsonl`,
  each replayed before it is saved and flagged if it doesn't reproduce.
- Later launches resume from `latest.pt`. Ctrl+C stops cleanly within seconds.
- `tools/watch.ps1 -Run <run>` keeps the PC awake, prints status every minute, and restarts training only
  after a crash, never after a deliberate stop.
- Stops are the config's (e.g. v4b: 25 evals without a new best, or an eval averaging more than 1.5 joker
  sells per game), plus the safety stops in `docs/model_v1.md`, section 7.
- Past runs (v1 to v4) launched from their own scripts; each is kept at its tag (`ARCHIVE.md`).
- A test with predictions (anything since 2026-12-16) is an experiment form, run with
  `python3 tools/experiment.py run <name> --work ~/balatro-work` ([`docs/experiments.md`](experiments.md)).

## 4. The evidence: what is published and where

| Evidence | Where | Published |
|---|---|---|
| Every beaten seed's route (all models, all stakes, the 114 v6g Gold wins included) | `wins/routes.jsonl`, `wins/beaten_seeds.csv` | yes |
| v6g best.pt r660 and v6dt weights | GitHub Release `v6g-r660` (with SHA256SUMS) | yes |
| The game's code | your own copy, through the bundle (section 1) | never: it isn't ours |
| Registrations, results, closures | `docs/hypotheses*.md`, `docs/closed_hypotheses.md`, index `docs/hypotheses.md` | yes |
| add7's weights (the policy every save is played by) | GitHub Release `add7-judged-005` (with SHA256SUMS; system card `docs/system_card_add7.md`) | yes |
| The saves: `cplus1`, `cplus2`, `cplus2u` and the 36 `base-*` saves | chud's work folder, `saves/` | **not yet** |
| The C+++ saves: `fresh/fresh-003` (from run 1), and `cplus3/cpp3-006` with its copies c07 and c08 (fingerprints in `docs/cplus3-first.md` and `docs/hypotheses-cplusplus.md`) | chud's work folder, `saves/` | **not yet** |
| `v7xs-jokerless` best.pt (plays the Jokerless challenge in every save) | GitHub Release `add7-judged-005` | yes |
| Every checkpoint and eval file a recorded result was measured on, where the record names it: the Gold eval files, experiment outputs, run logs, per-seed eval files (`weights/archive/files.csv`) | the weights archive (Zenodo; `weights/README.md`) | yes, from 2027-01-01 |
| Gold eval files and experiment outputs the record doesn't name for any result | chud's work folder, `gold/`, `experiments/<name>/` | **not yet** |
| Teacher games (Balatro Lab, AnteZero) | chud's work folder; regenerable by the commands in `reproduce/` | no (regenerable) |

Publishing what is marked **not yet** is owed work, not a decision of this guide. Until then, the commands below
that need those files run only on chud's machine.

## 5. Results, and the command that checks each

Run from `~/balatro/balatro-headless` with the venv active. `$SRC` is `~/balatro/local/source`.

| Claim | Command | Needs |
|---|---|---|
| Every published win replays move for move to the game's own win | `python3 train/verify_games.py --src $SRC wins/routes.jsonl --wins-only --full` | the game, `wins/` |
| The fast sim equals the untouched game, every deck at White and Gold and every challenge | `bash tests/run_coverage_checks.sh $SRC` | the game |
| The environment matches logged real games; fuzzing finds no fault | `bash tests/run_env_checks.sh $SRC` | the game |
| v6g wins Gold on all 15 decks (114 routes; rates in `gold/results/gold_rates.md`) | `python3 gold/verify_gold.py --workers 12` | the game, release `v6g-r660`, the Gold eval files |
| add7: Gold on all 15 decks, 1,016/15,000 = 6.77% | `python3 tools/eval_ladder.py --src $SRC --weights ~/balatro-work/runs/v7xs-add7/best.pt --back b_<deck> --stake 8 --temp 0 --games 1000 --seed-set v7-add7 --workers 12 --out <file>`, once per deck; then `python3 analysis/v7_add7_report.py <folder>` (as `train/v7_add7.sh` ran it) | the game, add7's weights |
| Completionist+ from a fresh save (`cplus2`, 626 runs, 0 mismatches) | `python3 train/verify_games.py --src $SRC --save ~/balatro-work/saves/cplus2.jsonl` | the game, the save |
| C+++ proven through the judge (`judged-005`, 4,935 runs to 525 boxes): its log replays on the untouched game, `valid`, 0 mismatches, bar 100% (`docs/cplus3-judge.md`, Result 2026-12-26) | from a checkout of the tag `cplus3-judge-v1.2`: `python3 tools/cplus3_verify.py --src $SRC --log log.cplus3.jsonl` (3 h 23 min on one core for judged-005's run) | the game, the log (Cplus3 `entries/003-balatro-headless-judged-005/log.cplus3.jsonl.gz`, unzipped). Step by step from Steam: [Cplus3 REPRODUCE](https://github.com/bapbapbapbap/Cplus3/blob/main/REPRODUCE.md), L1 |
| judged-005's deal sweep: every world the agent deals from the player view offers the real game's move list (271,020 worlds, 0 mismatches) | at `cplus3-judge-v1.2`: `python3 tests/deal_sweep.py --src $SRC --attempt <judged-005's folder> --out <dir> --workers 12` | the game, judged-005's judge folder (chud's work folder `judged/judged-005/`, 51 MB, not published; [Cplus3 REPRODUCE](https://github.com/bapbapbapbap/Cplus3/blob/main/REPRODUCE.md) section 8 lists every such input) |
| Rerun judged-005's agent through the judge with the released weights (a new attempt: new seeds, its own count) | at `cplus3-judge-v1.2`: `python3 tools/cplus3_judge.py --src $SRC --attempt <name> --agent "python3 train/agent_main.py --weights <balatro-bot-add7.pt> --temp 0 --priced --challenge-weights c_jokerless_1=<balatro-bot-v7xs-jokerless.pt>"`. Not yet done by anyone. | the game, release `add7-judged-005`. Step by step from Steam, with the release files' paths: [Cplus3 REPRODUCE](https://github.com/bapbapbapbap/Cplus3/blob/main/REPRODUCE.md), L2 |
| C+++ from a fresh save (`fresh-003`, 7,365 runs, all 525 boxes): the untouched replay PASSED, 0 mismatches, `SAVE 100% PROVEN` (2026-12-24/25, work folder `overnight/proof-fresh-003.out`) | `python3 train/verify_games.py --src $SRC --save ~/balatro-work/saves/fresh/fresh-003.jsonl --full` | the game, the save |
| The first C+++ (cpp3-006 then copy c08, 10,487 runs; c07, 11,563): fast and untouched replays PASS, 0 mismatches (`docs/cplus3-first.md`, Result 2026-12-24/25) | `bash analysis/cplus3_first/replay_full.sh full` (`fast` for the stripped replay) | the game, the saves and `replay_full.py` in the work folder's `cplus3-proof/` |
| Each finished experiment's predictions, scored (save-baseline, cplusplus-baseline, rehearsal-test, unlock-run) | `python3 tools/experiment.py score <name> --work ~/balatro-work` (or `run`, to play it again from the start) | the game, the experiment's outputs |
| Which results a stranger can check from public files, and on what evidence: covered v1 40, v2 87 of 242 (`weights/archive/trace.csv`, rules `weights/archive/COVERAGE*.md`) | `python3 tools/trace_table.py build`, then `check --work ~/balatro-work --releases <folder of the releases' .pt files>` | this repository; the work folder (chud's machine) for the file checks |
| The record's numbers recompute from the published per-game eval files: 389 numbers, all match at the record's precision (`weights/archive/recompute.csv`) | unzip the weights archive's `run-*`, `evals-*` and `experiments` zips into one folder, then `python3 tools/recompute.py --work <folder> --out <file>` | the weights archive; no game |
| Balatro Lab reproduced on the game's own code (70.8% on its own seeds; scoring 4,143/4,143) | [`reproduce/balatro_lab/README.md`](../reproduce/balatro_lab/README.md) | Balatro Lab's code, pinned |
| AnteZero's sim matches the game (600/600 bot games move for move) | [`reproduce/antezero/README.md`](../reproduce/antezero/README.md), Z3 | AnteZero's code and weights, pinned |
| The record's calls: 372 made, 173 hit and 64 missed of 237 graded, Brier 0.1897 over the 183 with a probability (`docs/ledger.md`, to 2026-12-24) | `python3 tools/ledger_check.py` (checks every quote against the record, then prints the counts) | this repository; `git fetch origin tag archive-branch-growth-options` for v6 V1-V4 |

Each result's numbers, its registration and its prediction scores are in the record (`docs/hypotheses.md`).
Which of these rows a stranger can run from public files, and the size of each input that isn't public: [Cplus3 REPRODUCE](https://github.com/bapbapbapbap/Cplus3/blob/main/REPRODUCE.md), section 8.


## 6. Checking and publishing new wins

The output is **seeds proven beatable**: `wins/beaten_seeds.csv` lists them and
`wins/routes.jsonl` has the routes. To check every route on the untouched game:
```bash
cd ~/balatro/balatro-headless/train
python3 verify_games.py --src ~/balatro/local/source ../wins/routes.jsonl --wins-only --full
```
Each route is replayed move by move. The move text, the number of moves, the final state's
hash and the win must all match. A seed counts only if its route replays to a win.

The seeds were won with every joker, tag and voucher unlocked. The harness unlocks
everything itself. To replay a route by hand in the real game, use a profile with everything
unlocked, because what can appear depends on unlocks.

To add a run's wins to `wins/`, run `.\tools\balatro.ps1 publish` from Windows. It runs
`train/publish_wins.py` (adds every new win that replays exactly; wins training already replayed
are trusted) and `train/tally.py` (updates the counts and badges), then commits and pushes. The
same thing by hand, inside WSL:
```bash
cd ~/balatro/balatro-headless/train
python3 publish_wins.py --src ~/balatro/local/source --out ../wins <work folder>/runs/*/wins.jsonl
python3 tally.py
```

## Versions

| Component | Version | Pin |
|---|---|---|
| Balatro | 1.0.1o-FULL, Windows Steam | `Balatro.exe` SHA-256 `0D75FE16…DE93F47` |
| LÖVE (the game's runtime) | 11.5 | |
| LuaJIT | 2.0.5 | git `0bf80b07`, built by `harness/build_lupa_luajit.sh`. Mike Pall, MIT (includes Lua 5.1 code, Lua.org/PUC-Rio, MIT) |
| lupa | 2.8, rebuilt against LuaJIT 2.0.5 | Stefan Behnel, MIT. Neither is in git (`harness/vendor/`); the build keeps both license files in `vendor/lupa/` |
| Python | 3.12.3 (WSL, training) and 3.13.18 (development checks) | |
| PyTorch | 2.15.0+cu132 (CUDA 13.2, cuDNN 9.26.0) | `requirements.txt` |
| numpy | 2.5.4 (WSL, training; recorded 2026-11-04) | `requirements.txt` |
| NVIDIA driver | 595.79 (Linux) / 32.0.15.9579 (Windows, 2026-03-03); CUDA 13.2 | |
| WSL | 2.6.3.0, kernel 6.6.87.2-microsoft-standard-WSL2; Ubuntu 24.04.5 LTS | `.wslconfig`: processors=16, memory=14GB, swap=8GB |
| gcc | 13.3.0 (builds LuaJIT and lupa) | |
| Lovely / Steamodded / Antelytics | 0.10.0 / 26.1002.0 / 1.3.0~alpha | only for logging and the modded game |

To record your own machine the same way: `powershell -NoProfile -ExecutionPolicy Bypass -File tools\sysinfo.ps1`
(hardware, Windows, WSL, GPU driver, CUDA, Python packages, repo commit and game hash; no host or user names).
To record the exact Python packages of your own run: `~/balatro/venv/bin/pip freeze > balatro-work/pip_freeze.txt`.

## The training machine

Every model and run in this repository (v1 through moe2, then v6, v7, add7 and v7xs-jokerless) was trained on one laptop
(for the last two: `docs/system_card_add7.md`, section 2, "Training hardware"; v7's sizes were timed on its GPU: `docs/hypotheses-v7.md`). Recorded
2026-11-04 with `tools/sysinfo.ps1`; the raw record is
`docs/machines/2026-11-04-training-laptop.txt` (at the tag `archive-2026-11-25`).

| | Recorded 2026-11-04 |
|---|---|
| Machine | ASUS Vivobook Pro 15 (N6506CU), BIOS N6506CU.303 (2025-01-01) |
| CPU | Intel Core Ultra 9 285H, 16 cores / 16 threads |
| Memory | 24 GB DDR5-5600 (8 + 16 GB); 23.4 GB visible to Windows |
| GPU | NVIDIA GeForce RTX 4050 Laptop GPU, 6 GB (training); Intel Arc 140T (integrated, unused) |
| Windows | Windows 11 Home 26H2, build 26300.9711; power plan Balanced, on AC power; Memory Integrity on |
| WSL | 2.6.3.0, kernel 6.6.87.2; Ubuntu 24.04.5 LTS; 16 processors, 14 GB memory, 8 GB swap (`.wslconfig`) |
| NVIDIA | driver 595.79 (Linux) / 32.0.15.9579 (Windows, 2026-03-03); CUDA 13.2 |
| Python | 3.12.3 venv: torch 2.15.0+cu132 (cuDNN 9.26.0), numpy 2.5.4; lupa 2.8 from `vendor/lupa` (built by the harness, not in the venv) |
| Toolchain | gcc 13.3.0, git 2.43.0 |
| Game | `Balatro.exe` SHA-256 `0D75FE16…DE93F47` (1.0.1o-FULL) |

Changes to this machine that bear on runs, dated:
- **2026-11-04, 00:22:** Windows Update installed *ASUSTeK System Driver Update 3.1.73.0* (ASUS System Control
  Interface v3). It took effect at a restart at 13:22. moe2 then crashed the machine twice
  (14:08 and about 15:20), both times with bugcheck 0x20001 HYPERVISOR_ERROR, first argument 0x28
  (an internal error in the hypervisor's I/O MMU module). WSL2 runs on that hypervisor.
- **2026-11-04, about 16:55:** the driver was rolled back to **3.1.72.0** and Windows Update driver installs were turned
  off (`ExcludeWUDriversInQualityUpdate`). moe2 has run since 17:00 without a crash. That supports
  the driver as the cause, but doesn't prove it.
- **2026-11-04, 18:07:** an external fan was set to vent heat away from the laptop, after moe2's heat-throttling alert
  (541 decisions/s against 1,056 in its first half hour).
- Under sustained load this laptop heat-throttles. Throughput figures in this repository (games per
  hour, decisions per second) are this machine's and vary with heat.

## Known gaps

- Python packages are pinned (`requirements.txt`, and the full environment in `requirements-lock.txt`, from the training venv on 2026-11-04). `setup_linux.sh` installs `requirements.txt`; `LOCK=1` installs the lock file. System pieces (NVIDIA driver, WSL, kernel) can't be pinned from the repo; they're recorded above.
- Training runs haven't been checked for bit-for-bit reproducibility: same seeds and settings on another machine (or GPU) aren't shown to give the same weights. What is exact is each saved game: a route replays move for move on any machine with the pinned game.
- Only the Windows Steam build is supported. Mac, Linux-native and mobile builds ship other runtimes.
- The environment hasn't been checked on the modded game; training uses the unmodded game.
- The evidence marked **not yet** in section 4 isn't public, so the results that rest on it can't be checked by anyone
  but chud until it is.

## How the harness is checked (moved from the README, 2026-11-25)
- **Validated on 2 logged runs**, Windows Steam 1.0.1o with Lovely 0.10.0, Steamodded
  26.1002.0 and Antelytics 1.3.0-alpha, with **0 mismatches**:
  - Tutorial run, Red Deck, White Stake: all 322 decisions. Covers packs, Death, Hanged Man, Cryptid copies, DNA, Sixth Sense, Buy & Use, vouchers, rerolls and selling. The sim wins at ante 9, same as the real run.
  - Ghost Deck, Purple Stake: 10 decisions, including Steamodded's own RNG streams.
- Not yet covered by a logged real run: challenges, Erratic Deck, seeded runs, quit-and-continue runs, Mac/mobile. Challenges
  and Erratic Deck are covered against the untouched game's code instead: `tests/run_coverage_checks.sh` (section 5) plays every
  challenge, and every deck the game has but the challenge deck (`H.deck_keys` in `harness/boot.lua`, so Erratic Deck too) at White
  and Gold Stake.
- Speed: ~12 ms per step (controls mode) to ~35 ms per move (ordered moves, with the encoder),
  visuals stripped. Training runs 14 sims in parallel.
- **Playable from code** (`harness/env.lua`): legal actions and
  player-visible observations at every decision. Both fixtures can be driven entirely through
  it with 0 mismatches.

More logged runs and bug reports are the most useful contribution. A run that doesn't
replay cleanly is a finding.
