# What the weights archive must publish for a result to count as covered

chud's requirement (2027-01-01): the archive exists so that a stranger can check every claim the record makes without
chud's laptop. This file fixes, before the trace table exists, what "checkable" means for each line of the ledger.
Written by Claude, reviewed by chud. Committed before the table (`weights/archive/trace.csv`) and its check; the
weights and eval-file lists come out of the table, nothing added by hand.

## The rows

The table has one row per row of `docs/ledger.csv` at main 5d0ea41: 381 rows (the file has 410 physical lines
because some quoted fields span lines). Each gets one **type**, from the ledger's own columns, in this order:

| Type | Rule | What it needs |
|---|---|---|
| `outcome` | `outcome_corrected` is hit, miss or partial | coverage, below |
| `prediction` | `counts_as_prediction` is yes, and the outcome is ungraded, void or withdrawn | nothing: no result is claimed |
| `registration` | not a prediction, and the record calls it a rule, requirement or design (a decision rule, a build-order check, a design interview) | nothing |
| `other` | everything else (duplicates, projections "not scored", chat-only lines) | nothing |

## An outcome row is covered when all of these hold

1. **Named inputs.** The record names every file the result was measured on: the checkpoint or weights file (by
   run and file, e.g. `runs/v6gd/ckpt_00660.pt`, or a release file) and the eval inputs the number was computed
   from (the eval output, log or `result.json`). The row gives the source line each name was read from (file and
   line in the record, at a commit). A file is never inferred: no fallback to `best.pt` or `final.pt`, no "the
   run's latest". Where the record names no file for an input, the row says **file unrecorded**, and the row is not
   covered.
2. **Published.** Every named file is public, identified by SHA-256: in this archive and listed in its MANIFEST, or
   already public (in git at a commit on the public repo, a GitHub release of it, a Cplus3 entry, or a tag). A file
   the record names that is missing from chud's machine is listed as **missing**, and the row is not covered.
3. **Code.** The commit whose code measured it is named (in the record, or in the named file's own provenance) and
   is on the public repo.

The game is never published (it isn't ours): a stranger brings their own Balatro 1.0.1o, and that never counts
against coverage. Nothing published carries a user name, host name or local path; a file that cannot be published
clean is **not published: identifiers**, and the rows that need it are not covered.

## What is recorded beside the verdict, without changing it

- **rerunnable:** yes when the checkpoint, the code commit and the seed set are public, so a stranger can measure
  the number again even where our own output file was not kept. A rerun is a new measurement, not a check of ours,
  so it does not make a row covered.
- **not published: <reason>** for a named file that is left out on purpose (not ours, such as a teacher's games or
  AnteZero's model; or regenerable by a command in `reproduce/`); the row is then not covered, and the reason says why.
- Faults the result was measured under (the hidden-card leak before 2026-12-25, the 11-27 fixes, the discoveries
  carry-over, the old win test) are on each run's card; they don't change coverage.

## Added before the table was built: two cases the rule above left open

Written after reading the result sections and before `trace.csv` existed; it narrows nothing above.
- **No policy measured.** Where the result measured no policy of ours (a check of the code, a replay of published
  routes, a toy), the row's checkpoint is "none" with the reason, and rule 1 asks only for the eval inputs. A
  teacher's policy (Balatro Lab, AnteZero) is not ours: it counts as a named file that is not published, so those
  rows are not covered under rule 2, whatever the teacher's own project publishes.
- **Published in another form.** A checkpoint is published as its export (`train/export_weights.py`: every tensor
  bit-identical, the optimizer and local paths dropped), and a log or eval file with its local paths replaced (every
  line kept). The file's bytes change, so the table keeps the source file's SHA-256 and the archive adds the
  published file's; the export's check proves the tensors equal.
