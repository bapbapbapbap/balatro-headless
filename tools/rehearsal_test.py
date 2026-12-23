"""The small test of algorithm 2 (docs/hypotheses-cplusplus.md): one policy at temperature 0 on the same fresh seeds, with the final
jokers rehearsed and without, one deck at Gold. Every game starts from the same record: the profile's locked jokers locked, and the
jokers it has a Gold sticker for already done. Counts new stickers a game, so a joker counts once per game it is won with.

  python3 tools/rehearsal_test.py --src <game source> --weights <best.pt> --profile <save profile.json> --games 200 --workers 2 \\
                                  --seed-set <name> --out <file.jsonl>

Resumes: finished seeds are skipped. Ends with one JSON line of results.

--before FILE (rehearsal-fair, docs/hypotheses-cplusplus.md 2026-12-21): an earlier games file of the same seeds. The plain arm uses no
copy, so it must play every seed move for move as there: `plain_before` counts the seeds both scored and those whose plain game differs,
and `on_before_seeds` gives the totals over the seeds both scored.

--list real (last-shop, docs/hypotheses-cplusplus.md 2026-12-23) tests the last-shop rule instead (Rehearser's few): both arms play with
goals.Stake (reward 4, packs 0.25), "stake" without a Rehearser and "rule" with it. Each game has a real C+++ list (train/savelist.py)
drawn from its seed; the seeds are the first --games of the seed set whose list has FEW jokers open or fewer. The arms of a seed are
played back to back, and which goes first alternates. Reports boxes a game and an hour, wins and the paired differences, for all of
them and for 1 to 3 and 4 to 10 open apart. It takes no --profile.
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
sys.path.insert(0, os.path.join(ROOT, "tools"))
from eval_ladder import FEW, box_counts, paired, stake_plan, wilson  # noqa: E402
W = {}
STAKE_REWARD = 4.0
GROUPS = {"all": (1, FEW), "open_1_3": (1, 3), "open_4_10": (4, FEW)}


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
               stake=8, backs=[], stakes=[], challenges=[], stuck_ends=True, unlock_profile=None, lists=a.list, win_boxes=None)
    args = Namespace(**cfg)
    sim = Sim(args.src, args.mods, mode=args.actions, enc=args.enc, **sim_kwargs(args))
    if not a.list:
        prof = json.load(open(a.profile))
        sim.env.set_locked(k for keys in prof["locked"].values() for k in keys)
    model = make_model(args, len(sim.vocab))
    model.load_state_dict(ck["model"])
    model.eval()
    W.update(sim=sim, args=args, model=model, state=model.state_dict(), play=rollout.play_games, reward=REWARDS[args.reward])
    if a.list:
        from unlock_search import Chain
        plan, open_ = stake_plan(sim, STAKE_REWARD), lambda: {b[6:] for b in sim.boxes - sim.list_start if b.startswith("joker:")}
        rule = Rehearser(open_, few=FEW)
        W.update(rule=rule, choosers={"stake": plan, "rule": Chain([plan, rule])})
        return
    needs = set(sim.env.joker_keys()) - set(prof["jokers_gold"])
    W.update(needs=needs, chooser=Rehearser(lambda: needs))


def one_listed(job):
    """--list: both arms of a seed; second: the rule's arm goes first."""
    seed, second = job
    out, sim = {"seed": seed}, W["sim"]
    for arm in ("rule", "stake") if second else ("stake", "rule"):
        W["args"].chooser, t = W["choosers"][arm], time.time()
        try:
            ep = W["play"](sim, W["model"], W["reward"], random.Random(0), W["args"], 0, (W["state"], [seed], "eval", 0, 0), set())[0]
        except Exception:  # noqa: BLE001
            return {"seed": seed, "arm": arm, "error": traceback.format_exc()[-1500:]}
        p = ep["progress"]
        out[arm] = {"won": bool(p["won"]), "ante": p["ante"], "hardest": p["hardest"], "boxes": p["boxes"], "held": ep.get("jokers_held") or [],
                    "n": ep["n"], "acts": ep["acts"], "desc": ep["desc"], "final": ep["final"], "seconds": round(time.time() - t, 2)}
        out["open"] = sum(b.startswith("joker:") for b in sim.boxes - sim.list_start)
    r = W["rule"]
    out["search"] = {"shops": r.shops, "rerolls": r.searched, "came_up": r.came_up, "log": r.log}
    return out


def swaps(r):
    """The jokers the rule took by a swap in this game."""
    return [x["pick"]["take"] for x in r["search"]["log"] if isinstance(x["pick"], dict)]


