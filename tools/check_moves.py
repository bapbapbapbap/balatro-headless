"""Pre-flight for the two save moves (docs/hypotheses-v7.md, 2026-12-14 16:02 section). Exit 0 when both hold.

1. Endless Mode: the first published win (Y45RM46C, Red, White; wins/routes.jsonl) replayed with endless on. The
   win is the game's own (win_game ran), the win screen is closed with Endless Mode, and the run goes on: not
   terminal, with moves offered.
2. Save and continue: on a new profile in save mode, a run asked to continue does so at its first autosave (taking
   the first offered move until then, at most 200). The game's start_run{savetext} unlocks Throwback.

  python3 tools/check_moves.py --src ~/balatro/local/source
"""
import argparse
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "train"))
sys.path.insert(0, os.path.join(ROOT, "harness"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", required=True)
    a = ap.parse_args()
    from sim import Sim
    ok = True

    route = next(json.loads(l) for l in open(os.path.join(ROOT, "wins", "routes.jsonl")) if '"Y45RM46C"' in l)
    sim = Sim(a.src, mode=route.get("actions", "subsets"), enc=route.get("enc", 1))
    sim.env.endless = True
    prog, n, final, problems = sim.replay(route["seed"], route["back"], route["stake"], route["acts"], route["desc"])
    legal = len(sim.observe()["act"]) if not sim.env.done else 0
    e_ok = (not problems and prog["won"] and bool(sim.H.endless_entered) and not sim.env.done and legal > 0)
    print(f"endless: replay problems {problems[:1] or 'none'}, won {prog['won']}, endless entered "
          f"{bool(sim.H.endless_entered)}, terminal {sim.env.done}, state {sim.env.state()}, {legal} moves offered: "
          f"{'PASS' if e_ok else 'FAIL'}")
    ok &= e_ok

    s2 = Sim(a.src, mode="ordered-capped", enc=4, save_mode=True)
    G = s2.env.lua.globals().G
    before = G.P_CENTERS.j_throwback.unlocked
    s2.env.continue_next = True
    o = s2.reset("SAVECHK2", "b_red", 1)
    k = 0
    while not s2.env.continued and k < 200 and not s2.env.done:
        s2.step(0)
        o = s2.observe()
        k += 1
    after = G.P_CENTERS.j_throwback.unlocked
    c_ok = before is False and s2.env.continued and after is True and len(o["act"]) > 0
    print(f"continue: Throwback locked before {before is False}; continued after {k} moves {s2.env.continued}; "
          f"state {s2.env.state()}; Throwback unlocked {after}: {'PASS' if c_ok else 'FAIL'}")
    ok &= c_ok
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
