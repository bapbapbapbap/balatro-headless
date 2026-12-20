# 1. Cut main to the current lineage; past runs to tags

- Status: Accepted 2026-11-25 (PR #132, commit `9d6950e`); superseded in part by 0002 (the record's placement).
  Recorded after the fact on 2026-12-20 and accepted as an accurate account by chud the same day.
- Deciders: chud (merged #132); proposed by Claude.
- Format: [MADR](https://adr.github.io/madr/), with Nygard's status line.

## Context and problem statement

On 2026-11-25 main still carried every run from v1 to v6: 16 hypotheses files, run pages, configs, released weights
0.1 to 1.0 and moe2-pins0, analysis scripts, and a 77 KB CHANGELOG. The maps (`README.md`, `llms.txt`, `AGENTS.md`)
described runs that had stopped. Every session, human or agent, read through five lineages to find the one in use.
An earlier plan (`claude/repo_audit.md`, 2026-11-10) had proposed archiving old *code* only and keeping the
*record* (registrations, results, run pages, weights) on main, reached through its index.

The question: what does main hold, and where does the rest go?

## Decision drivers

The research-compendium standard (Marwick, Boettiger & Mullen 2018, *The American Statistician* 72(1):80-88):
text, code and data in one container, in a recognizable layout, so that another person can inspect, reproduce and
extend the work. Measured against it:

1. **Inspect:** a reader of the default branch can find and check every claim the project makes.
2. **Reproduce:** the code that produced a result can be recovered exactly as it ran.
3. **Extend:** a new session finds the current work fast, without reading every past lineage.
4. **Append-only record:** committed sections are never edited; the order of commits shows predictions came
   before data.

## Considered options

- A. Keep everything on main; only rewrite the maps.
- B. Cut main to the current lineage; the record *and* the code of past runs leave main, kept at tags (chosen).
- C. Cut the code to the current lineage, keep the whole record on main (the 11-10 plan).
- D. Keep everything in the tree, moved under one `archive/` folder.
- E. Move past runs to a separate repository.

## Decision outcome

Chosen: **B**. Main holds what v6g best.pt (round 660) needed: the harness, the trainer, the teacher bridge, runs
v6e, v6dt and v6g, the Gold evaluation, and the record of beaten seeds. Everything else is at
`archive-2026-11-25` (= `ef3c0de`) and the run tags listed in `ARCHIVE.md`. No file was edited on its way out.

### Consequences

Good:
- Main became readable in one pass; `tools/check_repo.py` could check every path the maps name.
- Each past run's code sits at the commit it launched from, beside the record as it stood then. Re-running an old
  run means checking out its tag, not reconstructing an old trainer from a newer one.
- Nothing was lost: every removed file is reachable from a tag, and the pre-2026-11-09 hypotheses file (`e3778d0`)
  is in main's own history.

Bad (found by the 2026-12-20 audit):
- **The record left the working tree with the code.** 11 of 16 hypotheses files and `closed_hypotheses.md` are off
  main. 74 of the 297 predictions in the draft ledger live only at a tag, including the 11 rows that
  `closed_hypotheses.md` marks void as scored (v2's F1, v2b's H1, R0-R8). A reader of main sees no trace of the void
  scoring.
- **A pointer broke.** `docs/proof.md` cites "`docs/hypotheses.md` (correction, 2026-11-03)"; that section is in
  `hypotheses-general.md`, which is not on main. `check_repo.py` checks paths, not section references, so it passed.
- **Released weights went with it.** Weights 0.1, 0.2, 0.3-beta, 1.0 and moe2-pins0 were released files on main;
  now they are only blobs at a tag, not GitHub Release assets.
- **Archives multiplied.** The past is now in 6 archive tags, 14 run tags, a commit link (`e3778d0`), tag `0.03`,
  release `v6g-r660` and `ARCHIVE.md`. That is what 0002 takes up.
- GitHub code search indexes the default branch only, so archived files can't be searched on the site.
- Tags are references, not copies: a tag deleted from a clone and pushed takes its files' only easy path with it.

## Pros and cons of the options

### A. Keep everything on main
- Good: the record stays whole and searchable (drivers 1, 4).
- Bad: driver 3 fails, which was the problem in the first place. Old docs on main keep pointing at code that has
  since changed, so reproducing an old run from main is wrong in a quiet way (driver 2).

### B. Cut main to the current lineage; record and code to tags (chosen)
- Good: driver 3 fully met. Driver 2 well met: each tag pairs code and record as they ran.
- Bad: driver 1 fails for every run before v6. The compendium's "one container" is satisfied only if a reader is
  willing to clone and check out tags. A paper whose calibration result pools all 297 predictions draws a quarter of
  them from files that aren't on the default branch.

### C. Cut the code, keep the whole record on main (the 11-10 plan)
- Good: drivers 1 and 4 met, and driver 2 still holds through the tags. Matches the compendium's split between the
  text and data, which must stay inspectable, and the code, which only needs to be recoverable.
- Bad: about 2,200 lines of old registrations (11 hypotheses files plus `closed_hypotheses.md`) stay in `docs/`, so driver 3 is weaker than B, unless the index sends
  readers to the current files first.

### D. Everything in one `archive/` folder in the tree
- Good: one container, searchable, one place for the past (drivers 1, 3).
- Bad: archived code no longer runs where it sits (its imports point at today's modules), so driver 2 needs the tags
  anyway. Moving the files breaks every link and line number already cited in the record.

### E. A separate repository for past runs
- Good: main is the lightest of any option.
- Bad: two containers, which the compendium standard specifically argues against; and commit order, the proof that
  predictions came before data, would split across two histories.

## More information

- What was removed: `ARCHIVE.md`, "The cleanup of 2026-11-25". The plan it replaced: project doc
  `claude/repo_audit.md` (2026-11-10). The next plan: `claude/repo_cleanup.md` (2026-12-17).
- Superseded in part by: 0002 (the record returns to main; the cut of past code stands).
