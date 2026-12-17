"""Forecast of how many runs a new save takes v7xs-add7 to Completionist+ (experiments/save-baseline.toml, registered 2026-12-17).
Each draw: one set of true win rates from what is recorded (Beta, Jeffreys prior), then 36 saves, where each of 15 decks needs
one win at each of 8 stakes and runs are independent. Gold: add7's 1,000 games a deck, everything unlocked and on cplus1's end
profile, averaged (docs/hypotheses-v7.md, 2026-12-13 and 2026-12-14 results). Below Gold: the two saves' own runs, pooled.

  python3 analysis/save_forecast.py <work folder>/saves/cplus1.jsonl <work folder>/saves/cplus2.jsonl
"""
import json
import sys
from collections import defaultdict

import numpy as np

UNLOCKED = dict(magic=84, red=55, ghost=63, checkered=63, nebula=58, plasma=45, black=24, blue=142, green=82, yellow=138,
                zodiac=89, abandoned=53, erratic=55, anaglyph=43, painted=22)
PROFILE = dict(magic=92, red=50, ghost=62, checkered=74, nebula=49, plasma=30, black=12, blue=141, green=77, yellow=120,
               zodiac=99, abandoned=46, erratic=48, anaglyph=42, painted=23)


def main():
    rng, low = np.random.default_rng(1217), defaultdict(lambda: [0, 0])
    for path in sys.argv[1:]:
        for line in open(path):
            r = json.loads(line)
            low[r["stake"]][0] += bool(r["progress"]["won"])
            low[r["stake"]][1] += 1
    gold = np.array([(UNLOCKED[d] + PROFILE[d]) / 2 for d in UNLOCKED])

    def draw(n=36):
        runs = rng.geometric(rng.beta(gold + .5, 1000 - gold + .5)[:, None], (15, n)).sum(0)
        for s in range(1, 8):
            w, k = low[s]
            runs = runs + rng.geometric(rng.beta(w + .5, k - w + .5), (15, n)).sum(0)
        return runs
    sets = np.array([draw() for _ in range(4000)])
    for name, v in (("one save", sets.ravel()), ("mean of 36", sets.mean(1)), ("fastest of 36", sets.min(1)), ("slowest of 36", sets.max(1))):
        print(f"{name}: {np.percentile(v, 50):.0f} runs, 90% {np.percentile(v, 5):.0f} to {np.percentile(v, 95):.0f}")
    print(f"a save of 626 runs or fewer: {(sets <= 626).mean():.0%}")


if __name__ == "__main__":
    main()
