# 2. One archive: one index for everything past; the record is never archived

- Status: Accepted 2026-12-20 (chud). Supersedes 0001 in part (the record's placement); 0001's cut of past code stands.
- Deciders: chud; proposed by Claude.
- Format: [MADR](https://adr.github.io/madr/), with Nygard's status line.

## Context and problem statement

chud (2026-12-20): "I think I want just one archive." After 0001 the past is spread across
- git: 6 archive tags (`archive-2026-11-25`, `archive-branch-cleanup-2026-11-25`, `archive-branch-v4b-sell-followup`,
  `archive-hand-focus-bots`, `archive-known-winnable-seeds`, `pre-launcher`), 14 run tags, a commit link
  (`e3778d0`), tag `0.03` (a release with no files), release `v6g-r660`, and `ARCHIVE.md`. `ARCHIVE.md` lists most
  of these but not the two `archive-branch-*` tags by name, and no v6gd or v7 run has a tag yet;
- the laptop work folder: about 80 loose v1-v5 files at its root, plus `release/`, `release_v6/`, `publish/`,
  `staged/` and others, beside the live `runs/`, `saves/`, `experiments/` and `gold/`; and a second drive holding
  v7_entropy's later games and checkpoints;
- the claude.ai project: plans that were carried out (`claude/repo_audit.md`, `claude/reproductions.md`) next to
  live ones.

And 0001 put the *record* in the archive: 11 hypotheses files and `closed_hypotheses.md`, holding 74 of 297
registered predictions and the only statement that 11 of them are void as scored.

The question: what is "the archive", where is it, and what never goes in it?

## Decision drivers

The research-compendium standard (Marwick, Boettiger & Mullen 2018), as in 0001:
1. **Inspect:** every claim checkable from the default branch.
2. **Reproduce:** the code behind a result recoverable exactly as it ran.
3. **Extend:** the current work found fast.
4. **Append-only record.**

Plus two of chud's:
5. **One place to look** for anything past, in any of the four places (GitHub, laptop, project, memory).
6. **Nothing lost, and nothing irreversible without his yes.**

## Considered options

- A. Keep 0001's arrangement; fix `ARCHIVE.md`'s gaps.
- B. **One index, the record back on main** (proposed): `ARCHIVE.md` becomes the single list of everything past,
  wherever it is stored; the hypotheses record returns to main unedited; the laptop's past goes into one folder.
- C. One archive tag: fold the six `archive-*` tags into one and delete the rest.
- D. One deposited snapshot with a DOI (Zenodo or Software Heritage), the standard's own archive.
- E. One `archive/` folder in the repo tree holding all past files.

## Decision outcome

Proposed: **B**, with D as a later step at the paper (not decided here).

1. **The record is never archived.** The record is the registrations, scored results, closures and corrections.
   The 11 hypotheses files and `closed_hypotheses.md` return to `docs/`, byte-identical to `archive-2026-11-25`, in
   one commit that adds nothing else to them. The index `docs/hypotheses.md` gets their rows and a new dated
   section saying so; its 11-25 paragraph is not edited. Their original commits stay in history, so the order of
   commits still shows each prediction came before its data.
2. **Only what is no longer used is archived**: past code, configs, run pages, system cards, the old CHANGELOG,
   weights released before v6g, laptop outputs of finished runs.
3. **One index: `ARCHIVE.md`.** Every past thing gets one row, wherever it is: tag, commit, release, a folder in
   the laptop work folder, the second drive. Rows give names relative to the work folder, never a username or full
   path. Nothing past is listed anywhere else; other files point at `ARCHIVE.md`.
4. **Storage stays where it is safe.** Git tags stay: each one pins the exact commit a run launched from (driver 2)
   or a branch's last head. None is deleted. Stale branches are tagged before they are deleted.
5. **On the laptop, one folder:** `balatro-work/archive/`, for every file of a finished run that no live script
   reads. What repo code reads stays put until that code changes (checked by grep before any move).
6. **Project and memory hold no archive.** A carried-out plan leaves the project; what it decided is in a decision
   record or `ARCHIVE.md` (see 0003).

### Consequences

Good:
- Every graded and ungraded call, and every void, is readable on main again (driver 1). `docs/proof.md`'s pointer
  to the 2026-11-03 correction can be followed again: the index gets a row for that section of `hypotheses-general.md`.
- Anyone looking for something past opens one file (driver 5).
- No tag, commit or file is deleted (driver 6).

Bad:
- `docs/` grows by about 160 KB of old registrations (driver 3). Mitigation: the index lists the current files
  first, and `AGENTS.md` names the current file.
- "One archive" is one *index* over several stores (tags, releases, the laptop, a second drive), not one physical
  place. A reader still needs git to fetch archived code.
- The laptop folder and the second drive are not public, so a row pointing at them is a note for chud, not part
  of the compendium. Anything a claim depends on must be in the repo or a release (0003).
- Tags stay deletable references. D is the protection against that, and it is not part of this decision.

## Pros and cons of the options

### A. Keep 0001's arrangement, fix the index's gaps
- Good: smallest change; nothing moves.
- Bad: the record stays off main (driver 1 fails), and the laptop and project keep their own pasts (driver 5 fails).

### B. One index, the record back on main (proposed)
- Good: drivers 1, 2, 4, 5, 6 met. Restoring files is adding, not editing, so it breaks no rule of the record.
- Bad: driver 3 slightly worse; the index still spans several media.
- Against, on the standard's terms: a compendium is meant to be self-contained, and B is still not, because
  archived code is reachable only through tags. The answer is that B keeps whatever a claim needs on main and
  leaves at tags only code that no current claim uses. Claims about old runs rest on the restored record, and the
  code that produced them is at their own tags, which is the most exact place for it to be.

### C. One archive tag
- Good: literally one name in git.
- Bad: the six tags pin different commits (branch heads, the pre-launcher code), so one tag can't hold them
  without a synthetic commit that ran nothing. Exact re-runs (driver 2) still need the run tags. Deleting tags is
  irreversible on the remote. Fails 2 and 6 for a gain in naming only.

### D. A deposited, DOI-backed snapshot
- Good: what the standard recommends at publication. Immutable, citable, survives GitHub. chud already deposits on
  Zenodo, under CC BY 4.0 and MIT.
- Bad: a snapshot freezes one moment, so it doesn't replace a working index. Laptop data (16 GB of runs) needs a
  choice about what to deposit. Belongs with the paper's release, not this cleanup.

### E. An `archive/` folder in the repo
- Good: one physical place, searchable.
- Bad: archived code no longer runs where it sits (its imports point at today's modules), so tags are still needed
  for driver 2. Moving files breaks every link and line number the record cites.

## More information

- Follows from 0001 (cut main to the current lineage). Placement of each kind of thing across the four places: 0003.
- To carry out: the table of moves that follows the accepted records; nothing moves before chud has seen it.
