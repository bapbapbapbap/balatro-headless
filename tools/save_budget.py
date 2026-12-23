"""What stands between a set of saves and C+++, in hours: every requirement still open, what it is expected to take at the rates in
the saves' own run lists, what it waits on, and how many hours the whole save would lose if it were free. Reads the run lists
only: no game, no replay, seconds to run, so it can run beside a job.

  python3 tools/save_budget.py ~/balatro-work/saves/cplus3 --name cpp3 [--stickers-from ~/balatro-work/saves/past-reh reh]
                               [--rate c_jokerless_1=7/30000@1.7] [--locked j_astronomer,j_stuntman] [--json out.json]

How each number is made
- A requirement's rate is first times over tries: runs of the kind that can give it, counted only while the save still lacked it (and,
  for a sticker, only while the joker was unlocked as far as the lists show). Pooled over the saves.
- Unlock runs serve every locked joker at once, and sticker runs every missing sticker, so those groups take the expected time until the
  LAST one comes, not the sum. Challenge runs serve one challenge each, so they add up. The three groups are played one after another.
- "Cuts" is the save's total minus its total with that one requirement free. It is the number to choose work by.
- A requirement with tries but no success gets half a success over its tries, and is marked "no win yet": a guess, not a measurement.
  One with no tries at all has no rate and is listed as unknown; then the total is a floor.
- A joker locked on every save, with no unlock on file, can't be told from the lists: name it with --locked.
Limits: rates are taken as constant and independent between jokers; a policy that aims at what is missing breaks both a little.
"""
import argparse
import glob
import json
import math
import os
import sys
from collections import Counter, defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "train"))
import saves  # noqa: E402

JOKERS, CHALLENGES, OPEN_WINS = 150, 20, 5      # OPEN_WINS: the menu offers the first min(20, won + 5) challenges


def won(r):
    return bool(r["progress"]["won"])


def load(folder, name):
    files = sorted(p for p in glob.glob(os.path.join(os.path.expanduser(folder), f"{name}-*.jsonl")))
    if not files:
        raise SystemExit(f"no saves named {name}-*.jsonl in {folder}")
    out = {}
    for p in files:
        runs = []
        for line in open(p):
            if not line.endswith("\n"):
                break                           # the run being written right now
            if line.strip():
                runs.append(json.loads(line))
        cplus = saves.cplus_run(runs)
        if cplus is None:
            print(f"{os.path.basename(p)}: no Completionist+ yet, left out", file=sys.stderr)
            continue
        out[os.path.basename(p)[:-6]] = (runs, cplus)
    if not out:
        raise SystemExit("no save at Completionist+")
    return out


def unlock_events(sets):
    """Per save: {joker: the run it unlocked in}; and every joker that ever did."""
    when = {s: {j: i for i, r in reversed(list(enumerate(runs, 1))) for j in r.get("unlocked_jokers") or []} for s, (runs, _) in sets.items()}
    return when, {j for w in when.values() for j in w}


def held_ever(runs):
    return {j for r in runs for j in r.get("jokers_held") or []}


class Rates:
    """first times / tries, and seconds a run, by requirement."""

    def __init__(self):
        self.hit, self.tries, self.sec, self.n = Counter(), Counter(), defaultdict(float), Counter()

    def time(self, kind, r):
        if r.get("seconds"):
            self.sec[kind] += r["seconds"]
            self.n[kind] += 1

    def seconds(self, kind):
        return self.sec[kind] / self.n[kind] if self.n[kind] else None

    def rate(self, key):
        """(rate, measured?) or (None, False) when it was never tried."""
        t, h = self.tries[key], self.hit[key]
        return (None, False) if not t else (h / t, True) if h else (0.5 / t, False)


