"""Closing the game and opening it again (boot.lua H.reopen; docs/hypotheses-v7.md, 2026-12-17 16:29 section), on the untouched
game with save base-007's first 14 runs (tests/fixtures/ghost_dropped.jsonl):
1. the game's own unlock check drops Ghost Deck from G.P_LOCKED while it is still locked (run 4, Blue's win), and Ghost's
   unlock is earned once Yellow has a win (run 13);
2. without a reopen, a win (run 14) leaves Ghost locked;
3. with the game opened again before run 14, the same run plays the same moves to the same end, and its win unlocks Ghost;
4. a save whose run says reopen_before replays with it: selectable, the same, Ghost unlocked;
5. a reopen on a profile with nothing dropped changes nothing the game records;
6. the rule (tools/play_save.py unstick): reopen once for the decks earned but locked, play the first deck at White until a
   win, and stop if a win since the reopen didn't open them.

  python3 tests/reopen_check.py <game source>
"""
import copy
import os
import sys
from types import SimpleNamespace as NS

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, d) for d in ("train", "harness", "tools")]
FIXTURE = os.path.join(ROOT, "tests", "fixtures", "ghost_dropped.jsonl")


def main():
    import saves
    from play_save import FIRST, unstick
    src = sys.argv[1]
    fails = []

    def check(name, ok, note=""):
        print(f"{'ok  ' if ok else 'FAIL'} {name}" + (f"  ({note})" if note and not ok else ""), flush=True)
        fails.extend([] if ok else [name])

    runs = saves.read(FIXTURE)
    first13, run14 = runs[:13], runs[13]
    ghost_locked = lambda sim: "b_ghost" in sim.env.locked_keys().get("Back", [])

    drops = {}
    sim, got = saves.replay(src, first13, strict=True, each=lambda i, r, s: drops.setdefault(i, s.env.dropped_locks()))
    check("1. Ghost dropped from the game's unlock list at Blue's win (run 4), still locked, and earned after run 13",
          drops[3] == [] and drops[4] == ["b_ghost"] and ghost_locked(sim) and sim.env.decks_due() == ["b_ghost"],
          f"dropped after 3: {drops[3]}, after 4: {drops[4]}, due {sim.env.decks_due()}")
    problems = saves.replay_run(sim, run14)
    check("2. without a reopen, run 14's win leaves Ghost locked", not problems and run14["progress"]["won"] and ghost_locked(sim),
          str(problems))

    sim, _ = saves.replay(src, first13, strict=True)
    before = sim.env.progress_record()
    sim.env.reopen()
    check("3a. a reopen puts Ghost back on the list, and unlocks nothing by itself",
          sim.env.dropped_locks() == [] and ghost_locked(sim) and sim.env.progress_record() == before)
    problems = saves.replay_run(sim, run14, before=False)
    check("3b. after the reopen, run 14 plays the same moves to the same end, and its win unlocks Ghost",
          not problems and not ghost_locked(sim), str(problems))

    marked = first13 + [dict(copy.deepcopy(run14), reopen_before=["b_ghost"])]
    sim, got = saves.replay(src, marked)
    check("4. a save whose run says reopen_before replays with it: selectable, the same, Ghost unlocked",
          not got["mismatches"] and not got["unselectable"] and not ghost_locked(sim) and sim.env.decks_due() == [], str(got))

    sim, _ = saves.replay(src, runs[:3], strict=True)
    rec, locked = sim.env.progress_record(), sim.env.locked_keys()
    sim.env.reopen()
    check("5. a reopen with nothing dropped changes nothing the game records",
          sim.env.progress_record() == rec and sim.env.locked_keys() == locked and sim.env.dropped_locks() == [])

    def stand_in(due):
        return NS(env=NS(decks_due=lambda: list(due)))

    def run(won, reopen=None):
        return {"progress": {"won": won}, "reopen_before": reopen}
    rows = [
        ([], [run(True)], (None, None)),                                                  # nothing earned: stop as before
        (["b_ghost"], [run(True)], ((FIRST, ["b_ghost"]), None)),                         # earned and locked: reopen
        (["b_ghost"], [run(True), run(False, ["b_ghost"])], ((FIRST, None), None)),       # reopened, lost: again, no reopen
        (["b_ghost"], [run(True), run(False, ["b_ghost"]), run(False)], ((FIRST, None), None)),
        (["b_ghost"], [run(False, ["b_ghost"]), run(True)], None),                        # reopened and won since: stop
        (["b_ghost"], [run(True, ["b_nebula"]), run(True)], ((FIRST, ["b_ghost"]), None)),  # an earlier reopen for another deck
    ]
    out = [unstick(stand_in(d), p) for d, p, _ in rows]
    ok = all(o == want for o, (_, _, want) in zip(out, rows) if want is not None) and out[4][0] is None and out[4][1]
    check("6. the rule: reopen once for decks earned but locked, the first deck at White until a win, stop if a win didn't do it",
          ok, str(out))

    print("ALL PASS" if not fails else f"FAILED: {', '.join(fails)}", flush=True)
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
