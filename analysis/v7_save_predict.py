"""Predictions for the Completionist++ save, phase 1 (docs/hypotheses-v7.md, 2026-12-13, the 13:29 section), from data.

Runs: each deck must be won once at every stake, White to Gold, so the runs on a deck at a stake are geometric in
the student's win rate there. Gold rates: v7xs-add7 on `v7-add7` (1,000 seeds per deck). Below Gold, v7 was never
measured; the teacher's table (AnteZero v0.2.0 README, every deck and stake, ~1,024 runs per cell) gives the shape,
anchored at add7's Gold rate per deck two ways: "odds" (the student's odds = the teacher's times one factor per
deck) and "linear" (the student's rate = the teacher's times one factor per deck, capped at 0.99).

Jokers: phase 1 ends at the first Gold win on each deck, so the Gold stickers it earns are the jokers held at 15
Gold wins, one per deck. Bootstrapped from v7's verified Gold wins with their lineups (balatro-work/v7_routes).

  python3 analysis/v7_save_predict.py [--routes <balatro-work>/v7_routes]
"""
import argparse
import glob
import json
import math
import random
from collections import defaultdict

DECKS = ["red", "blue", "yellow", "green", "black", "magic", "nebula", "ghost", "abandoned", "checkered", "zodiac",
         "painted", "anaglyph", "plasma", "erratic"]
TEACHER = [  # AnteZero v0.2.0 README, win %, White ... Gold, decks in DECKS order
    [96, 90, 71, 63, 59, 31, 20, 12], [99, 96, 85, 77, 74, 51, 37, 24], [97, 96, 81, 78, 73, 49, 37, 21],
    [96, 94, 81, 79, 63, 38, 24, 13], [83, 67, 43, 41, 31, 13, 8, 3], [95, 90, 74, 69, 59, 36, 23, 15],
    [93, 88, 69, 57, 50, 29, 16, 10], [93, 91, 69, 63, 56, 35, 21, 12], [94, 86, 66, 61, 52, 28, 16, 11],
    [96, 90, 71, 61, 58, 30, 21, 12], [98, 92, 78, 74, 64, 42, 29, 17], [92, 87, 58, 53, 46, 19, 16, 5],
    [94, 85, 62, 58, 49, 25, 16, 8], [91, 87, 64, 52, 46, 23, 12, 6], [95, 88, 67, 58, 52, 29, 17, 10]]
ADD7_GOLD = {"red": 55, "blue": 142, "yellow": 138, "green": 82, "black": 24, "magic": 84, "nebula": 58, "ghost": 63,
             "abandoned": 53, "checkered": 63, "zodiac": 89, "painted": 22, "anaglyph": 43, "plasma": 45, "erratic": 55}


def rates(model):
    logit = lambda p: math.log(p / (1 - p))   # noqa: E731
    out = {}
    for d, row in zip(DECKS, TEACHER):
        t, g = [x / 100 for x in row], ADD7_GOLD[d] / 1000
        if model == "odds":
            k = logit(g) - logit(t[7])
            out[d] = [1 / (1 + math.exp(-(logit(min(q, .995)) + k))) for q in t[:7]] + [g]
        else:
            out[d] = [min(.99, g / t[7] * q) for q in t[:7]] + [g]
    return out


def q(a):
    a = sorted(a)
    return a[int(.05 * len(a))], a[len(a) // 2], a[int(.95 * len(a))]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--routes", help="balatro-work/v7_routes (v7's verified Gold wins with jokers held)")
    ap.add_argument("--trials", type=int, default=20000)
    a = ap.parse_args()
    rng = random.Random(7)

    def geo(p):
        n = 1
        while rng.random() >= p:
            n += 1
        return n
    for model in ("odds", "linear"):
        P = rates(model)
        tot, gold = [], []
        for _ in range(a.trials):
            g = sum(geo(v[7]) for v in P.values())
            gold.append(g)
            tot.append(g + sum(geo(p) for v in P.values() for p in v[:7]))
        print(f"{model}: expected runs {sum(1 / p for v in P.values() for p in v):.0f} (Gold "
              f"{sum(1 / v[7] for v in P.values()):.0f}); all runs 5/50/95% {q(tot)}; Gold runs {q(gold)}")
    if a.routes:
        L = defaultdict(list)
        for f in glob.glob(f"{a.routes}/*.jsonl"):
            for line in open(f):
                if line.strip():
                    r = json.loads(line)
                    if r.get("stake") == 8 and r.get("jokers_held") and r.get("progress", {}).get("won", True):
                        L[r["back"]].append(r["jokers_held"])
        res = []
        for _ in range(a.trials):
            s = set()
            for v in L.values():
                s.update(rng.choice(v))
            res.append(len(s))
        print(f"jokers Gold-stickered after one Gold win per deck ({len(L)} decks, "
              f"{sum(map(len, L.values()))} wins): 5/50/95% {q(res)}")


if __name__ == "__main__":
    main()
