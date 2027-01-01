# Games simulated: the census

**About 2.5 million games (2,495,957), a lower bound**, counted on 2026-12-29 from the work folder on the training laptop (`balatro-work`),
the only machine that trained or played. The count is chud's question; the method and the count are Claude's, reviewed by chud.

| Where | Games | How counted |
|---|---|---|
| RL training | 1,152,716 | each run's `metrics.jsonl`, `games_total` at its last line |
| Evals during training | 226,004 | the same files' eval games |
| Recorded games with moves, outside training | 844,534 | every game line in the folder's `*.jsonl` files, deduplicated by seed, deck, stake, challenge and moves |
| Result-only records | 272,703 | game lines with a result and no moves |
| **Total** | **2,495,957** | |

**Left out, so it is a lower bound:** games played in cloud sandboxes, on the laptop's second drive, the rehearsal copies the bot plays
inside a decision, and every replay.

**Why it is reported.** C+++ took 4,935 runs (`docs/cplus3-judge.md`). That is how many games the finished bot needed on one save, not how
many the project played to get there. The two are reported together so the first isn't read as learning the game from 4,935 games.

**The badge** on the front page reads `badge.json` here. It changes when the census is run again; a tool that recounts the work folder and
writes this page and the badge is owed (the count above was made once, by hand-written queries in the project chat).
