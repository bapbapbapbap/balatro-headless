# What makes a result covered: addendum v2.1 (2027-01-01)

An addendum to `COVERAGE-v2.md` (rule v2), which stays as written, as `COVERAGE.md` (rule v1) does. Results are
reported under all three: v1, v2, and v2 with this addendum. chud's decisions of 2027-01-01.

## The evidence classes, strongest first
A covered result's class is its weakest named file's strongest evidence.

1. **hash / round / git / teacher.** The file's sha256, or its round (the `iteration` inside it, a log line with the
   round), is what the record gives; or it is in git at a commit, or it is a teacher's file pinned by commit and hash.
2. **stored eval.** A checkpoint pinned by path and time whose own stored eval (`best_eval`) equals the eval its run
   logged at the checkpoint's round (`train.log`'s `[eval N]` line or `metrics.jsonl`). **For the imitation runs
   (round 0: v6, v6e, v6eb, v6d-r1, v6dt, v6m2, v6c450, v6c900, v7xs, v7s, v7m, v7xs-ctl, v7xs-add7) the log it is
   checked against sits beside the checkpoint in the same run folder, so the check does not catch both being
   replaced together** (a rerun of the same run writes a new checkpoint and a new log).
3. **recomputed.** A per-game eval file from whose lines `tools/recompute.py` recomputes every number the record
   reports from it, and each matches at the record's stated precision (`recompute.csv`: the record's line, the
   recorded number, the recomputed one). The file's content is then the measured content, whatever its modification
   time. A mismatch doesn't uncover a result; it is listed. Logs without per-game lines aren't recomputed and keep
   their class. Files later extended past the measurement (the Blue and Red Gold files, to 9,000 seeds) are cut to
   the measurement's seeds (`common.eval_seeds`), not to their first lines: eval files are written in finishing order.
4. **path+mtime only.** The file's modification time is no later than the result (rule v2).

## Named, not evidential
A named file that holds **none of the numbers the result reports** counts as *named, not evidential*, and only if
the result's other files pin everything it would:
- the weights: every checkpoint of the result is pinned by more than its time (class 1 or 2), or it measured none;
- the seeds and the date: at least one of the result's per-game files is recomputed (class 3).

Such a file stays listed in the trace table and is published, but doesn't count in the result's weakest-link class.
"The numbers the result reports" are the numbers on its ledger line in the record and the numbers its result section
reports from its files (`recompute.csv`), counting those of two digits or more or with a decimal point, and not
inside a clock time (`12:33:11` holds no 33). A file that holds any of them is evidential and counts as rule v2 says.

Columns: `v21_not_evidential` (each such file and why), `v21_class` (the class with them left out).
