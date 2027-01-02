# Changelog

Dates are YYYY-MM-DD. Everything before 2026-11-25 (tooling versions 0.1.0 to 0.13.x and the unreleased v4-v6 work)
is in the CHANGELOG at the tag `archive-2026-11-25` (`git show archive-2026-11-25:CHANGELOG.md`).

## 2027-01-01: wins-profiles-publish
### Added
- The 14,693 training wins played from a set profile and kept by the wins-profiles replay, published as replayed: 14,197 in
  `wins/setups/cplus2.routes.jsonl.gz`, and the 496 practice-lists wins as everything-unlocked routes in `wins/routes.jsonl`, since P3 held
  (485 new; no practice-lists setup file, as the wins-profiles task planned). Seeds proven beatable 4,922 to 19,503. The 298 routes of chunks 049 and 061 come with wins-profiles-finish (TC-157).
### Fixed
- `train/tally.py` names P3's chunks (`p3/`) as model v7xs-stickers.

## 2027-01-01: weights-archive
### Added
- The weights archive (a Zenodo record, built here, uploaded as a draft by `upload.sh` in chud's hands): every recorded result traced to the
  files it was measured on, and those files published. `tools/trace_table.py` (the trace table, `weights/archive/trace.csv`, one row per
  ledger line; its check writes `files.csv`), `tools/recompute.py` (389 numbers of the record recomputed from the per-game eval files, all
  matching; `recompute.csv`), `tools/build_archive.py` (the zips from `files.csv`, with the identifier check inside every exported `.pt`).
- The coverage rules: `weights/archive/COVERAGE.md` (v1, 40 of 242 covered), `COVERAGE-v2.md` (v2, 87), `COVERAGE-v2.1.md` (the evidence
  classes and "named, not evidential"; 87, the same split). `RECORD_README.md`, the archive's own README.
- `docs/hypotheses-v4b.md`: a dated note on the section that scored S1-S3: the `best.pt` it names was overwritten; what survives.
### Changed
- `train/export_weights.py`: keeps each tensor's dtype as the checkpoint holds it, removes any local path left in a string, takes a bare
  state dict's metadata from `--meta-from`, and checks against a local identifier list (`--identifiers`).
- `weights/README.md`, README, `docs/REPRODUCE.md` sections 4 and 5: the archive, its rules and counts, and the two commands.

## 2027-01-01: eval-ladder-commit
### Added
- `tools/eval_ladder.py` writes the code it ran: the header line gets `"code": {"commit", "dirty"}` (the repo's HEAD, and whether tracked
  files differed from it), and a resume under another commit or dirty state appends a `{"code", "resumed_after"}` line. Readers take only the
  lines with a seed, so earlier eval files and tools read as before. Eval files written before this name no commit, and none is filled in
  for them. Check: `tests/eval_ladder_code_check.py`.

## 2027-01-01: record-claims
### Changed
- README, llms.txt: the preregistration line no longer says every design and prediction came first; it points to the exceptions logged in
  `docs/transparent-changes.md` (TC-001 to TC-156). "Every move replays" now says it is the attempt's moves, not all 2.5 million games.
- README, AGENTS: the clean-room walk dated 2026-12-30/31 (when it ran), as llms.txt had it.
- CHANGELOG: entries for #217 to #228.

## 2027-01-01: llms-from-scratch (#228)
- `llms.txt` rewritten as an index, not a second README, each fact line cited.

## 2027-01-01: wins-profiles (#227)
### Added
- `wins/setups/`: the 15,016 training wins played from a set profile become routes replayed from that setup, keyed, stored and counted with it.

## 2027-01-01: readme-limits-match-paper (#226), readme-front-page-2027 (#225)
### Changed
- README front page: the claim beside the 2.5 M games, badges that match it, what 100% means, how to check it, a bests table.
- README Limits in line with the paper's section 10: two finished attempts, the 6.77% caveat, the game's own crash.

## 2027-01-01: wins-backlog (#223), wins-publish-backlog (#224), add7-wins (#222)
### Added
- `tools/wins_backlog.sh`, `tools/add7_wins.sh`: unpublished training wins and add7's 15-deck Gold eval wins to routes, replayed fast and
  untouched before publishing. Seeds proven beatable 1,504 to 4,922. wins/README's "fair play" claim corrected (leak A1).

## 2027-01-01: repo-fixup-2027-01 (#221), cleanroom (#220)
### Added
- The clean-room reproduction, registered before its guide (#220) and graded C1 to C10 (#221): L1 and L2 passed.
- `CITATION.cff`.
### Changed
- README Related work and the add7 system card credit arXiv 2610.39049 for `phase_split`, routed credit and the entropy schedule.
- LICENSE plain MIT so GitHub detects it; the note on Balatro's ownership moved to the README.

## 2026-12-29: turns-in-games (#218), record-current (#219)
### Changed
- `train/savelist.py`: the order's turns counted in games, not wall seconds; resume count; a fallback for `train/priced.py`'s StopIteration.
- Every page in line with judged-005 and the overnight replays (docs only).

## 2026-12-27: card-fixes (#217)
- `docs/system_card_add7.md`: three wording fixes from the sanity check.

## 2026-12-26: release-add7
### Added
- GitHub Release `add7-judged-005` (tag at 8437844, `cplus3-judge-v1.2`): `balatro-bot-add7.pt` and `balatro-bot-v7xs-jokerless.pt`, exported by
  `train/export_weights.py`, MIT, with SHA256SUMS. The teacher cited exactly (AnteZero v0.2.0: model SHA-256, simulator commit).
- `docs/system_card_add7.md`: the system card of judged-005's agent, the same as Cplus3 entry 003.
### Changed
- README, llms.txt, AGENTS, `weights/README.md`, `docs/REPRODUCE.md` section 4: the two networks are released; README's Limits name the step
  order's wall-second turns.

## 2026-12-26: cplus3-proven
- README, llms.txt, AGENTS: C+++ is proven by judged-005 (4,935 runs, self-judged, `verify` valid); its result is in `docs/cplus3-judge.md`, and E3 is graded in `docs/hypotheses-cplusplus.md`.

## 2026-12-25: judge v1.2
### Fixed
- `train/saves.py`: a run cut short in mid-run (the judge's journal) replays and records where its moves leave it. A judge stopped in a run went
  no further on restart (`KeyError: 'final'`), v1.1's fault 1.
- `tools/cplus3_judge.py`: the judge plays the untouched game and refuses `--fast` outside the checks. The game picks the art of three boxes
  (Charm Tag, Meteor Tag, the first Buffoon Pack) by unseeded `math.random`, right after particle and text draws on its frame clock. The stripped sim
  could tick the other box of the pair (v1.1's fault 2, a v1.1 `--fast` attempt's run 10). While an art box is open, a restart rebuilds the profile
  from run 1.
- `docs/cplus3-judge.md`: release v1.2, judged-004 stopped by chud (v1.1 `--fast` has fault 2, its log not verified), the resume claim corrected.
### Added
- `tests/cplus3_judge_check.py` J7 (kill in a run, restart, verify) and J8 (the art case, `tests/fixtures/judge_art_case.jsonl`, played by
  `tests/script_agent.py`); J5 also checks that `--fast` is refused.

## 2026-12-25: judged attempts
### Added
- `docs/cplus3-judge.md`, "Releases and judged attempts": the judge releases (`cplus3-judge-v1`, `cplus3-judge-v1.1` at 81252ee) and every
  attempt played through the judge, judged-001 to judged-004, with how each ended and why. Cplus3 v1.0 lists the releases and links the count.

## 2026-12-25: erratic-no-reroll
### Changed
- `train/goals.py`: the lock programs never give a run up at the deal, so Erratic Deck is no longer rerolled for a lucky deck (chud). `deal` is 0
  everywhere and the first-move check is gone. Seeing Double and Hit the Road buy, pick and use Strength, Death, Cryptid and The Moon
  (`CARD_MAKERS`, a `("card", (rank, suit))` target): a held card is used, or picked from a pack, where it adds the target or cards one Tarot from it.
  On a practice profile all five Erratic locks opened in 1 to 18 runs (2 copies each, 0 given up). judged-003 was stopped by chud for the reroll;
  judged-004 starts from a fresh profile.

## 2026-12-25: deal-sweep
### Fixed
- `harness/view.lua` `H.deal`: a slot keeps what is shown on it. A hand slot keeps its forced selection (Cerulean Bell) and highlight, and a
  discard-pile slot its discard mark, as every slot keeps its facing; the hand's highlighted list is rebuilt from the dealt hand, and undeal puts
  all of it back. judged-002 stopped on it (run 1630, c_xray_1, Cerulean Bell: the forced card left the hand in the deal, so a dealt world offered
  `play 2,8`). Same issue as acorn-deal, second instance.
- `train/rollout.py` `Decision.open`: with something hidden, every move whose base form isn't on the player's list (the real game's moves; from the
  judge's message in `train/agent_main.py`) is masked before the argmax, the ranking and the probabilities; no move left raises `NoMoveOffered`
  with the state. `base` also drops Death's copied card (`src`), as the judge's does.
### Added
- `tests/deal_sweep_check.py` (launch check `deal-sweep`), with judged-002's stopped state as a fixture, and `tests/deal_sweep.py`: replays
  judged attempts and compares every dealt world's move list with the real one at every decision with something hidden.

## 2026-12-25: acorn-deal
### Fixed
- `harness/view.lua` `H.deal`: a face-down joker is dealt only among face-down slots that show the same sell button and price (eternal, sell cost), as
  the game still shows them face down. judged-001 stopped on it (run 127, Amber Acorn: a dealt world offered the eternal Blueprint's sell).
  `tests/fairness_check.py`'s other world follows the same rule, and its D2 gives the turned jokers one sell price so they can still be moved. New check `tests/acorn_deal_check.py` (launch check `acorn-deal`), with
  judged-001's stopped state as a fixture.

## 2026-12-24: front page for C+++
### Changed
- `README.md` leads with C+++ (100% of the game on one save): fresh-003's 7,365 runs and 2.88 h by step, the first
  C+++ for comparison, its proof status (untouched replay pending), how the project got here, and limits that say the
  C+++ evidence isn't public yet. The v6g per-deck table moved off the front page (it stays in `gold/README.md`).
  Related work leads with AnteZero, add7's teacher.
- `llms.txt` and `AGENTS.md` ("Now"): C+++ is reached; the saves not to write to; tonight's replays.
- `weights/README.md`: v6g is the latest released policy, not the current best; add7 and v7xs-jokerless not released yet.
- `README.md` credits: who did what points to the ledger (`docs/ledger.md`), which records each role per prediction.
- `docs/REPRODUCE.md`: the C+++ saves and v7xs-jokerless in the evidence table (not yet published), and the replay
  command for each C+++ claim.
### Fixed
- `docs/hypotheses.md`: index rows for the three 2026-12-24 sections of `docs/hypotheses-cplusplus.md` (PR #201 left
  them out, so `tools/check_repo.py` failed on main).
### Not covered here
- What happened between 2026-12-20 and 2026-12-24 (the C+++ list, lock-turns, priced, the fresh saves) is in the record,
  `docs/hypotheses-cplusplus.md`; it isn't summarized in this log yet.

## 2026-12-20: audit, part 1 (structure)
### Added
- `docs/decisions/`: decision records 0001-0004 (MADR): the 11-25 cleanup, one archive, where each thing lives, the
  ledger. All four accepted by chud.
### Changed
- The record is back on main: 11 hypotheses files and `docs/closed_hypotheses.md`, byte-identical to
  `archive-2026-11-25`; rows and a dated section in `docs/hypotheses.md` (nothing above it edited).
- `ARCHIVE.md` is the one index of everything past: run tags for v6gd and the v7 runs (created from chud's clone), the
  `archive-branch-*` tags by name, releases, and the work folder's `archive/`.
- `docs/REPRODUCE.md` is the one guide: setup, the evidence and whether it is published, one command per claimed result.
  The reproduce READMEs link to it for setup.
- `AGENTS.md`, `README.md`, `llms.txt`, `docs/proof.md`: add7 and the saves are current; v6g is the earlier lineage.
- No username or local path outside the committed record, data and configs that ran: the work folder is `~/balatro-work`
  (a link made once in setup). `tools/check_repo.py` fails on one.
- Not touched: `docs/hypotheses-v7.md`, `train/rehearse.py` (the unl-001 fix is open).

## 2026-11-25 (later): front page
### Changed
- README cut to two screens: the claim, how to replay a win, one results table, limits, related work, links. Its
  layout follows the front pages of AnteZero and Atol8/balatro-ai. The harness checks moved to `docs/REPRODUCE.md`.
- The long tally now lives only in `wins/README.md`; the front page keeps the badges (`train/tally.py` writes the
  README block only if the README has the markers).
- Related work dated: AnteZero v0.1.0 (2026-11-12, Red/White only, 1-2% Gold on six decks) and v0.2.0 (2026-11-20);
  correction section in `docs/hypotheses-v6.md`; system card limits updated.

## 2026-11-25: cleanup to the current lineage
### Changed
- Main now holds only what the current policy (v6g best.pt, round 660) needs: the harness, the trainer, the teacher
  bridge (`reproduce/balatro_lab/`), runs v6e, v6dt, v6g, the Gold evaluation and the record of beaten seeds.
  Every earlier run's code, configs, docs, registrations and released weights are at tags (`ARCHIVE.md`).
- Merged: branch `v6-win-attempts` (v5-v6 code and record, eval at any deck and stake, win attempts, the skip test),
  PR #130 (Gold wins: Green, Abandoned, Yellow, Ghost), PR #131 (BalatroBench comparison).
- README, `llms.txt`, `AGENTS.md`, `ARCHIVE.md`, the run index and the hypotheses index rewritten for the current
  lineage; related work (Balatro Lab, AnteZero, Atol8/balatro-ai) cited in the README.
- `tools/balatro.ps1` defaults to run v6g.
### Added
- `gold/`: `verify_gold.py`, `gold_table.py`, `seed_pool.py` and their results (`gold/results/`).
- `docs/system_card_v6g.md`: the policy, its checks, what was learned, limits.
- `docs/hypotheses-v6.md`: the 15-deck Gold results, verification and seed sharing (2026-11-25 section).
- `tools/archive_branches.sh`: creates the archive tags and, with `--delete`, removes merged branches (chud's clone).
