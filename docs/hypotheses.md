# Hypotheses (pre-registered)

Written 2026-11-01 ~20:25 CST, while the v1 overnight run was in progress and before its results
were known. The git commit that adds this file is the registration timestamp. Changes after this
point get a new dated section; nothing above it is edited.

Status of every item: **proposed**. Thresholds marked *(chud to confirm)* are drafts until he
confirms or changes them.

## Where the sections are

On 2026-11-09 the sections were moved, verbatim and in order, into one file per training run. On 2026-11-25 every
file but the current lineage's left main, unedited; they are at the tag `archive-2026-11-25` (`ARCHIVE.md`), with
this index as it stood. The file as it stood before the 2026-11-09 move is at
[commit e3778d0](https://github.com/bapbapbapbap/balatro-headless/blob/e3778d071534439425b2eca5eba2fff1b26002f1/docs/hypotheses.md).

New sections go at the end of the file they concern, dated, with a row added here. One page per run: [`runs/`](runs/README.md).

| File | Contents |
|---|---|
| [`hypotheses-reproduce.md`](hypotheses-reproduce.md) | Reproducing other bots (Balatro Lab, the teacher; AnteZero) |
| [`hypotheses-v6.md`](hypotheses-v6.md) | Model v6: taught by Balatro Lab's bot (v6e, v6dt), then our reward at Gold (v6g) |
| [`hypotheses-v7.md`](hypotheses-v7.md) | Model v7: a student of AnteZero's bot on the corrected harness; size pilot and deck generalization |
| [`hypotheses-cplusplus.md`](hypotheses-cplusplus.md) | Completionist++: a Gold win holding every joker, in the fewest games |

## Every section on main, in the order it was added

| Section | File |
|---|---|
| [Added 2026-11-14 ~15:55 CST: Balatro Lab, what is already measured, and two tests registered before they run](hypotheses-reproduce.md#added-2026-11-14-1555-cst-balatro-lab-what-is-already-measured-and-two-tests-registered-before-they-run) | reproduce |
| [Added 2026-11-14 ~16:15 CST: T1 withdrawn; T2 replaced by ranking test R; how v5 is chosen](hypotheses-reproduce.md#added-2026-11-14-1615-cst-t1-withdrawn-t2-replaced-by-ranking-test-r-how-v5-is-chosen) | reproduce |
| [Added 2026-11-14 ~16:50 CST: R's code, decided before R runs (two details beyond the 16:05 section); a time correction](hypotheses-reproduce.md#added-2026-11-14-1650-cst-rs-code-decided-before-r-runs-two-details-beyond-the-1605-section-a-time-correction) | reproduce |
| [Added 2026-11-14 16:24 CST: time correction](hypotheses-reproduce.md#added-2026-11-14-1624-cst-time-correction) | reproduce |
| [Added 2026-11-14, after chud's 16:48 CST message (the commit's time is the record): R's pre-flight, and jokers mirrored whole](hypotheses-reproduce.md#added-2026-11-14-after-chuds-1648-cst-message-the-commits-time-is-the-record-rs-pre-flight-and-jokers-mirrored-whole) | reproduce |
| [Added 2026-11-15, after chud's 09:56 CST message: R's result, scored](hypotheses-reproduce.md#added-2026-11-15-after-chuds-0956-cst-message-rs-result-scored) | reproduce |
| [Added 2026-11-16, after chud's 11:30 CST message: v6 registered before any of its code](hypotheses-v6.md#added-2026-11-16-after-chuds-1130-cst-message-v6-registered-before-any-of-its-code) | v6 |
| [Added 2026-11-16, after chud's 12:00 CST message: v6 cut down before any of its code](hypotheses-v6.md#added-2026-11-16-after-chuds-1200-cst-message-v6-cut-down-before-any-of-its-code) | v6 |
| [2026-11-16: stage 0 built; the bridge's checks in the cloud (before the data run)](hypotheses-v6.md#2026-11-16-stage-0-built-the-bridges-checks-in-the-cloud-before-the-data-run) | v6 |
| [Added 2026-11-18, after chud's 23:15 CST message: the data run's result, more teacher games, and stage 1 registered before its code](hypotheses-v6.md#added-2026-11-18-after-chuds-2315-cst-message-the-data-runs-result-more-teacher-games-and-stage-1-registered-before-its-code) | v6 |
| [Added 2026-11-19, after chud's 11:28 CST message: the second teacher run's result](hypotheses-v6.md#added-2026-11-19-after-chuds-1128-cst-message-the-second-teacher-runs-result) | v6 |
| [Added 2026-11-19, after chud's 11:42 CST message: where the teacher's ~4 points go (registered before the fix and the run)](hypotheses-v6.md#added-2026-11-19-after-chuds-1142-cst-message-where-the-teachers-4-points-go-registered-before-the-fix-and-the-run) | v6 |
| [Added 2026-11-19, after chud's 11:47 CST message: stage 1 code fix (GPU memory), no design change](hypotheses-v6.md#added-2026-11-19-after-chuds-1147-cst-message-stage-1-code-fix-gpu-memory-no-design-change) | v6 |
| [Added 2026-11-19: fix F1's first cloud check, and F1b (registered before its code)](hypotheses-v6.md#added-2026-11-19-fix-f1s-first-cloud-check-and-f1b-registered-before-its-code) | v6 |
| [Added 2026-11-19: F1 and F1b's cloud results so far, and measurement F1c (registered before it runs)](hypotheses-v6.md#added-2026-11-19-f1-and-f1bs-cloud-results-so-far-and-measurement-f1c-registered-before-it-runs) | v6 |
| [Added 2026-11-19: the cloud Bell reruns, stopped at 23 (the laptop's F1c will measure all 244)](hypotheses-v6.md#added-2026-11-19-the-cloud-bell-reruns-stopped-at-23-the-laptops-f1c-will-measure-all-244) | v6 |
| [Added 2026-11-19, after chud's 15:37 CST message: the roadmap after the pending laptop runs, test K, and stage 2's details (registered before their code)](hypotheses-v6.md#added-2026-11-19-after-chuds-1537-cst-message-the-roadmap-after-the-pending-laptop-runs-test-k-and-stage-2s-details-registered-before-their-code) | v6 |
| [Added 2026-11-19: test K and stage 2 built, checked in the cloud (no results)](hypotheses-v6.md#added-2026-11-19-test-k-and-stage-2-built-checked-in-the-cloud-no-results) | v6 |
| [Added 2026-11-20, after chud's 11:06 CST message: stage 1's result, the gap tests' results, and the rule](hypotheses-v6.md#added-2026-11-20-after-chuds-1106-cst-message-stage-1s-result-the-gap-tests-results-and-the-rule) | v6 |
| [Added 2026-11-20, after chud's 12:38 CST message: the new direction, step 0's findings, and step 1 registered before its code](hypotheses-v6.md#added-2026-11-20-after-chuds-1238-cst-message-the-new-direction-step-0s-findings-and-step-1-registered-before-its-code) | v6 |
| [Added 2026-11-20, after chud's 15:13 CST message: step 1 scored, the delivery score, the single-card finding, and more teacher games registered before they run](hypotheses-v6.md#added-2026-11-20-after-chuds-1513-cst-message-step-1-scored-the-delivery-score-the-single-card-finding-and-more-teacher-games-registered-before-they-run) | v6 |
| [Added 2026-11-21, after chud's 09:38 CST message: the third teacher run's result, and step 2 (the student on 3,600 games) registered before its code](hypotheses-v6.md#added-2026-11-21-after-chuds-0938-cst-message-the-third-teacher-runs-result-and-step-2-the-student-on-3600-games-registered-before-its-code) | v6 |
| [Added 2026-11-21, after chud's 16:09 CST message: step 2 scored; the round-margin input and a fourth teacher run registered before their code and data](hypotheses-v6.md#added-2026-11-21-after-chuds-1609-cst-message-step-2-scored-the-round-margin-input-and-a-fourth-teacher-run-registered-before-their-code-and-data) | v6 |
| [Added 2026-11-21, after chud's 23:42 CST message: the score check, causal confusion, and three tests registered before their code (the game-rule constraint, the teacher on the student's death rounds, DAgger re-registered)](hypotheses-v6.md#added-2026-11-21-after-chuds-2342-cst-message-the-score-check-causal-confusion-and-three-tests-registered-before-their-code-the-game-rule-constraint-the-teacher-on-the-students-death-rounds-dagger-re-registered) | v6 |
| [Added 2026-11-22, after chud's 23:42 CST message (11-21): tests G and T scored](hypotheses-v6.md#added-2026-11-22-after-chuds-2342-cst-message-11-21-tests-g-and-t-scored) | v6 |
| [Added 2026-11-22, after chud's 09:45 CST message: teacher run 4 scored](hypotheses-v6.md#added-2026-11-22-after-chuds-0945-cst-message-teacher-run-4-scored) | v6 |
| [Added 2026-11-22, after chud's 18:03 CST message: DAgger round 1 and its twin scored](hypotheses-v6.md#added-2026-11-22-after-chuds-1803-cst-message-dagger-round-1-and-its-twin-scored) | v6 |
| [Added 2026-11-22, after chud's 18:10 CST message: the student at Gold, registered before it runs](hypotheses-v6.md#added-2026-11-22-after-chuds-1810-cst-message-the-student-at-gold-registered-before-it-runs) | v6 |
| [Added 2026-11-22, after chud's 18:18 CST message: test S scored](hypotheses-v6.md#added-2026-11-22-after-chuds-1818-cst-message-test-s-scored) | v6 |
| [Added 2026-11-22, after chud's 18:26 CST message: fix F2 built, and the teacher on the eval seeds at any stake](hypotheses-v6.md#added-2026-11-22-after-chuds-1826-cst-message-fix-f2-built-and-the-teacher-on-the-eval-seeds-at-any-stake) | v6 |
| [Added 2026-11-22, after chud's 19:15 CST message: test X, the student kept off stickered jokers (registered before its code)](hypotheses-v6.md#added-2026-11-22-after-chuds-1915-cst-message-test-x-the-student-kept-off-stickered-jokers-registered-before-its-code) | v6 |
| [Added 2026-11-22: test X built (no results)](hypotheses-v6.md#added-2026-11-22-test-x-built-no-results) | v6 |
| [Added 2026-11-22, after chud's 19:26 CST message: test X scored](hypotheses-v6.md#added-2026-11-22-after-chuds-1926-cst-message-test-x-scored) | v6 |
| [Added 2026-11-22, after chud's 19:36 CST message: stage 3 at Gold (run v6g), registered before its code](hypotheses-v6.md#added-2026-11-22-after-chuds-1936-cst-message-stage-3-at-gold-run-v6g-registered-before-its-code) | v6 |
| [Added 2026-11-22, after chud's 23:12 CST message: chud's White-vs-Gold prediction, registered before its evals](hypotheses-v6.md#added-2026-11-22-after-chuds-2312-cst-message-chuds-white-vs-gold-prediction-registered-before-its-evals) | v6 |
| [Added 2026-11-23, after chud's 11:06 CST message: v6g stopped by hand at round 731, before its evals](hypotheses-v6.md#added-2026-11-23-after-chuds-1106-cst-message-v6g-stopped-by-hand-at-round-731-before-its-evals) | v6 |
| [Added 2026-11-23, after chud's 11:39 CST message: v6g scored at temperature 0 (G4, G5, G7, chud's prediction)](hypotheses-v6.md#added-2026-11-23-after-chuds-1139-cst-message-v6g-scored-at-temperature-0-g4-g5-g7-chuds-prediction) | v6 |
| [Added 2026-11-23, after chud's 11:50 CST message: the skip test, registered before its code ran](hypotheses-v6.md#added-2026-11-23-after-chuds-1150-cst-message-the-skip-test-registered-before-its-code-ran) | v6 |
| [Added 2026-11-23, after chud's 12:21 CST message: the skip test scored](hypotheses-v6.md#added-2026-11-23-after-chuds-1221-cst-message-the-skip-test-scored) | v6 |
| [Added 2026-11-23, after chud's 12:24 CST message: v6g on Blue Deck at Gold, zero-shot, registered before it runs](hypotheses-v6.md#added-2026-11-23-after-chuds-1224-cst-message-v6g-on-blue-deck-at-gold-zero-shot-registered-before-it-runs) | v6 |
| [Added 2026-11-23, after chud's 13:02 CST message: v6g on Blue Deck at Gold scored (B1, B2)](hypotheses-v6.md#added-2026-11-23-after-chuds-1302-cst-message-v6g-on-blue-deck-at-gold-scored-b1-b2) | v6 |
| [Added 2026-11-23, after chud's 13:16 CST message: the six Blue Deck Gold routes replay](hypotheses-v6.md#added-2026-11-23-after-chuds-1316-cst-message-the-six-blue-deck-gold-routes-replay) | v6 |
| [Added 2026-11-25, after chud's 22:00 CST message: v6g at Gold on all 15 decks, verification, seed sharing (results)](hypotheses-v6.md#added-2026-11-25-after-chuds-2200-cst-message-v6g-at-gold-on-all-15-decks-verification-seed-sharing-results) | v6 |
| [Added 2026-11-25, after chud's 22:31 CST message: correction to the prior-art paragraph of the 22:00 section](hypotheses-v6.md#added-2026-11-25-after-chuds-2231-cst-message-correction-to-the-prior-art-paragraph-of-the-2200-section) | v6 |
| [Added 2026-11-25, after chud's 23:23 CST message: v6gd, v6g with the deck mixed, registered before it runs](hypotheses-v6.md#added-2026-11-25-after-chuds-2323-cst-message-v6gd-v6g-with-the-deck-mixed-registered-before-it-runs) | v6 |
| [Added 2026-11-26, after chud's 10:55 CST message: v6gd's pre-flight, a phi_build cache gap, v6gd unchanged](hypotheses-v6.md#added-2026-11-26-after-chuds-1055-cst-message-v6gds-pre-flight-a-phi_build-cache-gap-v6gd-unchanged) | v6 |
| [Added 2026-11-26, after chud's 10:55 CST message: the seed band test (v6dt on r660's shared seeds)](hypotheses-v6.md#added-2026-11-26-after-chuds-1055-cst-message-the-seed-band-test-v6dt-on-r660s-shared-seeds) | v6 |
| [Added 2026-11-27, after chud's 13:52 CST message: v6gd scored against v6g: the Red specialist wins](hypotheses-v6.md#added-2026-11-27-after-chuds-1352-cst-message-v6gd-scored-against-v6g-the-red-specialist-wins) | v6 |
| [Added 2026-11-27, after chud's 13:58 CST message: issue #138 found (Blackboard reads the hand on screen), fix registered](hypotheses-v6.md#added-2026-11-27-after-chuds-1358-cst-message-issue-138-found-blackboard-reads-the-hand-on-screen-fix-registered) | v6 |
| [Added 2026-11-27, after chud's 13:58 CST message: issue #138 measured, old code vs fixed](hypotheses-v6.md#added-2026-11-27-after-chuds-1358-cst-message-issue-138-measured-old-code-vs-fixed) | v6 |
| [Added 2026-11-27, after chud's 14:56 CST message: per-joker scoring audit, registered before its full run](hypotheses-v6.md#added-2026-11-27-after-chuds-1456-cst-message-per-joker-scoring-audit-registered-before-its-full-run) | v6 |
| [Added 2026-11-27, after chud's 14:56 CST message: per-joker audit, first full run](hypotheses-v6.md#added-2026-11-27-after-chuds-1456-cst-message-per-joker-audit-first-full-run) | v6 |
| [Added 2026-11-27, after chud's 14:56 CST message: money earned in one valued play leaked into the next (fix registered)](hypotheses-v6.md#added-2026-11-27-after-chuds-1456-cst-message-money-earned-in-one-valued-play-leaked-into-the-next-fix-registered) | v6 |
| [Added 2026-11-27, after chud's 14:56 CST message: the dollar_buffer fix, results](hypotheses-v6.md#added-2026-11-27-after-chuds-1456-cst-message-the-dollar_buffer-fix-results) | v6 |
| [Added 2026-11-27, after chud's 15:40 CST message: the jokers' before step in score(), registered before its code](hypotheses-v6.md#added-2026-11-27-after-chuds-1540-cst-message-the-jokers-before-step-in-score-registered-before-its-code) | v6 |
| [Added 2026-11-27, after chud's 15:40 CST message: correction to the before-step section: play values only](hypotheses-v6.md#added-2026-11-27-after-chuds-1540-cst-message-correction-to-the-before-step-section-play-values-only) | v6 |
| [Added 2026-11-27, after chud's 15:40 CST message: the before step, results](hypotheses-v6.md#added-2026-11-27-after-chuds-1540-cst-message-the-before-step-results) | v6 |
| [Added 2026-11-27, after chud's 15:40 CST message: phi_build's growth projection vs the bot's own games, registered](hypotheses-v6.md#added-2026-11-27-after-chuds-1540-cst-message-phi_builds-growth-projection-vs-the-bots-own-games-registered) | v6 |
| [Added 2026-11-27, after chud's 15:40 CST message: phi_build's growth projection, results](hypotheses-v6.md#added-2026-11-27-after-chuds-1540-cst-message-phi_builds-growth-projection-results) | v6 |
| [Added 2026-11-27, after chud's 20:14 CST message: encoding 4, the blinds as the player sees them (bug, registered)](hypotheses-v6.md#added-2026-11-27-after-chuds-2014-cst-message-encoding-4-the-blinds-as-the-player-sees-them-bug-registered) | v6 |
| [Added 2026-11-27, after chud's 20:14 CST message: encoding 4, check results](hypotheses-v6.md#added-2026-11-27-after-chuds-2014-cst-message-encoding-4-check-results) | v6 |
| [Added 2026-11-27, after chud's 20:57 CST message (the commit's time is the record): AnteZero's simulator, what is already measured, and tests Z1-Z2 registered before their code](hypotheses-reproduce.md#added-2026-11-27-after-chuds-2057-cst-message-the-commits-time-is-the-record-antezeros-simulator-what-is-already-measured-and-tests-z1-z2-registered-before-their-code) | reproduce |
| [Added 2026-11-27, after chud's 20:57 CST message (the commit's time is the record): Z3, AnteZero's bot on the game's code, registered before its code](hypotheses-reproduce.md#added-2026-11-27-after-chuds-2057-cst-message-the-commits-time-is-the-record-z3-antezeros-bot-on-the-games-code-registered-before-its-code) | reproduce |
| [Added 2026-11-27, after chud's 20:57 CST message (the commit's time is the record): Z1-Z3 results, scored; Z0 still to run](hypotheses-reproduce.md#added-2026-11-27-after-chuds-2057-cst-message-the-commits-time-is-the-record-z1-z3-results-scored-z0-still-to-run) | reproduce |
| [Added 2026-11-27, after chud's 22:17 CST message: correction to the Z3 seed caveat](hypotheses-reproduce.md#added-2026-11-27-after-chuds-2217-cst-message-correction-to-the-z3-seed-caveat) | reproduce |
| [Added 2026-11-27, after chud's 22:32 CST message (the commit's time is the record): AnteZero as teacher, stage 0 (the data), registered before its code](hypotheses-reproduce.md#added-2026-11-27-after-chuds-2232-cst-message-the-commits-time-is-the-record-antezero-as-teacher-stage-0-the-data-registered-before-its-code) | reproduce |
| [Added 2026-11-27, after chud's 22:32 CST message (the commit's time is the record): AnteZero teacher, stage 0 checks, scored](hypotheses-reproduce.md#added-2026-11-27-after-chuds-2232-cst-message-the-commits-time-is-the-record-antezero-teacher-stage-0-checks-scored) | reproduce |
| [Added 2026-12-01, after chud's 16:49 CST message: phi_build's GROWTH options measured against each other, registered before its code](hypotheses-v6.md#added-2026-12-01-after-chuds-1649-cst-message-phi_builds-growth-options-measured-against-each-other-registered-before-its-code) | v6 |
| [Added 2026-12-01, after chud's 18:35 CST message: phi_build's predictive validity, the before step and GROWTH, registered before its code](hypotheses-v6.md#added-2026-12-01-after-chuds-1835-cst-message-phi_builds-predictive-validity-the-before-step-and-growth-registered-before-its-code) | v6 |
| [Added 2026-12-01, after chud's 18:38 CST message: phi_build's GROWTH options, results](hypotheses-v6.md#added-2026-12-01-after-chuds-1838-cst-message-phi_builds-growth-options-results) | v6 |
| [Added 2026-12-02, after chud's 09:22 CST message: the v7 size pilot and the deck generalization test, registered before its code](hypotheses-v7.md#added-2026-12-02-after-chuds-0922-cst-message-the-v7-size-pilot-and-the-deck-generalization-test-registered-before-its-code) | v7 |
| [Results 2026-12-04 (size pilot), written after chud's 09:14 CST message](hypotheses-v7.md#results-2026-12-04-size-pilot-written-after-chuds-0914-cst-message) | v7 |
| [Results 2026-12-04 (deck generalization test), written after chud's 18:32 CST message](hypotheses-v7.md#results-2026-12-04-deck-generalization-test-written-after-chuds-1832-cst-message) | v7 |
| [Added 2026-12-05, after chud's 19:46 CST message: teacher recordings for the 7 flagged decks (data only), registered before its code](hypotheses-v7.md#added-2026-12-05-after-chuds-1946-cst-message-teacher-recordings-for-the-7-flagged-decks-data-only-registered-before-its-code) | v7 |
| [Results 2026-12-06 (teacher recordings, 7 decks), written after chud's 08:59 CST message](hypotheses-v7.md#results-2026-12-06-teacher-recordings-7-decks-written-after-chuds-0859-cst-message) | v7 |
| [Added 2026-12-06, after chud's 10:37 CST message: the 7-deck teacher data, with a control for extra passes, registered before its code](hypotheses-v7.md#added-2026-12-06-after-chuds-1037-cst-message-the-7-deck-teacher-data-with-a-control-for-extra-passes-registered-before-its-code) | v7 |
| [Results 2026-12-13 (the 7-deck data test), written after chud's 13:02 CST message](hypotheses-v7.md#results-2026-12-13-the-7-deck-data-test-written-after-chuds-1302-cst-message) | v7 |
| [Added 2026-12-13, after chud's 13:21 CST message: Completionist++ on one new save, registered before its code](hypotheses-v7.md#added-2026-12-13-after-chuds-1321-cst-message-completionist-on-one-new-save-registered-before-its-code) | v7 |
| [Added 2026-12-13, after chud's 13:29 CST message: phase 1's predictions from data, before the save is played](hypotheses-v7.md#added-2026-12-13-after-chuds-1329-cst-message-phase-1s-predictions-from-data-before-the-save-is-played) | v7 |
| [Results 2026-12-13 (Completionist++ save, phase 1), written after chud's 23:20 CST message](hypotheses-v7.md#results-2026-12-13-completionist-save-phase-1-written-after-chuds-2320-cst-message) | v7 |
| [Added 2026-12-13, after chud's 23:35 CST message: the save's profile, read and tested before phase 2, registered before its code](hypotheses-v7.md#added-2026-12-13-after-chuds-2335-cst-message-the-saves-profile-read-and-tested-before-phase-2-registered-before-its-code) | v7 |
| [Results 2026-12-14 (the save's profile, read and tested), written after chud's 10:46 CST message](hypotheses-v7.md#results-2026-12-14-the-saves-profile-read-and-tested-written-after-chuds-1046-cst-message) | v7 |
| [Added 2026-12-14, after chud's 11:21 CST message: the main menu, a save's missing step; attempt 2 registered before its code](hypotheses-v7.md#added-2026-12-14-after-chuds-1121-cst-message-the-main-menu-a-saves-missing-step-attempt-2-registered-before-its-code) | v7 |
| [Results 2026-12-14 (save attempt 2, with the main menu), written after chud's 14:54 CST message](hypotheses-v7.md#results-2026-12-14-save-attempt-2-with-the-main-menu-written-after-chuds-1454-cst-message) | v7 |
| [Added 2026-12-14, after chud's 16:02 CST message: two player moves for a save, registered before their code](hypotheses-v7.md#added-2026-12-14-after-chuds-1602-cst-message-two-player-moves-for-a-save-registered-before-their-code) | v7 |
| [Added 2026-12-14, after chud's 16:18 CST message: reading progress toward each locked joker (stage 2's first part), registered before its code](hypotheses-v7.md#added-2026-12-14-after-chuds-1618-cst-message-reading-progress-toward-each-locked-joker-stage-2s-first-part-registered-before-its-code) | v7 |
| [Results 2026-12-14 (save mode on the untouched game; the reach of `cplus2`), written after chud's 16:49 CST message](hypotheses-v7.md#results-2026-12-14-save-mode-on-the-untouched-game-the-reach-of-cplus2-written-after-chuds-1649-cst-message) | v7 |
| [Added 2026-12-14, after chud's 16:53 CST message: stage 2 practice (v7xs-unlock), registered before its code](hypotheses-v7.md#added-2026-12-14-after-chuds-1653-cst-message-stage-2-practice-v7xs-unlock-registered-before-its-code) | v7 |
| [Added 2026-12-15, after chud's 08:52 CST message: why v7xs-unlock's updates were cut short, and two fixes; registered before the test and the code](hypotheses-v7.md#added-2026-12-15-after-chuds-0852-cst-message-why-v7xs-unlocks-updates-were-cut-short-and-two-fixes-registered-before-the-test-and-the-code) | v7 |
| [Added 2026-12-15, after chud's 08:52 CST message: the stale-data test on the game (v7xs-fresh), registered before its config](hypotheses-v7.md#added-2026-12-15-after-chuds-0852-cst-message-the-stale-data-test-on-the-game-v7xs-fresh-registered-before-its-config) | v7 |
| [Results 2026-12-15: v7xs-unlock (U1-U3), and the stale-data toy (O1-O3), written after chud's 08:52 CST message](hypotheses-v7.md#results-2026-12-15-v7xs-unlock-u1-u3-and-the-stale-data-toy-o1-o3-written-after-chuds-0852-cst-message) | v7 |
| [Added 2026-12-15, after chud's 20:50 CST message: the jokers passed up in the ante 8 shops of won Gold games, registered before its code](hypotheses-v7.md#added-2026-12-15-after-chuds-2050-cst-message-the-jokers-passed-up-in-the-ante-8-shops-of-won-gold-games-registered-before-its-code) | v7 |
| [Results 2026-12-15: v7xs-fresh (G1-G2) and the no-legal-move probe, written after chud's 20:41 CST message](hypotheses-v7.md#results-2026-12-15-v7xs-fresh-g1-g2-and-the-no-legal-move-probe-written-after-chuds-2041-cst-message) | v7 |
| [Results 2026-12-15: the jokers passed up in the ante 8 shops (N1-N3), written after chud's 20:50 CST message](hypotheses-v7.md#results-2026-12-15-the-jokers-passed-up-in-the-ante-8-shops-n1-n3-written-after-chuds-2050-cst-message) | v7 |
| [Added 2026-12-15, after chud's 21:17 CST message: what makes PPO lose wins, two runs (v7xs-noent, v7xs-winonly), registered before their configs](hypotheses-v7.md#added-2026-12-15-after-chuds-2117-cst-message-what-makes-ppo-lose-wins-two-runs-v7xs-noent-v7xs-winonly-registered-before-their-configs) | v7 |
| [Added 2026-12-15, after chud's 21:17 CST message: seeing which jokers still need a Gold sticker, and a reward for the first one (phase 2's input and reward), registered before its code](hypotheses-v7.md#added-2026-12-15-after-chuds-2117-cst-message-seeing-which-jokers-still-need-a-gold-sticker-and-a-reward-for-the-first-one-phase-2s-input-and-reward-registered-before-its-code) | v7 |
| [Results 2026-12-16: v7xs-noent and v7xs-winonly (E1-E4), written after chud's 09:26 CST message](hypotheses-v7.md#results-2026-12-16-v7xs-noent-and-v7xs-winonly-e1-e4-written-after-chuds-0926-cst-message) | v7 |
| [Added 2026-12-16, after chud's 09:36 CST message: the Immolate dead end counts as a loss, and a one-off Lua error doesn't cost a round; committed before the code](hypotheses-v7.md#added-2026-12-16-after-chuds-0936-cst-message-the-immolate-dead-end-counts-as-a-loss-and-a-one-off-lua-error-doesnt-cost-a-round-committed-before-the-code) | v7 |
| [Added 2026-12-16, after chud's 12:03 CST message: unlock-run, registered before its data](hypotheses-v7.md#added-2026-12-16-after-chuds-1203-cst-message-unlock-run-registered-before-its-data) | v7 |
| [Added 2026-12-16, after chud's 13:20 and 13:21 CST messages: one template for the harness's what-ifs, and what the nil `G` crash shows; committed before the code](hypotheses-v7.md#added-2026-12-16-after-chuds-1320-and-1321-cst-messages-one-template-for-the-harnesss-what-ifs-and-what-the-nil-g-crash-shows-committed-before-the-code) | v7 |
| [Results 2026-12-16: the what-if template, and what is known about the nil `G` crash](hypotheses-v7.md#results-2026-12-16-the-what-if-template-and-what-is-known-about-the-nil-g-crash) | v7 |
| [Added 2026-12-16, after chud's 17:53 CST message: making the sim faster without changing a game; committed before the code](hypotheses-v7.md#added-2026-12-16-after-chuds-1753-cst-message-making-the-sim-faster-without-changing-a-game-committed-before-the-code) | v7 |
| [Results 2026-12-16: the sim is 2.5 times faster and plays the same games](hypotheses-v7.md#results-2026-12-16-the-sim-is-25-times-faster-and-plays-the-same-games) | v7 |
| [Added 2026-12-17, after chud's 12:29 CST message: save-baseline, registered before its data](hypotheses-v7.md#added-2026-12-17-after-chuds-1229-cst-message-save-baseline-registered-before-its-data) | v7 |
| [Added 2026-12-17, after chud's 13:15 and 13:24 CST messages: two algorithms that need no training, registered before their code](hypotheses-cplusplus.md#added-2026-12-17-after-chuds-1315-and-1324-cst-messages-two-algorithms-that-need-no-training-registered-before-their-code) | cplusplus |
| [Added 2026-12-17, after chud's 13:24 CST message: rehearsal-test, registered before its data](hypotheses-cplusplus.md#added-2026-12-17-after-chuds-1324-cst-message-rehearsal-test-registered-before-its-data) | cplusplus |
| [Added 2026-12-17, after chud's 16:29 CST message: closing and opening the game again, for the save-baseline saves stuck without Ghost; committed before the code](hypotheses-v7.md#added-2026-12-17-after-chuds-1629-cst-message-closing-and-opening-the-game-again-for-the-save-baseline-saves-stuck-without-ghost-committed-before-the-code) | v7 |
| [Results 2026-12-17: rehearsal-test (S1, S2, S3 all hit)](hypotheses-cplusplus.md#results-2026-12-17-rehearsal-test-s1-s2-s3-all-hit) | cplusplus |
| [Added 2026-12-17, after chud's 20:38 CST message: cplusplus-baseline, registered before its data](hypotheses-cplusplus.md#added-2026-12-17-after-chuds-2038-cst-message-cplusplus-baseline-registered-before-its-data) | cplusplus |
| [Added 2026-12-18, after chud's 10:15 CST message: the unlock search (roadmap step 5), part 1: practice games no longer carry discoveries from one to the next; committed before the code](hypotheses-v7.md#added-2026-12-18-after-chuds-1015-cst-message-the-unlock-search-roadmap-step-5-part-1-practice-games-no-longer-carry-discoveries-from-one-to-the-next-committed-before-the-code) | v7 |
| [Added 2026-12-18, after chud's 10:15 CST message: the unlock search, part 2: the feat check at every hand; committed before the code](hypotheses-v7.md#added-2026-12-18-after-chuds-1015-cst-message-the-unlock-search-part-2-the-feat-check-at-every-hand-committed-before-the-code) | v7 |
| [Added 2026-12-18, after chud's 10:15 CST message: the unlock search, part 3: rehearsing choices for unlocks; committed before the code](hypotheses-v7.md#added-2026-12-18-after-chuds-1015-cst-message-the-unlock-search-part-3-rehearsing-choices-for-unlocks-committed-before-the-code) | v7 |
| [Added 2026-12-18, after chud's 10:15 CST message: the unlock search, part 4: rehearsing a sale in the last boss; committed before the code](hypotheses-v7.md#added-2026-12-18-after-chuds-1015-cst-message-the-unlock-search-part-4-rehearsing-a-sale-in-the-last-boss-committed-before-the-code) | v7 |
| [Added 2026-12-18, after chud's 10:15 CST message: unlock-search, registered before its data](hypotheses-v7.md#added-2026-12-18-after-chuds-1015-cst-message-unlock-search-registered-before-its-data) | v7 |
| [Correction 2026-12-18 to part 3's checks, written before any data of the test](hypotheses-v7.md#correction-2026-12-18-to-part-3s-checks-written-before-any-data-of-the-test) | v7 |
| [Correction 2026-12-18 to unlock-search's registration, before its data](hypotheses-v7.md#correction-2026-12-18-to-unlock-searchs-registration-before-its-data) | v7 |

## Added 2026-12-20: the past runs' files return to main (decision record 0002)

On 2026-11-25 the files below left main with their runs' code. Decision record
[0002](decisions/0002-one-archive.md) (chud, 2026-12-20) holds that the record is never archived, so they are back,
byte-identical to the tag `archive-2026-11-25`. Their original commits stay in history, so commit order still shows each
prediction came before its data. Where each one ended (scored, void, closed, still open): [`closed_hypotheses.md`](closed_hypotheses.md).
The code they cite is at their runs' tags (`ARCHIVE.md`). Nothing above this section was edited.

| File | Contents |
|---|---|
| [`hypotheses-general.md`](hypotheses-general.md) | General: aims, the main experiment, corrections, standing decisions |
| [`hypotheses-v1.md`](hypotheses-v1.md) | Run v1 (model 0.1) |
| [`hypotheses-v2.md`](hypotheses-v2.md) | Run v2 (model 0.2) |
| [`hypotheses-v2b.md`](hypotheses-v2b.md) | Run v2b (models 0.3 and 1.0) |
| [`hypotheses-moe.md`](hypotheses-moe.md) | Run moe (first mixture of experts) |
| [`hypotheses-moe2.md`](hypotheses-moe2.md) | Run moe2 (moe2-pins0) |
| [`hypotheses-v3.md`](hypotheses-v3.md) | Model v3 (never trained) |
| [`hypotheses-v4.md`](hypotheses-v4.md) | Model v4 |
| [`hypotheses-v4b.md`](hypotheses-v4b.md) | Model v4b |
| [`hypotheses-v5.md`](hypotheses-v5.md) | Model v5 |

Their sections, in the order they were added (rows as the index had them on 2026-11-25):

| Section | File |
|---|---|
| [A. The v1 overnight run (Red Deck, White Stake, reward `blinds` + shaping, unmodded 1.0.1o)](hypotheses-v1.md#a-the-v1-overnight-run-red-deck-white-stake-reward-blinds--shaping-unmodded-101o) | v1 |
| [B. Shaping is speed, not values](hypotheses-general.md#b-shaping-is-speed-not-values) | general |
| [C. Isolating oughts (the main experiment)](hypotheses-general.md#c-isolating-oughts-the-main-experiment) | general |
| [D. Before the main training (what still has to be done)](hypotheses-general.md#d-before-the-main-training-what-still-has-to-be-done) | general |
| [Added 2026-11-01 ~20:30 CST](hypotheses-v1.md#added-2026-11-01-2030-cst) | v1 |
| [Added 2026-11-01 ~22:35 CST](hypotheses-v1.md#added-2026-11-01-2235-cst) | v1 |
| [Added 2026-11-02 ~10:35 CST: v2 vs v1 (registered before v2's RL phase has produced any result)](hypotheses-v2.md#added-2026-11-02-1035-cst-v2-vs-v1-registered-before-v2s-rl-phase-has-produced-any-result) | v2 |
| [Added 2026-11-02 ~11:05 CST: authorship, and v3 (registered before v3 exists)](hypotheses-v2.md#added-2026-11-02-1105-cst-authorship-and-v3-registered-before-v3-exists) | v2 |
| [Added 2026-11-02 ~18:25 CST: F1 result (v2 vs v1)](hypotheses-v2.md#added-2026-11-02-1825-cst-f1-result-v2-vs-v1) | v2 |
| [Added 2026-11-02 ~20:55 CST: H. v2b vs v2, solved rate (registered before the window opens)](hypotheses-v2b.md#added-2026-11-02-2055-cst-h-v2b-vs-v2-solved-rate-registered-before-the-window-opens) | v2b |
| [Added 2026-11-02 ~23:05 CST: the project's aims (stated by chud)](hypotheses-general.md#added-2026-11-02-2305-cst-the-projects-aims-stated-by-chud) | general |
| [Added 2026-11-03 ~12:45 CST: H result (v2b vs v2, solved rate)](hypotheses-v2b.md#added-2026-11-03-1245-cst-h-result-v2b-vs-v2-solved-rate) | v2b |
| [Added 2026-11-03 ~16:15 CST: R. Re-solve: model 1.0 on the published won seeds (registered after the run started, before any of its output was read)](hypotheses-v2b.md#added-2026-11-03-1615-cst-r-re-solve-model-10-on-the-published-won-seeds-registered-after-the-run-started-before-any-of-its-output-was-read) | v2b |
| [Added 2026-11-03 ~17:00 CST: I. Strategy specialists (design registered before any specialist exists)](hypotheses-moe.md#added-2026-11-03-1700-cst-i-strategy-specialists-design-registered-before-any-specialist-exists) | moe |
| [Added 2026-11-03 ~18:00 CST: roadmap, and what 100% completion means (stated by chud)](hypotheses-general.md#added-2026-11-03-1800-cst-roadmap-and-what-100-completion-means-stated-by-chud) | general |
| [Added 2026-11-03 ~20:15 CST: R result (re-solve by 1.0)](hypotheses-v2b.md#added-2026-11-03-2015-cst-r-result-re-solve-by-10) | v2b |
| [Added 2026-11-03 ~20:50 CST: correction: final-boss losses were counted as wins](hypotheses-general.md#added-2026-11-03-2050-cst-correction-final-boss-losses-were-counted-as-wins) | general |
| [Added 2026-11-03 ~21:35 CST: the MoE run started (section I)](hypotheses-moe.md#added-2026-11-03-2135-cst-the-moe-run-started-section-i) | moe |
| [Added 2026-11-04 ~13:40 CST: the first MoE run stopped; changes for the second (section I)](hypotheses-moe.md#added-2026-11-04-1340-cst-the-first-moe-run-stopped-changes-for-the-second-section-i) | moe |
| [Added 2026-11-04 ~13:35 CST: I2, Full House is one of the strongest experts (section I)](hypotheses-moe2.md#added-2026-11-04-1335-cst-i2-full-house-is-one-of-the-strongest-experts-section-i) | moe2 |
| [Added 2026-11-04 ~13:50 CST: review of the early Full House pin (for a critical reader)](hypotheses-moe2.md#added-2026-11-04-1350-cst-review-of-the-early-full-house-pin-for-a-critical-reader) | moe2 |
| [Added 2026-11-04 ~13:40 CST: completion criterion: the MoE has learned Full House](hypotheses-moe2.md#added-2026-11-04-1340-cst-completion-criterion-the-moe-has-learned-full-house) | moe2 |
| [Added 2026-11-05 ~10:40 CST: Full House not learned so far (moe2, through round 900)](hypotheses-moe2.md#added-2026-11-05-1040-cst-full-house-not-learned-so-far-moe2-through-round-900) | moe2 |
| [Added 2026-11-05 ~11:00 CST: J, the next mixture of experts (design draft; nothing registered)](hypotheses-moe2.md#added-2026-11-05-1100-cst-j-the-next-mixture-of-experts-design-draft-nothing-registered) | moe2 |
| [Added 2026-11-05 ~15:40 CST: moe2 at pins zero: results](hypotheses-moe2.md#added-2026-11-05-1540-cst-moe2-at-pins-zero-results) | moe2 |
| [Added 2026-11-05 ~15:45 CST: Claude's predictions for the first paired run (section J)](hypotheses-moe2.md#added-2026-11-05-1545-cst-claudes-predictions-for-the-first-paired-run-section-j) | moe2 |
| [Added 2026-11-05 ~15:45 CST: the first paired run's size (2,000 seeds), and its pilot](hypotheses-moe2.md#added-2026-11-05-1545-cst-the-first-paired-runs-size-2000-seeds-and-its-pilot) | moe2 |
| [Added 2026-11-05 ~21:10 CST: the first paired run, scored (section J)](hypotheses-moe2.md#added-2026-11-05-2110-cst-the-first-paired-run-scored-section-j) | moe2 |
| [Added 2026-11-05 ~21:15 CST: what moe2 says about aim 1 (chud's reading, with limits)](hypotheses-moe2.md#added-2026-11-05-2115-cst-what-moe2-says-about-aim-1-chuds-reading-with-limits) | moe2 |
| [Added 2026-11-05 ~21:19 CST: model v3, registered before any of its code exists (section J)](hypotheses-v3.md#added-2026-11-05-2119-cst-model-v3-registered-before-any-of-its-code-exists-section-j) | v3 |
| [Added 2026-11-05 ~23:01 CST: model v4, registered before any of its code (section J)](hypotheses-v4.md#added-2026-11-05-2301-cst-model-v4-registered-before-any-of-its-code-section-j) | v4 |
| [Added 2026-11-09 ~12:00 CST: v4 amended before any of its code (section J)](hypotheses-v4.md#added-2026-11-09-1200-cst-v4-amended-before-any-of-its-code-section-j) | v4 |
| [Added 2026-11-09 ~15:25 CST: model v4's definitions, fixed before any v4 training (section J)](hypotheses-v4.md#added-2026-11-09-1525-cst-model-v4s-definitions-fixed-before-any-v4-training-section-j) | v4 |
| [Added 2026-11-09 ~15:48 CST: W4b's compute target fixed, and Claude's odds after the measured costs (section J)](hypotheses-v4.md#added-2026-11-09-1548-cst-w4bs-compute-target-fixed-and-claudes-odds-after-the-measured-costs-section-j) | v4 |
| [Added 2026-11-09 ~18:17 CST: the Full House venture closed, and the bar for going up the decks and stakes](hypotheses-general.md#added-2026-11-09-1817-cst-the-full-house-venture-closed-and-the-bar-for-going-up-the-decks-and-stakes) | general |
| [Added 2026-11-09 ~18:30 CST: hypotheses that will never be scored as registered are closed](hypotheses-general.md#added-2026-11-09-1830-cst-hypotheses-that-will-never-be-scored-as-registered-are-closed) | general |
| [Added 2026-11-09 ~18:40 CST: the last three open settings, fixed](hypotheses-general.md#added-2026-11-09-1840-cst-the-last-three-open-settings-fixed) | general |
| [Added 2026-11-10 ~10:30 CST: why v4 stalled (diagnosis after the run, section J)](hypotheses-v4.md#added-2026-11-10-1030-cst-why-v4-stalled-diagnosis-after-the-run-section-j) | v4 |
| [Added 2026-11-10 ~10:30 CST: model v4b, registered before any of its code (section J)](hypotheses-v4b.md#added-2026-11-10-1030-cst-model-v4b-registered-before-any-of-its-code-section-j) | v4b |
| [Added 2026-11-11 ~09:25 CST: v4b stopped at round 280 on the sell stop; S1-S3 scored](hypotheses-v4b.md#added-2026-11-11-0925-cst-v4b-stopped-at-round-280-on-the-sell-stop-s1-s3-scored) | v4b |
| [Added 2026-11-11 ~09:25 CST: why v4b's shop network sold, and what it cost (diagnosis after the stop)](hypotheses-v4b.md#added-2026-11-11-0925-cst-why-v4bs-shop-network-sold-and-what-it-cost-diagnosis-after-the-stop) | v4b |
| [Added 2026-11-11 ~09:25 CST: v4b continues from round 280 with the sell stop off, registered before its config changes](hypotheses-v4b.md#added-2026-11-11-0925-cst-v4b-continues-from-round-280-with-the-sell-stop-off-registered-before-its-config-changes) | v4b |
| [Added 2026-11-11 ~09:30 CST: whose the 09:25 sections are](hypotheses-v4b.md#added-2026-11-11-0930-cst-whose-the-0925-sections-are) | v4b |
| [Added 2026-11-15, after chud's 09:56 CST message: v5 registered before any of its code](hypotheses-v5.md#added-2026-11-15-after-chuds-0956-cst-message-v5-registered-before-any-of-its-code) | v5 |
| [2026-11-15: implementation, checks and smoke (before launch)](hypotheses-v5.md#2026-11-15-implementation-checks-and-smoke-before-launch) | v5 |
| [2026-11-15: correction to the section above](hypotheses-v5.md#2026-11-15-correction-to-the-section-above) | v5 |
| [Added 2026-11-16, after chud's 11:19 CST message: v5 stopped by chud; V1-V3 and chud's prediction scored](hypotheses-v5.md#added-2026-11-16-after-chuds-1119-cst-message-v5-stopped-by-chud-v1-v3-and-chuds-prediction-scored) | v5 |
| [Added 2026-12-20, after chud's message: challenge runs past Completionist+ (toward C+++, C++ plus all 20 challenges); committed before the code](hypotheses-v7.md#added-2026-12-20-after-chuds-message-challenge-runs-past-completionist-toward-c-c-plus-all-20-challenges-committed-before-the-code) | v7 |
| [Added 2026-12-20, after chud's message (the challenge-loop task): challenge-loop, registered before its data](hypotheses-v7.md#added-2026-12-20-after-chuds-message-the-challenge-loop-task-challenge-loop-registered-before-its-data) | v7 |
| [Added 2026-12-20, after chud's message (the challenge-loop task): challenge-baseline, registered before its data](hypotheses-v7.md#added-2026-12-20-after-chuds-message-the-challenge-loop-task-challenge-baseline-registered-before-its-data) | v7 |
| [Added 2026-12-20, after chud's message (the v7xs-jokerless task): v7xs-jokerless, a run to make add7 win Jokerless, registered before its code and config](hypotheses-v7.md#added-2026-12-20-after-chuds-message-the-v7xs-jokerless-task-v7xs-jokerless-a-run-to-make-add7-win-jokerless-registered-before-its-code-and-config) | v7 |
| [Added 2026-12-20, after chud's message (the v7xs-jokerless task): jokerless-test, registered before its data](hypotheses-v7.md#added-2026-12-20-after-chuds-message-the-v7xs-jokerless-task-jokerless-test-registered-before-its-data) | v7 |
| [Correction 2026-12-21: rehearsals could see the deck's real order](hypotheses-cplusplus.md#correction-2026-12-21-rehearsals-could-see-the-decks-real-order) | cplusplus |
| [Added 2026-12-21, after chud's message (the jokerless-search task): rehearsal-fair, registered before its data](hypotheses-cplusplus.md#added-2026-12-21-after-chuds-message-the-jokerless-search-task-rehearsal-fair-registered-before-its-data) | cplusplus |
| [Results 2026-12-21: v7xs-jokerless and jokerless-test (J1 to J10 all hit; no Jokerless win in 1,000 games)](hypotheses-v7.md#results-2026-12-21-v7xs-jokerless-and-jokerless-test-j1-to-j10-all-hit-no-jokerless-win-in-1000-games) | v7 |
| [Added 2026-12-21, after chud's message (the jokerless-search task): the shop search on Jokerless, its design; committed before the code](hypotheses-v7.md#added-2026-12-21-after-chuds-message-the-jokerless-search-task-the-shop-search-on-jokerless-its-design-committed-before-the-code) | v7 |
| [Added 2026-12-21, after chud's message (the jokerless-search task): jokerless-search, registered before its data](hypotheses-v7.md#added-2026-12-21-after-chuds-message-the-jokerless-search-task-jokerless-search-registered-before-its-data) | v7 |
| [Added 2026-12-21 (the jokerless-search task): jokerless-search's horizon and number of games, from the timing, before its data](hypotheses-v7.md#added-2026-12-21-the-jokerless-search-task-jokerless-searchs-horizon-and-number-of-games-from-the-timing-before-its-data) | v7 |
| [Added 2026-12-21, after chud's message (the cplus3-save task): a C+++ attempt from the saves at C+ with every rehearsal fair, its design; committed before the code](hypotheses-v7.md#added-2026-12-21-after-chuds-message-the-cplus3-save-task-a-c-attempt-from-the-saves-at-c-with-every-rehearsal-fair-its-design-committed-before-the-code) | v7 |
| [Added 2026-12-21, after chud's message (the cplus3-save task): cplus3-save, registered before its data](hypotheses-v7.md#added-2026-12-21-after-chuds-message-the-cplus3-save-task-cplus3-save-registered-before-its-data) | v7 |
| [Added 2026-12-21 (the cplus3-save task): the unlock-rehearsal memory crash is the harness's action list, and its fix; committed before the code](hypotheses-v7.md#added-2026-12-21-the-cplus3-save-task-the-unlock-rehearsal-memory-crash-is-the-harnesss-action-list-and-its-fix-committed-before-the-code) | v7 |
| [Added 2026-12-21 (the cplus3-save task): the smoke run, jokerless-search's answer, the timing, N = 900 and the search on in Jokerless; committed before the run](hypotheses-v7.md#added-2026-12-21-the-cplus3-save-task-the-smoke-run-jokerless-searchs-answer-the-timing-n--900-and-the-search-on-in-jokerless-committed-before-the-run) | v7 |
| [Added 2026-12-22, after chud's message (the cplus3-finish task): cplus3-save stopped, and the parts already built connected for its 12 saves, with no new training: the design; committed before the code](hypotheses-v7.md#added-2026-12-22-after-chuds-message-the-cplus3-finish-task-cplus3-save-stopped-and-the-parts-already-built-connected-for-its-12-saves-with-no-new-training-the-design-committed-before-the-code) | v7 |
| [Added 2026-12-22, after chud's message (the cplus3-finish task): jokerless-temp, registered before its data](hypotheses-v7.md#added-2026-12-22-after-chuds-message-the-cplus3-finish-task-jokerless-temp-registered-before-its-data) | v7 |
| [Added 2026-12-22, after chud's message (the cplus3-finish task): unlock-shop, registered before its data](hypotheses-v7.md#added-2026-12-22-after-chuds-message-the-cplus3-finish-task-unlock-shop-registered-before-its-data) | v7 |
| [Added 2026-12-22 (the cplus3-finish task): jokerless-temp's result: 7, 6 and 5 wins in 30,000, too few for a save](hypotheses-v7.md#added-2026-12-22-the-cplus3-finish-task-jokerless-temps-result-7-6-and-5-wins-in-30000-too-few-for-a-save) | v7 |
| [Added 2026-12-22, after chud's message (the cplus3-finish task): the Jokerless limit judged by hours, not runs; unlock-shop not run; what the reach replays and the timing showed; committed before the resume's data](hypotheses-v7.md#added-2026-12-22-after-chuds-message-the-cplus3-finish-task-the-jokerless-limit-judged-by-hours-not-runs-unlock-shop-not-run-what-the-reach-replays-and-the-timing-showed-committed-before-the-resumes-data) | v7 |
| [Added 2026-12-22, after chud's message (the cplus3-finish task): cplus3-resume, registered before its data](hypotheses-v7.md#added-2026-12-22-after-chuds-message-the-cplus3-finish-task-cplus3-resume-registered-before-its-data) | v7 |
| [Added 2026-12-22, after chud's message (the cplus3-finish task): a correction of who decided the hours limit, unlock-shop and the resume's settings](hypotheses-v7.md#added-2026-12-22-after-chuds-message-the-cplus3-finish-task-a-correction-of-who-decided-the-hours-limit-unlock-shop-and-the-resumes-settings) | v7 |
| [Added 2026-12-22, after chud's messages (the cplus3-machine task): what C+++ is, and every goal compiled into an algorithm: the design](hypotheses-cplusplus.md#added-2026-12-22-after-chuds-messages-the-cplus3-machine-task-what-c-is-and-every-goal-compiled-into-an-algorithm-the-design) | cplusplus |
| [Added 2026-12-22, after chud's messages (the cplus3-machine task, part 1): the programs that were still words, decks chosen by computing, and the test's design](hypotheses-cplusplus.md#added-2026-12-22-after-chuds-messages-the-cplus3-machine-task-part-1-the-programs-that-were-still-words-decks-chosen-by-computing-and-the-tests-design) | cplusplus |
| [Added 2026-12-22, after chud's message (the cplus3-machine task, part 1: "u overcomplicating?"): the design above, cut down before its code](hypotheses-cplusplus.md#added-2026-12-22-after-chuds-message-the-cplus3-machine-task-part-1-u-overcomplicating-the-design-above-cut-down-before-its-code) | cplusplus |
| [Added 2026-12-22, after chud's messages (the cplus3-machine task, part 1): goal-programs, registered before its data](hypotheses-cplusplus.md#added-2026-12-22-after-chuds-messages-the-cplus3-machine-task-part-1-goal-programs-registered-before-its-data) | cplusplus |
| [Added 2026-12-23, after chud's messages (the cplus3-list task): C+++ as one list, a reward that wants the list done, and v7xs-finisher, registered before its code](hypotheses-cplusplus.md#added-2026-12-23-after-chuds-messages-the-cplus3-list-task-c-as-one-list-a-reward-that-wants-the-list-done-and-v7xs-finisher-registered-before-its-code) | cplusplus |
| [Added 2026-12-23, after chud's 13:36 message (the cplus3-list task, "hardcoding is fine if it's for the list. the ordering!"): the order of the list, registered before its code](hypotheses-cplusplus.md#added-2026-12-23-after-chuds-1336-message-the-cplus3-list-task-hardcoding-is-fine-if-its-for-the-list-the-ordering-the-order-of-the-list-registered-before-its-code) | cplusplus |
| [Added 2026-12-23, after chud's 13:39 message (the cplus3-list task): the order corrected before its code: when a step is done, and turns](hypotheses-cplusplus.md#added-2026-12-23-after-chuds-1339-message-the-cplus3-list-task-the-order-corrected-before-its-code-when-a-step-is-done-and-turns) | cplusplus |
| [Added 2026-12-23, before any training of v7xs-finisher: the critics start on the new reward's scale (Claude's, reviewed by chud)](hypotheses-cplusplus.md#added-2026-12-23-before-any-training-of-v7xs-finisher-the-critics-start-on-the-new-rewards-scale-claudes-reviewed-by-chud) | cplusplus |
| [Added 2026-12-23, after chud's 13:43 message ("gotta be nonarbitrary numbers"): the turns of the order from the record, registered before its code is committed](hypotheses-cplusplus.md#added-2026-12-23-after-chuds-1343-message-gotta-be-nonarbitrary-numbers-the-turns-of-the-order-from-the-record-registered-before-its-code-is-committed) | cplusplus |
| [Found 2026-12-23 while building the order: on the cplus3 saves, some runs labelled add7 were played by the Jokerless weights](hypotheses-cplusplus.md#found-2026-12-23-while-building-the-order-on-the-cplus3-saves-some-runs-labelled-add7-were-played-by-the-jokerless-weights) | cplusplus |
| [Added 2026-12-23, after chud's 13:43 and later messages (the cplus3-list task, second PR): the reward, practice lists, v7xs-finisher and its test, registered again before any of it is run](hypotheses-cplusplus.md#added-2026-12-23-after-chuds-1343-and-later-messages-the-cplus3-list-task-second-pr-the-reward-practice-lists-v7xs-finisher-and-its-test-registered-again-before-any-of-it-is-run) | cplusplus |
| [Added 2026-12-23, after chud's 14:43 message ("are you telling me I'm not running the right thing the right way?"): v7xs-stickers, the finisher's run started from add7, registered before its config](hypotheses-cplusplus.md#added-2026-12-23-after-chuds-1443-message-are-you-telling-me-im-not-running-the-right-thing-the-right-way-v7xs-stickers-the-finishers-run-started-from-add7-registered-before-its-config) | cplusplus |
| [Added 2026-12-23, before v7xs-stickers is launched: a trial of its settings, and the boxes to learn from corrected](hypotheses-cplusplus.md#added-2026-12-23-before-v7xs-stickers-is-launched-a-trial-of-its-settings-and-the-boxes-to-learn-from-corrected) | cplusplus |
