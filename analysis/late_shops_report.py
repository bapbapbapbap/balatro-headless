"""Scores tools/late_shops.py against N1-N3 (docs/hypotheses-v7.md, 2026-12-15, after chud's 20:50 message), then the
parts that were not registered: the best sale for each joker, and how many Gold wins a save would need with one swap a
win. Resampling can only return jokers these wins hold or could have taken, so a joker count here is never a ceiling.

  python3 analysis/late_shops_report.py <late_shops.jsonl> [--gold <save profile json with jokers_gold>]"""
import argparse
import json
import math
import random
from collections import Counter

NEVER = """astronomer baron ceremonial dna dusk faceless family glass hack luchador merry_andy mime order pareidolia
perkeo seance sixth_sense trading tribe triboulet troubadour turtle_bean vagabond yorick zany""".split()


def ci(k, n):
    """Wilson 95% interval, in percent."""
    if not n:
        return "n/a"
    z, p = 1.96, k / n
    m, h = (p + z * z / 2 / n) / (1 + z * z / n), z * math.sqrt(p * (1 - p) / n + z * z / 4 / n / n) / (1 + z * z / n)
    return f"{k}/{n} = {100 * p:.1f}% [{100 * (m - h):.1f}, {100 * (m + h):.1f}]"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("file")
    ap.add_argument("--gold", default=None)
    a = ap.parse_args()
    rows = [json.loads(line) for line in open(a.file)]
    bad = [r for r in rows if r.get("error")]
    R = [r for r in rows if not r.get("error")]
    print(f"{len(R)} wins scored, {len(bad)} dropped", Counter(r["error"][:60] for r in bad) if bad else "")
    print("ante of the last shop:", dict(Counter(r["last_shop_ante"] for r in R)))

    take = [[j for j, s in r["passed_up"].items() if s["takeable"]] for r in R]
    print("\nN1 wins that passed up a takeable joker at ante 8:", ci(sum(bool(t) for t in take), len(R)))
    n = sorted(len(t) for t in take)
    print(f"   takeable jokers passed up a win: mean {sum(n) / len(n):.1f}, median {n[len(n) // 2]}, "
          f"into a free slot: mean {sum(s['takeable'] and s['free_slot'] for r in R for s in r['passed_up'].values()) / len(R):.1f}")

    reg = [x for r in R for x in r["swaps"] if x["registered"]]
    free = [x for x in reg if x["sell"] is None]
    sold = [x for x in reg if x["sell"] is not None]
    print("\nN2 last-shop swaps that still win holding the joker:", ci(sum(x["holds"] for x in reg), len(reg)))
    print("   into a free slot:", ci(sum(x["holds"] for x in free), len(free)))
    print("   selling one at random:", ci(sum(x["holds"] for x in sold), len(sold)))
    why = Counter("recorded move no longer offered" if (x["why"] or "").startswith("not offered") else x["why"]
                  for x in reg if not x["holds"])
    print("   failures:", dict(why))

    c = Counter("j_" + k for k in ())
    for t in take:
        c.update(t)
    got = [k for k in NEVER if c["j_" + k]]
    print(f"\nN3 of the 25 jokers in no win, takeable in some win's ante 8 shops: {len(got)}")
    print("   wins each:", {k: c["j_" + k] for k in NEVER})

    best = {}
    for r in R:
        for x in r["swaps"]:
            k = (r["id"], x["joker"])
            best[k] = best.get(k, False) or x["holds"]
    print("\nNot registered")
    print("   with the best sale (hindsight), jokers on display that could be held at the win:", ci(sum(best.values()), len(best)))
    some = {i for (i, _), h in best.items() if h}
    print("   wins whose last display had at least one such joker:", ci(len(some), len(R)))
    if not a.gold:
        return
    prof = json.load(open(a.gold))
    gold = set(prof["jokers_gold"])
    held_all = set().union(*[set(r["held"]) for r in R])
    by = {}
    for r in R:
        o = by.setdefault(r["id"], [set(r["held"]), []])
        for x in r["swaps"]:
            if x["holds"]:
                o[1].append((x["joker"], set(x["end"])))
    P = list(by.values())
    reach = held_all | {j for _, s in P for j, _ in s} | gold
    print(f"   from {len(gold)} stickers; jokers held in these wins {len(held_all)}, with swaps {len(reach)}")
    print("   Gold wins to reach N stickers, median of 200 draws (recorded wins / one swap a win, hindsight):")
    for target in (60, 75, 90, 105, 120):
        res = []
        for use in (False, True):
            rng, out = random.Random(1), []
            for _ in range(200):
                have, k = set(gold), 0
                while len(have) < target and k < 20000:
                    h, s = P[rng.randrange(len(P))]
                    opts = [h] + ([e for j, e in s if j not in have] if use else [])
                    have |= max(opts, key=lambda e: len(e - have))
                    k += 1
                out.append(k)
            out.sort()
            res.append(str(out[100]) if out[100] < 20000 else "not in this sample")
        print(f"     {target}: {res[0]} / {res[1]}")


if __name__ == "__main__":
    main()
