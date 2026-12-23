"""Practice games on a save's profile deal the same game whatever was played before (docs/hypotheses-v7.md, 2026-12-18 10:15
section, part 1). On the profile, add7 at temperature 0:
D1. plays some seeds in one order on one sim and in the opposite order on a new sim: every seed, the same screen at every decision
    (skip tags included), the same moves, end and unlocks;
D2. discoveries flipped by hand between two games (what the five skip tags need) are put back before the next game;
D3. with the fix switched off, the same plant changes that game (so D2 can fail);
D4. the profile's discoveries and table are what the game holds after the first game is set up.

  python3 tests/deal_order_check.py <game source> <weights> <profile json>
"""
import json
import os
import sys
from argparse import Namespace

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, d) for d in ("train", "harness", "tools")]
SEEDS = ["DEAL0RD1", "7QK2MZ4P", "XW1N0TAG"]
GAMES = [("b_red", 1), ("b_blue", 1), ("b_checkered", 1)]
MAX_STEPS = 2500


def main():
    import torch
    torch.set_num_threads(1)
    from model import make_model
    from rollout import greedy_move
    from sim import Sim, sim_kwargs
    src, weights, profile = sys.argv[1:4]
    fails = []

    def check(name, ok, note=""):
        print(f"{'ok  ' if ok else 'FAIL'} {name}" + (f"  ({note})" if note and not ok else ""), flush=True)
        fails.extend([] if ok else [name])

    ck = torch.load(weights, map_location="cpu", weights_only=False)
    cfg = dict(ck["provenance"]["config"])
    cfg.update(src=src, unlock_profile=profile, lists=None, win_boxes=None)
    args = Namespace(**cfg)

    def new_sim():
        return Sim(src, args.mods, mode=args.actions, enc=args.enc, **sim_kwargs(args))

    a = new_sim()
    model = make_model(args, len(a.vocab))
    model.load_state_dict(ck["model"])
    model.eval()

    def play(sim, seed, back, stake):
        """The game as a player sees it: what is on screen at every decision (skip tags included), the moves, the end, the unlocks."""
        o, done, seen = sim.reset(seed, back, stake), False, []
        while not done and sim.steps < MAX_STEPS and len(o["act"]):
            seen.append(sim.final_hash())
            _, _, done = sim.step(greedy_move(sim, model, args, o))
            if not done:
                o = sim.observe()
        return {"desc": list(sim.desc), "seen": seen, "final": sim.final_hash(), "won": sim.progress["won"],
                "unlocked": sim.progress.get("unlocked_keys")}

    games = list(zip(SEEDS, GAMES))
    forward = {s: play(a, s, *g) for s, g in games}
    b = new_sim()
    backward = {s: play(b, s, *g) for s, g in reversed(games)}
    for s, _ in games:
        same = forward[s] == backward[s]
        check(f"D1 seed {s}: same game in either order ({len(forward[s]['desc'])} moves, won {forward[s]['won']})", same,
              "" if same else f"first difference at move "
              f"{next((i for i, (x, y) in enumerate(zip(forward[s]['desc'], backward[s]['desc'])) if x != y), 'end')}")

    with open(profile) as f:
        prof = json.load(f)
    G = a.env.lua.globals().G
    if "discovered" in prof:
        a.env.H.restore_profile()
        now = a.env.discovered_keys()
        check("D4 the profile's discoveries are on the game", all(sorted(now[k]) == sorted(prof["discovered"][k]) for k in now))
    # Plant: flip the discovery of everything a skip tag needs (Rare: Blueprint; Negative, Foil, Holographic, Polychrome: their
    # edition), as other games' discoveries would
    plant = ["j_blueprint", "e_negative", "e_foil", "e_holo", "e_polychrome"]
    seed, game = games[0]

    def flip(G):
        for k in plant:
            G.P_CENTERS[k].discovered = not G.P_CENTERS[k].discovered
    flip(G)
    planted = play(a, seed, *game)
    check("D2 the tags' discoveries flipped by hand between games: the next game is as without it", planted == forward[seed])
    c = new_sim()
    play(c, games[1][0], *games[1][1])
    c.env.H.restore_profile = c.env.H.snapshot_profile         # the fix switched off: nothing is put back
    flip(c.env.lua.globals().G)
    unfixed = play(c, seed, *game)
    check("D3 without the fix the same plant changes the game", unfixed != forward[seed])
    print("ALL PASS" if not fails else f"FAILED: {', '.join(fails)}")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
