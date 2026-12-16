"""play_save.py --unlock-plan (docs/hypotheses-v7.md, 2026-12-16 12:03 section). The plan's rule on a stand-in, then one real
run on a throwaway save: run 1 makes the save-and-continue, which unlocks Throwback and so ends the plan.
1. the deck is the first step's with a joker still locked, at White, and the plan ends when none is;
2. a deck the save hasn't unlocked, or a joker that doesn't exist, stops with a message;
3. the real run continues, unlocks Throwback, and the plan then stops by itself;
4. that save replays on a new profile.

  python3 tests/unlock_plan_check.py <game source> <weights>
"""
import json
import os
import subprocess
import sys
import tempfile
from types import SimpleNamespace as NS

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from play_save import next_run, parse_plan  # noqa: E402

PLAN = "b_checkered:j_arrowhead+j_bloodstone,b_yellow:j_satellite,b_blue:j_glass"


def main():
    src, weights = sys.argv[1:3]
    fails = []

    def check(name, ok, note=""):
        print(f"{'ok  ' if ok else 'FAIL'} {name}" + (f"  ({note})" if note else ""), flush=True)
        fails.extend([] if ok else [name])

    def pick(locked, decks=("b_checkered", "b_yellow", "b_blue"), plan=PLAN):
        sim = NS(env=NS(locked_keys=lambda: {"Joker": locked}, save_options=lambda: {"decks": dict.fromkeys(decks, 8)},
                        joker_keys=lambda: ["j_arrowhead", "j_bloodstone", "j_satellite", "j_glass", "j_wee"]))
        try:
            return next_run(sim, parse_plan(plan))[0]
        except SystemExit as e:
            return str(e)

    rows = [(["j_arrowhead", "j_bloodstone", "j_satellite", "j_glass", "j_wee"], ("b_checkered", 1)),
            (["j_bloodstone", "j_glass"], ("b_checkered", 1)), (["j_satellite", "j_glass"], ("b_yellow", 1)),
            (["j_glass", "j_wee"], ("b_blue", 1)), (["j_wee"], None), ([], None)]
    check("the plan's deck follows the locks, at White, and ends when its jokers are unlocked",
          all(pick(locked) == want for locked, want in rows))
    check("a deck the save hasn't unlocked stops it", "isn't unlocked" in pick(["j_satellite"], decks=("b_red",)))
    check("a joker that doesn't exist stops it", "no such joker" in pick(["j_wee"], plan="b_blue:j_glas"))

    with tempfile.TemporaryDirectory() as d:
        save = os.path.join(d, "plancheck.jsonl")
        cmd = [sys.executable, os.path.join(ROOT, "tools", "play_save.py"), "--src", src, "--weights", weights, "--save", save,
               "--unlock-plan", "b_red:j_throwback", "--continue-run", "1", "--endless", "--runs", "3"]
        out = subprocess.run(cmd, capture_output=True, text=True)
        runs = [json.loads(l) for l in open(save)] if os.path.exists(save) else []
        r = runs[0] if runs else {}
        check("the real run continues, unlocks Throwback, and the plan stops after it",
              len(runs) == 1 and r["continued"] and "j_throwback" in r["unlocked_jokers"] and r["stake"] == 1
              and "STOP: every joker of the unlock plan" in out.stdout, (out.stdout + out.stderr)[-300:].replace("\n", " | "))
        if runs:                        # Endless Mode itself is checked by tools/check_moves.py
            print(f"     run 1: {'won' if r['progress']['won'] else 'lost'}, ended at ante {r['progress']['ante']}")
        out = subprocess.run([sys.executable, os.path.join(ROOT, "train", "verify_games.py"), "--src", src, "--save", save],
                             capture_output=True, text=True)
        check("the save replays on a new profile", out.returncode == 0, out.stdout.strip().split("\n")[-1])
    print("ALL PASS" if not fails else f"{len(fails)} FAILED")
    sys.exit(bool(fails))


if __name__ == "__main__":
    main()
