# The ledger: every call in the record

`ledger.csv` lists every call (prediction) registered in this record, one row each, from 2026-11-01 to 2026-12-18
(decision record [0004](decisions/0004-the-ledger-indexes-the-record.md)). It is an index: each row points into the
record and quotes it verbatim. The record decides; a disagreement between the two is a bug in the ledger.
Deviations and gaps are in [transparent-changes.md](transparent-changes.md), linked from each row they explain.

Check it and print its summary: `python3 tools/ledger_check.py`.

## Summary (2026-12-20)

**288 calls made**, from 14 files and 76 sections (297 rows; 9 aren't counted, each with its reason: 7 the record
itself says aren't predictions or were projected, 2 duplicates of a call registered elsewhere).

| Outcome | Calls |
|---|---|
| hit | 137 |
| miss | 52 |
| partial | 1 |
| ungraded | 49 |
| void | 41 |
| withdrawn | 8 |

As each file grades them, before the void-as-scored correction (`closed_hypotheses.md`): 144 hit, 56 miss.

| Whose | Calls | Graded | Hits | With a probability | Brier |
|---|---|---|---|---|---|
| all | 288 | 189 | 137 (72.5%) | 135 | 0.1745 |
| Claude's | 255 | 177 | 127 (71.8%) | 128 | 0.1828 |
| chud's | 26 | 5 | 3 | 0 | |
| unstated | 7 | 7 | 7 | 7 | 0.0230 |

chud's calls carry no probabilities, so the Brier score is Claude's (and the unstated rows'). Stating the observed
hit rate (0.726) for every call with a probability would score 0.199.

By stated probability (graded calls with a probability):

| Stated | n | Mean stated | Hit rate |
|---|---|---|---|
| under 0.5 | 19 | 0.342 | 0.421 |
| 0.5 to 0.7 | 47 | 0.579 | 0.702 |
| 0.7 to 0.8 | 39 | 0.723 | 0.744 |
| 0.8 to 0.9 | 19 | 0.828 | 0.895 |
| 0.9 and up | 11 | 0.925 | 1.000 |

Underconfident at every level.

## How it was built

- **Rows.** Five readers transcribed every call from the 16 hypotheses files (statement, rule and outcome copied
  verbatim); the 30 predictions in `experiments/*.toml` are folded into their prose twins (`form` column). Calls
  with no ID in the record get one (`audit_id`, `U-<file>-L<line>`), listed in the Transparent Changes log.
- **Key.** `file#section-anchor#ID` (GitHub's anchor for the section heading). IDs repeat across files, so an ID
  alone names nothing; a key with `.1` / `.2` is one bullet holding two calls.
- **Dates.** `reg_commit` is the earlier of the first commit on any ref whose diff adds the statement
  (`git log --all -S`) and `git blame -w -C -C -C` of its line; `reg_how` says which. The two agree on 280 of the
  283 statements both could date, and no statement changed after its first commit. Outcomes are dated the same way;
  none precedes its registration.
- **Authorship.** `pred_by` is whose forecast it is (Claude, chud, or unstated where nothing says);
  `label_verbatim` copies the record's label and `label_where` says where it stands. `idea_by` marks calls whose
  idea the record credits to chud and whose odds to Claude. Twelve rows are credited to chud only by the note added
  later at `hypotheses-v2.md` lines 50-51.
- **Two grades.** `outcome_as_recorded` is the grade in the call's own file; `outcome_corrected` applies
  `closed_hypotheses.md`'s "void as scored" (F1, H1, R0-R8) and the other corrections in the log. Briers follow each.
- **Where the outcome is.** `outcome_where` cites a file and line, the tag `archive-branch-growth-options` (v6
  V1-V4), or an experiment's `result.json` in the work folder for the three experiments whose results sections
  aren't written yet (save-baseline, cplusplus-baseline, unlock-run).
- **Counted or not.** `counts_as_prediction` is `yes`, or `no:` with the reason; `chat_only` marks the two calls
  made in chat and written down after their data.

New rows: `tools/experiment.py` is to append each form's calls and fill in their outcomes (0004, point 7; not built
yet). Until then a new call is added by hand, and `tools/ledger_check.py` must pass.
