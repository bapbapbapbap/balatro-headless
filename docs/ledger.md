# The ledger: every prediction in the record

`ledger.csv` lists every prediction registered in this record, one row each, from 2026-11-01 to 2026-12-18
(decision record [0004](decisions/0004-the-ledger-indexes-the-record.md)). It is an index: each row points into the
record and quotes it verbatim. The record decides; a disagreement between the two is a bug in the ledger.
Deviations and gaps are in [transparent-changes.md](transparent-changes.md), linked from each row they explain.

Check it and print its summary: `python3 tools/ledger_check.py`.

## Summary (2026-12-20)

**288 predictions**, from 14 files and 76 sections (297 rows; 9 aren't counted, each with its reason: 7 the record
itself says aren't predictions or were projected, 2 duplicates of one registered elsewhere). Whose forecast each is,
as the record labels it:

| Outcome | Claude's | chud's | not stated | All |
|---|---|---|---|---|
| hit | 127 | 3 | 7 | 137 |
| miss | 50 | 2 | | 52 |
| partial | 1 | | | 1 |
| ungraded | 39 | 10 | | 49 |
| void | 30 | 11 | | 41 |
| withdrawn | 8 | | | 8 |
| **predictions** | **255** | **26** | **7** | **288** |
| with a probability, graded | 128 | 0 | 7 | 135 |
| Brier | 0.1828 | | 0.0230 | 0.1745 |

As each file grades them, before the void-as-scored correction (`closed_hypotheses.md`): 144 hit, 56 miss.
chud's predictions carry no probabilities, so the Brier score is Claude's (and the 7 unlabeled rows'). Stating the
observed hit rate (0.726) for every graded prediction with a probability would score 0.199.

**Who did what.** The project is chud's: its goals are his ("chud's goals, in order", AGENTS.md), and 52 of the 57
sections registered from 11-14 on are headed "after chud's ... message". Each section of the record also says, in its own words,
whose decision, question, design, prediction and review it holds; the ledger copies those words (`roles_quote`) and
records each role.

| Of the 288 predictions | chud | Claude | not stated |
|---|---|---|---|
| whose decision to test or run it (`decided_by`) | 283 | 4, at chud's request | 1 |
| whose question, idea or hypothesis it tests (`question_by`) | 77 | 126 | 85 |
| who designed the test (`design_by`) | 20 | 230 | 38 |
| whose forecast it is (`pred_by`) | 26 | 255 | 7 |
| who reviewed it (`reviewed_by`) | 204 | 20 | 64 |

chud decided what was tested: 173 predictions sit in sections that name his decision, call, question, order or go,
and 110 more in sections whose label is "Claude's, reviewed by chud" (nothing ran without his review; `decided_by`
says "chud, by review"). Within that, Claude designed most tests and wrote most predictions and their odds (255 of
288). The four marked Claude's are the 12-05 teacher recordings, run because chud asked for an overnight run Claude
would vouch for. The one not stated is a prediction made in chat in a results-only section (v6 line 1032).

By stated probability (graded predictions with a probability):

| Stated | n | Mean stated | Hit rate |
|---|---|---|---|
| under 0.5 | 19 | 0.342 | 0.421 |
| 0.5 to 0.7 | 47 | 0.579 | 0.702 |
| 0.7 to 0.8 | 39 | 0.723 | 0.744 |
| 0.8 to 0.9 | 19 | 0.828 | 0.895 |
| 0.9 and up | 11 | 0.925 | 1.000 |

Underconfident at every level.

## How it was built

- **Rows.** Five readers transcribed every prediction from the 16 hypotheses files (statement, rule and outcome copied
  verbatim); the 30 predictions in `experiments/*.toml` are folded into their prose twins (`form` column). Predictions
  with no ID in the record get one (`audit_id`, `U-<file>-L<line>`), listed in the Transparent Changes log.
- **Key.** `file#section-anchor#ID` (GitHub's anchor for the section heading). IDs repeat across files, so an ID
  alone names nothing; a key with `.1` / `.2` is one bullet holding two predictions.
- **Dates.** `reg_commit` is the earlier of the first commit on any ref whose diff adds the statement
  (`git log --all -S`) and `git blame -w -C -C -C` of its line; `reg_how` says which. The two agree on 280 of the
  283 statements both could date, and no statement changed after its first commit. Outcomes are dated the same way;
  none precedes its registration.
- **Authorship.** `pred_by` is whose forecast it is (Claude, chud, or unstated where nothing says);
  `label_verbatim` copies the label at the prediction and `label_where` says where it stands. `decided_by`,
  `question_by`, `design_by` and `reviewed_by` come from the section's own statement of who did what, quoted in
  `roles_quote` at `roles_where` (two quotes where one doesn't cover every role); a label on the prediction itself
  (R0, W4a/W4b, chud's stated beliefs at v7 C1/C2, F0, ...) overrides its section's. Twelve rows (v1 A1-A7, general
  B1 and C1-C3, v2 F1) are credited to chud only by the note added later at `hypotheses-v2.md` lines 50-51.
- **Two grades.** `outcome_as_recorded` is the grade in the call's own file; `outcome_corrected` applies
  `closed_hypotheses.md`'s "void as scored" (F1, H1, R0-R8) and the other corrections in the log. Briers follow each.
- **Where the outcome is.** `outcome_where` cites a file and line, the tag `archive-branch-growth-options` (v6
  V1-V4), or an experiment's `result.json` in the work folder for the three experiments whose results sections
  aren't written yet (save-baseline, cplusplus-baseline, unlock-run).
- **Counted or not.** `counts_as_prediction` is `yes`, or `no:` with the reason; `chat_only` marks the two predictions
  made in chat and written down after their data.

New rows: `tools/experiment.py` is to append each form's predictions and fill in their outcomes (0004, point 7; not built
yet). Until then a new prediction is added by hand, and `tools/ledger_check.py` must pass.
