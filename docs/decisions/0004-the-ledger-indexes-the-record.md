# 4. The ledger: one row per call, an index into the record, kept by the tools

- Status: Accepted 2026-12-20 (chud, 12:53: "ok go").
- Deciders: chud; proposed by Claude.
- Format: [MADR](https://adr.github.io/madr/), with Nygard's status line.

## Context and problem statement

From 2026-11-01 to 2026-12-18 the project registered 297 predictions in 16 hypotheses files and 31 more in
experiment forms (the form ones are prose twins of file rows). Nothing lists them. Counts were made by hand: the
12-18 quick count found 96 graded calls; the audit's draft ledger found 188 graded, excluding void ones (Brier
0.177, slightly underconfident at every level of stated probability). A reader has no way to check either count
without rereading about 5,700 lines.

The record's facts:
- Outcomes as the record states them: hit 143, miss 56, ungraded 57, void 32, withdrawn 8, partial 1.
- 11 rows are void as scored by `closed_hypotheses.md` and graded hit or miss in their own files.
- IDs repeat across files (T1, S1, W1, C1-C6...), so an ID alone names nothing.
- Some calls carry a probability, some don't; some are chud's, some Claude's, some unlabeled in prose but labeled
  in the form.

chud (2026-12-20): the large number of ungraded calls is a strength, not a gap to hide. "I made many calls."

The question: what is the ledger, where is it, and who keeps it?

## Decision drivers

1. **The record is the authority** (append-only, committed before data). Nothing may compete with it.
2. **Every count checkable by code** against the record, quote for quote.
3. **Every call counted**, whatever its outcome, with its reason when it wasn't graded.
4. **Never built by hand again**: the tools that register and score keep it.
5. A recognized form: a reader from psychology or ML should know what they're looking at (a registry's index;
   the OSF "Transparent Changes" convention for deviations).

## Considered options

- A. No ledger; the hypotheses files are the registry, counted ad hoc.
- B. **The ledger is a derived index of the record** (proposed): one CSV row per call, pointing into the record;
  rebuilt and checked by code; appended by `tools/experiment.py`.
- C. The ledger becomes the registry: new predictions are registered in the CSV, prose points to it.
- D. An outside registry (OSF) for each experiment.

## Decision outcome

Proposed: **B**, with D as an option at the paper.

1. **`docs/ledger.csv`**, one row per call, keyed by **file + section + ID** (never ID alone). Columns as in the
   audit's draft: the statement, rule and outcome quoted verbatim with their lines; author (chud's, Claude's,
   unlabeled) and where that label comes from; probability; registration commit and date and how they were found;
   outcome, outcome commit and date; Brier where there is a probability; note.
2. **It indexes, it doesn't decide.** Each quote must be an exact substring of the line it cites. A disagreement
   between ledger and record is a bug in the ledger. The ledger may be regenerated or corrected; the record never is.
3. **Every call is a row.** Outcome is one of hit, miss, partial, ungraded, void, withdrawn. Every ungraded row
   names its reason (not run, moved to another file and not run there, closed by chud's 11-09 rule, result never
   written...). Every void and every ungraded row has a matching entry in the Transparent Changes log.
4. **Two grades where the record has two:** the 11 void-as-scored rows carry the grade in their own file *and* the
   void in `closed_hypotheses.md`.
5. **The summary leads with calls made:** total calls, then each outcome, then hit rate and Brier over the graded
   ones with probabilities, split by author. Ungraded calls are reported as calls, not as missing data.
6. **`docs/transparent-changes.md`:** the deviations log (OSF convention; the standardized deviation-reporting
   template of "Best Laid Plans", *AMPPS*, doi 10.1177/25152459231213802), one entry per gap or change, each a new
   dated section, linked from the ledger rows it explains.
7. **Kept by the tools from now on:** `experiment.py register` appends the form's predictions as rows; `score` fills
   in their outcomes; a check in `check_repo.py` verifies every quote against the record and every form prediction
   against a row. Prose registrations outside forms are added by the same tool's `ledger add`.

### Consequences

Good:
- Every number about the project's predictions (how many, how good, whose) comes from one file a script checks.
- Your ungraded calls count as calls (57 of them), each with its reason, rather than disappearing from the
  denominator.
- The paper's calibration result can be rerun with one command (it goes in `docs/REPRODUCE.md`'s results table).

Bad:
- A second file describes the same predictions; it stays honest only because the check runs on every launch. Until
  that check is built, the ledger is a snapshot that can drift.
- Authorship of unlabeled prose rows is a judgment, made by hand once and noted per row; the tool can't settle it.
- Dates traced by git (`git log -S`) are as good as the commit dates, which the committer sets. Commit order and
  GitHub's pull-request records are the stronger evidence; an outside timestamp (D) is stronger still.

## Pros and cons of the options

### A. No ledger
- Good: nothing to keep in step.
- Bad: fails 2, 3, 4. Two hand counts of the same record already disagreed by half.

### B. Derived index, kept by the tools (proposed)
- Good: meets 1-5. The record stays the only place a call is made; the ledger only makes it countable.
- Bad: needs the check and the tool changes built before it can be trusted (a Claude Code job; the record chat
  writes its prompt).
- Against, on the standard's terms: registries such as OSF and AsPredicted are themselves the registration, with
  a timestamp held by a third party. B's index rests on git, which the project controls. Answer: commit order plus
  GitHub's pull-request records have carried that weight since 11-01, and D can add an outside timestamp later
  without changing B.

### C. The ledger as the registry
- Good: machine-first, like AsPredicted's fixed fields.
- Bad: two ways of registering (297 calls in prose, new ones in a CSV), and the reasoning around a prediction leaves
  the place it's registered. Forms already give the fixed fields, inside the record.

### D. OSF registration for each experiment
- Good: third-party timestamp, the field's standard. chud already uses OSF.
- Bad: a manual step for every experiment, and the timestamp only strengthens what git already shows. Best done
  once, at the paper: freeze the repo (Zenodo DOI) and register the analysis plan.

## More information

- Draft ledger, its readers' instructions and the quote checker: `balatro-work/audit/` on chud's laptop (to move into
  the repo with this decision). Finishing the ledger and writing the Transparent Changes log: the record chat.
- Builds on 0002 (the record is never archived) and 0003 (the record lives in the repo).
