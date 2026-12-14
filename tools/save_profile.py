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
    from sim import Sim
    runs = [json.loads(l) for l in open(a.save) if l.strip()]
    if a.first:
        runs = runs[:a.first]
    sims = {}
    sim = None
    for i, r in enumerate(runs, 1):
        key = (r.get("actions", "controls"), r.get("enc", 4))
        if sim is None:
            sim = Sim(a.src, mode=key[0], enc=key[1], save_mode=True)
            sims[key] = sim
        assert key in sims, f"run {i}: another action mode/encoding than run 1's; one profile needs one runtime"
        sim.env.endless, sim.env.continue_next = bool(r.get("endless")), bool(r.get("continue"))
        prog, n, final, problems = sim.replay(r["seed"], r["back"], r["stake"], r["acts"], r["desc"], r.get("challenge"))
        if problems or n != r["n"] or final != r["final"]:
            raise SystemExit(f"run {i} doesn't replay ({problems[:1]})")
        if r.get("menu_after"):
            sim.env.main_menu()
        if i % 100 == 0:
            print(f"{i} of {len(runs)} replayed", flush=True)
    G = sim.env.lua.globals().G
    if G.STAGE == G.STAGES.RUN:
        G.delete_run(G)
    locked = sim.env.locked_keys()
    rec = sim.env.progress_record()
    jokers = sim.env.joker_keys()
    from env import to_py
    prof = G.PROFILES[G.SETTINGS.profile]
    career = dict(to_py(prof.career_stats) or {})
    p_locked = list(G.P_LOCKED.values()) if G.P_LOCKED else None
    out = {"save": os.path.abspath(a.save), "runs": len(runs), "locked": locked,
           "career_stats": career, "p_locked_count": None if p_locked is None else len(p_locked),
           "losses_in_save": sum(1 for r in runs if not r["progress"]["won"]),
           "locked_counts": {k: len(v) for k, v in sorted(locked.items())},
           "jokers_gold": sorted(j for j in jokers if rec["jokers"].get(j, 0) >= 8),
           "jokers_no_gold_unlocked": sorted(j for j in jokers if rec["jokers"].get(j, 0) < 8
                                             and j not in set(locked.get("Joker", []))),
           "decks": rec["decks"], "save_options": sim.env.save_options()}
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    with open(a.out, "w") as f:
        json.dump(out, f, indent=1)
    print(f"{len(runs)} runs replayed. Still locked, by set: {out['locked_counts']}")
    print(f"jokers: {len(out['jokers_gold'])} with a Gold sticker; {len(locked.get('Joker', []))} locked; "
          f"{len(out['jokers_no_gold_unlocked'])} unlocked without a Gold sticker")
    print("locked jokers: " + ", ".join(locked.get("Joker", [])))
    print(f"career stats on the profile: {json.dumps(career, sort_keys=True)}")
    print(f"losses in these runs: {out['losses_in_save']}; G.P_LOCKED holds {out['p_locked_count']}")


if __name__ == "__main__":
    main()
