"""The v7 7-deck data test, scored as registered (docs/hypotheses-v7.md, 2026-12-06 10:37 section). Claude's.

    python3 analysis/v7_add7_report.py <eval folder>

The folder holds tools/eval_ladder.py outputs named <policy>_<deck>.jsonl, policy in ctl, add7, base (seed set
v7-add7, Gold, temperature 0, 1,000 seeds per deck). Per deck: wins and Wilson 95% per policy. Paired differences
pooled over a deck group: the same seeds and decks, a game dropped from both sides if either errored; the mean of the
per-game differences (won 1, lost 0) +- 1.96 standard errors. Groups: F (the 7 flagged decks), T (Blue, Green,
Yellow), U (the 5 decks no arm trains on), ALL. Scores D1-D4. Works on partial folders (prints what it has).
"""
import json, math, os, sys

F = ["b_magic", "b_red", "b_ghost", "b_checkered", "b_nebula", "b_plasma", "b_black"]
T = ["b_blue", "b_green", "b_yellow"]
U = ["b_zodiac", "b_abandoned", "b_erratic", "b_anaglyph", "b_painted"]
GROUPS = {"F": F, "T": T, "U": U, "ALL": F + T + U}
POLS = ["base", "ctl", "add7"]
TEACHER_1206 = {"b_magic": 15.0, "b_red": 10.2, "b_ghost": 11.7, "b_checkered": 11.5, "b_nebula": 9.1,
                "b_plasma": 7.8, "b_black": 3.2}   # measured 12-06, its sim, 6,000 games each


def wilson(w, n, z=1.96):
    if n == 0:
        return 0.0, 0.0
    p = w / n; d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return c - h, c + h


def load(folder, pol, deck):
    path = os.path.join(folder, f"{pol}_{deck}.jsonl")
    if not os.path.exists(path):
        return None
    recs = [json.loads(l) for l in open(path) if l.strip()]
    head = recs[0].get("run", {}) if recs else {}
    assert head.get("seed_set") == "v7-add7" and head.get("stake") == 8 and head.get("temp") == 0, (path, head)
    out = {r["seed"]: bool(r["won"]) for r in recs if "seed" in r and not r.get("error")}
    return out if len(out) >= 990 else None          # a deck counts once its eval is (nearly) complete


def paired(res, a, b, decks):
    d = []
    for deck in decks:
        ra, rb = res[a].get(deck), res[b].get(deck)
        if ra is None or rb is None:
            return None
        d += [int(ra[s]) - int(rb[s]) for s in ra if s in rb]
    n = len(d); m = sum(d) / n
    sd = math.sqrt(sum((x - m) ** 2 for x in d) / (n - 1))
    h = 1.96 * sd / math.sqrt(n)
    return 100 * m, 100 * (m - h), 100 * (m + h), n


def main():
    folder = sys.argv[1]
    res = {p: {d: load(folder, p, d) for d in GROUPS["ALL"]} for p in POLS}
    print("deck        " + "".join(f"{p:>26}" for p in POLS))
    for deck in GROUPS["ALL"]:
        row = f"{deck:<12}"
        for p in POLS:
            r = res[p][deck]
            if r is None:
                row += f"{'-':>26}"
            else:
                w, n = sum(r.values()), len(r); lo, hi = wilson(w, n)
                row += f"{f'{w}/{n} {100 * w / n:.1f}% [{100 * lo:.1f},{100 * hi:.1f}]':>26}"
        print(row)
    print()
    out = {}
    for a, b in (("add7", "ctl"), ("ctl", "base"), ("add7", "base")):
        for g, decks in GROUPS.items():
            r = paired(res, a, b, decks)
            out[(a, b, g)] = r
            if r:
                print(f"{a} - {b}, {g:<3}: {r[0]:+.2f} pts [{r[1]:+.2f}, {r[2]:+.2f}], {r[3]:,} paired games")
    print()

    def verdict(key, test):
        r = out.get(key)
        return "not yet" if r is None else ("HIT" if test(r) else "MISS")
    print("D1 (add7 - ctl on F, interval above 0):", verdict(("add7", "ctl", "F"), lambda r: r[1] > 0))
    print("D2 (add7 - ctl on T, interval includes 0):", verdict(("add7", "ctl", "T"), lambda r: r[1] <= 0 <= r[2]))
    print("D3 (add7 - ctl on U, interval includes 0):", verdict(("add7", "ctl", "U"), lambda r: r[1] <= 0 <= r[2]))
    print("D4 (ctl - base on ALL, above 0 and under 1 point):",
          verdict(("ctl", "base", "ALL"), lambda r: 0 < r[0] < 1))
    print("\nDescriptive: r on the flagged decks against the teacher's rates measured 12-06")
    for deck in F:
        cells = []
        for p in POLS:
            r = res[p][deck]
            cells.append(f"{p} {'-' if r is None else f'{100 * sum(r.values()) / len(r) / TEACHER_1206[deck]:.2f}'}")
        print(f"  {deck:<12} " + "  ".join(cells))


if __name__ == "__main__":
    main()
