"""C+++ goals compiled into algorithms (train/goals.py), with the game:
1. every joker a new profile starts without has a program, and nothing else does: 45;
2. every joker without a Gold sticker has one: 150 on a new save, and the 40 locked jokers that aren't legendary wait on their unlock program;
3. the collection is the game's own count: what is missing plus what is discovered is 340;
4. Stake at reward 0 plays the policy's own game, move for move;
5. Brainstorm's program unlocks Brainstorm, and that run replays from its moves with the sim's fast paths off: locked before, unlocked after.

  python3 tests/goals_check.py <game source> <weights> <save profile.json with Brainstorm locked>
"""
import json
import os
import random
import sys
from argparse import Namespace

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, "train"), os.path.join(ROOT, "harness")]
import goals  # noqa: E402

GOAL, TRIES = "j_brainstorm", 25


class Unlocked(Exception):
    pass


def main():
    import torch
    torch.set_num_threads(1)
    import rollout
    from common import rand_seed
    from env import BalatroEnv
    from model import make_model
    from rewards import REWARDS
    from sim import Sim, sim_kwargs
    from unlock_search import load_lua
    src, weights, profile = sys.argv[1:4]
    fails = []

    def check(name, ok, note=""):
        print(f"{'ok  ' if ok else 'FAIL'} {name}" + (f"  ({note})" if note and not ok else ""), flush=True)
        fails.extend([] if ok else [name])
    ck = torch.load(weights, map_location="cpu", weights_only=False)
    cfg = dict(ck["provenance"]["config"])
    cfg.update(src=src, mods=None, verify_wins=False, save_games="none", eval_temp=0.0, survive=0, shun_stickers=0, no_skip=0, back="b_blue", stake=8,
               backs=[], stakes=[], challenges=[], stuck_ends=True, unlock_profile=None, sticker_profile=None)
    args = Namespace(**cfg)
    prof = json.load(open(profile))

    def new_sim(fast=True):
        s = Sim(src, None, fast=fast, mode=args.actions, enc=args.enc, count_progress=True, **(sim_kwargs(args) if fast else {}))
        s.env.set_profile(prof)
        load_lua(s)
        return s
    sim = new_sim()
    model = make_model(args, len(sim.vocab))
    model.load_state_dict(ck["model"])
    model.eval()
    new = set(BalatroEnv(src, save_mode=True).locked_keys()["Joker"])
    locks = goals.compile_goals(sim, new)
    check("every joker locked on a new profile has a program", len(new) == 45 and set(locks) == new, str(len(locks)))
    stakes = goals.compile_stakes(sim, set(), new)
    check("150 sticker programs; 40 wait on an unlock program", len(stakes) == 150 and sum(p.after is not None for p in stakes.values()) == 40)
    sim.reset("AAAAAAAA", "b_blue", 1)
    missing = goals.compile_collection(sim)
    sim.env.lua.execute("set_discover_tallies()")
    t = sim.env.lua.globals().G.DISCOVER_TALLIES.total
    check("the collection is the game's own count", t.of == 340 and len(missing) == t.of - t.tally, f"{len(missing)} missing, the game says {t.tally}/{t.of}")

    def play(seed, chooser):
        args.chooser = chooser
        return rollout.play_games(sim, model, REWARDS[args.reward], random.Random(0), args, 0, (ck["model"], [seed], "eval", 0, 0), set())[0]
    rng = random.Random("goals-check")
    open_ = goals.compile_stakes(sim, set(prof["jokers_gold"]), set(prof["locked"]["Joker"]))
    seeds = [rand_seed(rng) for _ in range(3)]
    check("Stake at reward 0 is the policy's own game", all(play(s, None)["acts"] == play(s, goals.Stake(lambda: open_, 0))["acts"] for s in seeds))

    def locked(s):
        return GOAL in str(s.H.locked_joker_keys()).split()
    p, route = locks[GOAL], None
    args.back, args.stake = p.deck, p.stake
    runner = goals.Runner(p)
    choose = runner.choose

    def watched(s, policy, o, a):
        if not locked(s):
            raise Unlocked
        return choose(s, policy, o, a)
    runner.choose = watched
    for n in range(1, TRIES + 1):
        seed = rand_seed(rng)
        try:
            play(seed, runner)
        except goals.GiveUp:
            continue
        except Unlocked:
            route = list(sim.route), list(sim.desc)
            break
    check(f"{GOAL}'s program unlocks it within {TRIES} runs", route is not None)
    if route:
        s2 = new_sim(fast=False)
        o = s2.reset(seed, p.deck, p.stake)
        before, same = locked(s2), True
        for a, d in zip(*route):
            same = same and s2.H.action_desc(a + 1) == d
            _, _, done = s2.step(a)
            if not done:
                o = s2.observe()  # noqa: F841
        check(f"that run (the {n}th) replays with the fast paths off: locked before, unlocked after", same and before and not locked(s2))
    print("ALL PASS" if not fails else f"FAILED: {', '.join(fails)}")
    raise SystemExit(1 if fails else 0)


if __name__ == "__main__":
    main()
