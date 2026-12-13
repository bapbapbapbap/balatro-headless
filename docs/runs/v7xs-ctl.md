# v7xs-ctl: model v7, the 7-deck data test, arm ctl

**What it is.** v7xs warm-started at its pass 23 (`runs/v7xs/best.pt`), 12 more passes on the same Blue/Green/Yellow teacher data (`balatro-work/teach_az_gold_byg_e4a`): the control for extra passes. 96 / 2 / 4, 0.56M parameters, lr 3e-4 with a fresh optimizer, no early stop; the kept pass is
the one with the lowest held-out move loss. Registered in [docs/hypotheses-v7.md](../hypotheses-v7.md) (2026-12-06,
after chud's 10:37 CST message), with the predictions.

**Status:** finished 12-06 22:14 CST (kept pass 12 of 12). Gold, all 15 decks: 938/14,999 = 6.25% (results in [docs/hypotheses-v7.md](../hypotheses-v7.md), 2026-12-13).

**Eval (registered):** Gold, temperature 0, seed set v7-add7, 1,000 seeds on each of the 15 decks, by
`tools/eval_ladder.py`; scored by `analysis/v7_add7_report.py` against the other arm and v7xs on the same seeds.

Started by `train/v7_add7.sh` (ctl, then add7, then the evals). Output: `balatro-work/runs/v7xs-ctl/`.
