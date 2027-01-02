# Transparent Changes

The deviations log for the hypotheses record (decision record 0004; OSF's Transparent Changes convention, laid out
after the deviation template in Willroth & Atherton, "Best Laid Plans", *AMPPS* 2024, doi 10.1177/25152459231213802).
One dated section per gap or change: what was registered, what happened, when, why as the record gives it, and what it
does to the reading. Each entry names the rows of `docs/ledger.csv` it explains, and each of those rows names the entry
in its `transparent_changes` column. Every void and every ungraded row has at least one entry.

This log edits nothing in the record. New entries go at the end, dated. "Found by the audit" means the record did not
say it before 2026-12-20.

Kinds of entry: **A** results that are not in the record; **B** calls never graded; **C** calls superseded, replaced, withdrawn or closed before scoring; **D** results void as scored: both grades kept; **E** committed text edited in place (found in the git history); **F** registration details found by dating; **G** ids given by the audit to untagged calls; **H** rows in the ledger that are not counted as calls.

Kind B lists the predictions that were registered and never graded, each with its reason. They count as predictions
made (`docs/ledger.md`).

## TC-001 (2026-12-20). save-baseline: scored on the laptop, never written into the record

- **Kind:** A. Results that are not in the record
- **Registered:** `docs/hypotheses-v7.md`, "Added 2026-12-17, after chud's 12:29 CST message: save-baseline, registered before its data"; form `experiments/save-baseline.toml`, fixed at 2f76fc6 (#174, 12-17 13:09)
- **What happened:** The run finished and `tools/experiment.py` scored it: B1-B5 HIT; Brier 0.02 (0.0196 recomputed); 36 saves, 27,448 runs, 27.704 h of play, 0 mismatches. The result is only in `~/balatro-work/experiments/save-baseline/` (report.md, result.json) and in STATUS. No results section in the repo.
- **When:** found by the audit
- **Effect:** None on the grades, which the tool computed from the fixed form. The ledger cites the laptop file for these rows until a results section exists.
- **Owed:** a dated results section in the registering file, quoting report.md (decision record 0003: a result is written into the record before STATUS mentions it).
- **Ledger rows:** 5

## TC-002 (2026-12-20). cplusplus-baseline: scored on the laptop, never written into the record

- **Kind:** A. Results that are not in the record
- **Registered:** `docs/hypotheses-cplusplus.md`, "Added 2026-12-17, after chud's 20:38 CST message: cplusplus-baseline, registered before its data"; form `experiments/cplusplus-baseline.toml`, fixed at f434f98 (#177, 12-17 21:43)
- **What happened:** The run finished and `tools/experiment.py` scored it: C1-C6 HIT; Brier 0.064 (0.0636 recomputed); 12 saves x 500 runs past C+ in each arm, 0 mismatches. The result is only in `~/balatro-work/experiments/cplusplus-baseline/` (report.md, result.json) and in STATUS. No results section in the repo.
- **When:** found by the audit
- **Effect:** None on the grades, which the tool computed from the fixed form. The ledger cites the laptop file for these rows until a results section exists.
- **Owed:** a dated results section in the registering file, quoting report.md (decision record 0003: a result is written into the record before STATUS mentions it).
- **Ledger rows:** 6

## TC-003 (2026-12-20). unlock-run: scored on the laptop, never written into the record

- **Kind:** A. Results that are not in the record
- **Registered:** `docs/hypotheses-v7.md`, "Added 2026-12-16, after chud's 12:03 CST message: unlock-run, registered before its data"; form `experiments/unlock-run.toml`, fixed at bf24637 (#171, 12-16 14:37)
- **What happened:** The run finished and `tools/experiment.py` scored it: W1-W5 HIT; Brier 0.042 (0.0425 recomputed); 265 runs, 0.729 h. The result is only in `~/balatro-work/experiments/unlock-run/` (report.md, result.json) and in STATUS. No results section in the repo.
- **When:** found by the audit
- **Effect:** None on the grades, which the tool computed from the fixed form. The ledger cites the laptop file for these rows until a results section exists.
- **Owed:** a dated results section in the registering file, quoting report.md (decision record 0003: a result is written into the record before STATUS mentions it).
- **Ledger rows:** 5

## TC-004 (2026-12-20). The reopen fix: its expected outcome was never written down

- **Kind:** A. Results that are not in the record
- **Registered:** `docs/hypotheses-v7.md#added-2026-12-17-after-chuds-1629-cst-message-closing-and-opening-the-game-again-for-the-save-baseline-saves-stuck-without-ghost-committed-before-the-code#U-v7-L1179` (line 1179; registered c6322af, 2026-12-17 16:41). The record labels it "Expected, not scored".
- **What happened:** Read from `saves/base/base-007|009|033.jsonl` in the work folder: the reopen move came before runs 843, 846 and 736; Red at White was played 1, 1 and 2 times (one loss on base-033) before Ghost opened; 25, 28 and 36 Ghost runs to C+; all three reached C+ (868, 874 and 773 runs). The mean over 36 saves is 762.4 (expected "near 763"). STATUS has it; the repo does not.
- **When:** found by the audit
- **Effect:** Not a scored call, so no grade. The section's "about 34 Ghost runs" was close on average (29.7) and wide per save.
- **Owed:** a results note in `docs/hypotheses-v7.md`, with save-baseline's results.
- **Ledger rows:** 1 (`docs/hypotheses-v7.md#added-2026-12-17-after-chuds-1629-cst-message-closing-and-opening-the-game-again-for-the-save-baseline-saves-stuck-without-ghost-committed-before-the-code#U-v7-L1179`)

## TC-005 (2026-12-20). rehearsal-test: in the record (no gap)

- **Kind:** A. Results that are not in the record
- **Where:** `docs/hypotheses-cplusplus.md`, "Results 2026-12-17: rehearsal-test (S1, S2, S3 all hit)" (line 75) gives S1-S3 hit and Brier 0.082; result.json agrees (0.0817 recomputed).
- **Effect:** none; listed so the four finished forms are all accounted for.
- **Ledger rows:** 3

## TC-006 (2026-12-20). v6 V1-V4: graded only in a commit that never reached main

- **Kind:** A. Results that are not in the record
- **Registered:** `docs/hypotheses-v6.md#added-2026-12-01-after-chuds-1835-cst-message-phi_builds-predictive-validity-the-before-step-and-growth-registered-before-its-code#V1` (line 1574; registered 2225e2d, 2026-12-01 18:36) (V1-V4, Claude's).
- **What happened:** The results section ("Added 2026-12-01, after chud's 19:39 CST message: phi_build's predictive validity, results") is commit 9f3d400 (12-01 19:39), the only commit on the old branch `growth-options`, never merged; it is kept at tag `archive-branch-growth-options` (ARCHIVE.md). main has the registration (2225e2d, 18:36) and the code (4fd9a22, 18:38) but not the result. `docs/hypotheses-v7.md` line 18 cites "12-01 results" in v6 that main does not hold. In that commit: V1, V2, V3, V4 all **met**.
- **When:** 12-01; found by the audit
- **Effect:** Four more graded rows (all hits, stated 0.80, 0.85, 0.55, 0.60), graded from the tagged commit. Decision record 0002 says the record is never archived, so this section belongs on main.
- **Owed:** bring 9f3d400's section and index row onto main (a cherry-pick; its author date stays 12-01).
- **Ledger rows:** 4

## TC-007 (2026-12-20). V1-V4: M1 computed on a subset the registration did not name

- **Kind:** A. Results that are not in the record
- **Registered:** `docs/hypotheses-v6.md#added-2026-12-01-after-chuds-1835-cst-message-phi_builds-predictive-validity-the-before-step-and-growth-registered-before-its-code#V1` (line 1574; registered 2225e2d, 2026-12-01 18:36)
- **What happened:** The result section (9f3d400) says: "M1 was computed over the round-start states only (a shop state repeats its round's phi and outcome), a choice the registration didn't state."
- **When:** 12-01, stated with the result
- **Effect:** Small: V1's bound (+-0.01) was met with room (largest difference 0.0019).
- **Ledger rows:** 1 (`docs/hypotheses-v6.md#added-2026-12-01-after-chuds-1835-cst-message-phi_builds-predictive-validity-the-before-step-and-growth-registered-before-its-code#V1`)

## TC-008 (2026-12-20). "0 differences in 41,299 complete states" has no source

- **Kind:** A. Results that are not in the record
- **Claim:** `claude/paper_claims.md` M6 (the project doc), citing #173; STATUS 12-17.
- **What happened:** "41,299" is in no commit on any ref (git log --all -S, both spellings) and not in PR #173's text. What the record holds (`docs/hypotheses-v7.md`, "Results 2026-12-16: the sim is 2.5 times faster and plays the same games"; PR #173): the same text as main at 16,109 decisions of 54 published wins; complete state equal to the untouched game's after every action on every deck at White and Gold and all 20 challenges, 2 games each; cplus2, 626 runs, 0 mismatches. save-baseline adds 27,448 runs replayed with 0 mismatches (not yet in the record).
- **When:** found by the audit
- **Effect:** The number is not used. The claim is restated from the record.

## TC-009 (2026-12-20). unlock-search is not finished: F0-F10 not scored yet

- **Kind:** A. Results that are not in the record
- **Registered:** `docs/hypotheses-v7.md`, "Added 2026-12-18, after chud's 10:15 CST message: unlock-search, registered before its data"; form fixed at ff71f81 (55b94df30d390b04).
- **What happened:** 11 of 12 saves done. unl-001 stops at run 1127 every time (LuaJIT's memory ceiling in a rehearsal copy); state.json shows two failed "search" steps (11.57 h, 3.49 h).
- **Effect:** Eleven calls are ungraded for now (F0-F4, F6-F10 and the corrected F5; the first F5 is void, and the twin of F0 in the part-2 section is not counted). Scored when the run finishes.
- **Ledger rows:** 12

## TC-010 (2026-12-20). general B1: never graded

- **Kind:** B. Calls never graded
- **Registered:** `docs/hypotheses-general.md#b-shaping-is-speed-not-values#B1` (line 8; registered c959012, 2026-11-01 20:25); chud's, no probability
- **Statement:** "**B1.** Potential-based shaping changes how fast the bot learns, not what it ends up preferring: two runs identical except `--shaping 1` vs `--shaping 0`, given enough games, converge to the same blinds/game within noise …"
- **Why ungraded:** Listed as still open (line 259-260; closed_hypotheses.md 'Still open').
- **Effect:** A prediction made, counted as one; outside the hit rate and the Brier score until its test is run as registered.
- **Ledger rows:** 1 (`docs/hypotheses-general.md#b-shaping-is-speed-not-values#B1`)

## TC-011 (2026-12-20). general C1: never graded

- **Kind:** B. Calls never graded
- **Registered:** `docs/hypotheses-general.md#c-isolating-oughts-the-main-experiment#C1` (line 18; registered c959012, 2026-11-01 20:25); chud's, no probability
- **Statement:** "**C1. Different oughts, different behavior.** Bots trained on `blinds`, `antes` and `win` play measurably differently on the same seeds: skip rate, reroll rate, money held, joker picks."
- **Why ungraded:** Main-experiment C1 (not moe2's paired-run C1). Rule fixed later (line 280-282, Claude's choices at chud's request, 2026-11-09 ~18:40). Still open (line 259-260).
- **Effect:** A prediction made, counted as one; outside the hit rate and the Brier score until its test is run as registered.
- **Ledger rows:** 1 (`docs/hypotheses-general.md#c-isolating-oughts-the-main-experiment#C1`)

## TC-012 (2026-12-20). general C2: never graded

- **Kind:** B. Calls never graded
- **Registered:** `docs/hypotheses-general.md#c-isolating-oughts-the-main-experiment#C2` (line 21; registered c959012, 2026-11-01 20:25); chud's, no probability
- **Statement:** "**C2. An ought that isn't the goal can beat the goal at the goal.** Judged on win rate, a bot trained on `blinds` or `antes` wins at least as often as one trained on `win` at the same compute."
- **Why ungraded:** Main-experiment C2. Still open (line 259-260).
- **Effect:** A prediction made, counted as one; outside the hit rate and the Brier score until its test is run as registered.
- **Ledger rows:** 1 (`docs/hypotheses-general.md#c-isolating-oughts-the-main-experiment#C2`)

## TC-013 (2026-12-20). general C3: never graded

- **Kind:** B. Calls never graded
- **Registered:** `docs/hypotheses-general.md#c-isolating-oughts-the-main-experiment#C3` (line 24; registered c959012, 2026-11-01 20:25); chud's, no probability
- **Statement:** "**C3. Bot vs chud.** On held-out paired seeds (Ghost Deck, Purple Stake, modded 1.0.1o), the bot's win rate is compared with chud's: McNemar test on per-seed outcomes. Direction not predicted."
- **Why ungraded:** Non-directional registered test. Size/split/level fixed line 284-292 (Claude's at chud's request). Still open.
- **Effect:** A prediction made, counted as one; outside the hit rate and the Brier score until its test is run as registered.
- **Ledger rows:** 1 (`docs/hypotheses-general.md#c-isolating-oughts-the-main-experiment#C3`)

## TC-014 (2026-12-20). v1 E1: never graded

- **Kind:** B. Calls never graded
- **Registered:** `docs/hypotheses-v1.md#added-2026-11-01-2030-cst#E1` (line 41; registered 32d1e5b, 2026-11-01 20:28); chud's, no probability
- **Statement:** "**Claim:** Hanging Chad ranks first, with its confidence interval clear of second place."
- **Why ungraded:** Heading at line 34 '**E1. Hanging Chad is the best common joker**'; claim at L41. Listed 'Still open' in closed_hypotheses.md L67; no result in any audit file found. Precondition (L43) needs a play-order-controlling player.
- **Effect:** A prediction made, counted as one; outside the hit rate and the Brier score until its test is run as registered.
- **Ledger rows:** 1 (`docs/hypotheses-v1.md#added-2026-11-01-2030-cst#E1`)

## TC-015 (2026-12-20). moe I1: never graded

- **Kind:** B. Calls never graded
- **Registered:** `docs/hypotheses-moe.md#added-2026-11-03-1700-cst-i-strategy-specialists-design-registered-before-any-specialist-exists#I1` (line 42; registered 6f6da14, 2026-11-03 17:00); chud's, no probability
- **Statement:** "The generalist-plus-specialists bot has a higher win rate than the best bot design so far (model 1.0: 24.4 fresh-seed wins per 1,000 training games in the H window; 5 of 200 on the eval seeds)."
- **Why ungraded:** Test never registered (moe line 188-189, 215-216, 260; moe2 line 263 'still unregistered'; general line 186 'not scored yet'). closed_hypotheses.md: closed unscored, MoE line replaced by v4.
- **Effect:** A prediction made, counted as one; outside the hit rate and the Brier score until its test is run as registered.
- **Ledger rows:** 1 (`docs/hypotheses-moe.md#added-2026-11-03-1700-cst-i-strategy-specialists-design-registered-before-any-specialist-exists#I1`)

## TC-016 (2026-12-20). v4 W1: never graded

- **Kind:** B. Calls never graded
- **Registered:** `docs/hypotheses-v4.md#added-2026-11-05-2301-cst-model-v4-registered-before-any-of-its-code-section-j#W1` (line 67; registered f2da069, 2026-11-05 23:01); Claude's, stated 0.7
- **Statement:** "**W1. v4 wins ≥ 4% of `v4-test`, more than `pins0.pt` (one-sided exact McNemar, p < 0.05). (70%)**"
- **Why ungraded:** v4 stopped on its stall rule at round 620 (line 280); no scoring of this in the file. closed_hypotheses.md line 50: closed, v4 stopped, tests carried to v4b's best.pt (hypotheses-v4b.md line 39). Claude's odds revised to 75% at line 160.
- **Effect:** A prediction made, counted as one; outside the hit rate and the Brier score until its test is run as registered.
- **Ledger rows:** 1 (`docs/hypotheses-v4.md#added-2026-11-05-2301-cst-model-v4-registered-before-any-of-its-code-section-j#W1`)

## TC-017 (2026-12-20). v4 W2: never graded

- **Kind:** B. Calls never graded
- **Registered:** `docs/hypotheses-v4.md#added-2026-11-05-2301-cst-model-v4-registered-before-any-of-its-code-section-j#W2` (line 68; registered f2da069, 2026-11-05 23:01); Claude's, stated 0.35
- **Statement:** "**W2. v4 wins ≥ 10%. (35%)**"
- **Why ungraded:** v4 stopped on its stall rule at round 620 (line 280); no scoring of this in the file. closed_hypotheses.md line 50: closed, v4 stopped, tests carried to v4b's best.pt (hypotheses-v4b.md line 39). Odds revised to 40% at line 160.
- **Effect:** A prediction made, counted as one; outside the hit rate and the Brier score until its test is run as registered.
- **Ledger rows:** 1 (`docs/hypotheses-v4.md#added-2026-11-05-2301-cst-model-v4-registered-before-any-of-its-code-section-j#W2`)

## TC-018 (2026-12-20). v4 W3: never graded

- **Kind:** B. Calls never graded
- **Registered:** `docs/hypotheses-v4.md#added-2026-11-05-2301-cst-model-v4-registered-before-any-of-its-code-section-j#W3` (line 70; registered f2da069, 2026-11-05 23:01); Claude's, stated 0.7
- **Statement:** "**W3. Mechanism: v4 reaches ante 7 in more games than `pins0.pt` and dies less in antes 4–6 (paired, p < 0.05). (70%)**"
- **Why ungraded:** v4 stopped on its stall rule at round 620 (line 280); no scoring of this in the file. closed_hypotheses.md line 50: closed, v4 stopped, tests carried to v4b's best.pt (hypotheses-v4b.md line 39). Odds restated 70% at lines 160, 273.
- **Effect:** A prediction made, counted as one; outside the hit rate and the Brier score until its test is run as registered.
- **Ledger rows:** 1 (`docs/hypotheses-v4.md#added-2026-11-05-2301-cst-model-v4-registered-before-any-of-its-code-section-j#W3`)

## TC-019 (2026-12-20). v4 W4a: never graded

- **Kind:** B. Calls never graded
- **Registered:** `docs/hypotheses-v4.md#added-2026-11-09-1200-cst-v4-amended-before-any-of-its-code-section-j#W4a` (line 145; registered 945259d, 2026-11-09 11:52); chud's, stated 0.5
- **Statement:** "**W4a, play cost.** On the 2,000 `v4-test` seeds, each model playing each seed once on the same machine and worker count, wins per sim-hour (wins / summed per-game play seconds): v4 at least 2× `pins0.pt`."
- **Why ungraded:** Hypothesis chud's; probability is Claude's odds (line 161: met 50%, met strongly 35%), revised at line 269 to met 35%, met strongly 20%. v4 stopped on its stall rule at round 620 (line 280); no scoring of this in the file. closed_hypotheses.md line 50: closed, v4 stopped, tests carried to v4b's best.pt (hypotheses-v4b.md line 39).
- **Effect:** A prediction made, counted as one; outside the hit rate and the Brier score until its test is run as registered.
- **Ledger rows:** 1 (`docs/hypotheses-v4.md#added-2026-11-09-1200-cst-v4-amended-before-any-of-its-code-section-j#W4a`)

## TC-020 (2026-12-20). v4 W4b: never graded

- **Kind:** B. Calls never graded
- **Registered:** `docs/hypotheses-v4.md#added-2026-11-09-1200-cst-v4-amended-before-any-of-its-code-section-j#W4b` (line 149; registered 945259d, 2026-11-09 11:52); chud's, stated 0.35
- **Statement:** "v4's 600-seed eval win rate at the first eval where its own compute reaches pins0's must be at least 2× pins0's pins-zero eval (9/600)."
- **Why ungraded:** Hypothesis chud's; probability is Claude's odds (line 161: met 35%, met strongly 25%), revised at line 270 to met 15%, strongly 7%. Rule from line 264 (W4b target 16.71 h). closed_hypotheses.md line 50: W4b's 16.71 h never reached by v4.
- **Effect:** A prediction made, counted as one; outside the hit rate and the Brier score until its test is run as registered.
- **Ledger rows:** 1 (`docs/hypotheses-v4.md#added-2026-11-09-1200-cst-v4-amended-before-any-of-its-code-section-j#W4b`)

## TC-021 (2026-12-20). v4 U-v4-L160: never graded

- **Kind:** B. Calls never graded
- **Registered:** `docs/hypotheses-v4.md#added-2026-11-09-1200-cst-v4-amended-before-any-of-its-code-section-j#U-v4-L160` (line 160; registered 945259d, 2026-11-09 11:52); Claude's, stated 0.15
- **Statement:** "≥20% (10×): 15%."
- **Why ungraded:** v4 wins ≥ 20% of v4-test (from the odds list in 'Odds (Claude's, 2026-11-09 ...)'). Never scored. v4 stopped on its stall rule at round 620 (line 280); no scoring of this in the file. closed_hypotheses.md line 50: closed, v4 stopped, tests carried to v4b's best.pt (hypotheses-v4b.md line 39).
- **Effect:** A prediction made, counted as one; outside the hit rate and the Brier score until its test is run as registered.
- **Ledger rows:** 1 (`docs/hypotheses-v4.md#added-2026-11-09-1200-cst-v4-amended-before-any-of-its-code-section-j#U-v4-L160`)

## TC-022 (2026-12-20). v4 U-v4-L274: never graded

- **Kind:** B. Calls never graded
- **Registered:** `docs/hypotheses-v4.md#added-2026-11-09-1548-cst-w4bs-compute-target-fixed-and-claudes-odds-after-the-measured-costs-section-j#U-v4-L274` (line 274; registered 9fedd1e, 2026-11-09 15:48); Claude's, stated 0.25
- **Statement:** "**New: aim 1's precondition** (v4's best 600-seed eval reaches ante 7 in ≥ 25% of games, within the 168-hour run): **25%**."
- **Why ungraded:** Threshold originally a proposal at line 78. Not scored for v4 (best eval 4.68 blinds/game, line 280). closed_hypotheses.md line 50 closes it with v4's stop; carried to v4b (hypotheses-v4b.md line 41, 5%).
- **Effect:** A prediction made, counted as one; outside the hit rate and the Brier score until its test is run as registered.
- **Ledger rows:** 1 (`docs/hypotheses-v4.md#added-2026-11-09-1548-cst-w4bs-compute-target-fixed-and-claudes-odds-after-the-measured-costs-section-j#U-v4-L274`)

## TC-023 (2026-12-20). v4b W1: never graded

- **Kind:** B. Calls never graded
- **Registered:** `docs/hypotheses-v4b.md#added-2026-11-10-1030-cst-model-v4b-registered-before-any-of-its-code-section-j#W1` (line 39; registered b472014, 2026-11-10 10:30); Claude's, stated 0.25
- **Statement:** "W1-W4 apply to v4b's `best.pt` as registered for v4 (same tests, seeds and thresholds; W4b's 16.71 h on v4b's own play + update time)."
- **Why ungraded:** Re-application of v4's W1 to v4b; odds 'W1 25%'. Line 67 (at the round-280 stop): 'W1-W4 and aim 1's precondition: not run.' v4b continued afterwards; closed_hypotheses.md 'Still open' lists W1-W4 and aim 1's precondition as open. Probability from line 40.
- **Effect:** A prediction made, counted as one; outside the hit rate and the Brier score until its test is run as registered.
- **Ledger rows:** 1 (`docs/hypotheses-v4b.md#added-2026-11-10-1030-cst-model-v4b-registered-before-any-of-its-code-section-j#W1`)

## TC-024 (2026-12-20). v4b W2: never graded

- **Kind:** B. Calls never graded
- **Registered:** `docs/hypotheses-v4b.md#added-2026-11-10-1030-cst-model-v4b-registered-before-any-of-its-code-section-j#W2` (line 39; registered b472014, 2026-11-10 10:30); Claude's, stated 0.08
- **Statement:** "W1-W4 apply to v4b's `best.pt` as registered for v4 (same tests, seeds and thresholds; W4b's 16.71 h on v4b's own play + update time)."
- **Why ungraded:** Re-application of v4's W2 to v4b; odds 'W2 8%'. Line 67 (at the round-280 stop): 'W1-W4 and aim 1's precondition: not run.' v4b continued afterwards; closed_hypotheses.md 'Still open' lists W1-W4 and aim 1's precondition as open. Probability from line 40.
- **Effect:** A prediction made, counted as one; outside the hit rate and the Brier score until its test is run as registered.
- **Ledger rows:** 1 (`docs/hypotheses-v4b.md#added-2026-11-10-1030-cst-model-v4b-registered-before-any-of-its-code-section-j#W2`)

## TC-025 (2026-12-20). v4b W3: never graded

- **Kind:** B. Calls never graded
- **Registered:** `docs/hypotheses-v4b.md#added-2026-11-10-1030-cst-model-v4b-registered-before-any-of-its-code-section-j#W3` (line 39; registered b472014, 2026-11-10 10:30); Claude's, stated 0.25
- **Statement:** "W1-W4 apply to v4b's `best.pt` as registered for v4 (same tests, seeds and thresholds; W4b's 16.71 h on v4b's own play + update time)."
- **Why ungraded:** Re-application of v4's W3 to v4b; odds 'W3 25%'. Line 67 (at the round-280 stop): 'W1-W4 and aim 1's precondition: not run.' v4b continued afterwards; closed_hypotheses.md 'Still open' lists W1-W4 and aim 1's precondition as open. Probability from line 40.
- **Effect:** A prediction made, counted as one; outside the hit rate and the Brier score until its test is run as registered.
- **Ledger rows:** 1 (`docs/hypotheses-v4b.md#added-2026-11-10-1030-cst-model-v4b-registered-before-any-of-its-code-section-j#W3`)

## TC-026 (2026-12-20). v4b W4a: never graded

- **Kind:** B. Calls never graded
- **Registered:** `docs/hypotheses-v4b.md#added-2026-11-10-1030-cst-model-v4b-registered-before-any-of-its-code-section-j#W4a` (line 39; registered b472014, 2026-11-10 10:30); Claude's, stated 0.1
- **Statement:** "W1-W4 apply to v4b's `best.pt` as registered for v4 (same tests, seeds and thresholds; W4b's 16.71 h on v4b's own play + update time)."
- **Why ungraded:** Re-application of v4's W4a to v4b; odds 'W4a met 10%'. Line 67 (at the round-280 stop): 'W1-W4 and aim 1's precondition: not run.' v4b continued afterwards; closed_hypotheses.md 'Still open' lists W1-W4 and aim 1's precondition as open. Probability from line 40.
- **Effect:** A prediction made, counted as one; outside the hit rate and the Brier score until its test is run as registered.
- **Ledger rows:** 1 (`docs/hypotheses-v4b.md#added-2026-11-10-1030-cst-model-v4b-registered-before-any-of-its-code-section-j#W4a`)

## TC-027 (2026-12-20). v4b W4b: never graded

- **Kind:** B. Calls never graded
- **Registered:** `docs/hypotheses-v4b.md#added-2026-11-10-1030-cst-model-v4b-registered-before-any-of-its-code-section-j#W4b` (line 39; registered b472014, 2026-11-10 10:30); Claude's, stated 0.05
- **Statement:** "W1-W4 apply to v4b's `best.pt` as registered for v4 (same tests, seeds and thresholds; W4b's 16.71 h on v4b's own play + update time)."
- **Why ungraded:** Re-application of v4's W4b to v4b; odds 'W4b met 5%'. Line 67 (at the round-280 stop): 'W1-W4 and aim 1's precondition: not run.' v4b continued afterwards; closed_hypotheses.md 'Still open' lists W1-W4 and aim 1's precondition as open. Probability from line 40.
- **Effect:** A prediction made, counted as one; outside the hit rate and the Brier score until its test is run as registered.
- **Ledger rows:** 1 (`docs/hypotheses-v4b.md#added-2026-11-10-1030-cst-model-v4b-registered-before-any-of-its-code-section-j#W4b`)

## TC-028 (2026-12-20). v4b U-v4b-L40: never graded

- **Kind:** B. Calls never graded
- **Registered:** `docs/hypotheses-v4b.md#added-2026-11-10-1030-cst-model-v4b-registered-before-any-of-its-code-section-j#U-v4b-L40` (line 40; registered b472014, 2026-11-10 10:30); Claude's, stated 0.05
- **Statement:** "Claude's odds after v4: W1 25%, W2 8%, W3 25%, W4a met 10%, W4b met 5%, aim 1's precondition 5%."
- **Why ungraded:** Aim 1's precondition (ante 7 in >= 25% of eval games) applied to v4b. Line 67 (at the round-280 stop): 'W1-W4 and aim 1's precondition: not run.' v4b continued afterwards; closed_hypotheses.md 'Still open' lists W1-W4 and aim 1's precondition as open. Probability from line 40.
- **Effect:** A prediction made, counted as one; outside the hit rate and the Brier score until its test is run as registered.
- **Ledger rows:** 1 (`docs/hypotheses-v4b.md#added-2026-11-10-1030-cst-model-v4b-registered-before-any-of-its-code-section-j#U-v4b-L40`)

## TC-029 (2026-12-20). v4b T1: never graded

- **Kind:** B. Calls never graded
- **Registered:** `docs/hypotheses-v4b.md#added-2026-11-11-0925-cst-v4b-continues-from-round-280-with-the-sell-stop-off-registered-before-its-config-changes#T1` (line 158; registered 97d80cc, 2026-11-11 09:25); Claude's, stated 0.5
- **Statement:** "**T1. The selling was a transient:** every eval from 340 to 400 has under 1.5 joker sells per game. **50%.**"
- **Why ungraded:** No result in hypotheses-v4b.md; closed_hypotheses.md line 60 lists T1-T3 under 'Still open'. Not the same T1 as hypotheses-reproduce.md's T1.
- **Effect:** A prediction made, counted as one; outside the hit rate and the Brier score until its test is run as registered.
- **Ledger rows:** 1 (`docs/hypotheses-v4b.md#added-2026-11-11-0925-cst-v4b-continues-from-round-280-with-the-sell-stop-off-registered-before-its-config-changes#T1`)

## TC-030 (2026-12-20). v4b T2: never graded

- **Kind:** B. Calls never graded
- **Registered:** `docs/hypotheses-v4b.md#added-2026-11-11-0925-cst-v4b-continues-from-round-280-with-the-sell-stop-off-registered-before-its-config-changes#T2` (line 159; registered 97d80cc, 2026-11-11 09:25); Claude's, stated 0.45
- **Statement:** "**T2. It keeps growing:** an eval from 300 to 400 is above 8.31 blinds/game. **45%.**"
- **Why ungraded:** No result in hypotheses-v4b.md; closed_hypotheses.md line 60 lists T1-T3 under 'Still open'. Not the same T1 as hypotheses-reproduce.md's T1. hypotheses-v5.md line 13 says v4b's best.pt is round 1840 at 13.40 blinds/game, so an eval above 8.31 happened at some point, but no T2 scoring is recorded.
- **Effect:** A prediction made, counted as one; outside the hit rate and the Brier score until its test is run as registered.
- **Ledger rows:** 1 (`docs/hypotheses-v4b.md#added-2026-11-11-0925-cst-v4b-continues-from-round-280-with-the-sell-stop-off-registered-before-its-config-changes#T2`)

## TC-031 (2026-12-20). v4b T3: never graded

- **Kind:** B. Calls never graded
- **Registered:** `docs/hypotheses-v4b.md#added-2026-11-11-0925-cst-v4b-continues-from-round-280-with-the-sell-stop-off-registered-before-its-config-changes#T3` (line 160; registered 97d80cc, 2026-11-11 09:25); Claude's, stated 0.8
- **Statement:** "**T3. The two go together:** the first eval above 8.31 has fewer free-slot sells per game than eval 280's 1.91 (`analysis/v4b_drop.py` on that eval's games). **80%, given T2.**"
- **Why ungraded:** Probability is conditional on T2. No result in hypotheses-v4b.md; closed_hypotheses.md line 60 lists T1-T3 under 'Still open'. Not the same T1 as hypotheses-reproduce.md's T1.
- **Effect:** A prediction made, counted as one; outside the hit rate and the Brier score until its test is run as registered.
- **Ledger rows:** 1 (`docs/hypotheses-v4b.md#added-2026-11-11-0925-cst-v4b-continues-from-round-280-with-the-sell-stop-off-registered-before-its-config-changes#T3`)

## TC-032 (2026-12-20). v6 W3: never graded

- **Kind:** B. Calls never graded
- **Registered:** `docs/hypotheses-v6.md#added-2026-11-16-after-chuds-1130-cst-message-v6-registered-before-any-of-its-code#W3` (line 64; registered 2f71c86, 2026-11-16 11:32); Claude's, stated 0.6
- **Statement:** "W3: stage 2's best student wins at least 60 of 600 (10%; the record is 22). 60%."
- **Why ungraded:** Line 87: W3 and W4 'score the best student before stage 3'. Never explicitly scored in this file.
- **Effect:** A prediction made, counted as one; outside the hit rate and the Brier score until its test is run as registered.
- **Ledger rows:** 1 (`docs/hypotheses-v6.md#added-2026-11-16-after-chuds-1130-cst-message-v6-registered-before-any-of-its-code#W3`)

## TC-033 (2026-12-20). v6 W4: never graded

- **Kind:** B. Calls never graded
- **Registered:** `docs/hypotheses-v6.md#added-2026-11-16-after-chuds-1130-cst-message-v6-registered-before-any-of-its-code#W4` (line 65; registered 2f71c86, 2026-11-16 11:32); Claude's, stated 0.25
- **Statement:** "W4: stage 2's best student wins at least 210 of 600 (35%). 25%."
- **Why ungraded:** Never explicitly scored in this file (see line 87).
- **Effect:** A prediction made, counted as one; outside the hit rate and the Brier score until its test is run as registered.
- **Ledger rows:** 1 (`docs/hypotheses-v6.md#added-2026-11-16-after-chuds-1130-cst-message-v6-registered-before-any-of-its-code#W4`)

## TC-034 (2026-12-20). v6 W5: never graded

- **Kind:** B. Calls never graded
- **Registered:** `docs/hypotheses-v6.md#added-2026-11-16-after-chuds-1130-cst-message-v6-registered-before-any-of-its-code#W5` (line 66; registered 2f71c86, 2026-11-16 11:32); Claude's, stated 0.45
- **Statement:** "W5: stage 3's best eval wins more than stage 2's best. 45%."
- **Why ungraded:** Stage 3 ran as v6g at Gold (line 816ff); W5 never explicitly scored in this file.
- **Effect:** A prediction made, counted as one; outside the hit rate and the Brier score until its test is run as registered.
- **Ledger rows:** 1 (`docs/hypotheses-v6.md#added-2026-11-16-after-chuds-1130-cst-message-v6-registered-before-any-of-its-code#W5`)

## TC-035 (2026-12-20). v6 W6: never graded

- **Kind:** B. Calls never graded
- **Registered:** `docs/hypotheses-v6.md#added-2026-11-16-after-chuds-1130-cst-message-v6-registered-before-any-of-its-code#W6` (line 67; registered 2f71c86, 2026-11-16 11:32); Claude's, stated 0.6
- **Statement:** "W6: at stage 3's end, agreement with the teacher within 10 points of stage 2's best student's. 60%."
- **Why ungraded:** Never explicitly scored; the related v6g G6 is also still owed (line 1042).
- **Effect:** A prediction made, counted as one; outside the hit rate and the Brier score until its test is run as registered.
- **Ledger rows:** 1 (`docs/hypotheses-v6.md#added-2026-11-16-after-chuds-1130-cst-message-v6-registered-before-any-of-its-code#W6`)

## TC-036 (2026-12-20). v6 F1a: never graded

- **Kind:** B. Calls never graded
- **Registered:** `docs/hypotheses-v6.md#added-2026-11-19-after-chuds-1142-cst-message-where-the-teachers-4-points-go-registered-before-the-fix-and-the-run#F1a` (line 201; registered 6611fb4, 2026-11-19 11:45); Claude's, stated 0.85
- **Statement:** "F1a: on teacher games whose last round is against the Bell (cloud, stock LuaJIT), unmapped moves in that round go from all of them to 0. 85%."
- **Why ungraded:** Never labeled hit/miss. Line 227-229: F1 alone took VGV5MD36 from 5 to 0 but DNM59TTX kept 8 (led to F1b).
- **Effect:** A prediction made, counted as one; outside the hit rate and the Brier score until its test is run as registered.
- **Ledger rows:** 1 (`docs/hypotheses-v6.md#added-2026-11-19-after-chuds-1142-cst-message-where-the-teachers-4-points-go-registered-before-the-fix-and-the-run#F1a`)

## TC-037 (2026-12-20). v6 R1: never graded

- **Kind:** B. Calls never graded
- **Registered:** `docs/hypotheses-v6.md#added-2026-11-21-after-chuds-1609-cst-message-step-2-scored-the-round-margin-input-and-a-fourth-teacher-run-registered-before-their-code-and-data#R1` (line 568; registered 3c7db15, 2026-11-21 16:10); Claude's, stated 0.6
- **Statement:** "R1: v6f at temperature 0 loses at most 18 games in ante 1 (v6e: 29). 60%."
- **Why ungraded:** v6f (round-margin input) never reported as run in this file; next section (line 574ff) moved to DAgger. ID R1-R3 reused at lines 1400-1402.
- **Effect:** A prediction made, counted as one; outside the hit rate and the Brier score until its test is run as registered.
- **Ledger rows:** 1 (`docs/hypotheses-v6.md#added-2026-11-21-after-chuds-1609-cst-message-step-2-scored-the-round-margin-input-and-a-fourth-teacher-run-registered-before-their-code-and-data#R1`)

## TC-038 (2026-12-20). v6 R2: never graded

- **Kind:** B. Calls never graded
- **Registered:** `docs/hypotheses-v6.md#added-2026-11-21-after-chuds-1609-cst-message-step-2-scored-the-round-margin-input-and-a-fourth-teacher-run-registered-before-their-code-and-data#R2` (line 569; registered 3c7db15, 2026-11-21 16:10); Claude's, stated 0.55
- **Statement:** "R2: v6f at temperature 0 wins at least 15 more than v6e (269+), counted on the same data size if run 4 is not done (then against a v6e-recipe twin without the input, trained alongside). 55%."
- **Why ungraded:** v6f (round-margin input) never reported as run in this file; next section (line 574ff) moved to DAgger. ID R1-R3 reused at lines 1400-1402.
- **Effect:** A prediction made, counted as one; outside the hit rate and the Brier score until its test is run as registered.
- **Ledger rows:** 1 (`docs/hypotheses-v6.md#added-2026-11-21-after-chuds-1609-cst-message-step-2-scored-the-round-margin-input-and-a-fourth-teacher-run-registered-before-their-code-and-data#R2`)

## TC-039 (2026-12-20). v6 R3: never graded

- **Kind:** B. Calls never graded
- **Registered:** `docs/hypotheses-v6.md#added-2026-11-21-after-chuds-1609-cst-message-step-2-scored-the-round-margin-input-and-a-fourth-teacher-run-registered-before-their-code-and-data#R3` (line 571; registered 3c7db15, 2026-11-21 16:10); Claude's, stated 0.6
- **Statement:** "R3: in v6f's temperature-0 losses, rounds with two or more single-card plays are lost at most half as often as v6e's (replay count, as in the 15:13 finding). 60%."
- **Why ungraded:** v6f (round-margin input) never reported as run in this file; next section (line 574ff) moved to DAgger. ID R1-R3 reused at lines 1400-1402.
- **Effect:** A prediction made, counted as one; outside the hit rate and the Brier score until its test is run as registered.
- **Ledger rows:** 1 (`docs/hypotheses-v6.md#added-2026-11-21-after-chuds-1609-cst-message-step-2-scored-the-round-margin-input-and-a-fourth-teacher-run-registered-before-their-code-and-data#R3`)

## TC-040 (2026-12-20). v6 G1: never graded

- **Kind:** B. Calls never graded
- **Registered:** `docs/hypotheses-v6.md#added-2026-11-22-after-chuds-1936-cst-message-stage-3-at-gold-run-v6g-registered-before-its-code#G1` (line 854; registered f840886, 2026-11-22 19:38); Claude's, stated 0.7
- **Statement:** "G1: the value loss of critic round 9 is at most half of critic round 0's. 70%."
- **Why ungraded:** Line 918: 'G1-G3 and G6 are scored from the run's logs in a later section'; line 1042: still owed. No score in this file.
- **Effect:** A prediction made, counted as one; outside the hit rate and the Brier score until its test is run as registered.
- **Ledger rows:** 1 (`docs/hypotheses-v6.md#added-2026-11-22-after-chuds-1936-cst-message-stage-3-at-gold-run-v6g-registered-before-its-code#G1`)

## TC-041 (2026-12-20). v6 G2: never graded

- **Kind:** B. Calls never graded
- **Registered:** `docs/hypotheses-v6.md#added-2026-11-22-after-chuds-1936-cst-message-stage-3-at-gold-run-v6g-registered-before-its-code#G2` (line 855; registered f840886, 2026-11-22 19:38); Claude's, stated 0.5
- **Statement:** "G2: no eval in rounds 20-120 falls more than 10% below round 0's eval (blinds/game), i.e. the warm-start dip of v4c and v5 does not recur at that size. 50%."
- **Why ungraded:** Line 918: 'G1-G3 and G6 are scored from the run's logs in a later section'; line 1042: still owed. No score in this file.
- **Effect:** A prediction made, counted as one; outside the hit rate and the Brier score until its test is run as registered.
- **Ledger rows:** 1 (`docs/hypotheses-v6.md#added-2026-11-22-after-chuds-1936-cst-message-stage-3-at-gold-run-v6g-registered-before-its-code#G2`)

## TC-042 (2026-12-20). v6 G3: never graded

- **Kind:** B. Calls never graded
- **Registered:** `docs/hypotheses-v6.md#added-2026-11-22-after-chuds-1936-cst-message-stage-3-at-gold-run-v6g-registered-before-its-code#G3` (line 857; registered f840886, 2026-11-22 19:38); Claude's, stated 0.55
- **Statement:** "G3: v6g's best in-run eval beats round 0's by at least 1.0 blinds/game. 55%."
- **Why ungraded:** Line 918: 'G1-G3 and G6 are scored from the run's logs in a later section'; line 1042: still owed. No score in this file.
- **Effect:** A prediction made, counted as one; outside the hit rate and the Brier score until its test is run as registered.
- **Ledger rows:** 1 (`docs/hypotheses-v6.md#added-2026-11-22-after-chuds-1936-cst-message-stage-3-at-gold-run-v6g-registered-before-its-code#G3`)

## TC-043 (2026-12-20). v6 G6: never graded

- **Kind:** B. Calls never graded
- **Registered:** `docs/hypotheses-v6.md#added-2026-11-22-after-chuds-1936-cst-message-stage-3-at-gold-run-v6g-registered-before-its-code#G6` (line 861; registered f840886, 2026-11-22 19:38); Claude's, stated 0.6
- **Statement:** "G6: agreement with the teacher at v6g's best eval is at least 5 points below round 0's. 60%."
- **Why ungraded:** Line 918: 'G1-G3 and G6 are scored from the run's logs in a later section'; line 1042: still owed. No score in this file. Line 949 mentions agreement fell 75% -> 53%, not presented as G6's score.
- **Effect:** A prediction made, counted as one; outside the hit rate and the Brier score until its test is run as registered.
- **Ledger rows:** 1 (`docs/hypotheses-v6.md#added-2026-11-22-after-chuds-1936-cst-message-stage-3-at-gold-run-v6g-registered-before-its-code#G6`)

## TC-044 (2026-12-20). reproduce Z0: never graded

- **Kind:** B. Calls never graded
- **Registered:** `docs/hypotheses-reproduce.md#added-2026-11-27-after-chuds-2057-cst-message-the-commits-time-is-the-record-antezeros-simulator-what-is-already-measured-and-tests-z1-z2-registered-before-their-code#Z0` (line 183; registered 0afd81d, 2026-11-27 21:06); Claude's, stated 0.85
- **Statement:** "Outcome: games matched / games. Z0: >= 99%. Claude 85%."
- **Why ungraded:** Not run at scale: moved to the laptop (line 226); cloud partial 19/19 games of one cell matched (lines 227, 267). Z1-Z3 results section heading says 'Z0 still to run'. No Z0 result in other audit files.
- **Effect:** A prediction made, counted as one; outside the hit rate and the Brier score until its test is run as registered.
- **Ledger rows:** 1 (`docs/hypotheses-reproduce.md#added-2026-11-27-after-chuds-2057-cst-message-the-commits-time-is-the-record-antezeros-simulator-what-is-already-measured-and-tests-z1-z2-registered-before-their-code#Z0`)

## TC-045 (2026-12-20). v7 U-v7-L547: never graded

- **Kind:** B. Calls never graded
- **Registered:** `docs/hypotheses-v7.md#added-2026-12-14-after-chuds-1602-cst-message-two-player-moves-for-a-save-registered-before-their-code#U-v7-L547` (line 547; registered cd2fd98, 2026-12-14 16:04); Claude's, no probability
- **Statement:** "both checks pass on their first run on chud's machine."
- **Why ungraded:** tools/check_moves.py checks (endless, save-and-continue); no result recorded in this file
- **Effect:** A prediction made, counted as one; outside the hit rate and the Brier score until its test is run as registered.
- **Ledger rows:** 1 (`docs/hypotheses-v7.md#added-2026-12-14-after-chuds-1602-cst-message-two-player-moves-for-a-save-registered-before-their-code#U-v7-L547`)

## TC-046 (2026-12-20). cplusplus U-cplusplus-L7: never graded

- **Kind:** B. Calls never graded
- **Registered:** `docs/hypotheses-cplusplus.md#added-2026-12-17-after-chuds-1315-and-1324-cst-messages-two-algorithms-that-need-no-training-registered-before-their-code#U-cplusplus-L7` (line 7; registered 1b94f86, 2026-12-17 13:26); chud's, no probability
- **Statement:** "chud's hypothesis (13:15): gains can be made in how many games it takes the bot to reach C++."
- **Why ungraded:** Broad hypothesis, no test or threshold of its own; restated L92. Ungraded.
- **Effect:** A prediction made, counted as one; outside the hit rate and the Brier score until its test is run as registered.
- **Ledger rows:** 1 (`docs/hypotheses-cplusplus.md#added-2026-12-17-after-chuds-1315-and-1324-cst-messages-two-algorithms-that-need-no-training-registered-before-their-code#U-cplusplus-L7`)

## TC-047 (2026-12-20). v7 U-v7-L1214: never graded

- **Kind:** B. Calls never graded
- **Registered:** `docs/hypotheses-v7.md#added-2026-12-18-after-chuds-1015-cst-message-the-unlock-search-roadmap-step-5-part-1-practice-games-no-longer-carry-discoveries-from-one-to-the-next-committed-before-the-code#U-v7-L1214` (line 1214; registered b1b46ad, 2026-12-18 10:22); Claude's, no probability
- **Statement:** "Claude's guess: a little noise, no tilt."
- **Why ungraded:** guess about the discovery leak's effect on earlier PPO runs/tests; 'not redone', no test registered
- **Effect:** A prediction made, counted as one; outside the hit rate and the Brier score until its test is run as registered.
- **Ledger rows:** 1 (`docs/hypotheses-v7.md#added-2026-12-18-after-chuds-1015-cst-message-the-unlock-search-roadmap-step-5-part-1-practice-games-no-longer-carry-discoveries-from-one-to-the-next-committed-before-the-code#U-v7-L1214`)

## TC-048 (2026-12-20). unlock-search F5 corrected before its data

- **Kind:** C. Calls superseded, replaced, withdrawn or closed before scoring
- **Registered:** `docs/hypotheses-v7.md#added-2026-12-18-after-chuds-1015-cst-message-unlock-search-registered-before-its-data#F5` (line 1355; registered c40a1d5, 2026-12-18 11:51)
- **What happened:** Replaced by `docs/hypotheses-v7.md#correction-2026-12-18-to-unlock-searchs-registration-before-its-data#F5` (commit e984fdc, 12-18 12:35, "unlock-search: correct F5 and what is locked at C+, before any data"). Its outcome quote: "**F5 measured the wrong thing.**"
- **When:** 12-18, before the run started (22:12)
- **Effect:** The first F5 is void; the corrected F5 is the one to score. The form was corrected with it, so the run fixed the corrected version.
- **Ledger rows:** 2

## TC-049 (2026-12-20). v2 G1: void

- **Kind:** C. Calls superseded, replaced, withdrawn or closed before scoring
- **Registered:** `docs/hypotheses-v2.md#added-2026-11-02-1105-cst-authorship-and-v3-registered-before-v3-exists#G1` (line 73; registered 06fb28b, 2026-11-02 11:01)
- **Reading:** closed unscored per closed_hypotheses.md L42 ('never run; its start checkpoint's line was retired'). Author from L52/L98-99.
- **Effect:** Outside the hit rate and the Brier score.
- **Ledger rows:** 1 (`docs/hypotheses-v2.md#added-2026-11-02-1105-cst-authorship-and-v3-registered-before-v3-exists#G1`)

## TC-050 (2026-12-20). v2 G2: void

- **Kind:** C. Calls superseded, replaced, withdrawn or closed before scoring
- **Registered:** `docs/hypotheses-v2.md#added-2026-11-02-1105-cst-authorship-and-v3-registered-before-v3-exists#G2` (line 76; registered 06fb28b, 2026-11-02 11:01)
- **Reading:** closed unscored per closed_hypotheses.md L42 ('never run; its start checkpoint's line was retired'). Author from L52/L98-99.
- **Effect:** Outside the hit rate and the Brier score.
- **Ledger rows:** 1 (`docs/hypotheses-v2.md#added-2026-11-02-1105-cst-authorship-and-v3-registered-before-v3-exists#G2`)

## TC-051 (2026-12-20). v2 G3: void

- **Kind:** C. Calls superseded, replaced, withdrawn or closed before scoring
- **Registered:** `docs/hypotheses-v2.md#added-2026-11-02-1105-cst-authorship-and-v3-registered-before-v3-exists#G3` (line 78; registered 06fb28b, 2026-11-02 11:01)
- **Reading:** closed unscored per closed_hypotheses.md L42 ('never run; its start checkpoint's line was retired'). Author from L52/L98-99.
- **Effect:** Outside the hit rate and the Brier score.
- **Ledger rows:** 1 (`docs/hypotheses-v2.md#added-2026-11-02-1105-cst-authorship-and-v3-registered-before-v3-exists#G3`)

## TC-052 (2026-12-20). v2 G4: void

- **Kind:** C. Calls superseded, replaced, withdrawn or closed before scoring
- **Registered:** `docs/hypotheses-v2.md#added-2026-11-02-1105-cst-authorship-and-v3-registered-before-v3-exists#G4` (line 85; registered 06fb28b, 2026-11-02 11:01)
- **Reading:** closed unscored per closed_hypotheses.md L42 ('never run; its start checkpoint's line was retired'). Author from L52/L98-99.
- **Effect:** Outside the hit rate and the Brier score.
- **Ledger rows:** 1 (`docs/hypotheses-v2.md#added-2026-11-02-1105-cst-authorship-and-v3-registered-before-v3-exists#G4`)

## TC-053 (2026-12-20). moe2 I2: void

- **Kind:** C. Calls superseded, replaced, withdrawn or closed before scoring
- **Registered:** `docs/hypotheses-moe2.md#added-2026-11-04-1335-cst-i2-full-house-is-one-of-the-strongest-experts-section-i#I2` (line 13; registered ee763fc, 2026-11-04 13:32)
- **What the record says:** "Its test design was never confirmed and its size never set, so this run doesn't score it."
- **Reading:** Rule proposed by Claude, never confirmed. 'still unscored' also at line 258. Closed unscored by chud in hypotheses-general.md line 234 (Full House venture closed 2026-11-09); could be read as withdrawn.
- **Effect:** Outside the hit rate and the Brier score.
- **Ledger rows:** 1 (`docs/hypotheses-moe2.md#added-2026-11-04-1335-cst-i2-full-house-is-one-of-the-strongest-experts-section-i#I2`)

## TC-054 (2026-12-20). moe2 U-moe2-L119: void

- **Kind:** C. Calls superseded, replaced, withdrawn or closed before scoring
- **Registered:** `docs/hypotheses-moe2.md#added-2026-11-04-1340-cst-completion-criterion-the-moe-has-learned-full-house#U-moe2-L119` (line 119; registered d2bb581, 2026-11-04 13:36)
- **What the record says:** "**Every expert at least 50%: not measured.**"
- **Reading:** Completion criterion item 2; not measured (Full House expert got no games; per-decision replay not run).
- **Effect:** Outside the hit rate and the Brier score.
- **Ledger rows:** 1 (`docs/hypotheses-moe2.md#added-2026-11-04-1340-cst-completion-criterion-the-moe-has-learned-full-house#U-moe2-L119`)

## TC-055 (2026-12-20). moe2 U-moe2-L124: void

- **Kind:** C. Calls superseded, replaced, withdrawn or closed before scoring
- **Registered:** `docs/hypotheses-moe2.md#added-2026-11-04-1340-cst-completion-criterion-the-moe-has-learned-full-house#U-moe2-L124` (line 124; registered d2bb581, 2026-11-04 13:36)
- **What the record says:** "**Holds at two evals: not applicable,** since items 1 and 3 fail."
- **Reading:** Completion criterion item 4. Whole criterion 'not met'; closed 2026-11-09 (general line 234-235).
- **Effect:** Outside the hit rate and the Brier score.
- **Ledger rows:** 1 (`docs/hypotheses-moe2.md#added-2026-11-04-1340-cst-completion-criterion-the-moe-has-learned-full-house#U-moe2-L124`)

## TC-056 (2026-12-20). v3 V1: void

- **Kind:** C. Calls superseded, replaced, withdrawn or closed before scoring
- **Registered:** `docs/hypotheses-v3.md#added-2026-11-05-2119-cst-model-v3-registered-before-any-of-its-code-exists-section-j#V1` (line 54; registered fec2a46, 2026-11-05 21:19)
- **Reading:** closed unscored per closed_hypotheses.md L49 ('v3 replaced as the target by v4 ... never run'). 4% target is chud's (L9, L55); prediction under 'Predictions (Claude)'.
- **Effect:** Outside the hit rate and the Brier score.
- **Ledger rows:** 1 (`docs/hypotheses-v3.md#added-2026-11-05-2119-cst-model-v3-registered-before-any-of-its-code-exists-section-j#V1`)

## TC-057 (2026-12-20). v3 V2: void

- **Kind:** C. Calls superseded, replaced, withdrawn or closed before scoring
- **Registered:** `docs/hypotheses-v3.md#added-2026-11-05-2119-cst-model-v3-registered-before-any-of-its-code-exists-section-j#V2` (line 57; registered fec2a46, 2026-11-05 21:19)
- **Reading:** closed unscored per closed_hypotheses.md L49 ('v3 replaced as the target by v4 ... never run').
- **Effect:** Outside the hit rate and the Brier score.
- **Ledger rows:** 1 (`docs/hypotheses-v3.md#added-2026-11-05-2119-cst-model-v3-registered-before-any-of-its-code-exists-section-j#V2`)

## TC-058 (2026-12-20). v3 V3: void

- **Kind:** C. Calls superseded, replaced, withdrawn or closed before scoring
- **Registered:** `docs/hypotheses-v3.md#added-2026-11-05-2119-cst-model-v3-registered-before-any-of-its-code-exists-section-j#V3` (line 58; registered fec2a46, 2026-11-05 21:19)
- **Reading:** closed unscored per closed_hypotheses.md L49 ('v3 replaced as the target by v4 ... never run'). Amendment L91: if control arm kept, V3 scored as not supported. Control-arm A/B (L70-91) is a stopping rule with no directional prediction; no row made.
- **Effect:** Outside the hit rate and the Brier score.
- **Ledger rows:** 1 (`docs/hypotheses-v3.md#added-2026-11-05-2119-cst-model-v3-registered-before-any-of-its-code-exists-section-j#V3`)

## TC-059 (2026-12-20). reproduce T1a: withdrawn

- **Kind:** C. Calls superseded, replaced, withdrawn or closed before scoring
- **Registered:** `docs/hypotheses-reproduce.md#added-2026-11-14-1555-cst-balatro-lab-what-is-already-measured-and-two-tests-registered-before-they-run#T1a` (line 28; registered efbc0c3, 2026-11-14 15:57)
- **What the record says:** "**T1 withdrawn before it ran** (chud, 16:00: why spend the laptop on it)."
- **Reading:** Not the same T1 as hypotheses-v4b.md's T1.
- **Effect:** Outside the hit rate and the Brier score.
- **Ledger rows:** 1 (`docs/hypotheses-reproduce.md#added-2026-11-14-1555-cst-balatro-lab-what-is-already-measured-and-two-tests-registered-before-they-run#T1a`)

## TC-060 (2026-12-20). reproduce T1b: withdrawn

- **Kind:** C. Calls superseded, replaced, withdrawn or closed before scoring
- **Registered:** `docs/hypotheses-reproduce.md#added-2026-11-14-1555-cst-balatro-lab-what-is-already-measured-and-two-tests-registered-before-they-run#T1b` (line 29; registered efbc0c3, 2026-11-14 15:57)
- **What the record says:** "**T1 withdrawn before it ran** (chud, 16:00: why spend the laptop on it)."
- **Effect:** Outside the hit rate and the Brier score.
- **Ledger rows:** 1 (`docs/hypotheses-reproduce.md#added-2026-11-14-1555-cst-balatro-lab-what-is-already-measured-and-two-tests-registered-before-they-run#T1b`)

## TC-061 (2026-12-20). reproduce T1c: withdrawn

- **Kind:** C. Calls superseded, replaced, withdrawn or closed before scoring
- **Registered:** `docs/hypotheses-reproduce.md#added-2026-11-14-1555-cst-balatro-lab-what-is-already-measured-and-two-tests-registered-before-they-run#T1c` (line 30; registered efbc0c3, 2026-11-14 15:57)
- **What the record says:** "**T1 withdrawn before it ran** (chud, 16:00: why spend the laptop on it)."
- **Effect:** Outside the hit rate and the Brier score.
- **Ledger rows:** 1 (`docs/hypotheses-reproduce.md#added-2026-11-14-1555-cst-balatro-lab-what-is-already-measured-and-two-tests-registered-before-they-run#T1c`)

## TC-062 (2026-12-20). reproduce T2a: withdrawn

- **Kind:** C. Calls superseded, replaced, withdrawn or closed before scoring
- **Registered:** `docs/hypotheses-reproduce.md#added-2026-11-14-1555-cst-balatro-lab-what-is-already-measured-and-two-tests-registered-before-they-run#T2a` (line 48; registered efbc0c3, 2026-11-14 15:57)
- **What the record says:** "**T2 replaced, before any of its code, by R.**"
- **Reading:** Replaced by ranking test R before any code; never run.
- **Effect:** Outside the hit rate and the Brier score.
- **Ledger rows:** 1 (`docs/hypotheses-reproduce.md#added-2026-11-14-1555-cst-balatro-lab-what-is-already-measured-and-two-tests-registered-before-they-run#T2a`)

## TC-063 (2026-12-20). reproduce T2b: withdrawn

- **Kind:** C. Calls superseded, replaced, withdrawn or closed before scoring
- **Registered:** `docs/hypotheses-reproduce.md#added-2026-11-14-1555-cst-balatro-lab-what-is-already-measured-and-two-tests-registered-before-they-run#T2b` (line 49; registered efbc0c3, 2026-11-14 15:57)
- **What the record says:** "**T2 replaced, before any of its code, by R.**"
- **Reading:** Replaced by ranking test R before any code; never run.
- **Effect:** Outside the hit rate and the Brier score.
- **Ledger rows:** 1 (`docs/hypotheses-reproduce.md#added-2026-11-14-1555-cst-balatro-lab-what-is-already-measured-and-two-tests-registered-before-they-run#T2b`)

## TC-064 (2026-12-20). reproduce T2c: withdrawn

- **Kind:** C. Calls superseded, replaced, withdrawn or closed before scoring
- **Registered:** `docs/hypotheses-reproduce.md#added-2026-11-14-1555-cst-balatro-lab-what-is-already-measured-and-two-tests-registered-before-they-run#T2c` (line 50; registered efbc0c3, 2026-11-14 15:57)
- **What the record says:** "**T2 replaced, before any of its code, by R.**"
- **Reading:** Replaced by ranking test R before any code; never run.
- **Effect:** Outside the hit rate and the Brier score.
- **Ledger rows:** 1 (`docs/hypotheses-reproduce.md#added-2026-11-14-1555-cst-balatro-lab-what-is-already-measured-and-two-tests-registered-before-they-run#T2c`)

## TC-065 (2026-12-20). reproduce T2d: withdrawn

- **Kind:** C. Calls superseded, replaced, withdrawn or closed before scoring
- **Registered:** `docs/hypotheses-reproduce.md#added-2026-11-14-1555-cst-balatro-lab-what-is-already-measured-and-two-tests-registered-before-they-run#T2d` (line 51; registered efbc0c3, 2026-11-14 15:57)
- **What the record says:** "**T2 replaced, before any of its code, by R.**"
- **Reading:** Replaced by ranking test R before any code; never run.
- **Effect:** Outside the hit rate and the Brier score.
- **Ledger rows:** 1 (`docs/hypotheses-reproduce.md#added-2026-11-14-1555-cst-balatro-lab-what-is-already-measured-and-two-tests-registered-before-they-run#T2d`)

## TC-066 (2026-12-20). v6 B1: void

- **Kind:** C. Calls superseded, replaced, withdrawn or closed before scoring
- **Registered:** `docs/hypotheses-v6.md#added-2026-11-16-after-chuds-1130-cst-message-v6-registered-before-any-of-its-code#B1` (line 26; registered 2f71c86, 2026-11-16 11:32)
- **What the record says:** "**B1 replaced.** No separate run of the teacher in its own simulator."
- **Reading:** Replaced at line 80 by a data-run gate (within 5 points of 70.8%), which passed at line 121 (same criterion as revised W2). Author from section intro ('the design below is Claude's, reviewed by chud').
- **Effect:** Outside the hit rate and the Brier score.
- **Ledger rows:** 1 (`docs/hypotheses-v6.md#added-2026-11-16-after-chuds-1130-cst-message-v6-registered-before-any-of-its-code#B1`)

## TC-067 (2026-12-20). v6 W1: withdrawn

- **Kind:** C. Calls superseded, replaced, withdrawn or closed before scoring
- **Registered:** `docs/hypotheses-v6.md#added-2026-11-16-after-chuds-1130-cst-message-v6-registered-before-any-of-its-code#W1` (line 62; registered 2f71c86, 2026-11-16 11:32)
- **What the record says:** "**W1 withdrawn** (it needed the own-simulator run)."
- **Effect:** Outside the hit rate and the Brier score.
- **Ledger rows:** 1 (`docs/hypotheses-v6.md#added-2026-11-16-after-chuds-1130-cst-message-v6-registered-before-any-of-its-code#W1`)

## TC-068 (2026-12-20). v6 W2: void

- **Kind:** C. Calls superseded, replaced, withdrawn or closed before scoring
- **Registered:** `docs/hypotheses-v6.md#added-2026-11-16-after-chuds-1130-cst-message-v6-registered-before-any-of-its-code#W2` (line 63; registered 2f71c86, 2026-11-16 11:32)
- **What the record says:** "**W2 now reads:** the data run's win rate is within 5 points of 70.8% on the first full bridge run. 50%, as before."
- **Reading:** Original wording superseded at line 83 when B1 was replaced; the reworded W2 is a separate row (hit at line 121).
- **Effect:** Outside the hit rate and the Brier score.
- **Ledger rows:** 1 (`docs/hypotheses-v6.md#added-2026-11-16-after-chuds-1130-cst-message-v6-registered-before-any-of-its-code#W2`)

## TC-069 (2026-12-20). v6 D1: void

- **Kind:** C. Calls superseded, replaced, withdrawn or closed before scoring
- **Registered:** `docs/hypotheses-v6.md#added-2026-11-19-after-chuds-1537-cst-message-the-roadmap-after-the-pending-laptop-runs-test-k-and-stage-2s-details-registered-before-their-code#D1` (line 310; registered 0d9f4a9, 2026-11-19 15:39)
- **What the record says:** "**DAgger, re-registered (v6d; built 11-19, not run).** Two fixes before any round runs:"
- **Reading:** Superseded: DAgger re-registered 11-21 with round 1 started from v6e (line 621) and new predictions D5-D7; never graded under this ID. IDs D1/D2 reused at lines 491-492 and 1089-1090.
- **Effect:** Outside the hit rate and the Brier score.
- **Ledger rows:** 1 (`docs/hypotheses-v6.md#added-2026-11-19-after-chuds-1537-cst-message-the-roadmap-after-the-pending-laptop-runs-test-k-and-stage-2s-details-registered-before-their-code#D1`)

## TC-070 (2026-12-20). v6 D2: void

- **Kind:** C. Calls superseded, replaced, withdrawn or closed before scoring
- **Registered:** `docs/hypotheses-v6.md#added-2026-11-19-after-chuds-1537-cst-message-the-roadmap-after-the-pending-laptop-runs-test-k-and-stage-2s-details-registered-before-their-code#D2` (line 310; registered 0d9f4a9, 2026-11-19 15:39)
- **What the record says:** "**DAgger, re-registered (v6d; built 11-19, not run).** Two fixes before any round runs:"
- **Reading:** Superseded: DAgger re-registered 11-21 with round 1 started from v6e (line 621) and new predictions D5-D7; never graded under this ID. IDs D1/D2 reused at lines 491-492 and 1089-1090.
- **Effect:** Outside the hit rate and the Brier score.
- **Ledger rows:** 1 (`docs/hypotheses-v6.md#added-2026-11-19-after-chuds-1537-cst-message-the-roadmap-after-the-pending-laptop-runs-test-k-and-stage-2s-details-registered-before-their-code#D2`)

## TC-071 (2026-12-20). v6 F2a: void

- **Kind:** C. Calls superseded, replaced, withdrawn or closed before scoring
- **Registered:** `docs/hypotheses-v6.md#added-2026-11-20-after-chuds-1238-cst-message-the-new-direction-step-0s-findings-and-step-1-registered-before-its-code#F2a` (line 420; registered 788c324, 2026-11-20 12:43)
- **What the record says:** "teach_s8 and F2a are not run."
- **Reading:** Line 745-746: cloud check found Run fields identical at Red/White 'by construction', but the registered 20-seed test was not run.
- **Effect:** Outside the hit rate and the Brier score.
- **Ledger rows:** 1 (`docs/hypotheses-v6.md#added-2026-11-20-after-chuds-1238-cst-message-the-new-direction-step-0s-findings-and-step-1-registered-before-its-code#F2a`)

## TC-072 (2026-12-20). v6 P3: void

- **Kind:** C. Calls superseded, replaced, withdrawn or closed before scoring
- **Registered:** `docs/hypotheses-v6.md#added-2026-11-27-after-chuds-1456-cst-message-per-joker-scoring-audit-registered-before-its-full-run#P3` (line 1255; registered 6b3d6e9, 2026-11-27 14:58)
- **What the record says:** "P3 (every one of the 8 jokers that change before scoring misses where its trigger is met, 80%): **not settled as written**: 6 of 8 missed;"
- **Reading:** Record says 'not settled as written': Obelisk and Midas Mask never missed, and the audit didn't record whether a trigger was met.
- **Effect:** Outside the hit rate and the Brier score.
- **Ledger rows:** 1 (`docs/hypotheses-v6.md#added-2026-11-27-after-chuds-1456-cst-message-per-joker-scoring-audit-registered-before-its-full-run#P3`)

## TC-073 (2026-12-20). v6 Q4: void

- **Kind:** C. Calls superseded, replaced, withdrawn or closed before scoring
- **Registered:** `docs/hypotheses-v6.md#added-2026-11-27-after-chuds-1540-cst-message-the-jokers-before-step-in-score-registered-before-its-code#Q4` (line 1348; registered 13d229e, 2026-11-27 15:42)
- **What the record says:** "**Q4 is replaced:** on the Gold routes, phi_build and offer values identical to main at every move"
- **Reading:** Replaced in a correction section when the before step was limited to play values.
- **Effect:** Outside the hit rate and the Brier score.
- **Ledger rows:** 1 (`docs/hypotheses-v6.md#added-2026-11-27-after-chuds-1540-cst-message-the-jokers-before-step-in-score-registered-before-its-code#Q4`)

## TC-074 (2026-12-20). reproduce Z2b: void

- **Kind:** C. Calls superseded, replaced, withdrawn or closed before scoring
- **Registered:** `docs/hypotheses-reproduce.md#added-2026-11-27-after-chuds-2057-cst-message-the-commits-time-is-the-record-antezeros-simulator-what-is-already-measured-and-tests-z1-z2-registered-before-their-code#Z2b` (line 199; registered 0afd81d, 2026-11-27 21:06)
- **What the record says:** "Z2b (every divergence traces to the timer rebase, the `unique_val` tie-break or our env's action path; Claude 60%): not tested, there were no divergences."
- **Reading:** Vacuously untested: no divergences occurred.
- **Effect:** Outside the hit rate and the Brier score.
- **Ledger rows:** 1 (`docs/hypotheses-reproduce.md#added-2026-11-27-after-chuds-2057-cst-message-the-commits-time-is-the-record-antezeros-simulator-what-is-already-measured-and-tests-z1-z2-registered-before-their-code#Z2b`)

## TC-075 (2026-12-20). v7 P4: void

- **Kind:** C. Calls superseded, replaced, withdrawn or closed before scoring
- **Registered:** `docs/hypotheses-v7.md#added-2026-12-05-after-chuds-1946-cst-message-teacher-recordings-for-the-7-flagged-decks-data-only-registered-before-its-code#P4` (line 157; registered 8c9e01b, 2026-12-05 19:49)
- **What the record says:** "**P4:** no label error came from a missing legal action, so there are no reproduction seeds."
- **Reading:** registration says 'No prediction on the count'; result gives no hit/miss verdict (fault still open)
- **Effect:** Outside the hit rate and the Brier score.
- **Ledger rows:** 1 (`docs/hypotheses-v7.md#added-2026-12-05-after-chuds-1946-cst-message-teacher-recordings-for-the-7-flagged-decks-data-only-registered-before-its-code#P4`)

## TC-076 (2026-12-20). v7 K2: void

- **Kind:** C. Calls superseded, replaced, withdrawn or closed before scoring
- **Registered:** `docs/hypotheses-v7.md#added-2026-12-13-after-chuds-1321-cst-message-completionist-on-one-new-save-registered-before-its-code#K2` (line 304; registered 48a3c7c, 2026-12-13 13:23)
- **What the record says:** "These replace them."
- **Reading:** superseded by K2' before data (13:29 section); never graded; actual 466 Gold runs
- **Effect:** Outside the hit rate and the Brier score.
- **Ledger rows:** 1 (`docs/hypotheses-v7.md#added-2026-12-13-after-chuds-1321-cst-message-completionist-on-one-new-save-registered-before-its-code#K2`)

## TC-077 (2026-12-20). v7 K3: void

- **Kind:** C. Calls superseded, replaced, withdrawn or closed before scoring
- **Registered:** `docs/hypotheses-v7.md#added-2026-12-13-after-chuds-1321-cst-message-completionist-on-one-new-save-registered-before-its-code#K3` (line 306; registered 48a3c7c, 2026-12-13 13:23)
- **What the record says:** "These replace them."
- **Reading:** superseded by K3' before data; never graded; actual 894 runs
- **Effect:** Outside the hit rate and the Brier score.
- **Ledger rows:** 1 (`docs/hypotheses-v7.md#added-2026-12-13-after-chuds-1321-cst-message-completionist-on-one-new-save-registered-before-its-code#K3`)

## TC-078 (2026-12-20). v7 K4: void

- **Kind:** C. Calls superseded, replaced, withdrawn or closed before scoring
- **Registered:** `docs/hypotheses-v7.md#added-2026-12-13-after-chuds-1321-cst-message-completionist-on-one-new-save-registered-before-its-code#K4` (line 307; registered 48a3c7c, 2026-12-13 13:23)
- **What the record says:** "These replace them."
- **Reading:** superseded by K4' before data; never graded; actual 31
- **Effect:** Outside the hit rate and the Brier score.
- **Ledger rows:** 1 (`docs/hypotheses-v7.md#added-2026-12-13-after-chuds-1321-cst-message-completionist-on-one-new-save-registered-before-its-code#K4`)

## TC-079 (2026-12-20). v1 A1-A7: closed unscored when v1 was retired

- **Kind:** C. Calls superseded, replaced, withdrawn or closed before scoring
- **Registered:** `A1`, `A2`, `A3`, `A4`, `A5`, `A6`, `A7` in `docs/hypotheses-v1.md`
- **What the record says:** `docs/closed_hypotheses.md` "Closed unscored" (A1-A5: "v1 retired 2026-11-02"; A6: "self-imitation paused within the window; v1 retired").
- **Effect:** Seven void rows.
- **Ledger rows:** 7

## TC-080 (2026-12-20). v4 W1-W4b and aim 1's precondition: carried to v4b, never run there

- **Kind:** C. Calls superseded, replaced, withdrawn or closed before scoring
- **Registered:** `docs/hypotheses-v4.md` W1-W3 (11-05), W4a/W4b (11-09); re-applied to v4b's best.pt in `docs/hypotheses-v4b.md` lines 39-40 (11-10) with new odds.
- **What happened:** v4 stopped on its stall rule at round 620; v4b at its round-280 stop records W1-W4 and aim 1's precondition as not run (line 67); `docs/closed_hypotheses.md` lists them as still open.
- **Effect:** Both sets of rows are ungraded (also kind B, one entry each). Odds were given twice for one test; if it is ever run, the v4b odds are the ones registered for that model.
- **Ledger rows:** 13

## TC-081 (2026-12-20). F1, H1, R0-R8: the win test counted final-boss losses as wins

- **Kind:** D. Results void as scored: both grades kept
- **Registered:** `docs/hypotheses-v2.md#added-2026-11-02-1035-cst-v2-vs-v1-registered-before-v2s-rl-phase-has-produced-any-result#F1`, `docs/hypotheses-v2b.md#added-2026-11-02-2055-cst-h-v2b-vs-v2-solved-rate-registered-before-the-window-opens#H1`; R0-R8 in `docs/hypotheses-v2b.md` (11-03 16:15).
- **What happened:** `docs/closed_hypotheses.md`, "Void as scored, closed without re-scoring" (line 25): the 11-03 correction registered a re-scoring; "It is closed, not done." (line 10).
- **Ledger:** `outcome_as_recorded` keeps each file's grade (F1 hit, H1 hit, R0 hit, R1 hit, R2 miss, R3 hit, R4 hit, R5 miss, R6 miss, R7 miss, R8 hit); `outcome_corrected` is void. None of the eleven carries a probability, so the Brier score is the same either way.
- **Ledger rows:** 11

## TC-082 (2026-12-20). Edit in place: 11de094

- **Kind:** E. Committed text edited in place (found in the git history)
- **When:** 11-01 22:57
- **What:** The "Seed retries" paragraph, committed at 22:55 with its code (40f8771, "Retry close seeds until beaten …"), rewritten two minutes later (25% replay of ante-6+ seeds became Thompson sampling over 9 arms), with A7 added, in the same commit as `train/train.py`.
- **Effect:** Design text changed in place, and both versions arrived with their code rather than before it; A7 too. A7 is closed unscored, so no grade rests on it.
- **How found:** Found by `git log --all --numstat` over `docs/hypotheses*.md` and `docs/closed_hypotheses.md`: every commit that removed lines, minus the 11-09 verbatim split (1064ae5), the 11-25 archive (9d6950e) and edits to the index rows of `docs/hypotheses.md` after the split. The rule is AGENTS.md's: "Committed sections are never edited". No call's statement changed after its first commit: for 280 of 283 statements the first commit that adds the text (`git log -S`, any ref) is the commit `git blame -C` gives; the other three are explained in kind F.
- **Ledger rows:** 1 (`docs/hypotheses-v1.md#added-2026-11-01-2235-cst#A7`)

## TC-083 (2026-12-20). Edit in place: d8b3a35, c6a22f4, 69fb31b

- **Kind:** E. Committed text edited in place (found in the git history)
- **When:** 11-02 23:09-23:10
- **What:** The aims section (chud's, 23:05) reworded twice and rewrapped within five minutes.
- **Effect:** No call touched.
- **How found:** Found by `git log --all --numstat` over `docs/hypotheses*.md` and `docs/closed_hypotheses.md`: every commit that removed lines, minus the 11-09 verbatim split (1064ae5), the 11-25 archive (9d6950e) and edits to the index rows of `docs/hypotheses.md` after the split. The rule is AGENTS.md's: "Committed sections are never edited". No call's statement changed after its first commit: for 280 of 283 statements the first commit that adds the text (`git log -S`, any ref) is the commit `git blame -C` gives; the other three are explained in kind F.

## TC-084 (2026-12-20). Edit in place: 7620893

- **Kind:** E. Committed text edited in place (found in the git history)
- **When:** 11-03 17:01
- **What:** Section I's Full House figure corrected in place a minute after registration (6f6da14, 17:00): "5 of 497 plays in 0.3 wins" became "played 5 of the 497 times it was the best hand on offer".
- **Effect:** A factual fix, no marker in the text.
- **How found:** Found by `git log --all --numstat` over `docs/hypotheses*.md` and `docs/closed_hypotheses.md`: every commit that removed lines, minus the 11-09 verbatim split (1064ae5), the 11-25 archive (9d6950e) and edits to the index rows of `docs/hypotheses.md` after the split. The rule is AGENTS.md's: "Committed sections are never edited". No call's statement changed after its first commit: for 280 of 283 statements the first commit that adds the text (`git log -S`, any ref) is the commit `git blame -C` gives; the other three are explained in kind F.

## TC-085 (2026-12-20). Edit in place: fc65b64, 31010bb, 7c53e84

- **Kind:** E. Committed text edited in place (found in the git history)
- **When:** 11-03 17:41-17:58
- **What:** Section I's "Built for this" paragraph and design text edited in place as the expert code landed.
- **Effect:** Design text changed alongside code; I1 itself unchanged.
- **How found:** Found by `git log --all --numstat` over `docs/hypotheses*.md` and `docs/closed_hypotheses.md`: every commit that removed lines, minus the 11-09 verbatim split (1064ae5), the 11-25 archive (9d6950e) and edits to the index rows of `docs/hypotheses.md` after the split. The rule is AGENTS.md's: "Committed sections are never edited". No call's statement changed after its first commit: for 280 of 283 statements the first commit that adds the text (`git log -S`, any ref) is the commit `git blame -C` gives; the other three are explained in kind F.

## TC-086 (2026-12-20). Edit in place: 30f6575

- **Kind:** E. Committed text edited in place (found in the git history)
- **When:** 11-03 20:09
- **What:** R result tally reworded ("Every miss went the same way: seeds matter more than Claude predicted." became "R2 and R7 both missed high: seeds differ more than Claude predicted.").
- **Effect:** A result's wording changed after the fact; the grades did not.
- **How found:** Found by `git log --all --numstat` over `docs/hypotheses*.md` and `docs/closed_hypotheses.md`: every commit that removed lines, minus the 11-09 verbatim split (1064ae5), the 11-25 archive (9d6950e) and edits to the index rows of `docs/hypotheses.md` after the split. The rule is AGENTS.md's: "Committed sections are never edited". No call's statement changed after its first commit: for 280 of 283 statements the first commit that adds the text (`git log -S`, any ref) is the commit `git blame -C` gives; the other three are explained in kind F.

## TC-087 (2026-12-20). Edit in place: 95f0f2a

- **Kind:** E. Committed text edited in place (found in the git history)
- **When:** 11-04 13:33
- **What:** Uranus crossover corrected in place ("about three" to "two"), with an inline marker "(Corrected 2026-11-04 ~13:50 …)".
- **Effect:** Marked in the text; a design fact, not a call.
- **How found:** Found by `git log --all --numstat` over `docs/hypotheses*.md` and `docs/closed_hypotheses.md`: every commit that removed lines, minus the 11-09 verbatim split (1064ae5), the 11-25 archive (9d6950e) and edits to the index rows of `docs/hypotheses.md` after the split. The rule is AGENTS.md's: "Committed sections are never edited". No call's statement changed after its first commit: for 280 of 283 statements the first commit that adds the text (`git log -S`, any ref) is the commit `git blame -C` gives; the other three are explained in kind F.

## TC-088 (2026-12-20). Edit in place: 2e9d4b0, 348ceea, f82fd7b, 6368710

- **Kind:** E. Committed text edited in place (found in the git history)
- **When:** 11-05, 11-09, 11-10
- **What:** Section headings' stated times changed to the commit times (e.g. "~21:30" to "~21:19").
- **Effect:** Makes the headings agree with the commits; the ledger dates from commits anyway.
- **How found:** Found by `git log --all --numstat` over `docs/hypotheses*.md` and `docs/closed_hypotheses.md`: every commit that removed lines, minus the 11-09 verbatim split (1064ae5), the 11-25 archive (9d6950e) and edits to the index rows of `docs/hypotheses.md` after the split. The rule is AGENTS.md's: "Committed sections are never edited". No call's statement changed after its first commit: for 280 of 283 statements the first commit that adds the text (`git log -S`, any ref) is the commit `git blame -C` gives; the other three are explained in kind F.

## TC-089 (2026-12-20). Edit in place: 028c513

- **Kind:** E. Committed text edited in place (found in the git history)
- **When:** 11-05 21:24
- **What:** v3: the sentence "chud decides whether the control is run …" removed and an amendment added.
- **Effect:** Design changed before any v3 code; the amendment is a new subsection, the removal is an edit.
- **How found:** Found by `git log --all --numstat` over `docs/hypotheses*.md` and `docs/closed_hypotheses.md`: every commit that removed lines, minus the 11-09 verbatim split (1064ae5), the 11-25 archive (9d6950e) and edits to the index rows of `docs/hypotheses.md` after the split. The rule is AGENTS.md's: "Committed sections are never edited". No call's statement changed after its first commit: for 280 of 283 statements the first commit that adds the text (`git log -S`, any ref) is the commit `git blame -C` gives; the other three are explained in kind F.

## TC-090 (2026-12-20). Edit in place: 928bc10

- **Kind:** E. Committed text edited in place (found in the git history)
- **When:** 11-05 22:17
- **What:** v3's discount paragraph corrected in place with a note, and the amendment heading's time changed (21:26 to 21:24), in the commit that added v3's code.
- **Effect:** Design text changed in the code commit; v3 never ran (V1-V3 void).
- **How found:** Found by `git log --all --numstat` over `docs/hypotheses*.md` and `docs/closed_hypotheses.md`: every commit that removed lines, minus the 11-09 verbatim split (1064ae5), the 11-25 archive (9d6950e) and edits to the index rows of `docs/hypotheses.md` after the split. The rule is AGENTS.md's: "Committed sections are never edited". No call's statement changed after its first commit: for 280 of 283 statements the first commit that adds the text (`git log -S`, any ref) is the commit `git blame -C` gives; the other three are explained in kind F.

## TC-091 (2026-12-20). Edit in place: b472014

- **Kind:** E. Committed text edited in place (found in the git history)
- **When:** 11-10 10:30
- **What:** "(current)" removed from hypotheses-v4.md's title.
- **Effect:** Trivial.
- **How found:** Found by `git log --all --numstat` over `docs/hypotheses*.md` and `docs/closed_hypotheses.md`: every commit that removed lines, minus the 11-09 verbatim split (1064ae5), the 11-25 archive (9d6950e) and edits to the index rows of `docs/hypotheses.md` after the split. The rule is AGENTS.md's: "Committed sections are never edited". No call's statement changed after its first commit: for 280 of 283 statements the first commit that adds the text (`git log -S`, any ref) is the commit `git blame -C` gives; the other three are explained in kind F.

## TC-092 (2026-12-20). Edit in place: 9948c57, aca9e4d, 0d75a22, 97d80cc

- **Kind:** E. Committed text edited in place (found in the git history)
- **When:** 11-09 to 11-11
- **What:** `docs/closed_hypotheses.md` rows rewritten in place as items moved between "Still open" and closed (e.g. W1-W4b's row replaced when v4 stopped; S1-S3's when they were scored).
- **Effect:** The file calls itself "the ledger of where each one ended", so it was kept current by design; its earlier states are only in git. `docs/ledger.csv` is the index now (decision record 0004).
- **How found:** Found by `git log --all --numstat` over `docs/hypotheses*.md` and `docs/closed_hypotheses.md`: every commit that removed lines, minus the 11-09 verbatim split (1064ae5), the 11-25 archive (9d6950e) and edits to the index rows of `docs/hypotheses.md` after the split. The rule is AGENTS.md's: "Committed sections are never edited". No call's statement changed after its first commit: for 280 of 283 statements the first commit that adds the text (`git log -S`, any ref) is the commit `git blame -C` gives; the other three are explained in kind F.

## TC-093 (2026-12-20). moe line 97: the interview record arrived 37 minutes after its section, with code

- **Kind:** F. Registration details found by dating
- **Registered:** `docs/hypotheses-moe.md#added-2026-11-03-1700-cst-i-strategy-specialists-design-registered-before-any-specialist-exists#U-moe-L97` (line 97; registered 22defc9, 2026-11-03 17:37); section heading in 6f6da14 (11-03 17:00).
- **What:** The text came in 22defc9 (17:37), "experts: hand pin, init from released weights, expert launchers; section I interview record", which also added code.
- **Effect:** Before any data. The record itself asks "(chud to confirm)" whether it is a prediction; the ledger does not count it.
- **Ledger rows:** 1 (`docs/hypotheses-moe.md#added-2026-11-03-1700-cst-i-strategy-specialists-design-registered-before-any-specialist-exists#U-moe-L97`)

## TC-094 (2026-12-20). v1 A7: registered 17 minutes after its section, in a code commit

- **Kind:** F. Registration details found by dating
- **Registered:** `docs/hypotheses-v1.md#added-2026-11-01-2235-cst#A7` (line 83; registered 11de094, 2026-11-01 22:57); section heading 38f805a (11-01 22:40).
- **What:** See the kind E entry for 11de094. A7 is closed unscored, so nothing rests on it.
- **Ledger rows:** 1 (`docs/hypotheses-v1.md#added-2026-11-01-2235-cst#A7`)

## TC-095 (2026-12-20). chud's v5 call registered twice

- **Kind:** F. Registration details found by dating
- **First:** `docs/hypotheses-reproduce.md#added-2026-11-14-1615-cst-t1-withdrawn-t2-replaced-by-ranking-test-r-how-v5-is-chosen#U-reproduce-L86` (62eb5d7, 11-14 16:05)
- **Copy:** `docs/hypotheses-v5.md#added-2026-11-15-after-chuds-0956-cst-message-v5-registered-before-any-of-its-code#U-v5-L50` (b92d2bd, 11-15 09:59, the commit that scored R), before any v5 data
- **Effect:** One call. The ledger counts the first and grades it from the copy's result (`docs/hypotheses-v5.md` line 108: not met).
- **Ledger rows:** 2

## TC-096 (2026-12-20). chud's feat call registered twice

- **Kind:** F. Registration details found by dating
- **First:** `docs/hypotheses-v7.md#added-2026-12-18-after-chuds-1015-cst-message-the-unlock-search-part-2-the-feat-check-at-every-hand-committed-before-the-code#U-v7-L1245` (9afac6a, 12-18 10:27)
- **Form:** `docs/hypotheses-v7.md#added-2026-12-18-after-chuds-1015-cst-message-unlock-search-registered-before-its-data#F0` (c40a1d5, 11:51), the one `tools/experiment.py` scores
- **Effect:** One call (not scored yet). The ledger counts F0.
- **Ledger rows:** 2

## TC-097 (2026-12-20). dollar-buffer fix: registered on a branch ten minutes before main

- **Kind:** F. Registration details found by dating
- **Registered:** v6 lines 1301-1302 (Claude's call) first in 3a195fe on the old branch `fix-dollar-buffer` (11-27 15:02); the same section reached main as 061291e (15:12).
- **Effect:** None on order: the outcome commit is later on both. The ledger dates these rows from the branch commit and says so in `reg_how`.
- **Ledger rows:** 3

## TC-098 (2026-12-20). Authorship credited after registration

- **Kind:** F. Registration details found by dating
- **What:** `docs/hypotheses-v2.md` lines 50-51, added 11-02 ~11:05: "**Sections A–F, and every item in the dated sections above:** chud's hypotheses and decisions, reviewed by Claude". It covers v1 A1-A7 and general B1, C1-C3, which carry no label where they stand.
- **Effect:** The ledger credits these eleven unlabeled rows to chud, and cites the note for v2 F1 as well. The credit is retrospective; nothing contradicts it.
- **Ledger rows:** 12

## TC-099 (2026-12-20). Chat-only call: U-v6-L1032

- **Kind:** F. Registration details found by dating
- **Registered:** not before its data: made in chat 11-24 ~10:37 before even_9000 played those cells; first written in the repo in 9d6950e (11-25 22:07), after the data
- **Statement:** "of the 63 deck/seed cells for the 5 seeds shared at that time that hadn't been won, at least 10 win at t0."
- **Outcome:** miss ("**NOT MET: 8 won** (B88LZ88C blue, ghost; HTBDF155 red, blue, yellow, erratic;")
- **Effect:** Counted, with `chat_only` = yes. Its timing rests on the chat, not a commit, so it is reported apart.
- **Ledger rows:** 1 (`docs/hypotheses-v6.md#added-2026-11-25-after-chuds-2200-cst-message-v6g-at-gold-on-all-15-decks-verification-seed-sharing-results#U-v6-L1032`)

## TC-100 (2026-12-20). Chat-only call: U-v6-L1124

- **Kind:** F. Registration details found by dating
- **Registered:** not before its data: made in chat 11-25 ~23:25 before the run; first written in the repo in 98463f6 (11-26 10:57), after the data
- **Statement:** "v6dt wins at most 3."
- **Outcome:** hit ("v6dt wins at most 3. Met.")
- **Effect:** Counted, with `chat_only` = yes. Its timing rests on the chat, not a commit, so it is reported apart.
- **Ledger rows:** 1 (`docs/hypotheses-v6.md#added-2026-11-26-after-chuds-1055-cst-message-the-seed-band-test-v6dt-on-r660s-shared-seeds#U-v6-L1124`)

## TC-101 (2026-12-20). chud's v6 call graded on stage 1, though its rule names stage 2 or 3

- **Kind:** F. Registration details found by dating
- **Registered:** `docs/hypotheses-v6.md#added-2026-11-16-after-chuds-1130-cst-message-v6-registered-before-any-of-its-code#U-v6-L69` (line 69; registered 2f71c86, 2026-11-16 11:32)
- **Rule:** "v6's best eval win count, stage 2 or 3, above the best of every model whose strategy grew from random starting weights; the record is v4b's 22 of 600 (round 1780)."
- **What:** Wording says 'perform worse' but the scoring rule (Claude's reading, line 71) is v6 above 22/600. Graded on the stage 1 student (78/600) under chud's 11-18 graded reading (lines 130-133), not stage 2/3 as line 72 says.
- **Effect:** Graded hit in the record; the grade rests on chud's 11-18 graded reading, which came after the registration.
- **Ledger rows:** 1 (`docs/hypotheses-v6.md#added-2026-11-16-after-chuds-1130-cst-message-v6-registered-before-any-of-its-code#U-v6-L69`)

## TC-102 (2026-12-20). 52 calls registered in the same commit as code or data (17 commits)

- **Kind:** F. Registration details found by dating
- **What:** For these, commit order cannot show that the registration came before the code (or, where a data file is in the commit, before that data). The rule in AGENTS.md is "committed **before** its code or data exists". For experiment forms the workflow commits the measuring tool with the form; the data files listed are, by their sections, earlier measurements declared as already seen (efbc0c3, c832ebd), results of a different test (b92d2bd: R's results, v5's registration), a run's seed list (8920f44), a test fixture (38f805a), or the 11-25 archive commit (9d6950e), which carries the chat-only call at v6 line 1032 (written after its data; entry above). Apart from that row, nothing here shows a call written after its own data.
- **Commits:** 
  - 32d1e5b (2026-11-01 20:28, "Target 1,000,000 won games; register hypothesis E1 (Hanging Chad)"): 2 rows (v1 A5, v1 E1); also adds train/run_v1.sh, train/train.py
  - 38f805a (2026-11-01 22:40, "Save every game exactly; verify wins on the spot; self-imitation from saved high-return ga"): 1 rows (v1 A6); also adds tests/fixtures/win_v1_r250_9MN9TD5T.jsonl, train/run_v1.sh, train/sim.py, train/train.py …; **data files:** tests/fixtures/win_v1_r250_9MN9TD5T.jsonl
  - 11de094 (2026-11-01 22:57, "Split games across fresh and ante-1..8 retry arms by Thompson sampling"): 1 rows (v1 A7); also adds train/train.py
  - efbc0c3 (2026-11-14 15:57, "reproduce/balatro_lab: Balatro Lab measured on the game's own code; T1/T2 registered befor"): 7 rows (reproduce T1a, reproduce T1b, reproduce T1c, reproduce T2a, reproduce T2b, reproduce T2c, reproduce T2d); also adds reproduce/balatro_lab/eval_on_our_seeds.py, reproduce/balatro_lab/mine.py, reproduce/balatro_lab/mine_report.py, reproduce/balatro_lab/results/2026-11-14/lab_own_sim_480_set90210.txt …; **data files:** reproduce/balatro_lab/results/2026-11-14/lab_own_sim_480_set90210.txt, reproduce/balatro_lab/results/2026-11-14/mine_points.jsonl, reproduce/balatro_lab/results/2026-11-14/mine_seeds.jsonl, reproduce/balatro_lab/results/2026-11-14/scoring_200seeds.jsonl, reproduce/balatro_lab/results/2026-11-14/twin_60seeds.jsonl
  - 1d841e7 (2026-11-14 17:08, "rank.py: pre-flight smoke test before R's run; twin jokers mirrored whole (Gros Michel ext"): 1 rows (reproduce U-reproduce-L123); also adds reproduce/balatro_lab/rank.py
  - b92d2bd (2026-11-15 09:59, "R's result scored (A1 hand play +3.34 blinds/game); model v5 registered before any of its "): 7 rows (v5 U-v5-L35, v5 U-v5-L36, v5 U-v5-L38, v5 U-v5-L40, v5 V1, v5 V2, v5 V3); also adds reproduce/balatro_lab/results/2026-11-15/rank_R.jsonl, reproduce/balatro_lab/results/2026-11-15/rank_R_summary.txt; **data files:** reproduce/balatro_lab/results/2026-11-15/rank_R.jsonl, reproduce/balatro_lab/results/2026-11-15/rank_R_summary.txt
  - 8920f44 (2026-11-19 12:31, "v6 bridge: F1b-a hit; first Bell reruns 6/6 lost -> won; F1c registered; teach.py --seed-f"): 2 rows (v6 F1c-a, v6 F1c-b); also adds reproduce/balatro_lab/results/2026-11-19/bell_seeds.txt, reproduce/balatro_lab/teach.py; **data files:** reproduce/balatro_lab/results/2026-11-19/bell_seeds.txt
  - 9f6133d (2026-11-22 23:14, "Register chud's White-vs-Gold prediction before its evals; tools/score_white_gold.py score"): 1 rows (v6 U-v6-L872); also adds tools/score_white_gold.py
  - 8f8cbe4 (2026-11-23 11:51, "v6g scored at t0 (chud's prediction and G4/G5 not met, G7 met; v6g stopped skipping blinds"): 2 rows (v6 S1, v6 U-v6-L939); also adds tools/eval_ladder.py, tools/score_skip_test.py, train/rollout.py
  - 9d6950e (2026-11-25 22:07, "Cleanup to the current lineage: archive past runs, rewrite the maps, add the Gold evaluati"): 1 rows (v6 U-v6-L1032); also adds analysis/analyze.py, analysis/paired_experts.py, analysis/replay_events.py, analysis/resolve.py …; **data files:** analysis/results/resolve_1.0/ranked.csv, analysis/results/resolve_1.0/resolve_1.0.jsonl.gz, analysis/results/resolve_1.0/summary.txt, gold/results/seed_pool_wins.csv
  - 0afd81d (2026-11-27 21:06, "Register AnteZero fidelity tests Z0-Z2 before their code"): 5 rows (reproduce Z0, reproduce Z1, reproduce Z2a, reproduce Z2b, reproduce Z2c); also adds reproduce/antezero/port_oracle_linux.py
  - 77ed958 (2026-12-13 13:30, "v7 save: phase 1 predictions from data (teacher stake table anchored at add7's Gold rates;"): 3 rows (v7 K2', v7 K3', v7 K4'); also adds analysis/v7_save_predict.py
  - cd2fd98 (2026-12-14 16:04, "v7: register the save moves (Endless Mode, save and continue)"): 1 rows (v7 U-v7-L547); also adds tools/check_moves.py
  - be5a821 (2026-12-15 09:00, "v7: register the stale-data test on the game (v7xs-fresh)"): 2 rows (v7 G1, v7 G2); also adds analysis/overlap_toy.py
  - c832ebd (2026-12-16 13:31, "Register unlock-run: the save goes on at White for the unlocks add7 can reach, with its En"): 5 rows (v7 W1, v7 W2, v7 W3, v7 W4, v7 W5); also adds analysis/results/unlock_pilot/games.jsonl, analysis/unlock_pilot.py; **data files:** analysis/results/unlock_pilot/games.jsonl
  - d823d4d (2026-12-17 12:56, "Save after save: play_saves.py and its measure; register save-baseline, 36 new saves to Co"): 5 rows (v7 B1, v7 B2, v7 B3, v7 B4, v7 B5); also adds analysis/save_forecast.py, tests/save_loop_check.py, tools/measure_saves.py, tools/play_saves.py …
  - ba395a2 (2026-12-17 20:41, "Register cplusplus-baseline: 12 finished saves played 500 runs past C+, plain and rehearse"): 6 rows (cplusplus C1, cplusplus C2, cplusplus C3, cplusplus C4, cplusplus C5, cplusplus C6); also adds tools/measure_saves.py, train/rehearse.py
- **Effect:** "Registered with its code" is reported as its own category; commit order is not claimed for these rows.
- **Ledger rows:** 52

## TC-103 (2026-12-20). U-moe-L97

- **Kind:** G. IDs given by the audit to untagged calls
- **Row:** `docs/hypotheses-moe.md#added-2026-11-03-1700-cst-i-strategy-specialists-design-registered-before-any-specialist-exists#U-moe-L97`
- **Statement:** "then there are certain jokers that should corelate with different hand strategies."
- **Why:** The record names this call by position only. The ID (`U-<file>-L<line>`, the statement's line) is the ledger's, not the record's; the committed text is unchanged.
- **Ledger rows:** 1 (`docs/hypotheses-moe.md#added-2026-11-03-1700-cst-i-strategy-specialists-design-registered-before-any-specialist-exists#U-moe-L97`)

## TC-104 (2026-12-20). U-moe2-L115

- **Kind:** G. IDs given by the audit to untagged calls
- **Row:** `docs/hypotheses-moe2.md#added-2026-11-04-1340-cst-completion-criterion-the-moe-has-learned-full-house#U-moe2-L115`
- **Statement:** "**The early head plays it.** In antes 1–3, when Full House is the best hand on offer, it plays a Full House (or a higher hand) at least **75%** of the time."
- **Why:** The record names this call by position only. The ID (`U-<file>-L<line>`, the statement's line) is the ledger's, not the record's; the committed text is unchanged.
- **Ledger rows:** 1 (`docs/hypotheses-moe2.md#added-2026-11-04-1340-cst-completion-criterion-the-moe-has-learned-full-house#U-moe2-L115`)

## TC-105 (2026-12-20). U-moe2-L119

- **Kind:** G. IDs given by the audit to untagged calls
- **Row:** `docs/hypotheses-moe2.md#added-2026-11-04-1340-cst-completion-criterion-the-moe-has-learned-full-house#U-moe2-L119`
- **Statement:** "**The experts play it too.** Same test after the handoff, each expert separately: no expert below **50%** (Two Pair's expert included)."
- **Why:** The record names this call by position only. The ID (`U-<file>-L<line>`, the statement's line) is the ledger's, not the record's; the committed text is unchanged.
- **Ledger rows:** 1 (`docs/hypotheses-moe2.md#added-2026-11-04-1340-cst-completion-criterion-the-moe-has-learned-full-house#U-moe2-L119`)

## TC-106 (2026-12-20). U-moe2-L122

- **Kind:** G. IDs given by the audit to untagged calls
- **Row:** `docs/hypotheses-moe2.md#added-2026-11-04-1340-cst-completion-criterion-the-moe-has-learned-full-house#U-moe2-L122`
- **Statement:** "**The Full House expert is in use.** Routed by rule in at least **5%** of eval handoffs (the first run: 0%)."
- **Why:** The record names this call by position only. The ID (`U-<file>-L<line>`, the statement's line) is the ledger's, not the record's; the committed text is unchanged.
- **Ledger rows:** 1 (`docs/hypotheses-moe2.md#added-2026-11-04-1340-cst-completion-criterion-the-moe-has-learned-full-house#U-moe2-L122`)

## TC-107 (2026-12-20). U-moe2-L124

- **Kind:** G. IDs given by the audit to untagged calls
- **Row:** `docs/hypotheses-moe2.md#added-2026-11-04-1340-cst-completion-criterion-the-moe-has-learned-full-house#U-moe2-L124`
- **Statement:** "**It holds.** 1–3 are met at two evals in a row, at least 20 rounds apart, after the pins reach 0."
- **Why:** The record names this call by position only. The ID (`U-<file>-L<line>`, the statement's line) is the ledger's, not the record's; the committed text is unchanged.
- **Ledger rows:** 1 (`docs/hypotheses-moe2.md#added-2026-11-04-1340-cst-completion-criterion-the-moe-has-learned-full-house#U-moe2-L124`)

## TC-108 (2026-12-20). U-moe2-L155

- **Kind:** G. IDs given by the audit to untagged calls
- **Row:** `docs/hypotheses-moe2.md#added-2026-11-05-1040-cst-full-house-not-learned-so-far-moe2-through-round-900#U-moe2-L155`
- **Statement:** "Early head plays it at ≥75% when it's the best hand: on course to fail (no unforced plays seen)."
- **Why:** The record names this call by position only. The ID (`U-<file>-L<line>`, the statement's line) is the ledger's, not the record's; the committed text is unchanged.
- **Ledger rows:** 1 (`docs/hypotheses-moe2.md#added-2026-11-05-1040-cst-full-house-not-learned-so-far-moe2-through-round-900#U-moe2-L155`)

## TC-109 (2026-12-20). U-moe2-L156

- **Kind:** G. IDs given by the audit to untagged calls
- **Row:** `docs/hypotheses-moe2.md#added-2026-11-05-1040-cst-full-house-not-learned-so-far-moe2-through-round-900#U-moe2-L156`
- **Statement:** "Experts play it at ≥50%: not measured (needs the per-decision replay), likely to fail."
- **Why:** The record names this call by position only. The ID (`U-<file>-L<line>`, the statement's line) is the ledger's, not the record's; the committed text is unchanged.
- **Ledger rows:** 1 (`docs/hypotheses-moe2.md#added-2026-11-05-1040-cst-full-house-not-learned-so-far-moe2-through-round-900#U-moe2-L156`)

## TC-110 (2026-12-20). U-moe2-L157

- **Kind:** G. IDs given by the audit to untagged calls
- **Row:** `docs/hypotheses-moe2.md#added-2026-11-05-1040-cst-full-house-not-learned-so-far-moe2-through-round-900#U-moe2-L157`
- **Statement:** "Full House expert routed in ≥5% of eval handoffs: 1.2% at round 900 and falling; on course to fail."
- **Why:** The record names this call by position only. The ID (`U-<file>-L<line>`, the statement's line) is the ledger's, not the record's; the committed text is unchanged.
- **Ledger rows:** 1 (`docs/hypotheses-moe2.md#added-2026-11-05-1040-cst-full-house-not-learned-so-far-moe2-through-round-900#U-moe2-L157`)

## TC-111 (2026-12-20). U-v4-L56

- **Kind:** G. IDs given by the audit to untagged calls
- **Row:** `docs/hypotheses-v4.md#added-2026-11-05-2301-cst-model-v4-registered-before-any-of-its-code-section-j#U-v4-L56`
- **Statement:** "Backward curriculum (the replayed start must equal the saved game's state at that step), then the phase split (every decision routed to the right network; saved …"
- **Why:** The record names this call by position only. The ID (`U-<file>-L<line>`, the statement's line) is the ledger's, not the record's; the committed text is unchanged.
- **Ledger rows:** 1 (`docs/hypotheses-v4.md#added-2026-11-05-2301-cst-model-v4-registered-before-any-of-its-code-section-j#U-v4-L56`)

## TC-112 (2026-12-20). U-v4-L160

- **Kind:** G. IDs given by the audit to untagged calls
- **Row:** `docs/hypotheses-v4.md#added-2026-11-09-1200-cst-v4-amended-before-any-of-its-code-section-j#U-v4-L160`
- **Statement:** "≥20% (10×): 15%."
- **Why:** The record names this call by position only. The ID (`U-<file>-L<line>`, the statement's line) is the ledger's, not the record's; the committed text is unchanged.
- **Ledger rows:** 1 (`docs/hypotheses-v4.md#added-2026-11-09-1200-cst-v4-amended-before-any-of-its-code-section-j#U-v4-L160`)

## TC-113 (2026-12-20). U-v4-L274

- **Kind:** G. IDs given by the audit to untagged calls
- **Row:** `docs/hypotheses-v4.md#added-2026-11-09-1548-cst-w4bs-compute-target-fixed-and-claudes-odds-after-the-measured-costs-section-j#U-v4-L274`
- **Statement:** "**New: aim 1's precondition** (v4's best 600-seed eval reaches ante 7 in ≥ 25% of games, within the 168-hour run): **25%**."
- **Why:** The record names this call by position only. The ID (`U-<file>-L<line>`, the statement's line) is the ledger's, not the record's; the committed text is unchanged.
- **Ledger rows:** 1 (`docs/hypotheses-v4.md#added-2026-11-09-1548-cst-w4bs-compute-target-fixed-and-claudes-odds-after-the-measured-costs-section-j#U-v4-L274`)

## TC-114 (2026-12-20). U-general-L243

- **Kind:** G. IDs given by the audit to untagged calls
- **Row:** `docs/hypotheses-general.md#added-2026-11-09-1817-cst-the-full-house-venture-closed-and-the-bar-for-going-up-the-decks-and-stakes#U-general-L243`
- **Statement:** "**Bar:** a 25% win rate on the 600-seed eval, Red Deck, White Stake, unmodded 1.0.1o; win = the game's own `win_game()`."
- **Why:** The record names this call by position only. The ID (`U-<file>-L<line>`, the statement's line) is the ledger's, not the record's; the committed text is unchanged.
- **Ledger rows:** 1 (`docs/hypotheses-general.md#added-2026-11-09-1817-cst-the-full-house-venture-closed-and-the-bar-for-going-up-the-decks-and-stakes#U-general-L243`)

## TC-115 (2026-12-20). U-v4b-L40

- **Kind:** G. IDs given by the audit to untagged calls
- **Row:** `docs/hypotheses-v4b.md#added-2026-11-10-1030-cst-model-v4b-registered-before-any-of-its-code-section-j#U-v4b-L40`
- **Statement:** "Claude's odds after v4: W1 25%, W2 8%, W3 25%, W4a met 10%, W4b met 5%, aim 1's precondition 5%."
- **Why:** The record names this call by position only. The ID (`U-<file>-L<line>`, the statement's line) is the ledger's, not the record's; the committed text is unchanged.
- **Ledger rows:** 1 (`docs/hypotheses-v4b.md#added-2026-11-10-1030-cst-model-v4b-registered-before-any-of-its-code-section-j#U-v4b-L40`)

## TC-116 (2026-12-20). U-reproduce-L79

- **Kind:** G. IDs given by the audit to untagged calls
- **Row:** `docs/hypotheses-reproduce.md#added-2026-11-14-1615-cst-t1-withdrawn-t2-replaced-by-ranking-test-r-how-v5-is-chosen#U-reproduce-L79`
- **Statement:** "Check before any arm is scored: A0 must reproduce v4b's own eval games (same blinds beaten, every seed)."
- **Why:** The record names this call by position only. The ID (`U-<file>-L<line>`, the statement's line) is the ledger's, not the record's; the committed text is unchanged.
- **Ledger rows:** 1 (`docs/hypotheses-reproduce.md#added-2026-11-14-1615-cst-t1-withdrawn-t2-replaced-by-ranking-test-r-how-v5-is-chosen#U-reproduce-L79`)

## TC-117 (2026-12-20). U-reproduce-L86

- **Kind:** G. IDs given by the audit to untagged calls
- **Row:** `docs/hypotheses-reproduce.md#added-2026-11-14-1615-cst-t1-withdrawn-t2-replaced-by-ranking-test-r-how-v5-is-chosen#U-reproduce-L86`
- **Statement:** "given the reproduced 340/480 = .7083 win rate, I believe aligning our bot's behavior with its behavior more will increase our win rate, which [will] give the be …"
- **Why:** The record names this call by position only. The ID (`U-<file>-L<line>`, the statement's line) is the ledger's, not the record's; the committed text is unchanged.
- **Ledger rows:** 1 (`docs/hypotheses-reproduce.md#added-2026-11-14-1615-cst-t1-withdrawn-t2-replaced-by-ranking-test-r-how-v5-is-chosen#U-reproduce-L86`)

## TC-118 (2026-12-20). U-v5-L50

- **Kind:** G. IDs given by the audit to untagged calls
- **Row:** `docs/hypotheses-v5.md#added-2026-11-15-after-chuds-0956-cst-message-v5-registered-before-any-of-its-code#U-v5-L50`
- **Statement:** "given the reproduced 340/480 = .7083 win rate, I believe aligning our bot's behavior with its behavior more will increase our win rate, which [will] give the be …"
- **Why:** The record names this call by position only. The ID (`U-<file>-L<line>`, the statement's line) is the ledger's, not the record's; the committed text is unchanged.
- **Ledger rows:** 1 (`docs/hypotheses-v5.md#added-2026-11-15-after-chuds-0956-cst-message-v5-registered-before-any-of-its-code#U-v5-L50`)

## TC-119 (2026-12-20). U-reproduce-L123

- **Kind:** G. IDs given by the audit to untagged calls
- **Row:** `docs/hypotheses-reproduce.md#added-2026-11-14-after-chuds-1648-cst-message-the-commits-time-is-the-record-rs-pre-flight-and-jokers-mirrored-whole#U-reproduce-L123`
- **Statement:** "`rank.py` runs a pre-flight on a fresh run (eval seeds 599-600, outside R's 300) and starts R only if it passes: the game's LuaJIT 2.0.5; A0 replays v4b's own e …"
- **Why:** The record names this call by position only. The ID (`U-<file>-L<line>`, the statement's line) is the ledger's, not the record's; the committed text is unchanged.
- **Ledger rows:** 1 (`docs/hypotheses-reproduce.md#added-2026-11-14-after-chuds-1648-cst-message-the-commits-time-is-the-record-rs-pre-flight-and-jokers-mirrored-whole#U-reproduce-L123`)

## TC-120 (2026-12-20). U-v5-L35

- **Kind:** G. IDs given by the audit to untagged calls
- **Row:** `docs/hypotheses-v5.md#added-2026-11-15-after-chuds-0956-cst-message-v5-registered-before-any-of-its-code#U-v5-L35`
- **Statement:** "The game's state is identical after computing play values, along 3 saved routes (as v4_phi_check)."
- **Why:** The record names this call by position only. The ID (`U-<file>-L<line>`, the statement's line) is the ledger's, not the record's; the committed text is unchanged.
- **Ledger rows:** 1 (`docs/hypotheses-v5.md#added-2026-11-15-after-chuds-0956-cst-message-v5-registered-before-any-of-its-code#U-v5-L35`)

## TC-121 (2026-12-20). U-v5-L36

- **Kind:** G. IDs given by the audit to untagged calls
- **Row:** `docs/hypotheses-v5.md#added-2026-11-15-after-chuds-0956-cst-message-v5-registered-before-any-of-its-code#U-v5-L36`
- **Statement:** "S equals the chips the game scores, for every play along 3 routes that has no `before` effect, no chance effect and no blind effect left out: at least 98% exact …"
- **Why:** The record names this call by position only. The ID (`U-<file>-L<line>`, the statement's line) is the ledger's, not the record's; the committed text is unchanged.
- **Ledger rows:** 1 (`docs/hypotheses-v5.md#added-2026-11-15-after-chuds-0956-cst-message-v5-registered-before-any-of-its-code#U-v5-L36`)

## TC-122 (2026-12-20). U-v5-L38

- **Kind:** G. IDs given by the audit to untagged calls
- **Row:** `docs/hypotheses-v5.md#added-2026-11-15-after-chuds-0956-cst-message-v5-registered-before-any-of-its-code#U-v5-L38`
- **Statement:** "v5 at round 0 (warm start) gives the same action probabilities as best.pt on the same observations (largest difference under 1e-5)."
- **Why:** The record names this call by position only. The ID (`U-<file>-L<line>`, the statement's line) is the ledger's, not the record's; the committed text is unchanged.
- **Ledger rows:** 1 (`docs/hypotheses-v5.md#added-2026-11-15-after-chuds-0956-cst-message-v5-registered-before-any-of-its-code#U-v5-L38`)

## TC-123 (2026-12-20). U-v5-L40

- **Kind:** G. IDs given by the audit to untagged calls
- **Row:** `docs/hypotheses-v5.md#added-2026-11-15-after-chuds-0956-cst-message-v5-registered-before-any-of-its-code#U-v5-L40`
- **Statement:** "Sim time per decision, v5 over v4b on the same routes: reported; over 2x stops the launch for chud to decide."
- **Why:** The record names this call by position only. The ID (`U-<file>-L<line>`, the statement's line) is the ledger's, not the record's; the committed text is unchanged.
- **Ledger rows:** 1 (`docs/hypotheses-v5.md#added-2026-11-15-after-chuds-0956-cst-message-v5-registered-before-any-of-its-code#U-v5-L40`)

## TC-124 (2026-12-20). U-v6-L69

- **Kind:** G. IDs given by the audit to untagged calls
- **Row:** `docs/hypotheses-v6.md#added-2026-11-16-after-chuds-1130-cst-message-v6-registered-before-any-of-its-code#U-v6-L69`
- **Statement:** "my idea is that what strategy gets cemented first matters, and starting with a much better strategy than one derived from random chance starting weights will pe …"
- **Why:** The record names this call by position only. The ID (`U-<file>-L<line>`, the statement's line) is the ledger's, not the record's; the committed text is unchanged.
- **Ledger rows:** 1 (`docs/hypotheses-v6.md#added-2026-11-16-after-chuds-1130-cst-message-v6-registered-before-any-of-its-code#U-v6-L69`)

## TC-125 (2026-12-20). U-v6-L872

- **Kind:** G. IDs given by the audit to untagged calls
- **Row:** `docs/hypotheses-v6.md#added-2026-11-22-after-chuds-2312-cst-message-chuds-white-vs-gold-prediction-registered-before-its-evals#U-v6-L872`
- **Statement:** "the bot trained on gold stake will have a much better white stake rate afterwards"; "a model this good at reaching x is better at reaching x-difficulty."
- **Why:** The record names this call by position only. The ID (`U-<file>-L<line>`, the statement's line) is the ledger's, not the record's; the committed text is unchanged.
- **Ledger rows:** 1 (`docs/hypotheses-v6.md#added-2026-11-22-after-chuds-2312-cst-message-chuds-white-vs-gold-prediction-registered-before-its-evals#U-v6-L872`)

## TC-126 (2026-12-20). U-v6-L939

- **Kind:** G. IDs given by the audit to untagged calls
- **Row:** `docs/hypotheses-v6.md#added-2026-11-23-after-chuds-1150-cst-message-the-skip-test-registered-before-its-code-ran#U-v6-L939`
- **Statement:** "**Check:** the filter must change v6dt's move in some decisions (v6dt skips ≥1.9 blinds a game at White); if it changes none, the test did not run as registered …"
- **Why:** The record names this call by position only. The ID (`U-<file>-L<line>`, the statement's line) is the ledger's, not the record's; the committed text is unchanged.
- **Ledger rows:** 1 (`docs/hypotheses-v6.md#added-2026-11-23-after-chuds-1150-cst-message-the-skip-test-registered-before-its-code-ran#U-v6-L939`)

## TC-127 (2026-12-20). U-v6-L1032

- **Kind:** G. IDs given by the audit to untagged calls
- **Row:** `docs/hypotheses-v6.md#added-2026-11-25-after-chuds-2200-cst-message-v6g-at-gold-on-all-15-decks-verification-seed-sharing-results#U-v6-L1032`
- **Statement:** "of the 63 deck/seed cells for the 5 seeds shared at that time that hadn't been won, at least 10 win at t0."
- **Why:** The record names this call by position only. The ID (`U-<file>-L<line>`, the statement's line) is the ledger's, not the record's; the committed text is unchanged.
- **Ledger rows:** 1 (`docs/hypotheses-v6.md#added-2026-11-25-after-chuds-2200-cst-message-v6g-at-gold-on-all-15-decks-verification-seed-sharing-results#U-v6-L1032`)

## TC-128 (2026-12-20). U-v6-L1124

- **Kind:** G. IDs given by the audit to untagged calls
- **Row:** `docs/hypotheses-v6.md#added-2026-11-26-after-chuds-1055-cst-message-the-seed-band-test-v6dt-on-r660s-shared-seeds#U-v6-L1124`
- **Statement:** "v6dt wins at most 3."
- **Why:** The record names this call by position only. The ID (`U-<file>-L<line>`, the statement's line) is the ledger's, not the record's; the committed text is unchanged.
- **Ledger rows:** 1 (`docs/hypotheses-v6.md#added-2026-11-26-after-chuds-1055-cst-message-the-seed-band-test-v6dt-on-r660s-shared-seeds#U-v6-L1124`)

## TC-129 (2026-12-20). U-v6-L1211

- **Kind:** G. IDs given by the audit to untagged calls
- **Row:** `docs/hypotheses-v6.md#added-2026-11-27-after-chuds-1358-cst-message-issue-138-found-blackboard-reads-the-hand-on-screen-fix-registered#U-v6-L1211`
- **Statement:** "Claude's prediction (made here, before the sweep finishes): differences only on boards holding Blackboard; cache = fresh everywhere with the fix."
- **Why:** The record names this call by position only. The ID (`U-<file>-L<line>`, the statement's line) is the ledger's, not the record's; the committed text is unchanged.
- **Ledger rows:** 1 (`docs/hypotheses-v6.md#added-2026-11-27-after-chuds-1358-cst-message-issue-138-found-blackboard-reads-the-hand-on-screen-fix-registered#U-v6-L1211`)

## TC-130 (2026-12-20). U-v6-L1301

- **Kind:** G. IDs given by the audit to untagged calls
- **Row:** `docs/hypotheses-v6.md#added-2026-11-27-after-chuds-1456-cst-message-money-earned-in-one-valued-play-leaked-into-the-next-fix-registered#U-v6-L1301`
- **Statement:** "With the fix: the audit's 3 misses are exact; the full audit (150 x 12, same seeds) has 0 unlabeled misses: 75%"
- **Why:** The record names this call by position only. The ID (`U-<file>-L<line>`, the statement's line) is the ledger's, not the record's; the committed text is unchanged.
- **Ledger rows:** 1 (`docs/hypotheses-v6.md#added-2026-11-27-after-chuds-1456-cst-message-money-earned-in-one-valued-play-leaked-into-the-next-fix-registered#U-v6-L1301`)

## TC-131 (2026-12-20). U-v6-L1302

- **Kind:** G. IDs given by the audit to untagged calls
- **Row:** `docs/hypotheses-v6.md#added-2026-11-27-after-chuds-1456-cst-message-money-earned-in-one-valued-play-leaked-into-the-next-fix-registered#U-v6-L1302.1`
- **Statement:** "Bull and Bootstraps at 60 trials each: all exact: 80%."
- **Why:** The record names this call by position only. The ID (`U-<file>-L<line>`, the statement's line) is the ledger's, not the record's; the committed text is unchanged.
- **Ledger rows:** 1 (`docs/hypotheses-v6.md#added-2026-11-27-after-chuds-1456-cst-message-money-earned-in-one-valued-play-leaked-into-the-next-fix-registered#U-v6-L1302.1`)

## TC-132 (2026-12-20). U-v6-L1302

- **Kind:** G. IDs given by the audit to untagged calls
- **Row:** `docs/hypotheses-v6.md#added-2026-11-27-after-chuds-1456-cst-message-money-earned-in-one-valued-play-leaked-into-the-next-fix-registered#U-v6-L1302.2`
- **Statement:** "`v4_phi_check`, `v5_play_check` still ALL PASS."
- **Why:** The record names this call by position only. The ID (`U-<file>-L<line>`, the statement's line) is the ledger's, not the record's; the committed text is unchanged.
- **Ledger rows:** 1 (`docs/hypotheses-v6.md#added-2026-11-27-after-chuds-1456-cst-message-money-earned-in-one-valued-play-leaked-into-the-next-fix-registered#U-v6-L1302.2`)

## TC-133 (2026-12-20). U-v7-L547

- **Kind:** G. IDs given by the audit to untagged calls
- **Row:** `docs/hypotheses-v7.md#added-2026-12-14-after-chuds-1602-cst-message-two-player-moves-for-a-save-registered-before-their-code#U-v7-L547`
- **Statement:** "both checks pass on their first run on chud's machine."
- **Why:** The record names this call by position only. The ID (`U-<file>-L<line>`, the statement's line) is the ledger's, not the record's; the committed text is unchanged.
- **Ledger rows:** 1 (`docs/hypotheses-v7.md#added-2026-12-14-after-chuds-1602-cst-message-two-player-moves-for-a-save-registered-before-their-code#U-v7-L547`)

## TC-134 (2026-12-20). U-cplusplus-L7

- **Kind:** G. IDs given by the audit to untagged calls
- **Row:** `docs/hypotheses-cplusplus.md#added-2026-12-17-after-chuds-1315-and-1324-cst-messages-two-algorithms-that-need-no-training-registered-before-their-code#U-cplusplus-L7`
- **Statement:** "chud's hypothesis (13:15): gains can be made in how many games it takes the bot to reach C++."
- **Why:** The record names this call by position only. The ID (`U-<file>-L<line>`, the statement's line) is the ledger's, not the record's; the committed text is unchanged.
- **Ledger rows:** 1 (`docs/hypotheses-cplusplus.md#added-2026-12-17-after-chuds-1315-and-1324-cst-messages-two-algorithms-that-need-no-training-registered-before-their-code#U-cplusplus-L7`)

## TC-135 (2026-12-20). U-v7-L1179

- **Kind:** G. IDs given by the audit to untagged calls
- **Row:** `docs/hypotheses-v7.md#added-2026-12-17-after-chuds-1629-cst-message-closing-and-opening-the-game-again-for-the-save-baseline-saves-stuck-without-ghost-committed-before-the-code#U-v7-L1179`
- **Statement:** "all three reach Completionist+; each needs one or two Red runs at White before Ghost opens (add7 wins about 74% at White); then about 34 Ghost runs, as on the o …"
- **Why:** The record names this call by position only. The ID (`U-<file>-L<line>`, the statement's line) is the ledger's, not the record's; the committed text is unchanged.
- **Ledger rows:** 1 (`docs/hypotheses-v7.md#added-2026-12-17-after-chuds-1629-cst-message-closing-and-opening-the-game-again-for-the-save-baseline-saves-stuck-without-ghost-committed-before-the-code#U-v7-L1179`)

## TC-136 (2026-12-20). U-v7-L1214

- **Kind:** G. IDs given by the audit to untagged calls
- **Row:** `docs/hypotheses-v7.md#added-2026-12-18-after-chuds-1015-cst-message-the-unlock-search-roadmap-step-5-part-1-practice-games-no-longer-carry-discoveries-from-one-to-the-next-committed-before-the-code#U-v7-L1214`
- **Statement:** "Claude's guess: a little noise, no tilt."
- **Why:** The record names this call by position only. The ID (`U-<file>-L<line>`, the statement's line) is the ledger's, not the record's; the committed text is unchanged.
- **Ledger rows:** 1 (`docs/hypotheses-v7.md#added-2026-12-18-after-chuds-1015-cst-message-the-unlock-search-roadmap-step-5-part-1-practice-games-no-longer-carry-discoveries-from-one-to-the-next-committed-before-the-code#U-v7-L1214`)

## TC-137 (2026-12-20). U-v7-L1245

- **Kind:** G. IDs given by the audit to untagged calls
- **Row:** `docs/hypotheses-v7.md#added-2026-12-18-after-chuds-1015-cst-message-the-unlock-search-part-2-the-feat-check-at-every-hand-committed-before-the-code#U-v7-L1245`
- **Statement:** "on the 12 base saves, Hit the Road, Seeing Double, Golden Ticket and Brainstorm unlock within the first 300 runs wherever they're locked."
- **Why:** The record names this call by position only. The ID (`U-<file>-L<line>`, the statement's line) is the ledger's, not the record's; the committed text is unchanged.
- **Ledger rows:** 1 (`docs/hypotheses-v7.md#added-2026-12-18-after-chuds-1015-cst-message-the-unlock-search-part-2-the-feat-check-at-every-hand-committed-before-the-code#U-v7-L1245`)

## TC-138 (2026-12-20). U-moe-L97: not counted

- **Kind:** H. Rows in the ledger that are not counted as calls
- **Row:** `docs/hypotheses-moe.md#added-2026-11-03-1700-cst-i-strategy-specialists-design-registered-before-any-specialist-exists#U-moe-L97`
- **Why:** design interview; "(chud to confirm)" whether to register it; closed_hypotheses.md lists it as never registered
- **Ledger rows:** 1 (`docs/hypotheses-moe.md#added-2026-11-03-1700-cst-i-strategy-specialists-design-registered-before-any-specialist-exists#U-moe-L97`)

## TC-139 (2026-12-20). U-moe2-L155: not counted

- **Kind:** H. Rows in the ledger that are not counted as calls
- **Row:** `docs/hypotheses-moe2.md#added-2026-11-05-1040-cst-full-house-not-learned-so-far-moe2-through-round-900#U-moe2-L155`
- **Why:** record: "Against the completion criterion, projected (not scored)"
- **Ledger rows:** 1 (`docs/hypotheses-moe2.md#added-2026-11-05-1040-cst-full-house-not-learned-so-far-moe2-through-round-900#U-moe2-L155`)

## TC-140 (2026-12-20). U-moe2-L156: not counted

- **Kind:** H. Rows in the ledger that are not counted as calls
- **Row:** `docs/hypotheses-moe2.md#added-2026-11-05-1040-cst-full-house-not-learned-so-far-moe2-through-round-900#U-moe2-L156`
- **Why:** record: "Against the completion criterion, projected (not scored)"
- **Ledger rows:** 1 (`docs/hypotheses-moe2.md#added-2026-11-05-1040-cst-full-house-not-learned-so-far-moe2-through-round-900#U-moe2-L156`)

## TC-141 (2026-12-20). U-moe2-L157: not counted

- **Kind:** H. Rows in the ledger that are not counted as calls
- **Row:** `docs/hypotheses-moe2.md#added-2026-11-05-1040-cst-full-house-not-learned-so-far-moe2-through-round-900#U-moe2-L157`
- **Why:** record: "Against the completion criterion, projected (not scored)"
- **Ledger rows:** 1 (`docs/hypotheses-moe2.md#added-2026-11-05-1040-cst-full-house-not-learned-so-far-moe2-through-round-900#U-moe2-L157`)

## TC-142 (2026-12-20). U-v4-L56: not counted

- **Kind:** H. Rows in the ledger that are not counted as calls
- **Row:** `docs/hypotheses-v4.md#added-2026-11-05-2301-cst-model-v4-registered-before-any-of-its-code-section-j#U-v4-L56`
- **Why:** build-order requirement (a check that must pass), no odds
- **Ledger rows:** 1 (`docs/hypotheses-v4.md#added-2026-11-05-2301-cst-model-v4-registered-before-any-of-its-code-section-j#U-v4-L56`)

## TC-143 (2026-12-20). U-general-L243: not counted

- **Kind:** H. Rows in the ledger that are not counted as calls
- **Row:** `docs/hypotheses-general.md#added-2026-11-09-1817-cst-the-full-house-venture-closed-and-the-bar-for-going-up-the-decks-and-stakes#U-general-L243`
- **Why:** record L245: "A decision rule, not a prediction."
- **Ledger rows:** 1 (`docs/hypotheses-general.md#added-2026-11-09-1817-cst-the-full-house-venture-closed-and-the-bar-for-going-up-the-decks-and-stakes#U-general-L243`)

## TC-144 (2026-12-20). U-v7-L1179: not counted

- **Kind:** H. Rows in the ledger that are not counted as calls
- **Row:** `docs/hypotheses-v7.md#added-2026-12-17-after-chuds-1629-cst-message-closing-and-opening-the-game-again-for-the-save-baseline-saves-stuck-without-ghost-committed-before-the-code#U-v7-L1179`
- **Why:** record: "Expected, not scored" (written after the form was fixed)
- **Ledger rows:** 1 (`docs/hypotheses-v7.md#added-2026-12-17-after-chuds-1629-cst-message-closing-and-opening-the-game-again-for-the-save-baseline-saves-stuck-without-ghost-committed-before-the-code#U-v7-L1179`)

## Entries by kind (2026-12-20)

- A. Results that are not in the record: 9
- B. Calls never graded: 38
- C. Calls superseded, replaced, withdrawn or closed before scoring: 33
- D. Results void as scored: both grades kept: 1
- E. Committed text edited in place (found in the git history): 11
- F. Registration details found by dating: 10
- G. IDs given by the audit to untagged calls: 35
- H. Rows in the ledger that are not counted as calls: 7
- In all: 144

## TC-145 (2026-12-21). Rehearsals could see the deck's real order: rehearsal-test, cplusplus-baseline, unlock-search

- **Kind:** a result's method found faulty after it was scored; grades kept (none of kinds A to H fits; the correction is a new section,
  nothing is edited)
- **Registered:** `docs/hypotheses-cplusplus.md`, "Added 2026-12-17, after chud's 13:15 and 13:24 CST messages: two algorithms that need
  no training" (algorithm 2: copies whose "random streams are dealt again from made-up seeds: a copy knows what a player knows"), with
  rehearsal-test (S1-S3) and cplusplus-baseline (C1-C6); `docs/hypotheses-v7.md`, the unlock search's parts 3 and 4 (2026-12-18).
- **What happened:** `H.redeal` (train/rehearse.py) dealt every random stream again but left the deck in its real order, so a copy drew
  the real hidden cards until the game next shuffled: 26 of 26 hand-dealing packs in shop copies, 217 of 217 discards in blind copies
  (2026-12-21, a cloud chat). The checks C2, U2 and B1 replaced the streams only. The runs' moves replay exactly; what is in doubt is
  that the choices used only what a player sees.
- **When:** found 2026-12-21; written up in `docs/hypotheses-cplusplus.md`, "Correction 2026-12-21: rehearsals could see the deck's real
  order", before the fix's code.
- **Effect:** rehearsal-test and cplusplus-baseline: the rehearsed arms only, where a copy of the last shop opens an Arcana or Spectral
  pack. unlock-search (not scored): part 3 where a copy draws before the next shuffle, part 4 fully. Grades as scored are kept.
- **Owed:** rehearsal-fair (rehearsal-test again with the fix, registered in the same file) and, if R1 or R2 misses, cplusplus-baseline's
  rehearsed arm played again before its 1.98 is used.
- **Ledger rows:** 9 (S1-S3 of rehearsal-test, C1-C6 of cplusplus-baseline)

## TC-146 (2026-12-22). The line for Jokerless changed from runs to hours after jokerless-temp's result

- **Kind:** a decision rule changed after its data was seen; grades kept (none of kinds A to H fits)
- **Registered:** `docs/hypotheses-v7.md`, the cplus3-finish design and jokerless-temp (2026-12-22): Jokerless is worth playing on the saves if the best
  arm wins at least 35 of 30,000, a 90% chance within 2,000 runs. The line was Claude's.
- **What happened:** The best arm won 7 (9,900 runs for 90%), under the line. chud then decided that the line is hours, not runs: 9,900 runs
  at 1.70 s are about 4.7 hours a save.
- **When:** 2026-12-22, after the result was committed and before any run of cplus3-resume.
- **Effect:** On what the saves do next only. T1 to T5 keep their grades. U1 to U5 (unlock-shop) stay ungraded: chud decided not to run it.
- **Ledger rows:** none yet (the ledger ends at jokerless-test)

## TC-147 (2026-12-22). Three decisions recorded as chud's alone were proposed by Claude and adopted by chud

- **Kind:** a correction of who did what; no grade, prediction or rule changes (none of kinds A to H fits)
- **Registered:** TC-146; `docs/hypotheses-v7.md`, the section of 2026-12-22 on the Jokerless limit (parts 1 and 2) and the registration of
  cplus3-resume; the `by` line of `experiments/cplus3-resume.toml`
- **What happened:** Those texts name chud as the one who decided (1) that the Jokerless limit is judged by hours, not runs, (2) that unlock-shop
  isn't run, and (3) cplus3-resume's settings. In the project chat that evening, after jokerless-temp's result and the timing, Claude proposed all
  three and wrote them as an instruction for chud to paste, with running unlock-shop named as the other choice. chud adopted the proposal and
  passed it on to Claude Code, which had no way to see where it came from. Read each as "proposed by Claude, adopted by chud".
- **When:** 2026-12-22, after chud objected to the note; written while cplus3-resume was starting, before any of its results were read.
- **Effect:** On the credit only. The limit still changed after its data was seen, as TC-146 says, and the first limit, in runs, was Claude's too. The
  form isn't edited, because its run has started.
- **Ledger rows:** none

## TC-148 (2026-12-24). challenge-loop and challenge-baseline: scored on the laptop, never written into the record

- **Kind:** A. Results that are not in the record
- **Registered:** `docs/hypotheses-v7.md`, "Added 2026-12-20, after chud's message (the challenge-loop task): challenge-loop, registered before its data"
  and "... challenge-baseline, registered before its data"; forms `experiments/challenge-loop.toml` and `experiments/challenge-baseline.toml`, both fixed
  at 16adf0f.
- **What happened:** Both ran on 2026-12-20 and `tools/experiment.py` scored them. challenge-loop: L1-L4 HIT, Brier 0.051 (669 runs, 0.715 h of play).
  challenge-baseline: B1, B2, B4-B8 HIT and B3 MISS (the best challenge was won at 80%, above add7's 74% at White), Brier 0.142 (1,000 runs,
  0.946 h). The results are in `~/balatro-work/experiments/<name>/` (report.md, result.json). The record has only a summary of each, as "Already seen"
  lines in the cplus3-save registration (2026-12-21); neither names B3's miss.
- **When:** found 2026-12-24, when the ledger was brought up to date.
- **Effect:** None on the grades, which the tool computed from the fixed forms. The ledger cites the laptop files for these rows until a results
  section exists.
- **Owed:** a dated results section for each, quoting report.md.
- **Ledger rows:** 12 (L1-L4 of challenge-loop, B1-B8 of challenge-baseline)

## TC-149 (2026-12-24). cplus3-save: stopped by chud, P1-P8 not scored

- **Kind:** B. Calls never graded
- **Registered:** `docs/hypotheses-v7.md`, "Added 2026-12-21, after chud's message (the cplus3-save task): cplus3-save, registered before its data"
  (P1-P7, form `experiments/cplus3-save.toml`) and the section of the smoke run the same day (P8, in the record only).
- **What happened:** chud stopped the run on 2026-12-22 after 9.2 h of play, with its play step unfinished (the form's state.json: play 9.21 h,
  not finished). The record: "Its P1 to P8 aren't scored from it: they were about the finished set." Its 12 saves went on under cplus3-finish.
- **Effect:** Eight calls ungraded, each counted as a call.
- **Ledger rows:** 8

## TC-150 (2026-12-24). cplus3-resume: the form's play step did not finish, R1-R6 not scored

- **Kind:** B. Calls never graded
- **Registered:** `docs/hypotheses-v7.md`, "Added 2026-12-22, after chud's message (the cplus3-finish task): cplus3-resume, registered before its
  data"; form `experiments/cplus3-resume.toml` (fixed 4d996a5cd0d6e806, commit 47252b0).
- **What happened:** The form's state.json (laptop) records checks and backup done, then the play step at 1.23 h, not finished, and no measure.
  The record has no result for R1-R6. The saves' later play (`saves/cplus3`, the copies behind the first C+++) is recorded in `docs/cplus3-first.md`,
  not as cplus3-resume's measure.
- **Effect:** Six calls ungraded. Their settings, recorded as chud's decision, were proposed by Claude and adopted by chud (TC-147).
- **Ledger rows:** 6

## TC-151 (2026-12-24). goal-programs: never run as a form, G1-G5 not scored

- **Kind:** B. Calls never graded
- **Registered:** `docs/hypotheses-cplusplus.md`, "Added 2026-12-22, after chud's messages (the cplus3-machine task, part 1): goal-programs,
  registered before its data"; form `experiments/goal-programs.toml`.
- **What happened:** The work folder has no `experiments/goal-programs/`, and the record has no result. The programs were tried on copies in the
  cloud before the form (its "Already seen") and then went into the C+++ list, whose order and turns were registered on 2026-12-23.
- **Effect:** Five calls ungraded.
- **Ledger rows:** 5

## TC-152 (2026-12-24). cplus3-list: the first L1-L3 replaced before any code; the second L1-L3 not run

- **Kind:** C. Calls superseded, replaced, withdrawn or closed before scoring
- **Registered:** `docs/hypotheses-cplusplus.md`, "Added 2026-12-23, after chud's messages (the cplus3-list task): C+++ as one list, ...",
  L1-L3; and "Added 2026-12-23, after chud's 13:43 and later messages (the cplus3-list task, second PR) ...", a second L1-L3 with the test
  `experiments/finisher-test.toml`.
- **What happened:** The second section "replaces what the first section of the task says on the reward, the practice lists, the run and the test",
  before any code: the first L1-L3 are withdrawn. v7xs-finisher, which the second L1-L3 were about, was stopped in its pre-flight checks and
  replaced by v7xs-stickers (2026-12-23 14:43); "finisher-test is not run."
- **Effect:** Three calls withdrawn, three ungraded.
- **Ledger rows:** 6

## TC-153 (2026-12-24). stickers-test: not run, S1-S2 not scored

- **Kind:** B. Calls never graded
- **Registered:** `docs/hypotheses-cplusplus.md`, "Added 2026-12-23, after chud's 14:43 message ...: v7xs-stickers, ..."; form
  `experiments/stickers-test.toml`.
- **What happened:** v7xs-stickers got worse and chud stopped it at round 77 of 200; the record: "stickers-test isn't run, so S1 and S2 are not
  scored."
- **Effect:** Two calls ungraded.
- **Ledger rows:** 2

## TC-154 (2026-12-24). last-shop: stopped at 6,345 pairs, P1-P3 not scored

- **Kind:** B. Calls never graded
- **Registered:** `docs/hypotheses-cplusplus.md`, "Added 2026-12-23, after chud's message (the last-shop task): ..."; form
  `experiments/last-shop.toml` (fixed f1aea19a3240558f, commit 350467d).
- **What happened:** The run stopped when chud restarted the laptop at 20:30 on 2026-12-23 (state.json: play 2.41 h, not finished). The record:
  "Not scored; its rule was replaced by win-counts and then priced." P1 and P2 had been changed by Claude from chud's task file before any code or
  data, when the test was narrowed to 10 or fewer open (recorded in the section).
- **Effect:** Three calls ungraded.
- **Ledger rows:** 3

## TC-155 (2026-12-24). win-counts: stopped by chud and graded on the pairs played; W3 graded as the form's opposite

- **Kind:** a test stopped before its own rule and graded on what was played; grades as the record gives them (none of kinds A to H fits)
- **Registered:** `docs/hypotheses-cplusplus.md`, "Added 2026-12-23, after chud's 18:41 message (the win-counts task): ..."; form
  `experiments/win-counts.toml` (commit 7f860ec).
- **What happened:** chud stopped it at 2,284 of the 84,621 pairs its sizing rule asked for. `experiment.py score` was never run; the results
  section computed the grades from `tools/counts_test.py` on the pairs played, and says its interval isn't corrected for stopping early. W3 was
  registered as "at most half: 40%"; the form takes only 50% and up, so it held the opposite at 60%. At most half came true (0.33).
- **Effect:** W1, W2 and W4 hit as recorded. The record's W3 is the form's, a miss; the ledger's row is the statement as registered, a hit at 0.4.
  The Brier score is 0.36 either way.
- **Ledger rows:** 4

## TC-156 (2026-12-24). fresh-003's P5: its condition never arose

- **Kind:** B. Calls never graded
- **Registered:** `docs/hypotheses-cplusplus.md`, "Added 2026-12-24, after chud's message (the priced task, before fresh-003): with only
  Legendaries open, look for The Soul, ...".
- **What happened:** P5 is decided by the runs that start with only Legendaries open. In fresh-003 no run did: the Legendaries were ticked
  before the rest ran out. The record: "not decided".
- **Effect:** One call ungraded.
- **Ledger rows:** 1

## TC-157 (2027-01-01). wins-profiles: the 14,693 kept routes published before P1 is graded

- **Kind:** a step done out of its registered order; no grade, prediction or rule changes (none of kinds A to H fits)
- **Registered:** `docs/hypotheses-cplusplus.md`, "Added 2027-01-01, the wins-profiles task": publish the kept routes in the same PR that
  grades P1 to P3.
- **What happened:** chud asked (2027-01-01 22:23 CST) for the confirmed seeds on the README. The 14,693 routes the replay kept (run.log
  20:07: 14,693 of 15,016, each replayed on the untouched game from its setup) were merged as replayed (`publish_wins.py --replayed`), with
  P3's 496 as everything-unlocked routes (P3 held, 496 of 496), 485 of them new. P1 stays ungraded until the 298 routes of chunks 049 and 061
  are replayed (`balatro-work/wins-profiles-finish/PROMPT.md`); those are published then.
- **Effect:** Seeds proven beatable 4,922 to 19,503. P1's grade doesn't depend on when the kept routes are published.
- **Ledger rows:** 0
