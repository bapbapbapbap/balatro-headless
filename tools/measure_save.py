"""Measures a save (tools/play_save.py's run list) for an experiment (docs/experiments.md): replays it whole on a new profile,
then prints one JSON line: runs and hours of play, wins by stake and deck, the run each joker unlocked in, what the
game's record holds, and whether every run replays. With --start N, runs, hours, wins and unlocks count from run N + 1
(the runs an experiment added); the replay and the record are always the whole save's.

  python3 tools/measure_save.py --src ~/balatro/local/source --save saves/x.jsonl [--start 626] [--cap 1000]
                                [--until j_glass+j_satellite] [--profile saves/x_profile.json]

finished: the save has Completionist+ (no --until), or every --until joker is unlocked, or --cap new runs are played.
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
    ap.add_argument("--start", type=int, default=0, help="runs the save had before the experiment")
    ap.add_argument("--cap", type=int, default=0, help="most new runs the experiment plays (0 = no cap)")
    ap.add_argument("--until", default="", help="joker+joker: finished when these are unlocked")
    ap.add_argument("--profile", help="also write the profile the save ends with")
    a = ap.parse_args()
    import saves
    runs = saves.read(a.save)
    sim = saves.new_sim(a.src, runs[0])
    jokers, locked, when, last_gold = sim.env.joker_keys(), saves.locked_jokers(sim), {}, {}
    at_start = set(locked)

    def each(i, run, sim):
        nonlocal locked, at_start
        still = saves.locked_jokers(sim)
        for j in locked - still:
            when[j] = i
        locked = still
        if i == a.start:
            at_start = set(still)
        if run["progress"]["won"] and run["stake"] == saves.GOLD:
            last_gold[run["back"]] = min(i, last_gold.get(run["back"], i))

    sim, got = saves.replay(a.src, runs, sim=sim, each=each, say=lambda m: print(m, flush=True))
    rec, new = saves.record(sim), runs[a.start:]
    if a.profile:
        with open(a.profile, "w") as f:
            json.dump(saves.profile(sim, a.save, runs), f, indent=1)
    # counted from the first new run; null = still locked, or (with --start) unlocked before
    unlocked_in = {j: when[j] - a.start if when.get(j, 0) > a.start else None for j in jokers}
    until = a.until.split("+") if a.until else []
    unknown = set(until) - set(jokers)
    if unknown:
        raise SystemExit(f"--until: no such joker: {', '.join(sorted(unknown))}")
    done = not (set(until) & locked) if until else rec["completionist_plus"]
    out = {"finished": bool(done or (a.cap and len(new) >= a.cap)), **saves.totals(new), "whole_save": saves.totals(runs),
           "unlocked_in": unlocked_in, "unlocked": sorted(at_start - locked), "locked": sorted(locked),
           "mismatches": len(got["mismatches"]), "unselectable": len(got["unselectable"]),
           "decks_gold": len(rec["decks_gold"]), "jokers_gold": len(rec["jokers_gold"]),
           "completionist_plus": rec["completionist_plus"], "completionist_plus_plus": rec["completionist_plus_plus"],
           "bar": saves.bar(sim), "challenges_done": rec["challenges_done"], "challenge_ids": sim.env.challenge_ids(),
           # the run of the last deck's first Gold win: what Completionist+ took, whatever was played after it
           "completionist_plus_run": max(last_gold.values()) if rec["completionist_plus"] and last_gold else None}
    for i, problems in got["mismatches"][:5]:
        print(f"run {i} doesn't replay: {problems[:2]}", flush=True)
    print(json.dumps(out), flush=True)


if __name__ == "__main__":
    main()
