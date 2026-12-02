"""The v7 size pilot, scored as registered (docs/hypotheses-v7.md, 2026-12-02 09:22 section). Claude's, reviewed by chud.

    python3 analysis/v7_size_report.py <eval folder>

The eval folder holds tools/eval_ladder.py outputs named v7<arm>_<deck>.jsonl (seed set v7-size, Gold, temperature
0, 1,000 seeds per deck; arms xs, s, m, l; decks b_blue, b_green, b_yellow). Prints each arm's pooled Gold win
rate (Wilson 95%), the paired differences between arms (bootstrap over (deck, seed) pairs, 2,000 draws), whether
the large arm is called for (m - s above 0), and the size the rule picks.
"""
import json, math, os, random, sys

ARMS = ["xs", "s", "m", "l"]
PARAMS = {"xs": 0.56, "s": 1.22, "m": 3.23, "l": 7.76}
DECKS = ["b_blue", "b_green", "b_yellow"]


def wilson(w, n, z=1.96):
    if not n:
        return (float("nan"), float("nan"))
    p = w / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return c - h, c + h


def load(folder, arm, deck):
    path = os.path.join(folder, f"v7{arm}_{deck}.jsonl")
    if not os.path.exists(path):
        return None
    recs = [json.loads(l) for l in open(path) if l.strip()]
    head = recs[0].get("run", {}) if recs else {}
    assert head.get("seed_set") == "v7-size" and head.get("stake") == 8 and head.get("temp") == 0, (path, head)
    return {r["seed"]: bool(r["won"]) for r in recs if "seed" in r and not r.get("error")}


def main():
    folder = sys.argv[1]
    res = {}
    for arm in ARMS:
        per = {d: load(folder, arm, d) for d in DECKS}
        if all(v is not None for v in per.values()):
            res[arm] = {(d, s): w for d, g in per.items() for s, w in g.items()}
    if not res:
        raise SystemExit("no complete arm in " + folder)
    keys = sorted(set.intersection(*(set(v) for v in res.values())))
    print(f"arms with all three decks: {', '.join(res)}; paired (deck, seed) games: {len(keys)}")
    rate = {}
    for arm, g in res.items():
        w = sum(g[k] for k in keys)
        lo, hi = wilson(w, len(keys))
        rate[arm] = w / len(keys)
        by = "  ".join(f"{d[2:]} {sum(g[k] for k in keys if k[0] == d)}/{sum(1 for k in keys if k[0] == d)}" for d in DECKS)
        print(f"  {arm:2s} ({PARAMS[arm]:.2f}M): {w}/{len(keys)} = {100 * rate[arm]:.2f}% [{100 * lo:.2f}, {100 * hi:.2f}]   {by}")
    rng = random.Random(1202)
    draws = [[keys[rng.randrange(len(keys))] for _ in keys] for _ in range(2000)]

    def diff(a, b):
        e = rate[a] - rate[b]
        ds = sorted(sum(res[a][k] - res[b][k] for k in smp) / len(smp) for smp in draws)
        return e, ds[49], ds[1949]

    arms = [a for a in ARMS if a in res]
    for i, a in enumerate(arms):
        for b in arms[i + 1:]:
            e, lo, hi = diff(b, a)
            print(f"  {b} - {a}: {100 * e:+.2f} points [{100 * lo:+.2f}, {100 * hi:+.2f}]")
    if "m" in res and "s" in res:
        e, lo, hi = diff("m", "s")
        print(f"large arm: m - s = {100 * e:+.2f} [{100 * lo:+.2f}, {100 * hi:+.2f}] -> "
              + ("TRAIN l (interval above 0)" if lo > 0 else "l not trained (interval not above 0)"))
    best = max(arms, key=lambda a: rate[a])
    pick = None
    for a in arms:                      # smallest first
        if a == best:
            pick = a; break
        e, lo, hi = diff(a, best)
        if not hi < 0:
            pick = a; break
    print(f"best arm {best}; size rule picks: {pick}"
          + ("" if "l" in res or ("m" in res and "s" in res and diff('m', 's')[1] <= 0) else " (provisional: l pending)"))


if __name__ == "__main__":
    main()
