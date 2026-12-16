"""Pilot for docs/hypotheses-v7.md, 2026-12-16 12:03 section: v7xs-add7 at temperature 0 and White on cplus2's locks, with
Endless Mode on, on seeds of the pilot's own. For each game: won, ante, jokers unlocked, and the best progress toward each
locked joker (boot.lua H.unlock_progress). Its 96 games: analysis/results/unlock_pilot/games.jsonl (Yellow 0-30,
Checkered 0-39, Blue 0-24).

  python3 analysis/unlock_pilot.py --src <game source> --work <work folder> --deck b_yellow --first 0 --games 31 --out FILE
"""
import argparse
import json
import os
import random
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for d in ("tools", "train", "harness"):
    sys.path.insert(0, os.path.join(ROOT, d))


def main():
    ap = argparse.ArgumentParser()
    for f in ("--src", "--work", "--deck", "--out"):
        ap.add_argument(f, required=True)
    ap.add_argument("--first", type=int, default=0)
    ap.add_argument("--games", type=int, required=True)
    a = ap.parse_args()
    import torch
    torch.set_num_threads(1)
    from play_save import load
    from sim import Sim, sim_kwargs
    from common import rand_seed
    from rewards import REWARDS
    from train import play_games
    a.weights, a.temp = os.path.join(a.work, "runs/v7xs-add7/best.pt"), 0.0
    args, _, model, it = load(a)
    args.unlock_profile = os.path.join(a.work, "saves/cplus2_profile.json")
    sim = Sim(args.src, args.mods, mode=args.actions, enc=args.enc, save_mode=True, **sim_kwargs(args))
    args.back, args.stake = a.deck, 1
    state, best, game_step = model.state_dict(), {}, sim.step

    def step(act):
        r = game_step(act)
        for k, v in sim.env.unlock_progress().items():
            best[k] = max(best.get(k, 0), v)
        return r

    sim.step = step
    for i in range(a.first, a.first + a.games):
        best.clear()
        sim.env.endless, t = True, time.time()
        seed = rand_seed(random.Random(f"unlock-pilot-{a.deck}-{i}"))
        e = play_games(sim, model, REWARDS[args.reward], random.Random(0), args, 0, (state, [seed], "eval", it, 0), set())[0]
        p = e["progress"]
        r = {"deck": a.deck, "seed": e["seed"], "won": p["won"], "ante": p["ante"], "n": e["n"], "capped": e["capped"],
             "stuck": bool(e.get("stuck")), "dead": p.get("dead_end"), "unlocked": p.get("unlocked_keys"),
             "best": {k: round(v, 2) for k, v in best.items()}, "s": round(time.time() - t, 1)}
        with open(a.out, "a") as f:
            f.write(json.dumps(r) + "\n")


if __name__ == "__main__":
    main()
