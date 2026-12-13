"""Which jokers have a Gold-stake win, by source: the jokers held at each verified Gold win (a joker's Gold sticker
comes from a run won while holding it). Completionist++ = all 150.

Each input is a routes file (wins/routes.jsonl format). A route that carries `jokers_held` is taken as it is; one that
doesn't is replayed on the fast sim to read it (the game's own state at the win), and kept only if the replay wins.

  python3 tools/gold_jokers.py --src ~/balatro/local/source --out <file.json> \
      published=wins/routes.jsonl v7=<folder>/*.jsonl teacher_7d=<gold_stickers.json> ...

A `name=<file>.json` input is a {joker key: wins} table (teach_az's sticker counts) and is reported but not replayed.
"""
import argparse
import glob
import json
import os
import sys
from collections import Counter
from multiprocessing import Pool

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "train"))
_SIMS = {}


def replay(job):
    src, r = job
    from sim import Sim
    key = (r.get("actions", "ordered-capped"), r.get("enc", 2))
    if key not in _SIMS:
        _SIMS[key] = Sim(src, fast=True, mode=key[0], enc=key[1])
    sim = _SIMS[key]
    try:
        p, n, f, e = sim.replay(r["seed"], r["back"], r["stake"], r["acts"])
        return r["seed"], r["back"], (sim.env.jokers_held() if p["won"] and not e else None)
    except Exception as ex:  # noqa: BLE001
        return r["seed"], r["back"], None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("inputs", nargs="+", help="name=path-or-glob")
    ap.add_argument("--src", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--workers", type=int, default=12)
    a = ap.parse_args()
    per, nwins, failed = {}, {}, {}
    for spec in a.inputs:
        name, pat = spec.split("=", 1)
        files = sorted(glob.glob(os.path.expanduser(pat)))
        c = per.setdefault(name, Counter())
        if len(files) == 1 and files[0].endswith(".json"):
            c.update({k: int(v) for k, v in json.load(open(files[0])).items()})
            nwins[name] = None
            continue
        gold = [json.loads(l) for f in files for l in open(f) if l.strip()]
        gold = [r for r in gold if r.get("stake") == 8 and not r.get("challenge") and r.get("acts")]
        have = [r for r in gold if r.get("jokers_held") is not None]
        todo = [r for r in gold if r.get("jokers_held") is None]
        for r in have:
            c.update(set(r["jokers_held"]))
        bad = 0
        if todo:
            with Pool(a.workers) as pool:
                for seed, back, held in pool.imap_unordered(replay, [(a.src, r) for r in todo]):
                    if held is None:
                        bad += 1
                    else:
                        c.update(set(held))
        nwins[name], failed[name] = len(gold) - bad, bad
        print(f"{name}: {len(gold)} Gold wins ({len(have)} with lineups, {len(todo)} replayed, {bad} failed)", flush=True)
    from sim import Sim
    s = Sim(a.src, fast=True, mode="ordered-capped", enc=2)
    all_keys = sorted(v for v in s.vocab if v.startswith("j_"))
    union = set().union(*[set(c) for c in per.values()])
    lines = [f"jokers in the game: {len(all_keys)}"]
    for name, c in per.items():
        miss = [k for k in all_keys if k not in c]
        lines.append(f"{name}: {len(all_keys) - len(miss)}/{len(all_keys)} with a Gold win"
                     + (f" ({nwins[name]} wins)" if nwins.get(name) else "") + f"; missing {len(miss)}: {', '.join(miss)}")
    own = set().union(*[set(c) for n, c in per.items() if not n.startswith("teacher")])
    lines.append(f"chud's bots (all but teacher*): {len(own & set(all_keys))}/{len(all_keys)}; missing: "
                 + ", ".join(k for k in all_keys if k not in own))
    lines.append(f"all sources: {len(union & set(all_keys))}/{len(all_keys)}; missing: "
                 + ", ".join(k for k in all_keys if k not in union))
    print("\n".join(lines))
    json.dump({"jokers": all_keys, "per_source": {n: dict(c) for n, c in per.items()}, "wins": nwins,
               "failed": failed, "summary": lines}, open(a.out, "w"), indent=1)


if __name__ == "__main__":
    main()
