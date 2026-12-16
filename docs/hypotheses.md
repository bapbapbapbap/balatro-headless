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
