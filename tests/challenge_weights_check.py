"""Weights by challenge, for saves (tools/play_save.py --challenge-weights, --challenge-search; docs/hypotheses-v7.md, 2026-12-21, the
jokerless-search task), on a copy of base-012 up to its Completionist+ run:
1. run 1 past C+ is the challenge the rule picks, played with the other weights given for it (--challenge-weights <it>=<weights>);
2. run 2, launched with other weights only for c_jokerless_1 (and the search there), is played with --weights and no search;
3. each run records the weights and the search it used;
4. the whole save replays on a new profile: 0 mismatches, every run selectable. The replay needs neither the weights nor the search.

The game offers Jokerless only once 15 challenges are won (set_challenge_unlock: completed + 5, in the game's order, Jokerless last),
and no save on file has that, so run 1 is the rule's own pick rather than Jokerless; the rule isn't changed for a check.

  python3 tests/challenge_weights_check.py <game source> <weights> <other weights> <base-012.jsonl>
"""
import os
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, d) for d in ("tools", "train", "harness")]
import saves  # noqa: E402
from play_saves import copy_start  # noqa: E402


def main():
    src, weights, other, base = sys.argv[1:5]
    weights, other = os.path.abspath(weights), os.path.abspath(other)
    fails = []

    def check(name, ok, note=""):
        print(f"{'ok  ' if ok else 'FAIL'} {name}" + (f"  ({note})" if note and not ok else ""), flush=True)
        fails.extend([] if ok else [name])

    runs = saves.read(base)
    cplus = saves.cplus_run(runs)
    with tempfile.TemporaryDirectory() as folder:
        save, log = os.path.join(folder, "chw-001.jsonl"), os.path.join(folder, "chw-001.log")
        copy_start(base, save)
        sim, got = saves.replay(src, saves.read(save))
        first = saves.next_challenge(sim, runs[:cplus])[0]
        del sim

        def play(n, extra):
            cmd = [sys.executable, os.path.join(ROOT, "tools", "play_save.py"), "--src", src, "--weights", weights, "--save", save,
                   "--challenge-runs", str(n)] + extra
            with open(log, "a") as f:
                return subprocess.run(cmd, stdout=f, stderr=subprocess.STDOUT).returncode
        codes = [play(1, ["--challenge-weights", f"{first}={other}"]),
                 play(2, ["--challenge-weights", f"c_jokerless_1={other}", "--challenge-search", "c_jokerless_1"])]
        played = saves.read(save)
        new = played[cplus:cplus + 2]
        ok = codes == [0, 0] and len(new) == 2 and all(r.get("challenge") for r in new)
        check(f"two challenge runs past C+ ({', '.join(str(r.get('challenge')) for r in new)})", ok, f"{codes} {open(log).read()[-600:]}")
        if ok:
            check(f"run 1 ({new[0]['challenge']}, the rule's pick) was played with the other weights, run 2 ({new[1]['challenge']}) with "
                  "--weights", new[0]["challenge"] == first and new[0]["weights"] == other and new[1]["weights"] == weights
                  and new[1]["challenge"] != "c_jokerless_1", str([(r["challenge"], r["weights"]) for r in new]))
            check("each run records the search it used: none for either", all("search_used" in r and r["search_used"] is None for r in new))
            sim, got = saves.replay(src, played)
            check(f"the whole save ({len(played)} runs) replays on a new profile: 0 mismatches, every run selectable",
                  not got["mismatches"] and not got["unselectable"], f"{got['mismatches'][:2]} {got['unselectable'][:5]}")
    print("ALL PASS" if not fails else f"FAILED: {', '.join(fails)}")
    raise SystemExit(1 if fails else 0)


if __name__ == "__main__":
    main()
