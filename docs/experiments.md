# Experiments: one form for every test

chud's idea (2026-12-16 13:02: fix the copied code, build what allows standardization, and let that become an empirical
template), designed by Claude, reviewed by chud. Design committed before its code.

**Why.** Until now each experiment came with a shell script, a report script and a hand-written section of its own. The
same parts were written again each time, results were measured in different ways, and nothing but care kept a
prediction from changing after its data.

**One experiment = one file,** `experiments/<name>.toml`:

| Part | What it holds |
|---|---|
| `question`, `why`, `by` | what is asked, what rides on it, whose idea |
| `registered` | the docs file its registration goes in |
| `seen` | what was already known when it was registered, so it isn't mistaken for a prediction |
| `checks` | pre-flight checks, by name, from `train/launch.py`'s `CHECKS` |
| `[[step]]` | the commands, in order; a finished step isn't run again after a restart |
| `[measure]` | one command that prints the results as JSON |
| `[baseline]` | the numbers to beat |
| `[[prediction]]` | a claim in words, the metric and the bound that decide it, and a confidence |

**One tool,** `tools/experiment.py`:

| Command | What it does |
|---|---|
| `new <name>` | a blank form from `experiments/TEMPLATE.toml` |
| `register <name> --after "chud's 12:03 CST message" --date 2026-12-16` | writes the registration into the docs file and the index, from the form |
| `run <name> --work <folder>` | checks, steps, measure, score; run it again to go on after a stop |
| `score <name> --work <folder>` | scores what has been measured |

**What it holds to**
1. A run starts only if the form is committed as it stands.
2. The predictions are fixed when the run starts. If they differ later, the tool stops and says so.
3. Every prediction is scored by its own metric and bound: HIT, MISS, or OPEN while the experiment isn't finished. A metric
   the results don't have is an error, not a MISS.
4. Confidence is scored too (Brier: the mean squared gap between confidence and outcome; always saying 50% gives 0.25).
   A prediction whose owner gave no confidence says `no_confidence = "why"` instead: it is scored HIT or MISS and left out of
   the Brier score (added 2026-12-18, for chud's prediction on the feats).
5. Every report gives **runs and hours** (chud, 2026-12-16): runs played, hours of play, and the hours the whole
   experiment took, checks and replays included.

**What it doesn't do.** It doesn't judge whether a bound was a good one, and it doesn't write the reading of the results. Those
stay written by hand, as a new section. Training runs keep `configs/<run>.toml` and `train/launch.py`; an experiment's
step can launch one.

**Saves.** `train/saves.py` is the one place that replays a save's run list (selectable, player moves, same moves and
ending, the main-menu visit). `play_save.py`, `verify_games.py --save`, `save_profile.py`, `unlock_reach.py` and
`measure_save.py` use it. Before, each had its own copy of that loop.
