"""Reads what train/priced.py prices a missing joker by from the work folder and writes train/prices.json (docs/hypotheses-cplusplus.md,
2026-12-24, the priced task). Counts only; train/priced.py turns them into prices.

  python3 tools/prices.py [work folder]        about a minute

  runs, wins, jokers   the 12 copies' Gold deck runs, the ones won, and the Gold wins holding each joker, without cpp3-006's own (they started from it)
  stake                the win-counts test's Stake arm: for each joker, [Gold wins on lists where it was open, those that held it]
  antes                the same test, ante by ante: [Stake games that reached it, won, rule games whose first forced take was there, won]
  decks                the 14 saves' Gold runs on each deck, up to and including its first Gold win: [runs, wins]
"""
import json
import os
import re
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, "train")]
GOLD = 8
COPIES = [f"cplus3-machine/finish/c{i:02d}" for i in range(1, 13)]
SAVES = [f"saves/cplus3/cpp3-{i:03d}.jsonl" for i in range(1, 13)] + ["saves/fresh/fresh-001.jsonl", "saves/fresh/fresh-002.jsonl"]


def table(text, start):
    """The Lua table that opens at text[start]."""
    depth = 0
    for i in range(start, len(text)):
        depth += (text[i] == "{") - (text[i] == "}")
        if not depth:
            return text[start:i + 1]
    raise ValueError("the table doesn't close")


def gold_wins(path):
    """{joker: Gold wins holding it} from a profile, read by key name: the order of the fields differs between profiles."""
    with open(path) as f:
        pack = json.load(f)["profile_pack"]
    mark = '["joker_usage"]='
    usage, out = table(pack, pack.index(mark) + len(mark)), {}
    for m in re.finditer(r'\["(j_\w+)"\]=', usage):
        one = table(usage, m.end())
        won = one.find('["wins"]=')
        n = re.search(rf"\[{GOLD}\]=(\d+)", table(one, won + len('["wins"]='))) if won >= 0 else None
        out[m[1]] = int(n[1]) if n else 0
    return out


def gold_runs(path):
    """The deck runs at Gold in a run list: (deck, won)."""
    with open(path) as f:
        rs = (json.loads(x) for x in f if f'"stake": {GOLD}' in x)
        return [(r["back"], bool(r["progress"]["won"])) for r in rs if r["stake"] == GOLD and not r["challenge"]]


def test_counts(path, jokers):
    """(stake, antes) of the win-counts test."""
    import savelist
    with open(path) as f:
        games = [json.loads(x) for x in f]
    opened, held, antes = Counter(), Counter(), {a: [0, 0, 0, 0] for a in range(1, GOLD + 1)}
    for g in games:
        s = g["stake"]
        for a in antes:
            if s["won"] or s["ante"] >= a:
                antes[a][0] += 1
                antes[a][1] += s["won"]
        forced = next((m["ante"] for m in g["moves"] if m["why"] == "take" and not m["own"]), None)
        if forced is not None:
            antes[forced][2] += 1
            antes[forced][3] += g["rule"]["won"]
        if s["won"]:
            real = {b[6:] for b in savelist.draw("real", g["seed"], jokers) if b.startswith("joker:")}
            got = {b[6:] for b in s["boxes"] if b.startswith("joker:")}
            if len(real) != g["open"] or not got <= real:
                raise SystemExit(f"{g['seed']}: not the list it was played with")
            opened.update(real)
            held.update(got)
    return {k: [opened[k], held[k]] for k in sorted(jokers) if opened[k]}, antes


def main():
    work = sys.argv[1] if len(sys.argv) > 1 else os.environ.get("BALATRO_WORK", os.path.expanduser("~/balatro-work"))
    start, jokers = gold_wins(f"{work}/cplus3-machine/cpp3-006.json"), Counter()
    for c in COPIES:
        own = gold_wins(f"{work}/{c}.json")
        jokers.update({k: n - start.get(k, 0) for k, n in own.items()})
    with ProcessPoolExecutor(4) as pool:
        lists = list(pool.map(gold_runs, [f"{work}/{c}.jsonl" for c in COPIES] + [f"{work}/{s}" for s in SAVES]))
    copies, decks = [r for rs in lists[:len(COPIES)] for r in rs], {}
    for rs in lists[len(COPIES):]:
        done = set()
        for back, won in rs:
            if back not in done:
                d = decks.setdefault(back, [0, 0])
                d[0] += 1
                d[1] += won
                done |= {back} if won else set()
    if len(jokers) != 150 or len(decks) != 15 or {d[1] for d in decks.values()} != {len(SAVES)}:
        raise SystemExit(f"{len(jokers)} jokers, {len(decks)} decks: {decks}")
    stake, antes = test_counts(f"{work}/experiments/win-counts/games.jsonl", set(jokers))
    out = {"runs": len(copies), "wins": sum(won for _, won in copies), "jokers": dict(sorted(jokers.items())), "stake": stake, "antes": antes,
           "decks": dict(sorted(decks.items()))}
    with open(os.path.join(ROOT, "train", "prices.json"), "w") as f:
        f.write("{\n" + ",\n".join(f'"{k}": {json.dumps(v)}' for k, v in out.items()) + "\n}\n")
    print(f"{out['runs']} Gold runs, {out['wins']} won; antes {antes}; decks {decks}")


if __name__ == "__main__":
    main()
