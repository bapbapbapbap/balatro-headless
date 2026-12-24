"""One step of the C+++ order (train/savelist.py ORDER) played by the real tools/play_save.py from a profile that has reached it, then replayed on
the same starting profile (docs/hypotheses-cplusplus.md, 2026-12-23, the fresh-save task). A new save only reaches the climb in a few minutes, so
this is how the later steps are tried together with the settings of the save. The steps before the one asked for count as having had their turn.

  python3 tests/step_smoke.py <game source> <profile.json, tools/save_profile.py's> <step, or "next" for the order's own> <runs> <out.jsonl> [--untick BOX] -- <play_save.py options>

--untick BOX: challenge:<id> or deck:<key> (its Gold win) is taken off the profile first. Prints one line a run and PASS or FAIL.
"""
import json
import os
import sys
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, d) for d in ("tools", "train", "harness")]
import play_save  # noqa: E402
import savelist  # noqa: E402
import saves  # noqa: E402


def put_on(sim, profile, untick):
    with open(profile) as f:
        sim.env.set_profile(json.load(f), accrue=True)
    sim.env.reset("AAAAAAAA", "b_red", 1)        # the first reset puts the profile on
    if untick:
        G, (kind, key) = sim.env.lua.globals().G, untick.split(":")
        p = G.PROFILES[G.SETTINGS.profile]
        if kind == "challenge":
            p.challenge_progress.completed[key] = None
        else:
            p.deck_usage[key].wins[savelist.GOLD] = None
        if key not in savelist.left(sim, kind):
            raise SystemExit(f"{untick} is still ticked")


def main():
    cut = sys.argv.index("--")
    mine, options = sys.argv[1:cut], sys.argv[cut + 1:]
    src, profile, step, n, out = mine[:5]
    untick = mine[6] if mine[5:6] == ["--untick"] else None
    if os.path.exists(out):
        raise SystemExit(f"{out} exists")
    load, order = play_save.load, savelist.next_run

    def loaded(*a):
        got = load(*a)
        put_on(got[1], profile, untick)
        print("at the start: " + play_save.summary(got[1], []), flush=True)
        return got

    def next_run(sim, played):
        had = []
        for f, _ in savelist.ORDER:
            if step in ("next", f.__name__):
                break
            for goal in savelist.lock_programs(sim) if f is savelist.locks else [None]:
                had.append({"round": 1, "phase": f.__name__, "goal": goal, "seconds": 1e6, "back": "b_red", "stake": 1, "challenge": None})
        return order(sim, had + played)
    play_save.load, savelist.next_run = loaded, next_run
    sys.argv = ["play_save.py", "--src", src, "--save", out, "--last-run", n, *options]
    play_save.main()

    runs, bad = saves.read(out), []
    sim = saves.new_sim(src, runs[0])
    put_on(sim, profile, untick)
    for i, r in enumerate(runs, 1):
        saves.before_run(sim, r)
        bad += [(i, "not selectable")] * (not saves.selectable(sim, r)) + [(i, p) for p in saves.replay_run(sim, r, before=False)]
    still = len(savelist.boxes(sim)) - len(savelist.done(sim))
    wrong = [r["phase"] for r in runs if step not in ("next", r["phase"])]
    why = Counter(m["why"] for r in runs for m in ((r.get("search") or {}).get("counts") or {}).get("moves", []))
    ok = len(runs) == int(n) and not bad and not wrong and still == runs[-1]["open"] and all(r["commit"] for r in runs)
    print(f"{'PASS' if ok else 'FAIL'} {step}: {len(runs)} runs ({', '.join(sorted({r['phase'] for r in runs}))}), {len(bad)} mismatches when replayed, "
          f"{still} boxes open in both{'' if still == runs[-1]['open'] else ' NOT: ' + str(runs[-1]['open'])}, weights "
          f"{', '.join(sorted({os.path.basename(os.path.dirname(r['weights'])) for r in runs}))}; the rule's moves: {dict(why)}", *bad[:3], *wrong)
    raise SystemExit(0 if ok else 1)


if __name__ == "__main__":
    main()
