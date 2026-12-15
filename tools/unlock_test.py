"""Stage 2's registered test (docs/hypotheses-v7.md, 2026-12-14 16:53 section). Plays one or more policies at
temperature 0 on the same seeds at White, on a save's profile (every game starts from its unlock state, in save
mode, so the game's own unlock checks fire), and counts per joker the games it unlocks in, plus wins. Scores U1-U3
when given exactly two weights (the trained run first, add7 second).

  python3 tools/unlock_test.py --src ~/balatro/local/source --profile saves/cplus2_profile.json \\
      --weights runs/v7xs-unlock/latest.pt runs/v7xs-add7/best.pt --games 200 --workers 12 --out v7_unlock/test.json
"""
import argparse
import json
import multiprocessing as mp
import os
import random
import sys
import traceback
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "train"))
sys.path.insert(0, os.path.join(ROOT, "harness"))
DECKS = ["b_checkered", "b_red", "b_blue", "b_erratic", "b_yellow"]
W = {}


def load(src, weights, profile):
    import torch
    from argparse import Namespace
    from model import make_model
    from sim import Sim, sim_kwargs
    ck = torch.load(weights, map_location="cpu", weights_only=False)
    cfg = dict(ck["provenance"]["config"])
    cfg.update(src=src, verify_wins=False, save_games="none", eval_temp=0.0, survive=0, shun_stickers=0, no_skip=0,
               backs=[], stakes=[], challenges=[], unlock_profile=profile, stake=1)
    args = Namespace(**cfg)
    sim = Sim(args.src, args.mods, mode=args.actions, enc=args.enc, **sim_kwargs(args))
    assert list(sim.vocab) == list(ck["vocab"]), f"{weights}: vocabulary differs"
    model = make_model(args, len(sim.vocab))
    model.load_state_dict(ck["model"])
    model.eval()
    return {"args": args, "sim": sim, "model": model, "state": model.state_dict(), "it": ck.get("iteration", 0)}


def init(src, weights, profile):
    import torch
    torch.set_num_threads(1)
    import train as T
    from rewards import REWARDS
    W.update(T=T, R=REWARDS, m={w: load(src, w, profile) for w in weights})


def one(task):
    w, deck, seed = task
    try:
        m = W["m"][w]
        m["args"].back = deck
        ep = W["T"].play_games(m["sim"], m["model"], W["R"][m["args"].reward], random.Random(0), m["args"], 0,
                               (m["state"], [seed], "eval", m["it"], 0), set())[0]
        p = ep["progress"]
        return {"weights": w, "deck": deck, "seed": seed, "won": bool(p["won"]), "ante": p["ante"],
                "unlocked": list(p.get("unlocked_keys", []))}
    except Exception as e:
        return {"weights": w, "deck": deck, "seed": seed, "error": traceback.format_exc()[-2000:],
                **({"stuck": e.record} if hasattr(e, "record") else {})}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", required=True)
    ap.add_argument("--profile", required=True)
    ap.add_argument("--weights", nargs="+", required=True)
    ap.add_argument("--games", type=int, default=200, help="seeds per deck")
    ap.add_argument("--workers", type=int, default=12)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    from common import rand_seed
    rng = random.Random("v7-unlock-test")
    seeds = [rand_seed(rng) for _ in range(a.games)]
    tasks = [(w, d, s) for w in a.weights for d in DECKS for s in seeds]
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    recs = []
    with mp.get_context("spawn").Pool(a.workers, initializer=init, initargs=(a.src, a.weights, a.profile)) as pool:
        for i, r in enumerate(pool.imap_unordered(one, tasks, chunksize=4), 1):
            recs.append(r)
            if i % 200 == 0:
                print(f"{i} of {len(tasks)} games", flush=True)
    with open(a.out, "w") as f:
        for r in recs:
            f.write(json.dumps(r) + "\n")
    locked = json.load(open(a.profile))["locked"].get("Joker", [])
    summary = {}
    for w in a.weights:
        rs = [r for r in recs if r["weights"] == w and "error" not in r]
        errs = sum(1 for r in recs if r["weights"] == w and "error" in r)
        c = Counter(k for r in rs for k in r["unlocked"])
        wins = sum(r["won"] for r in rs)
        summary[w] = {"games": len(rs), "errors": errs, "wins": wins, "unlocks": dict(c)}
        print(f"\n{w}: {len(rs)} games ({errs} errors), won {wins} ({100 * wins / max(len(rs), 1):.1f}%)")
        print(f"  jokers unlocked in at least one game: {len(c)} of {len(locked)}")
        for k in locked:
            print(f"  {k:<20} {c.get(k, 0):>5} games")
    if len(a.weights) == 2:
        t, b = (summary[w] for w in a.weights)
        n_t, n_b = len(t["unlocks"]), len(b["unlocks"])
        print(f"\nU1 (trained unlocks >= 4 of the 15 in some game, add7 <= 1): {'HIT' if n_t >= 4 and n_b <= 1 else 'MISS'}"
              f" ({n_t}, {n_b})")
        u2 = not any(k in t["unlocks"] for k in ("j_merry_andy", "j_wee"))
        print(f"U2 (Merry Andy and Wee Joker in no game): {'HIT' if u2 else 'MISS'}")
        rate = lambda s: s["wins"] / max(s["games"], 1)   # noqa: E731
        print(f"U3 (trained win rate >= 90% of add7's): {'HIT' if rate(t) >= 0.9 * rate(b) else 'MISS'} "
              f"({100 * rate(t):.1f}% vs {100 * rate(b):.1f}%)")
    with open(a.out.replace(".jsonl", "") + "_summary.json", "w") as f:
        json.dump(summary, f, indent=1)


if __name__ == "__main__":
    main()
