"""Stage 2's practice profile (docs/hypotheses-v7.md, 2026-12-14 16:53 section), checked on the game:
1. a Sim with an unlock profile starts every game with that profile's jokers locked, and progress carries
   `unlocked` = 0 and a potential between 0 and the number of locked jokers;
2. a joker unlocked by the game's own unlock_card counts in `unlocked` and the potential;
3. the next game has it locked again AND back in G.P_LOCKED, so the game's unlock check can unlock it again.

  python3 tests/unlock_profile_check.py <game source> <profile json>
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "train"))
sys.path.insert(0, os.path.join(ROOT, "harness"))


def main():
    src, prof = sys.argv[1], sys.argv[2]
    from sim import Sim
    sim = Sim(src, mode="ordered-capped", enc=4, unlock_profile=prof)
    G = sim.env.lua.globals().G
    ok = True
    n = len(sim.unlock_set)
    sim.reset("UNLCHK01", "b_red", 1)
    p = sim.progress
    c1 = p["unlocked"] == 0 and 0 <= p["phi_unlock"] <= n and all(not G.P_CENTERS[k].unlocked for k in sim.unlock_set)
    print(f"1. start: {n} locked, unlocked {p['unlocked']}, phi {p['phi_unlock']:.2f}: {'PASS' if c1 else 'FAIL'}")
    ok &= c1
    key = sim.unlock_set[0]
    sim.env.lua.globals().unlock_card(G.P_CENTERS[key])
    t = sim._unlock_terms(False)
    c2 = t["unlocked"] == 1 and t["unlocked_keys"] == [key] and t["phi_unlock"] >= 1
    print(f"2. unlock_card({key}): unlocked {t['unlocked']}, phi {t['phi_unlock']:.2f}: {'PASS' if c2 else 'FAIL'}")
    ok &= c2
    sim.reset("UNLCHK02", "b_red", 1)
    in_list = any(c.key == key for c in G.P_LOCKED.values())
    c3 = (not G.P_CENTERS[key].unlocked) and in_list and sim.progress["unlocked"] == 0
    print(f"3. next game: {key} locked {not G.P_CENTERS[key].unlocked}, in G.P_LOCKED {in_list}: {'PASS' if c3 else 'FAIL'}")
    ok &= c3
    print("ALL PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