def count(sets, always_locked, rates, unlocks=True, stickers=True):
    when, sometimes = unlock_events(sets)
    known = {j for runs, _ in sets.values() for r in runs for j in r.get("jokers_held") or []} | sometimes
    for s, (runs, cplus) in sets.items():
        seen = held_ever(runs)
        locked_until = {j: when[s].get(j, 0 if j in seen else math.inf) for j in sometimes}
        locked_until.update({j: math.inf for j in always_locked if j not in seen and j not in when[s]})
        held, done = set(), set()
        for i, r in enumerate(runs, 1):
            gold = r["stake"] == saves.GOLD and not r.get("challenge")
            if i > cplus:
                ch, phase = r.get("challenge"), r.get("phase")
                if ch and unlocks:
                    if ch not in done:
                        rates.tries[ch] += 1
                        rates.hit[ch] += won(r)
                    rates.time(ch, r)
                    rates.time("challenge", r)
                elif phase == "unlocks" and unlocks:
                    for j, u in locked_until.items():
                        if u >= i:
                            rates.tries["unlock " + j] += 1
                            rates.hit["unlock " + j] += u == i
                    rates.time("unlock", r)
                elif gold and phase is None and stickers:
                    got = set(r.get("jokers_held") or []) if won(r) else set()
                    for j in known:
                        if j not in held and locked_until.get(j, 0) < i:
                            rates.tries["sticker " + j] += 1
                            rates.hit["sticker " + j] += j in got
                    rates.time("sticker", r)
            if gold and won(r):
                held |= set(r.get("jokers_held") or [])
            if r.get("challenge") and won(r):
                done.add(r["challenge"])
    return known


