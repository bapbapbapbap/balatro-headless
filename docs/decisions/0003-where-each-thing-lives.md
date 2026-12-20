# 3. Where each thing lives: repo, laptop, project, memory

- Status: Accepted 2026-12-20 (chud, 12:53: "ok go").
- Deciders: chud; proposed by Claude.
- Format: [MADR](https://adr.github.io/madr/), with Nygard's status line.

## Context and problem statement

The project lives in four places. Each grew its own copy of the others.

- **GitHub** (`bapbapbapbap/balatro-headless`, public): code, configs, experiment forms, the hypotheses record,
  beaten-seed routes. The front pages (`README.md`, `llms.txt`, `AGENTS.md`, `docs/proof.md`) still describe v6g
  as current. Setup is written out in four places (`docs/REPRODUCE.md`, `AGENTS.md`, both `reproduce/*/README.md`),
  and nothing reproduces the save and experiment results. Your Windows username and full local paths appear in
  `AGENTS.md`, 13 scripts, 6 configs, 7 run pages, 2 reproduce READMEs, a test fixture and 211 lines of
  `wins/routes.jsonl`, and in 44 commits of history.
- **Laptop** (`balatro-work`, 24 GB, plus a second drive): run outputs, teacher data, saves, experiment outputs,
  about 80 loose files from v1-v5 at the root, and folders that hold copies of repo files (`publish/repo/`,
  `staged/`) or of released weights (`release/`, `release_v6/`).
- **The claude.ai project** (10 docs): `STATUS.md` is about 30 KB of results, history and commands. Results from
  save-baseline, cplusplus-baseline and unlock-run, and the 41,299-state check, exist only there and on the
  laptop. Two docs are copies of repo files (`harness/README.md`, `docs/naneinf_seeds.md`). Two are plans already
  carried out (`claude/repo_audit.md`, `claude/reproductions.md`).
- **Memory:** two Balatro area files (the account's and this project's). The project's copy carries dated plans
  and status lines from November that have since changed.

The question: for each kind of thing, which one place holds it?

## Decision drivers

1. **Research compendium** (Marwick, Boettiger & Mullen 2018): anything a claim rests on is in the public
   container, in a recognizable layout, so that someone else can check it.
2. **Who reads it:** a new chat reads the project and memory. A Claude Code session reads the repo only. chud
   reads all four.
3. **One home per thing, no copies:** a copy goes stale and then contradicts the original.
4. **Privacy:** nothing public carries a username, a host name or a local path (chud, standing rule).
5. **Cheap to keep true:** something that changes daily shouldn't need a pull request each time it changes.

## Considered options

- A. Leave it as it grew.
- B. **One home per kind, chosen by who reads it and whether it must be public** (proposed).
- C. Everything in the repo; the project syncs repo files through claude.ai's GitHub sync and holds nothing of its
  own.
- D. The repo holds code only; the record and results live in the project.

## Decision outcome

Proposed: **B**.

| Kind of thing | Its one home | Not here |
|---|---|---|
| Code, tests, configs, experiment forms | repo | |
| The record: registrations, results, closures, corrections, the Transparent Changes log | repo, `docs/` (0002: never archived) | STATUS, laptop |
| Evidence a claim rests on (routes, saves, released weights) | repo, or a GitHub Release when it is too big for the tree | laptop as its only home |
| How to reproduce: setup, getting the evidence, one command per claimed result | **one** guide, `docs/REPRODUCE.md`, laid out by the ML Code Completeness Checklist (Papers with Code: dependencies, training code, evaluation code, trained models, a results table with the exact command for each result) | `AGENTS.md`, other READMEs (they link to it) |
| Decisions about structure and method | repo, `docs/decisions/` | project plans |
| Everything past | `ARCHIVE.md`'s index (0002) | anywhere else |
| Map for agents | `AGENTS.md`: what is current, where things are, rules; no setup, no username or paths | |
| The plan: goal, steps, calls | project, `claude/ROADMAP.md` (**the one roadmap**) | repo, memory |
| What is in flight, open PRs, what is owed and by whom, the next command | project, `claude/STATUS.md`, **one screen** | results, history |
| Paper material not yet published (claims under check, prior art) | project, `claude/paper_claims.md`, `claude/prior_art.md` | |
| Run outputs, checkpoints, teacher data, game-source greps, the game bundle | laptop `balatro-work` (second drive for overflow); a one-screen `balatro-work/README.md` maps it | repo (the game's code is never public) |
| chud's standing preferences and decisions about the project | memory, this project's area file | status, results |

Rules that go with the table:
- **A result is written into the record before STATUS mentions it.** STATUS then names the section it's in.
- **No copies.** A file that copies another is deleted (each deletion needs chud's yes) or replaced by a link.
  "Copy" includes a stale snapshot kept "for reference".
- **Privacy, from now on:** maps, docs, scripts, the guide and new configs say `$BALATRO_WORK` (or `<work>`), never
  a username or a full path. What is already committed is not rewritten:
  - Committed record and data (`wins/routes.jsonl`'s `source` strings, test fixtures) stay byte for byte.
  - Configs that already ran stay as they ran, since `--check-provenance` compares them with the run.
  - History keeps all 44 commits: removing the name from history means rewriting it, which would destroy the
    commit order that proves each prediction came before its data.
- **Kept true by code, not care:** `tools/check_repo.py` (run in every launch's pre-flight) already fails on a hypotheses
  file missing from the index; it gains a check that fails on a username or full local path in any file outside the
  committed record, data and configs that already ran. Tools write their outputs to the place this table names (`tools/experiment.py` already writes to
  `<work>/experiments/<name>/`; the ledger: 0004).
- **Owed work** (open tasks, anyone's) is one line each in STATUS, naming who owes it and where its detail is.
  Nothing else keeps a list of open tasks; carried-out plans leave the project.

### Consequences

Good:
- Every place answers one question: the repo, *what is true and how to check it*; the project, *what is
  happening and what's next*; the laptop, *the bulk*; memory, *what chud wants*.
- A Claude Code session finds everything it needs in the repo. A chat finds what it needs without cloning.
- STATUS fits on one screen, because results and history leave it.

Bad:
- STATUS can't shrink until its results are in the record. Writing those results sections is open work for the
  record chat. Until then, the cut text is kept beside the audit on the laptop, not deleted.
- The plan is in the project, so a reader of the public repo sees results and registrations but not the roadmap.
  Registrations already state each step's intent before it runs, so the record doesn't depend on the roadmap.
- The privacy rule is forward only. Your username stays visible in committed data and in history; that cost is
  accepted to keep the record's commit order intact.
- The rule that evidence goes in the repo or a release leaves the C+ saves out of compliance until they are
  published (open task: `claude/repo_cleanup.md` item 1). Until then the guide says so plainly.

## Pros and cons of the options

### A. Leave it as it grew
- Good: no work.
- Bad: fails 1, 3 and 4. Results exist only in STATUS; four setup guides disagree; copies are already stale.

### B. One home per kind (proposed)
- Good: meets 1-5. Each place is read by the reader it serves.
- Bad: two places still hold hand-written prose (repo and project). Correct only if every session follows the
  rules above. `AGENTS.md` and STATUS both describe "now"; kept apart by content (AGENTS: what is current,
  stable for weeks; STATUS: what is moving today).
- Against, on the standard's terms: a compendium keeps the full research context in one container, and B leaves
  the roadmap and paper notes outside it. Answer: those are unpublished intent and drafts, not evidence. The
  compendium is complete for every claim made so far, and the paper's material joins it when the paper does.

### C. Everything in the repo, project synced from GitHub
- Good: one source of truth, versioned; closest to the standard.
- Bad: every status change becomes a pull request (fails 5), and unpublished paper notes become public early. The
  GitHub sync is a setting only chud can turn on, and how far it reaches is untested here.

### D. Code-only repo, record in the project
- Good: easy to edit.
- Bad: fails 1 outright: the record would be private, unversioned and unreadable to Claude Code.

## More information

- Builds on 0001 and 0002. The ledger's place: 0004.
- The moves this implies are listed in the table that follows the accepted records. Nothing moves before chud has
  seen it.
