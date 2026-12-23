"""The small test of algorithm 2 (docs/hypotheses-cplusplus.md): one policy at temperature 0 on the same fresh seeds, with the final
jokers rehearsed and without, one deck at Gold. Every game starts from the same record: the profile's locked jokers locked, and the
jokers it has a Gold sticker for already done. Counts new stickers a game, so a joker counts once per game it is won with.

  python3 tools/rehearsal_test.py --src <game source> --weights <best.pt> --profile <save profile.json> --games 200 --workers 2 \\
                                  --seed-set <name> --out <file.jsonl>

Resumes: finished seeds are skipped. Ends with one JSON line of results.

--before FILE (rehearsal-fair, docs/hypotheses-cplusplus.md 2026-12-21): an earlier games file of the same seeds. The plain arm uses no
copy, so it must play every seed move for move as there: `plain_before` counts the seeds both scored and those whose plain game differs,
and `on_before_seeds` gives the totals over the seeds both scored.
"""
import argparse
import json
import math
import multiprocessing as mp
import os
import random
import sys
import time
import traceback

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "train"))
sys.path.insert(0, os.path.join(ROOT, "harness"))
W = {}


def init(a):
    import torch
    torch.set_num_threads(1)
    import rollout
    from argparse import Namespace
    from model import make_model
    from rehearse import Rehearser
    from rewards import REWARDS
    from sim import Sim, sim_kwargs
    ck = torch.load(a.weights, map_location="cpu", weights_only=False)
    cfg = dict(ck["provenance"]["config"])
    cfg.update(src=a.src, verify_wins=False, save_games="none", eval_temp=0.0, survive=0, shun_stickers=0, no_skip=0, back=a.back,
               stake=8, backs=[], stakes=[], challenges=[], stuck_ends=True, unlock_profile=None, lists=None, win_boxes=None)
    args = Namespace(**cfg)
    sim = Sim(args.src, args.mods, mode=args.actions, enc=args.enc, **sim_kwargs(args))
    prof = json.load(open(a.profile))
    sim.env.set_locked(k for keys in prof["locked"].values() for k in keys)
    model = make_model(args, len(sim.vocab))
    model.load_state_dict(ck["model"])
    model.eval()
    needs = set(sim.env.joker_keys()) - set(prof["jokers_gold"])
    W.update(sim=sim, args=args, model=model, state=model.state_dict(), needs=needs, play=rollout.play_games,
             reward=REWARDS[args.reward], chooser=Rehearser(lambda: needs))


def one(seed):
    out = {"seed": seed}
    for arm in ("plain", "rehearsed"):
        W["args"].chooser = W["chooser"] if arm == "rehearsed" else None
        t = time.time()
        try:
            ep = W["play"](W["sim"], W["model"], W["reward"], random.Random(0), W["args"], 0, (W["state"], [seed], "eval", 0, 0), set())[0]
        except Exception:  # noqa: BLE001
            return {"seed": seed, "arm": arm, "error": traceback.format_exc()[-1500:]}
        p = ep["progress"]
        held = ep.get("jokers_held") or []
        out[arm] = {"won": bool(p["won"]), "ante": p["ante"], "new": sorted(set(held) & W["needs"]) if p["won"] else [],
                    "n": ep["n"], "acts": ep["acts"], "desc": ep["desc"], "final": ep["final"], "seconds": round(time.time() - t, 1)}
    out["log"] = W["chooser"].log
    return out


def totals(recs):
    n, out = len(recs), {"games": len(recs)}
    for arm in ("plain", "rehearsed"):
        out[arm] = {"won": sum(r[arm]["won"] for r in recs), "new_stickers": sum(len(r[arm]["new"]) for r in recs),
                    "different_jokers": len({j for r in recs for j in r[arm]["new"]}),
                    "seconds_a_game": round(sum(r[arm]["seconds"] for r in recs) / max(n, 1), 1)}
    d = [len(r["rehearsed"]["new"]) - len(r["plain"]["new"]) for r in recs]
    w = [r["rehearsed"]["won"] - r["plain"]["won"] for r in recs]

    def ci(v):
        m = sum(v) / len(v)
        se = math.sqrt(sum((x - m) ** 2 for x in v) / max(len(v) - 1, 1) / len(v))
        return [round(100 * x, 2) for x in (m, m - 1.96 * se, m + 1.96 * se)]
    for name, v in (("extra_stickers_per_100_games", d), ("win_rate_change_points", w)):
        out[name] = dict(zip(("mean", "low95", "high95"), ci(v)))
    out["times_as_many"] = round(out["rehearsed"]["new_stickers"] / max(out["plain"]["new_stickers"], 1), 2)
    out["runs"] = 2 * n
    out["hours"] = round(sum(r[arm]["seconds"] for r in recs for arm in ("plain", "rehearsed")) / 3600, 3)
    return out


def main():
    ap = argparse.ArgumentParser()
    for k in ("src", "weights", "profile", "out", "seed-set"):
        ap.add_argument(f"--{k}", required=True)
    ap.add_argument("--back", default="b_blue")
    ap.add_argument("--games", type=int, default=200)
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--before", default=None, help="an earlier games file of the same seeds: compare the plain arm game for game")
    a = ap.parse_args()
    from common import rand_seed
    rng = random.Random(f"rehearsal-{a.seed_set}")
    seeds = [rand_seed(rng) for _ in range(a.games)]
    recs = [json.loads(x) for x in open(a.out)] if os.path.exists(a.out) else []
    done = {r["seed"] for r in recs}
    with open(a.out, "a") as f, mp.get_context("spawn").Pool(a.workers, initializer=init, initargs=(a,)) as pool:
        for r in pool.imap_unordered(one, [s for s in seeds if s not in done]):
            recs.append(r)
            f.write(json.dumps(r) + "\n")
            f.flush()
    errors = [r for r in recs if "error" in r]
    good = [r for r in recs if "error" not in r]
    for r in errors[:3]:          # kept in the file: a game that fails is reported, not played again
        print(r["seed"], r["error"])
    out = {"finished": len(recs) >= a.games, "errors": len(errors), **(totals(good) if good else {})}
    if a.before:
        old = {r["seed"]: r for r in map(json.loads, open(a.before)) if "error" not in r}
        both = [r for r in good if r["seed"] in old]
        differ = sorted(r["seed"] for r in both if (r["plain"]["acts"], r["plain"]["won"], r["plain"]["new"])
                        != (old[r["seed"]]["plain"]["acts"], old[r["seed"]]["plain"]["won"], old[r["seed"]]["plain"]["new"]))
        out["plain_before"] = {"compared": len(both), "differ": len(differ), "seeds_differ": differ[:20]}
        out["on_before_seeds"] = totals(both) if both else None
    print(json.dumps(out))


if __name__ == "__main__":
    main()
