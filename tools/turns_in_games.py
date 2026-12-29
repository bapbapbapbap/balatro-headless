"""The turns of the C+++ order in games (docs/hypotheses-cplusplus.md, 2026-12-29, the turns-in-games task): the working, from the saves' run lists.
Read only. Every number of the registration's tables is printed here; none is typed.

  python3 tools/turns_in_games.py [work folder]       (default $BALATRO_WORK)

1. The record's turns, by the statistic of the hour turns (2026-12-23, "the turns of the order from the record"), in hours (to show the method
   gives back the registered numbers) and in games, give-ups at the deal left out:
   gold        stake-8 runs of each of the 12 cplus3 saves (saves/cplus3) up to its 15th deck's first Gold win; the turn is the most any save took
   challenges  challenge runs other than Jokerless up to the 19th won; the most any save took
   jokerless   Jokerless runs of the 12 saves over their wins
   collection  "collection" runs of the 12 copies (cplus3-machine/finish); their mean
   stickers    from cpp3-006's 39 stickers, each joker's rate is the stickers it earned per unit of sticker play it was open over the 12 copies,
               taken as constant; 20,000 simulated saves (numpy seed 0); the mean
2. The final algorithm's own attempts, games per step and round: judged-005 (judged/judged-005) and fresh-003 (saves/fresh).
3. The overnight saves (saves/night, 2026-12-24/25, commit e5bcd9c): runs to C+++, give-ups at the deal, and the spread with the give-ups
   taken out (a product-limit estimate: the saves cut short by a crash are censored at their last run).
"""
import glob
import json
import os
import sys
from collections import Counter

import numpy as np

JOKERLESS, GIVE_UP = "c_jokerless_1", "given up at the deal"


def read(path):
    with open(path) as f:
        return [json.loads(line) for line in f if line.strip()]


def given_up(r):
    return r.get("abandoned") == GIVE_UP


def gold_span(runs):
    """The stake-8 runs (not challenges) up to the 15th deck's first Gold win."""
    out, won = [], set()
    for r in runs:
        if r["stake"] == 8 and not r["challenge"]:
            out.append(r)
            if r["progress"]["won"]:
                won.add(r["back"])
            if len(won) == 15:
                break
    return out


def challenge_span(runs):
    out, won = [], set()
    for r in runs:
        if r["challenge"] and r["challenge"] != JOKERLESS:
            out.append(r)
            if r["progress"]["won"]:
                won.add(r["challenge"])
            if len(won) == 19:
                break
    return out


def sticker_rates(work, prices_path):
    """{joker: (stickers earned, hours open, games open)} over the 12 copies' sticker play, from cpp3-006's stickers."""
    start = set(json.load(open(os.path.join(work, "cplus3-machine", "cpp3-006.json")))["jokers_gold"])
    universe = set(json.load(open(prices_path))["jokers"])
    got, hours, games, gave = Counter(), Counter(), Counter(), 0
    for c in range(1, 13):
        held = set(start)
        for r in read(os.path.join(work, "cplus3-machine", "finish", f"c{c:02d}.jsonl")):
            if r.get("phase") != "stickers":
                continue
            if given_up(r):
                gave += 1
                continue
            for j in universe - held:
                hours[j] += r["seconds"] / 3600
                games[j] += 1
            if r["progress"]["won"] and r["stake"] == 8:
                new = set(r.get("jokers_held") or []) - held
                for j in new:
                    got[j] += 1
                held |= new
    keys = sorted(universe - start)
    return start, {k: (got[k], hours[k], games[k]) for k in keys}, gave


def simulate(rates, n=20000, seed=0):
    r = np.array(rates, dtype=float)
    t = (np.random.default_rng(seed).exponential(1.0, (n, len(r))) / r).max(1)
    return float(t.mean()), float(np.median(t))


def per_step(runs, phase_of):
    """{(phase, round): games}, give-ups counted apart."""
    out, gave = Counter(), Counter()
    for r in runs:
        ph, rd = phase_of(r)
        (gave if given_up(r) else out)[(ph, rd)] += 1
    return out, gave


