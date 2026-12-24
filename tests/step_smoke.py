"""One step of the C+++ order (train/savelist.py ORDER) played by the real tools/play_save.py from a profile that has reached it, then replayed on
the same starting profile (docs/hypotheses-cplusplus.md, 2026-12-23, the fresh-save task). A new save only reaches the climb in a few minutes, so
this is how the later steps are tried together with the settings of the save. The order starts at the step asked for.

  python3 tests/step_smoke.py <game source> <profile.json, tools/save_profile.py's> <step, or "next" for the order's own> <runs> <out.jsonl> [--untick BOX | --only JOKERS] -- <play_save.py options>

--untick BOX: challenge:<id> or deck:<key> (its Gold win) is taken off the profile first. --only JOKERS (keys, comma-separated): every other joker
and every deck is given its Gold win first, so these are the only Gold boxes open. Prints one line a run and PASS or FAIL.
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


def put_on(sim, profile, untick, only=None):
    with open(profile) as f:
        sim.env.set_profile(json.load(f), accrue=True)
    sim.env.reset("AAAAAAAA", "b_red", 1)        # the first reset puts the profile on
    if only is not None:
        for kind, usage in (("joker", "joker_usage"), ("deck", "deck_usage")):
            for key in sorted(savelist.keys(sim, kind) - set(only)):
                sim.env.lua.execute(f"local p = G.PROFILES[G.SETTINGS.profile].{usage}; p['{key}'] = p['{key}'] or {{count = 1, order = G.P_CENTERS['{key}'].order,"
                                    f" wins = {{}}, losses = {{}}}}; p['{key}'].wins[{savelist.GOLD}] = 1")
        if savelist.left(sim, "deck") or savelist.left(sim, "joker") - set(only):
            raise SystemExit("--only: other Gold boxes are still open")
    if untick:
        G, (kind, key) = sim.env.lua.globals().G, untick.split(":")
        p = G.PROFILES[G.SETTINGS.profile]
        if kind == "challenge":
            p.challenge_progress.completed[key] = None
        else:
            p.deck_usage[key].wins[savelist.GOLD] = None
        if key not in savelist.left(sim, kind):
            raise SystemExit(f"{untick} is still ticked")


def rule_moves(run):
    """What the chooser of a Gold run did against add7 or Stake: train/priced.py's log, or train/counts.py's."""
    log = run.get("search") or {}
    return log.get("priced") or (log.get("counts") or {}).get("moves", [])


def main():
    cut = sys.argv.index("--")
    mine, options = sys.argv[1:cut], sys.argv[cut + 1:]
    src, profile, step, n, out = mine[:5]
    untick = mine[6] if mine[5:6] == ["--untick"] else None
    only = mine[6].split(",") if mine[5:6] == ["--only"] else None
    if os.path.exists(out):
        raise SystemExit(f"{out} exists")
    load, names = play_save.load, [f.__name__ for f, _ in savelist.ORDER]

    def loaded(*a):
        got = load(*a)
        put_on(got[1], profile, untick, only)
        print("at the start: " + play_save.summary(got[1], []), flush=True)
        return got

    play_save.load = loaded
    if step != "next":
        savelist.ORDER = savelist.ORDER[names.index(step):]
    sys.argv = ["play_save.py", "--src", src, "--save", out, "--last-run", n, *options]
    play_save.main()

    runs, bad = saves.read(out), []
    sim = saves.new_sim(src, runs[0])
    put_on(sim, profile, untick, only)
    for i, r in enumerate(runs, 1):
        saves.before_run(sim, r)
        bad += [(i, "not selectable")] * (not saves.selectable(sim, r)) + [(i, p) for p in saves.replay_run(sim, r, before=False)]
    still = len(savelist.boxes(sim)) - len(savelist.done(sim))
    wrong = [r["phase"] for r in runs if step not in ("next", r["phase"])]
    why = Counter(m["why"] for r in runs for m in rule_moves(r))
    ok = len(runs) == int(n) and not bad and not wrong and still == runs[-1]["open"] and all(r["commit"] for r in runs)
    print(f"{'PASS' if ok else 'FAIL'} {step}: {len(runs)} runs ({', '.join(sorted({r['phase'] for r in runs}))}), {len(bad)} mismatches when replayed, "
          f"{still} boxes open in both{'' if still == runs[-1]['open'] else ' NOT: ' + str(runs[-1]['open'])}, weights "
          f"{', '.join(sorted({os.path.basename(os.path.dirname(r['weights'])) for r in runs}))}; the rule's moves: {dict(why)}", *bad[:3], *wrong)
    raise SystemExit(0 if ok else 1)


if __name__ == "__main__":
    main()
