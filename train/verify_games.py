"""Replays saved games in a fresh game runtime and checks each is reproduced exactly: the same move
at every step (index and text), the same number of steps, the same final state and outcome.

    python3 verify_games.py --src DIR <run dir or files...> [--wins-only] [--full] [--fresh-each]

--full runs the untouched game (no visual stripping), the reference the --fast sim is checked
against. --fresh-each boots a new runtime for every game (default: one per file, reset between).
Files may be gzipped (.gz). A route with a `setup` field replays from that setup (wins/setups/<name>.json: a save's
profile, or {"lists": ...}; docs/hypotheses-cplusplus.md 2027-01-01, the wins-profiles task); without one, everything unlocked.
--save checks a whole save (tools/play_save.py): one new profile, every run in file order, each
one selectable on the profile as it stood then, and at the end the game's own record against 100%
(a Gold Stake win with every joker, Gold Stake on every deck, every challenge), with Completionist+ (Gold on
every deck), Completionist++ (Gold with every joker) and Completionist+++ (all 525 boxes) reported on their own.
Exit code 0 only if every game checked replays exactly.
"""
import argparse
import glob
import gzip
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import savelist  # noqa: E402
import saves  # noqa: E402
from publish_wins import SETUPS, load_setups, sim_setup  # noqa: E402
from saves import NOT_REPLAYED  # noqa: E402
from sim import Sim  # noqa: E402


def records(paths, wins_only):
    files = []
    for p in paths:
        if os.path.isdir(p):
            files += [os.path.join(p, "wins.jsonl")] if wins_only else sorted(glob.glob(os.path.join(p, "games", "*.jsonl.gz")))
        else:
            files.append(p)
    for f in files:
        if not os.path.exists(f):
            continue
        op = gzip.open if f.endswith(".gz") else open
        with op(f, "rt") as fh:
            for line in fh:
                if line.strip():
                    r = json.loads(line)
                    if not wins_only or r["progress"]["won"]:
                        yield f, r


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("paths", nargs="+")
    ap.add_argument("--src", required=True)
    ap.add_argument("--wins-only", action="store_true")
    ap.add_argument("--full", action="store_true", help="untouched game, visuals not stripped")
    ap.add_argument("--fresh-each", action="store_true")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--save", action="store_true", help="the file is one save, played in order from a new profile")
    ap.add_argument("--setups", default=SETUPS, help="where a route's <setup>.json is (default: the repo's wins/setups)")
    args = ap.parse_args()
    if args.save:
        return check_save(args)
    setups = load_setups(args.setups)
    sim, cur, n, bad, wins = None, None, 0, 0, 0
    for f, r in records(args.paths, args.wins_only):
        # saved games before v2 are subsets/enc 1; a route won from a setup (wins/setups/) replays from it
        kind = (f, r.get("actions", "subsets"), r.get("enc", 1), r.get("setup"))
        if sim is None or args.fresh_each or kind != cur:
            sim, cur = Sim(args.src, fast=not args.full, mode=kind[1], enc=kind[2], **sim_setup(setups, kind[3])), kind
        prog, steps, final, problems = sim.replay(r["seed"], r["back"], r["stake"], r["acts"], r["desc"], r.get("challenge"))
        if not problems:
            if steps != r["n"]:
                problems.append(f"{steps} steps, saved {r['n']}")
            if final != r["final"]:
                problems.append("final state differs")
            # Compare the fields the saved game recorded (games saved before 2026-11-03 lack
            # final_boss / near_win). A final-boss loss saved as a win shows up here as won False.
            # phi_build (model v4+'s build potential) is reward shaping, not game state: the replay skips it
            # (sim.py replay), so it is not compared. Every game field still is.
            got = {k: prog.get(k) for k in r["progress"] if k not in NOT_REPLAYED}
            saved = {k: v for k, v in r["progress"].items() if k not in NOT_REPLAYED}
            if got != saved:
                problems.append(f"outcome {got} vs saved {saved}")
        n += 1
        wins += bool(r["progress"]["won"])
        if problems:
            bad += 1
            print(f"MISMATCH {os.path.basename(f)} round {r['iteration']} {r['mode']} seed {r['seed']}: {problems[:3]}")
        if args.limit and n >= args.limit:
            break
    print(f"{n} games replayed ({wins} wins), {bad} mismatches, {'full' if args.full else 'fast'} sim"
          + (", fresh runtime per game" if args.fresh_each else ""))
    print("PASS" if n and not bad else "FAIL")
    raise SystemExit(0 if n and not bad else 1)


def check_save(args):
    runs = [r for f in args.paths for r in saves.read(f)]
    if not runs:
        print("FAIL (empty save)")
        raise SystemExit(1)
    sim, got = saves.replay(args.src, runs, fast=not args.full, say=lambda m: print(m, flush=True))
    for i in got["unselectable"]:
        r = runs[i - 1]
        print(f"LOCKED run {i} seed {r['seed']}: {r.get('challenge') or r['back']} stake {r['stake']} "
              f"wasn't selectable on the profile at that point")
    for i, problems in got["mismatches"]:
        print(f"MISMATCH run {i} seed {runs[i - 1]['seed']}: {problems[:3]}")
    bad, locked, rec = len(got["mismatches"]), len(got["unselectable"]), saves.record(sim)
    gd, gj, dc = len(rec["decks_gold"]), len(rec["jokers_gold"]), len(rec["challenges_done"])
    done, total = gd + gj + dc, rec["decks"] + rec["jokers"] + rec["challenges"]
    print(f"{len(runs)} runs replayed in order on one new profile, {bad} mismatches, {locked} not selectable when played")
    print(f"game's record: Gold Stake on {gd}/{rec['decks']} decks, with {gj}/{rec['jokers']} jokers; "
          f"{dc}/{rec['challenges']} challenges: {done}/{total} ({100 * done / max(total, 1):.2f}%)")
    ok = not bad and not locked
    if ok:      # chud's milestones (docs/hypotheses-v7.md 2026-12-13): Gold on every deck, then with every joker
        print(f"Completionist+ (Gold Stake win on every deck): {'PROVEN' if rec['completionist_plus'] else 'not yet'}")
        print(f"Completionist++ (Gold Stake win with every joker): {'PROVEN' if rec['completionist_plus_plus'] else 'not yet'}")
        print(f"Completionist+++ (all {len(savelist.boxes(sim))} boxes, the collection too): {'PROVEN' if savelist.finished(sim) else 'not yet'}")
    print(f"the game's own profile bar: {json.dumps(saves.bar(sim))}")
    print(("SAVE 100% PROVEN" if ok and done == total else "PASS (save replays; not 100% yet)") if ok else "FAIL")
    raise SystemExit(0 if ok else 1)


if __name__ == "__main__":
    main()
