"""Weights by step and by challenge, for saves (tools/play_save.py --finish-weights, --challenge-weights, --challenge-search;
docs/hypotheses-v7.md, 2026-12-21, the jokerless-search task; docs/hypotheses-cplusplus.md, 2026-12-23, the cplus3-list task), on a copy of
the first 12 runs of tests/fixtures/ghost_dropped.jsonl, with wins on 8 decks, so the game offers challenges (at run 13 a deck is due). The order is cut down to the step a
run is wanted from; nothing else is changed:
1. run 13, a challenge, is played with the other weights given for it (--challenge-weights <it>=<weights>);
2. run 14, launched with other weights only for c_jokerless_1 (and the search there), is played with --weights and no search;
3. run 15, from the last step (stickers), is played with --finish-weights;
4. each run records its step, the weights and the search it used;
5. two runs in one launch, the first with other weights, are the same as in two launches (until 2026-12-23 the second was played with
   the first's weights);
6. the whole save replays on a new profile: 0 mismatches, every run selectable. The replay needs neither the weights nor the search.

  python3 tests/challenge_weights_check.py <game source> <weights> <other weights>
"""
import os
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, d) for d in ("tools", "train", "harness")]
PATHS = sys.path[:3]
import savelist  # noqa: E402
import saves  # noqa: E402
FIXTURE = os.path.join(ROOT, "tests", "fixtures", "ghost_dropped.jsonl")
# play_save.py with the order cut down to one step; the stickers' step is given a run on the first deck (Blue isn't at Gold here)
PLAY = """
import sys
sys.path[:0] = {paths!r}
import savelist, play_save
step = getattr(savelist, {step!r})
if {step!r} == "stickers":
    def stickers(*_): return savelist.Run("stickers", "b_red", 1)
    step = stickers
savelist.ORDER = ((step, None),)
sys.argv = ["play_save.py"] + sys.argv[1:]
play_save.main()
"""


def main():
    src, weights, other = sys.argv[1], os.path.abspath(sys.argv[2]), os.path.abspath(sys.argv[3])
    fails = []

    def check(name, ok, note=""):
        print(f"{'ok  ' if ok else 'FAIL'} {name}" + (f"  ({note})" if note and not ok else ""), flush=True)
        fails.extend([] if ok else [name])

    with tempfile.TemporaryDirectory() as folder:
        save, log = os.path.join(folder, "chw-001.jsonl"), os.path.join(folder, "chw-001.log")
        start = open(FIXTURE).readlines()[:12]
        open(save, "w").writelines(start)
        sim, _ = saves.replay(src, saves.read(save))
        first = savelist.challenges(sim, [], {b for b, waits in savelist.needs(sim, {}).items() if not waits}, {}).challenge
        del sim

        def play(step, n, *extra, save=save):
            cmd = [sys.executable, "-c", PLAY.format(paths=PATHS, step=step), "--src", src, "--weights", weights, "--save", save,
                   "--last-run", str(n), *extra]
            with open(log, "a") as f:
                return subprocess.run(cmd, stdout=f, stderr=subprocess.STDOUT).returncode
        twice = os.path.join(folder, "one-launch", "chw-001.jsonl")         # the same name: the same seeds
        os.makedirs(os.path.dirname(twice))
        open(twice, "w").writelines(start)
        pool = ThreadPoolExecutor(1)
        both = pool.submit(play, "challenges", 14, "--challenge-weights", f"{first}={other}", save=twice)
        codes = [play("challenges", 13, "--challenge-weights", f"{first}={other}"),
                 play("challenges", 14, "--challenge-weights", f"c_jokerless_1={other}", "--challenge-search", "c_jokerless_1"),
                 play("stickers", 15, "--finish-weights", other), both.result()]
        played = saves.read(save)
        new = played[12:]
        ok = codes == [0, 0, 0, 0] and len(new) == 3
        check(f"three runs: {', '.join(str(r['challenge'] or r['phase']) for r in new)}", ok, f"{codes} {open(log).read()[-900:]}")
        if ok:
            got = [(r["phase"], r["challenge"] == first, r["weights"]) for r in new]
            check("the challenge's own weights, then --weights, then --finish-weights for the last step",
                  got == [("challenges", True, other), ("challenges", False, weights), ("stickers", False, other)], str(got))
            check("each run records the search it used: none", all(r["search_used"] is None for r in new))
            one = [(r["challenge"], r["weights"], r["acts"]) for r in saves.read(twice)[12:]]
            check("the same two runs in one launch: the same moves", one == [(r["challenge"], r["weights"], r["acts"]) for r in new[:2]],
                  str([(c, w, len(m)) for c, w, m in one]))
            _, bad = saves.replay(src, played)
            check(f"the whole save ({len(played)} runs) replays on a new profile: 0 mismatches, every run selectable",
                  not bad["mismatches"] and bad["unselectable"] in ([], None), f"{bad['mismatches'][:2]} {bad['unselectable'][:5]}")
    print("ALL PASS" if not fails else f"FAILED: {', '.join(fails)}")
    raise SystemExit(1 if fails else 0)


if __name__ == "__main__":
    main()
