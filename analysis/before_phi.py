"""The before step in phi_build: what it would change (measurement for chud's decision; no definition changed).
Claude's, reviewed by chud.

    python3 analysis/before_phi.py <game source> <out.json> [routes]

Replays Gold routes (wins/routes.jsonl, stake 8). At every shop and every round's first move where a before-step
joker is held, phi_build and every offer's value are computed twice from scratch: as defined (no before step) and
with the jokers' before step run in each deal (H._phi_before, a measurement-only switch in build_phi.lua).
"""
import json, os, sys
from multiprocessing import Pool

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(ROOT, "train")); sys.path.insert(0, os.path.join(ROOT, "harness"))
BEFORE = {"Spare Trousers", "Square Joker", "Runner", "Ride the Bus", "Obelisk", "Green Joker", "Vampire",
          "Midas Mask", "To Do List", "Space Joker"}
SRC = None


def held(s):
    return [str(x) for x in s.env.lua.eval("(function() local t = {} for _, c in ipairs(G.jokers.cards) do "
                                          "t[#t+1] = c.ability.name end return t end)()").values()]


def both(s):
    H = s.H
    out = {}
    for flag in (False, True):
        H._phi_before = flag
        H._phi_cache = None
        phi = float(H.build_power_fresh()[0])
        ov = [int(x) for x in str(H.offer_values()).split()] if H._encoded_actions else []
        out[flag] = (phi, ov)
    H._phi_before = False
    H._phi_cache = None
    return out


def one(r):
    from sim import Sim
    s = Sim(SRC, fast=True, mode="ordered-capped", enc=2, build_phi=True, offer_values=True, play_values=True)
    s.reset(r["seed"], r["back"], 8)
    rows, last = [], None
    for a in r["acts"]:
        s.observe()
        st = s.H.state_name()
        rd = int(s.env.lua.eval("G.GAME.round"))
        first = st == "SELECTING_HAND" and rd != last
        if first:
            last = rd
        if st == "SHOP" or first:
            hj = held(s)
            bj = sorted(set(hj) & BEFORE)
            if bj:
                b = both(s)
                descs = [str(s.H.action_desc(n + 1)) for n in range(len(b[False][1]))]
                rows.append({"state": st, "round": rd, "before_jokers": bj, "phi": b[False][0], "phi_b": b[True][0],
                             "ov": b[False][1], "ov_b": b[True][1], "desc": descs})
        _, _, done = s.step(a)
        if done:
            break
    return {"seed": r["seed"], "back": r["back"], "rows": rows}


if __name__ == "__main__":
    SRC, OUT = sys.argv[1], sys.argv[2]
    n = int(sys.argv[3]) if len(sys.argv) > 3 else 20
    rs = [json.loads(l) for l in open(os.path.join(ROOT, "wins", "routes.jsonl"))]
    rs = [r for r in rs if int(r["stake"]) == 8 and r.get("actions") == "ordered-capped"
          and set(r.get("jokers_held") or []) & {"j_trousers", "j_square", "j_runner", "j_ride_the_bus", "j_obelisk",
                                                  "j_green_joker", "j_vampire", "j_midas_mask", "j_todo_list",
                                                  "j_space"}][:n]
    with Pool(int(os.environ.get("W", "1"))) as p:
        res = p.map(one, rs)
    json.dump(res, open(OUT, "w"))
    print(len(res), "routes,", sum(len(g["rows"]) for g in res), "states")
