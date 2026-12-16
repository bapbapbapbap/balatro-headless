"""How close a save came to each locked joker's unlock: replays the save's run list in order on a new profile (as
verify_games.py --save does: main-menu visits, Endless Mode and save-and-continue as recorded) and reads
H.unlock_progress() after every move. For each joker: the best progress reached (0..1), the run it was reached in,
and the run it unlocked in, if it did. The data behind stage 2's predictions (docs/hypotheses-v7.md, 2026-12-14
16:18 section).

  python3 tools/unlock_reach.py --src ~/balatro/local/source --save saves/cplus2.jsonl --out saves/cplus2_reach.json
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
    ap.add_argument("--first", type=int, default=0, help="only the first N runs (0 = all)")
    a = ap.parse_args()
    import saves
    runs = saves.read(a.save)
    if a.first:
        runs = runs[:a.first]
    sim = saves.new_sim(a.src, runs[0])
    best, best_run, unlocked_in = {}, {}, {}
    locked = saves.locked_jokers(sim)
    for i, r in enumerate(runs, 1):
        def read():
            for k, p in sim.env.unlock_progress().items():
                if p > best.get(k, -1):
                    best[k], best_run[k] = p, i
        problems = saves.replay_run(sim, r, watch=read)
        if problems:
            raise SystemExit(f"run {i} doesn't replay: {problems[:1]}")
        still = saves.locked_jokers(sim)
        for key in locked - still:
            unlocked_in[key] = i
        locked = still
        if i % 50 == 0:
            print(f"{i} of {len(runs)} runs", flush=True)
    still = locked
    rows = []
    for k in sorted(set(best) | set(unlocked_in), key=lambda k: (k not in still, -best.get(k, 0), k)):
        rows.append({"key": k, "best": round(best.get(k, 0), 3), "best_run": best_run.get(k),
                     "unlocked_in_run": unlocked_in.get(k), "still_locked": k in still})
        print(f"{k:<22} best {best.get(k, 0):.2f} (run {best_run.get(k)})"
              + (f"  unlocked in run {unlocked_in[k]}" if k in unlocked_in else "  still locked" if k in still else ""))
    with open(a.out, "w") as f:
        json.dump({"save": os.path.abspath(a.save), "runs": len(runs), "jokers": rows}, f, indent=1)


if __name__ == "__main__":
    main()