def product_limit(times, censored):
    """[(t, S(t))] of the Kaplan-Meier estimate: finished saves are events, the saves cut short are censored at their last run."""
    pts = sorted([(t, 1) for t in times] + [(t, 0) for t in censored])
    s, at_risk, out = 1.0, len(pts), []
    for t, event in pts:
        if event:
            s *= 1 - 1 / at_risk
            out.append((t, s))
        at_risk -= 1
    return out


def quantile(km, q):
    """The smallest t with F(t) >= q."""
    for t, s in km:
        if 1 - s >= q - 1e-12:
            return t
    return None


def main():
    work = sys.argv[1] if len(sys.argv) > 1 else os.environ.get("BALATRO_WORK", os.path.expanduser("~/balatro-work"))
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    saves = [read(os.path.join(work, "saves", "cplus3", f"cpp3-{i:03d}.jsonl")) for i in range(1, 13)]
    copies = [read(os.path.join(work, "cplus3-machine", "finish", f"c{c:02d}.jsonl")) for c in range(1, 13)]

    print("## 1. The record's turns (12 cplus3 saves; 12 copies for collection and stickers)\n")
    print("| save | gold games | gold h | challenge games | challenge h | Jokerless games | Jokerless wins | Jokerless h | give-ups at the deal in these |")
    print("|---|---|---|---|---|---|---|---|---|")
    G, C, JL = [], [], []
    for i, runs in enumerate(saves, 1):
        g, c = gold_span(runs), challenge_span(runs)
        jl = [r for r in runs if r["challenge"] == JOKERLESS]
        gave = sum(given_up(r) for r in g + c + jl)
        g, c, jl = [[r for r in x if not given_up(r)] for x in (g, c, jl)]
        G.append((len(g), sum(r["seconds"] for r in g) / 3600))
        C.append((len(c), sum(r["seconds"] for r in c) / 3600))
        JL.append((len(jl), sum(r["progress"]["won"] for r in jl), sum(r["seconds"] for r in jl) / 3600))
        print(f"| cpp3-{i:03d} | {G[-1][0]} | {G[-1][1]:.3f} | {C[-1][0]} | {C[-1][1]:.3f} | {JL[-1][0]} | {JL[-1][1]} | {JL[-1][2]:.3f} | {gave} |")
    col = [[r for r in runs if r.get("phase") == "collection" and not given_up(r)] for runs in copies]
    col_gave = sum(given_up(r) for runs in copies for r in runs if r.get("phase") == "collection")
    start, rates, st_gave = sticker_rates(work, os.path.join(root, "train", "prices.json"))
    keys = sorted(rates)
    h_mean, h_med = simulate([rates[k][0] / rates[k][1] for k in keys])
    g_mean, g_med = simulate([rates[k][0] / rates[k][2] for k in keys])
    slow_h = min(keys, key=lambda k: rates[k][0] / rates[k][1])
    slow_g = min(keys, key=lambda k: rates[k][0] / rates[k][2])
    jw = sum(x[1] for x in JL)
    turns = {
        "gold": (max(x[0] for x in G), max(x[1] for x in G), f"the most of the 12; mean {np.mean([x[0] for x in G]):.0f} games, {np.mean([x[1] for x in G]):.2f} h"),
        "challenges": (max(x[0] for x in C), max(x[1] for x in C), f"the most of the 12; mean {np.mean([x[0] for x in C]):.0f} games, {np.mean([x[1] for x in C]):.2f} h"),
        "jokerless": (round(sum(x[0] for x in JL) / jw), sum(x[2] for x in JL) / jw,
                      f"{sum(x[0] for x in JL)} games and {sum(x[2] for x in JL):.2f} h for {jw} wins on the 12 saves"),
        "collection": (round(np.mean([len(x) for x in col])), np.mean([sum(r['seconds'] for r in x) for x in col]) / 3600,
                       "mean of the 12 copies: " + ", ".join(str(len(x)) for x in col) + " games"),
        "stickers": (round(g_mean), h_mean, f"simulated, {len(keys)} jokers from cpp3-006's {len(start)}; median {g_med:.0f} games, {h_med:.1f} h; "
                     f"slowest {slow_g} ({rates[slow_g][0]} earned, {rates[slow_g][2] / max(rates[slow_g][0], 1):.0f} games each)"),
    }
    print(f"\nGive-ups at the deal in the copies' collection and sticker runs: {col_gave}, {st_gave} (they are all in the lock runs).\n")
    print("| step | turn in games | the same statistic in hours (registered 2026-12-23) | from |")
    print("|---|---|---|---|")
    for k, (games, hours, note) in turns.items():
        print(f"| {k} | {games} | {hours:.3f} h ({hours * 60:.2f} min) | {note} |")
    print("\nTURNS = " + json.dumps({k: v[0] for k, v in turns.items()}))

    print("\n## 2. The final algorithm's own attempts: games per step and round, give-ups apart\n")
    for name, path, phase_of in (
            ("judged-005", os.path.join(work, "judged", "judged-005", "runs.jsonl"),
             lambda r: ((r.get("agent_notes") or {}).get("phase"), (r.get("agent_notes") or {}).get("round"))),
            ("fresh-003", os.path.join(work, "saves", "fresh", "fresh-003.jsonl"), lambda r: (r.get("phase"), r.get("round")))):
        runs = read(path)
        out, gave = per_step(runs, phase_of)
        by = Counter()
        for (ph, rd), n in out.items():
            by[ph] += n
        rounds = "; ".join(f"{ph} r{rd} {n}" for (ph, rd), n in sorted(out.items(), key=lambda x: (str(x[0][1]), str(x[0][0]))))
        print(f"- {name}: {len(runs)} runs, {sum(gave.values())} given up at the deal ({dict(Counter(ph for ph, _ in gave.elements()))}). "
              f"By step: {dict(by)}. By round: {rounds}")

    print("\n## 3. The overnight saves (2026-12-24/25, e5bcd9c, 9 side by side, unjudged)\n")
    print("| save | runs | finished | given up at the deal | runs less give-ups | lock runs, not given up | Gold games, round 1 and all |")
    print("|---|---|---|---|---|---|---|")
    done, cut = [], []
    for p in sorted(glob.glob(os.path.join(work, "saves", "night", "night-*.jsonl"))):
        runs = read(p)
        fin = runs[-1].get("open") == 0
        gave = sum(given_up(r) for r in runs)
        locks = sum(r.get("phase") == "locks" and not given_up(r) for r in runs)
        gold = [r.get("round") for r in runs if r.get("phase") == "gold"]
        (done if fin else cut).append(len(runs) - gave)
        print(f"| {os.path.basename(p)[:-6]} | {len(runs)} | {'yes' if fin else 'no (crash)'} | {gave} | {len(runs) - gave} | {locks} | "
              f"{gold.count(1)}, {len(gold)} |")
    j005 = len(read(os.path.join(work, "judged", "judged-005", "runs.jsonl")))
    print(f"\nLess give-ups: finished {sorted(done)}; censored {sorted(cut)}; judged-005 {j005} (no give-ups) ranks "
          f"{1 + sum(t < j005 for t in done)} of {len(done) + 1} finished")
    for name, events in (("the 15 overnight saves", done), ("and judged-005", done + [j005])):
        km = product_limit(events, cut)
        above = min((s for t, s in km if t <= j005), default=1.0)
        print(f"Product-limit, {name}: " + ", ".join(f"{t} {1 - s:.3f}" for t, s in km))
        print(f"  median {quantile(km, 0.5)}; 10% {quantile(km, 0.1)}; 90% {quantile(km, 0.9)}; P(above {j005}) = {above:.3f}")


if __name__ == "__main__":
    main()
