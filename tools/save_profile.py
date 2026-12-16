"""Rebuilds a save's profile (tools/play_save.py's run list) by replaying every run in order on a new profile in save
mode, then writes what the game's profile holds at the end: every center it still marks locked (by set), the
decks' and jokers' best stakes won, and the decks a player could start. Registered: docs/hypotheses-v7.md,
2026-12-13 23:35 section. The output is what `eval_ladder.py --profile` plays with.

  python3 tools/save_profile.py --src ~/balatro/local/source --save saves/cplus1.jsonl --out saves/cplus1_profile.json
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
    ap.add_argument("--save", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--first", type=int, default=0, help="replay only the first N runs (0 = all)")
    a = ap.parse_args()
    import saves
    runs = saves.read(a.save)
    if a.first:
        runs = runs[:a.first]
    sim, _ = saves.replay(a.src, runs, strict=True, say=lambda m: print(m, flush=True))
    out = saves.profile(sim, a.save, runs)
    locked = out["locked"]
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    with open(a.out, "w") as f:
        json.dump(out, f, indent=1)
    print(f"{len(runs)} runs replayed. Still locked, by set: {out['locked_counts']}")
    print(f"jokers: {len(out['jokers_gold'])} with a Gold sticker; {len(locked.get('Joker', []))} locked; "
          f"{len(out['jokers_no_gold_unlocked'])} unlocked without a Gold sticker")
    print("locked jokers: " + ", ".join(locked.get("Joker", [])))
    print(f"career stats on the profile: {json.dumps(out["career_stats"], sort_keys=True)}")
    print(f"losses in these runs: {out['losses_in_save']}; G.P_LOCKED holds {out['p_locked_count']}")


if __name__ == "__main__":
    main()
