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
    from sim import Sim
    runs = [json.loads(l) for l in open(a.save) if l.strip()]
    if a.first:
        runs = runs[:a.first]
    r0 = runs[0]
    sim = Sim(a.src, mode=r0.get("actions", "subsets"), enc=r0.get("enc", 1), save_mode=True)
    G = sim.env.lua.globals().G
    best, best_run, unlocked_in = {}, {}, {}

    def read(run_no):
        for k, p in sim.env.unlock_progress().items():
            if p > best.get(k, -1):
                best[k], best_run[k] = p, run_no

    for i, r in enumerate(runs, 1):
        sim.env.endless, sim.env.continue_next = bool(r.get("endless")), bool(r.get("continue"))
        locked_before = {c.key for c in G.P_LOCKED.values() if c.set == "Joker"}
        o = sim.reset(r["seed"], r["back"], r["stake"], r.get("challenge"))
        read(i)
        for k, act in enumerate(r["acts"]):
            if sim.H.action_desc(act + 1) != r["desc"][k]:
                raise SystemExit(f"run {i} step {k}: doesn't replay")
            _, _, done = sim.step(act)
            read(i)
            if done:
                break
            o = sim.observe()
        if r.get("menu_after"):
            sim.env.main_menu()
        locked_after = {c.key for c in G.P_LOCKED.values() if c.set == "Joker"}
        for key in locked_before - locked_after:
            unlocked_in[key] = i
        if i % 50 == 0:
            print(f"{i} of {len(runs)} runs", flush=True)
    still = {c.key for c in G.P_LOCKED.values() if c.set == "Joker"}
    rows = []
    for k in sorted(set(best) | set(unlocked_in), key=lambda k: (k not in still, -best.get(k, 0))):
        rows.append({"key": k, "best": round(best.get(k, 0), 3), "best_run": best_run.get(k),
                     "unlocked_in_run": unlocked_in.get(k), "still_locked": k in still})
        print(f"{k:<22} best {best.get(k, 0):.2f} (run {best_run.get(k)})"
              + (f"  unlocked in run {unlocked_in[k]}" if k in unlocked_in else "  still locked" if k in still else ""))
    with open(a.out, "w") as f:
        json.dump({"save": os.path.abspath(a.save), "runs": len(runs), "jokers": rows}, f, indent=1)


if __name__ == "__main__":
    main()
