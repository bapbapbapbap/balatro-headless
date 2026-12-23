"""Whether a run still improved over some of its rounds (docs/hypotheses-cplusplus.md, 2026-12-23: v7xs-finisher goes on after round 200
only if it did from round 100 to 200): the return of its fresh training games, regressed on the round. Prints one JSON line.

  python3 tools/still_learning.py <work>/runs/v7xs-finisher --rounds 100 200
"""
import argparse
import gzip
import json
import math
import os


def slope(points):
    """Least squares slope of y on x and its 95% interval (normal approximation)."""
    n = len(points)
    mx, my = sum(x for x, _ in points) / n, sum(y for _, y in points) / n
    sxx = sum((x - mx) ** 2 for x, _ in points)
    b = sum((x - mx) * (y - my) for x, y in points) / sxx
    se = math.sqrt(sum((y - my - b * (x - mx)) ** 2 for x, y in points) / (n - 2) / sxx)
    return b, b - 1.96 * se, b + 1.96 * se


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("run")
    ap.add_argument("--rounds", nargs=2, type=int, default=(100, 200), metavar=("FROM", "TO"), help="FROM up to, not with, TO")
    a = ap.parse_args()
    points = []
    for it in range(*a.rounds):
        path = os.path.join(a.run, "games", f"r{it:05d}_train.jsonl.gz")
        if not os.path.exists(path):
            raise SystemExit(f"no games of round {it} in {a.run}")
        with gzip.open(path, "rt") as f:
            points += [(it, r["return"]) for r in map(json.loads, f) if r.get("arm") in (None, "fresh")]
    b, low, high = slope(points)
    print(json.dumps({"rounds": list(a.rounds), "fresh_games": len(points), "return_mean": round(sum(y for _, y in points) / len(points), 5),
                      "per_100_rounds": round(100 * b, 5), "low95": round(100 * low, 5), "high95": round(100 * high, 5), "still_improving": low > 0}))


if __name__ == "__main__":
    main()
