"""Scores E1-E4 (docs/hypotheses-v7.md, 2026-12-15, after chud's 21:17 message) from what train/v7_entropy.sh left in the
work folder. Parts not there yet are named and skipped.

  python3 analysis/entropy_report.py <work folder>"""
import json
import math
import os
import sys
from collections import Counter

WK = sys.argv[1]
ARMS = ["v7xs-fresh", "v7xs-noent", "v7xs-winonly"]


def rounds(run):
    path, recs = os.path.join(WK, "runs", run, "metrics.jsonl"), {}
    if os.path.exists(path):
        for line in open(path):
            r = json.loads(line)
            if "train" in r and r.get("ppo", {}).get("decisions"):
                recs[r["iteration"]] = r
    return recs


def games(path, want=None):
    """{(deck, seed): won} for one policy; a game with an error is left out of every pair."""
    if not os.path.exists(path):
        return None
    rows = [json.loads(line) for line in open(path)]
    rows = [r for r in rows if want is None or want in r["weights"]]
    return {(r["deck"], r["seed"]): r["won"] for r in rows if "error" not in r}


def diff(a, b):
    """Paired difference in win rate, a minus b, in points: (mean, low, high, pairs)."""
    keys = sorted(set(a) & set(b))
    d = [int(a[k]) - int(b[k]) for k in keys]
    m = sum(d) / len(d)
    se = math.sqrt(sum((x - m) ** 2 for x in d) / (len(d) - 1) / len(d))
    return 100 * m, 100 * (m - 1.96 * se), 100 * (m + 1.96 * se), len(d)


def say(ok):
    return "HIT" if ok else "MISS"


print("training (sampled games; described, they decide nothing)")
M = {r: rounds(r) for r in ARMS}
for r in ARMS:
    if not M[r]:
        print(f"  {r}: not there yet")
        continue
    for lo, hi in ((21, 30), (31, 40), (41, 50), (51, 55)):
        x = [v for i, v in M[r].items() if lo <= i <= hi]
        if x:
            w, n = sum(v["train"]["wins"] for v in x), sum(v["train"]["games"] for v in x)
            print(f"  {r:<13} rounds {lo}-{hi} ({len(x):>2}): won {w}/{n} ({w / n:.1%}), entropy table "
                  f"{sum(v['ppo']['entropy_table'] for v in x) / len(x):.2f}, shop {sum(v['ppo']['entropy_shop'] for v in x) / len(x):.2f}, "
                  f"stopped early {sum(v['ppo']['early_stop'] for v in x):.0f}")
T = {"add7": games(os.path.join(WK, "v7_unlock", "test.jsonl"), "v7xs-add7")}
for n in ["start"] + ARMS:
    T[n] = games(os.path.join(WK, "v7_entropy", f"{n}.jsonl"))
print("\ntest (temperature 0, the same 1,000 seeds at White)")
for n, g in T.items():
    if not g:
        print(f"  {n}: not there yet")
        continue
    dk = Counter(k[0] for k, v in g.items() if v)
    print(f"  {n:<13} won {sum(g.values())}/{len(g)} ({sum(g.values()) / len(g):.1%})  "
          + ", ".join(f"{d[2:]} {c}" for d, c in sorted(dk.items())))
D = {}
for a, b in (("v7xs-noent", "v7xs-fresh"), ("v7xs-winonly", "v7xs-fresh"), ("v7xs-noent", "start"), ("v7xs-winonly", "start"),
             ("v7xs-fresh", "start"), ("v7xs-noent", "add7"), ("start", "add7")):
    if T[a] and T[b]:
        D[a, b] = diff(T[a], T[b])
        print("  {} - {}: {:+.1f} points [{:+.1f}, {:+.1f}], {} pairs".format(a, b, *D[a, b]))
print()
x = [v["ppo"]["entropy_table"] for i, v in M["v7xs-noent"].items() if 51 <= i <= 55]
print(f"E1 (v7xs-noent's table entropy over rounds 51-55 below 1.00): {say(sum(x) / len(x) < 1)} ({sum(x) / len(x):.2f}, "
      f"{len(x)} rounds)" if x else "E1: no rounds 51-55 yet")
d = D.get(("v7xs-noent", "v7xs-fresh"))
print(f"E2 (v7xs-noent at least 3 points over v7xs-fresh): {say(d[0] >= 3)} ({d[0]:+.1f})" if d else "E2: not yet")
d0 = D.get(("v7xs-noent", "start"))
print(f"E3 (v7xs-noent not below its start: interval reaches 0): {say(d0[2] >= 0)} ({d0[0]:+.1f} [{d0[1]:+.1f}, {d0[2]:+.1f}])"
      if d0 else "E3: not yet")
w = D.get(("v7xs-winonly", "v7xs-fresh"))
print(f"E4 (v7xs-winonly gains less over v7xs-fresh than v7xs-noent): {say(w[0] < d[0])} ({w[0]:+.1f} against {d[0]:+.1f})"
      if d and w else "E4: not yet")
