"""The paired test of train/counts.py (docs/hypotheses-cplusplus.md, 2026-12-23, the win-counts task): add7 on Blue at Gold, temperature 0, each
seed with a real C+++ list drawn from it (train/savelist.py), played twice back to back in one worker: with goals.Stake alone ("stake") and with
the rule around it ("rule"). Which goes first alternates.

  python3 tools/counts_test.py --src <game source> --weights <best.pt> --seed-set <name> --games 2000 --workers 10 --out <file.jsonl>
  ... --size <size.json>            writes how many pairs the test should have, from the ones played; --games-from <size.json> reads it

A game's score is what its boxes are worth less its own hours, a box being worth the hours the 12 copies spent per sticker at that many open
jokers (prices). Resumes: finished seeds are skipped. Ends with one JSON line of results (experiments/win-counts.toml).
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
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, d) for d in ("train", "harness", "tools")]
from eval_ladder import STICKER_HOURS, box_counts, build, paired, stake_plan, wilson  # noqa: E402
W = {}
ARMS = ("stake", "rule")
REST_ON = 10                # stickers under a price, boxes under a ratio
COPIES = 12
GROUPS = {"all": (0, 150), "open_1_3": (1, 3), "open_4_10": (4, 10), "open_1_10": (1, 10), "open_11_30": (11, 30), "open_31_up": (31, 150)}


# ---------------- what a box is worth ----------------

def join(parts, enough):
    """Neighbours joined from the first on until enough(joined); what is left over at the end joins the last. parts: [(lowest, highest, *numbers)]."""
    out, now = [], None
    for p in parts:
        now = p if now is None else (now[0], p[1], *(x + y for x, y in zip(now[2:], p[2:])))
        if enough(now):
            out.append(now)
            now = None
    if now is not None and out:
        b = out.pop()
        out.append((b[0], now[1], *(x + y for x, y in zip(b[2:], now[2:]))))
    return out


def pools():
    """[(fewest open, most open, the copies' hours, their stickers)], each on at least REST_ON stickers."""
    import savelist
    start, moments = savelist.moments()
    hours, new = Counter(), Counter()
    with open(os.path.join(ROOT, "train", "copy_lists.json")) as f:
        copies = json.load(f)["copies"].values()
    for copy in copies:
        n = 150 - len(start)
        for h, got, _ in copy:
            hours[n] += h
            new[n] += len(got)
            n -= len(got)
    return join([(n, n, hours[n], new[n]) for n in range(1, 151 - len(start))], lambda p: p[3] >= REST_ON)


def pool_of(ps, n):
    return next((p for p in ps if n <= p[1]), ps[-1])


def score(ps, r, arm):
    _, _, hours, stickers = pool_of(ps, r["open"])
    return len(r[arm]["boxes"]) * hours / stickers - r[arm]["seconds"] / 3600


def sticker_hours(ps, recs):
    """A save's sticker hours estimated for each arm: the copies' hours at each count x Stake's boxes an hour there / the arm's."""
    parts = []
    for lo, hi, hours, _ in ps:
        g = [r for r in recs if pool_of(ps, r["open"])[0] == lo]
        parts.append((lo, hi, hours / COPIES, *(x for arm in ARMS for x in (sum(len(r[arm]["boxes"]) for r in g), sum(r[arm]["seconds"] for r in g) / 3600))))
    joined = join(parts, lambda p: min(p[3], p[5]) >= REST_ON)
    if not joined:
        return {"stake": None, "rule": None, "ratio": None, "pools": []}
    rows = [{"open": [p[0], p[1]], "copies_hours": round(p[2], 3), "stake_boxes": p[3], "rule_boxes": p[5], "ratio": (p[3] / p[4]) / (p[5] / p[6])} for p in joined]
    stake, rule = sum(p[2] for p in joined), sum(p[2] * x["ratio"] for p, x in zip(joined, rows))
    return {"stake": round(stake, 3), "rule": round(rule, 3), "ratio": round(rule / stake, 4), "pools": [{**x, "ratio": round(x["ratio"], 4)} for x in rows]}


# ---------------- playing ----------------

def init(a):
    """A worker's set-up. A failure is kept for its first job: a pool replaces a worker that dies here, for ever."""
    try:
        set_up(a)
    except Exception:  # noqa: BLE001
        W["failed"] = traceback.format_exc()


def set_up(a):
    import torch
    torch.set_num_threads(1)
    import rollout
    from argparse import Namespace
    from counts import Counts
    from rewards import REWARDS
    m = build(Namespace(weights=a.weights, src=a.src, temp=0.0, survive=0, shun_stickers=0, no_skip=0, back=a.back, stake=8, list="real", profile=None, policy="model"))
    m["args"].stuck_ends = True
    sim = m["sim"]
    rule = Counts(stake_plan(sim, 4.0), lambda: f"deck:{a.back}" in sim.list_start)
    W.update(m, play=rollout.play_games, reward=REWARDS[m["args"].reward], choosers={"stake": stake_plan(sim, 4.0), "rule": rule})


def one(job):
    """Both arms of a seed; second: the rule's goes first."""
    if "failed" in W:
        raise RuntimeError(W["failed"])
    seed, second = job
    out, sim = {"seed": seed}, W["sim"]
    for arm in ARMS[::-1] if second else ARMS:
        W["args"].chooser, t = W["choosers"][arm], time.time()
        try:
            ep = W["play"](sim, W["model"], W["reward"], random.Random(0), W["args"], 0, (W["state"], [seed], "eval", 0, 0), set())[0]
        except Exception:  # noqa: BLE001
            return {"seed": seed, "arm": arm, "error": traceback.format_exc()[-1500:]}
        p = ep["progress"]
        out[arm] = {"won": bool(p["won"]), "ante": p["ante"], "boxes": p["boxes"], "n": ep["n"], "acts": ep["acts"], "final": ep["final"],
                    "seconds": round(time.time() - t, 2)}
        out["open"] = sum(b.startswith("joker:") for b in sim.boxes - sim.list_start)
    out["moves"] = W["choosers"]["rule"].moves
    if out["rule"]["acts"] == out["stake"]["acts"]:
        out["rule"]["acts"] = None          # the same game
    return out


# ---------------- results ----------------

def did(recs):
    """What the rule did."""
    def of(r, why):
        return [m for m in r["moves"] if m["why"] == why]
    took = [r for r in recs if of(r, "take")]
    forced = [r for r in took if not all(m["own"] for m in of(r, "take"))]
    rolled = [len(of(r, "reroll")) for r in recs if of(r, "reroll")]

    def ended(g):
        return {"games": len(g), "won": sum(r["rule"]["won"] for r in g), "won_with_stake": sum(r["stake"]["won"] for r in g),
                "ticked": sum(bool({"joker:" + m["key"] for m in of(r, "take")} & set(r["rule"]["boxes"])) for r in g)}
    by = {}
    for r in took:
        by.setdefault(of(r, "take")[0]["ante"], []).append(r)
    return {"games_changed": sum(r["rule"]["acts"] is not None for r in recs), "took": ended(took), "took_against_stake": ended(forced),
            "took_by_first_ante": {str(k): ended(by[k]) for k in sorted(by)}, "sold_to_take": sum(len(of(r, "sell")) for r in recs),
            "sales_refused": sum(len(of(r, "keep")) for r in recs), "games_rerolled": len(rolled), "rerolls": sum(rolled), "most_rerolls": max(rolled, default=0),
            "rerolled_then_took": sum(any(m["why"] == "take" and m["step"] > of(r, "reroll")[0]["step"] for m in r["moves"]) for r in recs if of(r, "reroll"))}


def group(ps, recs):
    n, out = len(recs), {"pairs": len(recs)}
    for arm in ARMS:
        won = sum(r[arm]["won"] for r in recs)
        low, high = wilson(won, n)
        out[arm] = {**box_counts([{**r[arm], "open": r["open"]} for r in recs]), "won": won, "rate": round(won / n, 5), "rate_low95": round(low, 5),
                    "rate_high95": round(high, 5), "seconds_a_game": round(sum(r[arm]["seconds"] for r in recs) / n, 2),
                    "score_mean": round(sum(score(ps, r, arm) for r in recs) / n, 7),
                    "by_joker": dict(Counter(b[6:] for r in recs for b in r[arm]["boxes"] if b.startswith("joker:")).most_common())}
    for name, xs, digits in (("score", [score(ps, r, "rule") - score(ps, r, "stake") for r in recs], 7),
                             ("boxes", [len(r["rule"]["boxes"]) - len(r["stake"]["boxes"]) for r in recs], 6),
                             ("won_points", [100 * (r["rule"]["won"] - r["stake"]["won"]) for r in recs], 4)):
        out.update(zip((f"{name}_diff", f"{name}_low95", f"{name}_high95"), paired(xs, digits=digits)))
    x, y = out["rule"]["boxes_per_hour"], out["stake"]["boxes_per_hour"]
    return {**out, "per_hour_ratio": round(x / y, 3) if y else None, "did": did(recs)}


def results(recs):
    ps = pools()
    return {"runs": 2 * len(recs), "hours": round(sum(r[arm]["seconds"] for r in recs for arm in ARMS) / 3600, 3), "sticker_hours": sticker_hours(ps, recs),
            **{k: group(ps, g) for k, (a, b) in GROUPS.items() if len(g := [r for r in recs if a <= r["open"] <= b]) > 1}}


def size(recs, workers):
    """eval_ladder.test_size with the score in place of the boxes: the pairs N where 2 N s / workers = STICKER_HOURS x 1.96 d / (m sqrt N) hours,
    s being seconds a game, d the spread of the paired score and m what Stake's boxes are worth a game."""
    ps, n = pools(), len(recs)
    diff = [score(ps, r, "rule") - score(ps, r, "stake") for r in recs]
    mu = sum(diff) / n
    d = math.sqrt(sum((x - mu) ** 2 for x in diff) / (n - 1))
    s = sum(r[arm]["seconds"] for r in recs for arm in ARMS) / (2 * n)
    m = sum(score(ps, r, "stake") + r["stake"]["seconds"] / 3600 for r in recs) / n
    if not m or not d:
        raise SystemExit(f"{n} pairs ticked too little to size the test")
    games = math.ceil((STICKER_HOURS * 1.96 * d / m * 3600 * workers / (2 * s)) ** (2 / 3))
    return {"games": max(games, n), "from_pairs": n, "stake_worth_mean": round(m, 6), "diff_sd": round(d, 6), "seconds": round(s, 2),
            "test_hours": round(2 * max(games, n) * s / workers / 3600, 2), "margin_share": round(1.96 * d / m / math.sqrt(max(games, n)), 3)}


def main():
    ap = argparse.ArgumentParser()
    for k in ("src", "weights", "out", "seed-set"):
        ap.add_argument(f"--{k}", required=True)
    ap.add_argument("--back", default="b_blue")
    ap.add_argument("--games", type=int, default=2000, help="pairs")
    ap.add_argument("--games-from", help="take --games from this file (--size's)")
    ap.add_argument("--size", help="write the pairs the test should have to this file, from the first --games")
    ap.add_argument("--workers", type=int, default=10)
    a = ap.parse_args()
    from common import seed_set
    if a.games_from:
        with open(a.games_from) as f:
            a.games = json.load(f)["games"]
    seeds = seed_set(a.seed_set, a.games)
    recs = [json.loads(x) for x in open(a.out)] if os.path.exists(a.out) else []
    done = {r["seed"] for r in recs}
    todo = [(s, i % 2 == 1) for i, s in enumerate(seeds) if s not in done]
    t0 = time.time()
    if todo:
        with open(a.out, "a") as f, mp.get_context("spawn").Pool(a.workers, initializer=init, initargs=(a,)) as pool:
            for i, r in enumerate(pool.imap_unordered(one, todo), 1):
                recs.append(r)
                f.write(json.dumps(r) + "\n")
                f.flush()
                if i % 100 == 0:
                    print(f"{time.strftime('%H:%M:%S')}  {len(recs)} of {len(seeds)} pairs, {(len(todo) - i) * (time.time() - t0) / i / 3600:.2f} h left", flush=True)
    wanted = set(seeds)
    recs = [r for r in recs if r["seed"] in wanted]
    errors = [r for r in recs if "error" in r]
    good = [r for r in recs if "error" not in r]
    for r in errors[:3]:          # kept in the file: a game that fails is reported, not played again
        print(r["seed"], r["error"])
    if a.size:
        got = json.dumps(size(good, a.workers))
        with open(a.size, "w") as f:
            f.write(got + "\n")
        print(got)
        return
    print(json.dumps({"finished": len(recs) >= len(wanted), "errors": len(errors), **(results(good) if good else {})}))


if __name__ == "__main__":
    main()