def until_last(ps):
    """Expected runs until every one of these has come at least once, each run giving each with its own chance."""
    ps = [min(p, 1 - 1e-12) for p in ps if p]
    if not ps:
        return 0.0
    logs, total, n, step = [math.log1p(-p) for p in ps], 0.0, 0, 1
    while True:
        gone = 0.0
        for q in logs:
            x = -math.expm1(q * n)              # chance it has come within n runs
            if x <= 0:
                gone = -math.inf
                break
            gone += math.log(x)
        left = -math.expm1(gone) if gone > -math.inf else 1.0
        if left < 1e-6:
            return total
        total += left * step
        n += step
        step = max(1, n // 200)


def open_now(runs, known, sometimes, when, always_locked, all_challenges):
    held, done = set(), set()
    for r in runs:
        if won(r) and r["stake"] == saves.GOLD and not r.get("challenge"):
            held |= set(r.get("jokers_held") or [])
        if won(r) and r.get("challenge"):
            done.add(r["challenge"])
    seen = held_ever(runs)
    locked = {j for j in sometimes | always_locked if j not in when and j not in seen}
    return held, locked, done, all_challenges - done


def budget(rates, missing, locked, challenges, unnamed):
    """The groups, each requirement's row, and the total in hours."""
    sec_u, sec_s = rates.seconds("unlock"), rates.seconds("sticker")
    unknown, rows = [], []
    u, st, ch = {}, {}, {}
    for j in sorted(locked):
        p, ok = rates.rate("unlock " + j)
        (u.__setitem__(j, (p, ok)) if p and sec_u else unknown.append(f"unlock {j}"))
    for j in sorted(missing):
        p, ok = rates.rate("sticker " + j)
        (st.__setitem__(j, (p, ok)) if p and sec_s else unknown.append(f"sticker {j}"))
    for c in sorted(challenges):
        p, ok = rates.rate(c)
        sec = rates.seconds(c) or rates.seconds("challenge")
        (ch.__setitem__(c, (p, ok, sec)) if p and sec else unknown.append(f"challenge {c}"))
    if unnamed:
        unknown.append(f"stickers for {unnamed} jokers in no list here")
    h_u = until_last([p for p, _ in u.values()]) * (sec_u or 0) / 3600
    h_s = until_last([p for p, _ in st.values()]) * (sec_s or 0) / 3600
    h_c = sum(sec / p for p, _, sec in ch.values()) / 3600
    for j, (p, ok) in u.items():
        rest = until_last([q for k, (q, _) in u.items() if k != j]) * sec_u / 3600
        rows.append(dict(what=f"unlock {j}", rate=p, measured=ok, alone=sec_u / p / 3600, cuts=h_u - rest, waits="", tries=rates.tries["unlock " + j]))
    for j, (p, ok) in st.items():
        rest = until_last([q for k, (q, _) in st.items() if k != j]) * sec_s / 3600
        rows.append(dict(what=f"sticker {j}", rate=p, measured=ok, alone=sec_s / p / 3600, cuts=h_s - rest,
                         waits=f"unlock {j}" if j in locked else "", tries=rates.tries["sticker " + j]))
    for c, (p, ok, sec) in ch.items():
        rows.append(dict(what=c, rate=p, measured=ok, alone=sec / p / 3600, cuts=sec / p / 3600,
                         waits="15 other challenges" if c == "c_jokerless_1" and CHALLENGES - len(challenges) < CHALLENGES - OPEN_WINS else "",
                         tries=rates.tries[c]))
    rows.sort(key=lambda r: -r["cuts"])
    return {"hours": {"unlocks": h_u, "challenges": h_c, "stickers": h_s, "total": h_u + h_c + h_s}, "rows": rows, "unknown": unknown}


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0], formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("dir")
    ap.add_argument("--name", required=True)
    ap.add_argument("--stickers-from", nargs=2, metavar=("DIR", "NAME"), help="take the sticker rates from this set, played with more sticker runs")
    ap.add_argument("--rate", action="append", default=[], metavar="CHALLENGE=WINS/GAMES@SECONDS", help="a rate measured outside the saves, in place of theirs")
    ap.add_argument("--locked", default="j_astronomer,j_stuntman", help="jokers locked on every save with no unlock on file")
    ap.add_argument("--top", type=int, default=25)
    ap.add_argument("--json")
    a = ap.parse_args()
    always = set(filter(None, a.locked.split(",")))
    sets, rates = load(a.dir, a.name), Rates()
    known = count(sets, always, rates, stickers=not a.stickers_from)
    if a.stickers_from:
        known |= count(load(*a.stickers_from), always, rates, unlocks=False)
    for spec in a.rate:
        c, rest = spec.split("=")
        frac, sec = rest.split("@")
        w, g = frac.split("/")
        rates.hit[c], rates.tries[c], rates.sec[c], rates.n[c] = int(w), int(g), float(sec) * int(g), int(g)
    known |= always
    when, sometimes = unlock_events(sets)
    names = {r["challenge"] for runs, _ in sets.values() for r in runs if r.get("challenge")} | {s.split("=")[0] for s in a.rate}
    per, spent = {}, defaultdict(float)
    for s, (runs, cplus) in sets.items():
        held, locked, done, undone = open_now(runs, known, sometimes, when[s], always, names)
        per[s] = dict(held=len(held), locked=sorted(locked), won=len(done), runs=len(runs),
                      **budget(rates, known - held, locked, undone, max(0, JOKERS - len(known))))
        for i, r in enumerate(runs, 1):
            kind = "to C+" if i <= cplus else "challenges" if r.get("challenge") else "unlocks" if r.get("phase") == "unlocks" else "stickers"
            spent[kind] += (r.get("seconds") or 0) / 3600 / len(sets)
    print("Hours spent so far, a save: " + ", ".join(f"{k} {v:.1f}" for k, v in spent.items()) + "\n")
    print("| Save | Stickers | Challenges | Locked | Hours left: unlocks | challenges | stickers | total |\n|---|---|---|---|---|---|---|---|")
    for s, b in sorted(per.items(), key=lambda x: x[1]["hours"]["total"]):
        h = b["hours"]
        print(f"| {s} | {b['held']} | {b['won']} | {len(b['locked'])} | {h['unlocks']:.1f} | {h['challenges']:.1f} | {h['stickers']:.1f} | {h['total']:.1f}{'+' if b['unknown'] else ''} |")
    cut, on = defaultdict(float), Counter()
    first = {}
    for b in per.values():
        for r in b["rows"]:
            cut[r["what"]] += r["cuts"] / len(per)
            on[r["what"]] += 1
            first.setdefault(r["what"], r)
    print("\n| What to work on | Cuts, hours a save | Open on | Rate a run | Tries | Alone, hours | Waits on |\n|---|---|---|---|---|---|---|")
    for w in sorted(cut, key=lambda k: -cut[k])[:a.top]:
        r = first[w]
        print(f"| {w} | {cut[w]:.2f} | {on[w]} of {len(per)} | {r['rate']:.5f}{'' if r['measured'] else ' (no win yet)'} | {r['tries']} | {r['alone']:.1f} | {r['waits']} |")
    unknown = Counter(u for b in per.values() for u in b["unknown"])
    if unknown:
        print("\nNo rate, never tried here (the totals are floors): " + "; ".join(f"{u} ({n} saves)" for u, n in unknown.most_common()))
    if a.json:
        json.dump({"spent": spent, "saves": per}, open(a.json, "w"), indent=1)


if __name__ == "__main__":
    main()