def group(recs):
    """Both arms of --list on these seeds, what the rule did, and the paired differences."""
    from collections import Counter
    out, n = {"pairs": len(recs)}, len(recs)
    for arm in ("stake", "rule"):
        won = sum(r[arm]["won"] for r in recs)
        low, high = wilson(won, n)
        out[arm] = {**box_counts([{**r[arm], "open": r["open"]} for r in recs]), "won": won, "rate": round(won / n, 5), "rate_low95": round(low, 5),
                    "rate_high95": round(high, 5), "seconds_a_game": round(sum(r[arm]["seconds"] for r in recs) / n, 2),
                    "by_joker": dict(Counter(b[6:] for r in recs for b in r[arm]["boxes"] if b.startswith("joker:")).most_common())}
    d = paired([len(r["rule"]["boxes"]) - len(r["stake"]["boxes"]) for r in recs], digits=6)
    w = paired([100 * (r["rule"]["won"] - r["stake"]["won"]) for r in recs])
    out.update(zip(("boxes_diff", "boxes_low95", "boxes_high95", "won_points_diff", "won_points_low95", "won_points_high95"), d + w))
    x, y = out["rule"]["boxes_per_hour"], out["stake"]["boxes_per_hour"]
    out.update(per_hour_diff=round(x - y, 4), per_hour_ratio=round(x / y, 3) if y else None)
    last = [r for r in recs if r["search"]["shops"]]
    swapped = [r for r in last if swaps(r)]
    up = [r for r in last if r["search"]["came_up"]]
    out["search"] = {"reached_last_shop": len(last), "rerolls": sum(r["search"]["rerolls"] for r in last), "games_came_up": len(up),
                     "came_up_after_a_reroll": sum(max(r["search"]["came_up"].values()) > 0 for r in up), "games_swapped": len(swapped),
                     "swapped_and_won": sum(r["rule"]["won"] for r in swapped),
                     "swapped_and_ticked": sum(any("joker:" + k in r["rule"]["boxes"] for k in swaps(r)) for r in swapped)}
    return out


def listed_totals(recs):
    n = len(recs)
    out = {k: group(g) for k, (a, b) in GROUPS.items() if len(g := [r for r in recs if a <= r["open"] <= b]) > 1}
    return {"runs": 2 * n, "hours": round(sum(r[arm]["seconds"] for r in recs for arm in ("stake", "rule")) / 3600, 3), **out}


def few_open(src, rng, games):
    """The first seeds of this stream whose real list has FEW jokers open or fewer."""
    import savelist
    from common import rand_seed
    from env import BalatroEnv
    jokers, seeds = BalatroEnv(src).joker_keys(), []
    while len(seeds) < games:
        s = rand_seed(rng)
        if sum(b.startswith("joker:") for b in savelist.draw("real", s, jokers)) <= FEW:
            seeds.append(s)
    return seeds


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
    for k in ("src", "weights", "out", "seed-set"):
        ap.add_argument(f"--{k}", required=True)
    ap.add_argument("--profile", help="needed without --list")
    ap.add_argument("--list", default=None, choices=["real"], help="test the last-shop rule on real C+++ lists with few jokers open")
    ap.add_argument("--back", default="b_blue")
    ap.add_argument("--games", type=int, default=200)
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--before", default=None, help="an earlier games file of the same seeds: compare the plain arm game for game")
    a = ap.parse_args()
    if bool(a.profile) == bool(a.list) or a.list and a.before:
        ap.error("--profile or --list, not both; --before goes with --profile")
    from common import rand_seed
    rng = random.Random(f"rehearsal-{a.seed_set}")
    seeds = few_open(a.src, rng, a.games) if a.list else [rand_seed(rng) for _ in range(a.games)]
    recs = [json.loads(x) for x in open(a.out)] if os.path.exists(a.out) else []
    done = {r["seed"] for r in recs}
    todo = [(s, i % 2 == 1) if a.list else s for i, s in enumerate(seeds) if s not in done]
    t0 = time.time()
    if todo:
        with open(a.out, "a") as f, mp.get_context("spawn").Pool(a.workers, initializer=init, initargs=(a,)) as pool:
            for i, r in enumerate(pool.imap_unordered(one_listed if a.list else one, todo), 1):
                recs.append(r)
                f.write(json.dumps(r) + "\n")
                f.flush()
                if i % 100 == 0:
                    print(f"{time.strftime('%H:%M:%S')}  {len(recs)} of {len(seeds)} pairs, {(len(todo) - i) * (time.time() - t0) / i / 3600:.2f} h left", flush=True)
    errors = [r for r in recs if "error" in r]
    good = [r for r in recs if "error" not in r]
    for r in errors[:3]:          # kept in the file: a game that fails is reported, not played again
        print(r["seed"], r["error"])
    out = {"finished": len(recs) >= a.games, "errors": len(errors),
           **((listed_totals if a.list else totals)(good) if good else {})}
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
