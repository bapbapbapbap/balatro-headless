"""Pre-flight for a save (docs/hypotheses-v7.md, 2026-12-14 11:21 section): on a new profile in save mode, five
losses on the career record unlock Mr. Bones only when the player goes to the main menu, as in the game
(Game:main_menu is where it checks career unlocks). Exit 0 when it holds.

  python3 tools/check_main_menu.py --src ~/balatro/local/source
"""
import argparse
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "harness"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", required=True)
    a = ap.parse_args()
    from env import BalatroEnv
    env = BalatroEnv(a.src, save_mode=True)
    env.reset("SAVECHK1", "b_red", 1)                 # a run in save mode, so G.GAME is unseeded as in a save
    G = env.lua.globals().G
    stats = G.PROFILES[G.SETTINGS.profile].career_stats
    bones = G.P_CENTERS.j_mr_bones
    ok = True
    print(f"new profile: Mr. Bones unlocked = {bones.unlocked}")
    ok &= bones.unlocked is False
    stats.c_losses = 5
    print(f"5 losses, no menu: unlocked = {bones.unlocked}")
    ok &= bones.unlocked is False
    env.main_menu()
    print(f"after the main menu: unlocked = {bones.unlocked}")
    ok &= bones.unlocked is True
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
