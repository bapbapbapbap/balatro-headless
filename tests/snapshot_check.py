"""Going on with a save from its snapshot instead of replaying it (tools/play_save.py, train/saves.py write_snapshot and resume;
docs/hypotheses-cplusplus.md, 2026-12-24, the lock-turns task). A save's runs are replayed once; at each mark (a number of runs):
1. the profile is put on a game that has just started, and written again: the same bytes;
2. the next runs are played twice by the real play_save.py, with the same seeds, by a copy of the replaying process as it stands (never
   restored) and by a new process from the snapshot: the same runs, and the same bytes for the profile after them (so the same locked keys and
   the same boxes ticked);
3. a snapshot one run behind the file: that one run is replayed, no more, the profile is then the replaying process's at that run, and play goes on.
Then: a snapshot whose hash isn't the file's, and one cut off, are not used; the whole file is replayed, to the same profile.

  python3 tests/snapshot_check.py <game source> <weights> [--save s.jsonl] [--marks 4 13] [--runs 3] [--weights-for CHALLENGE=WEIGHTS] [--open KEY]

Without --save: tests/fixtures/ghost_dropped.jsonl, where after run 4 a deck is locked but missing from the game's unlock list.
--open: a lock the order takes as open on both sides (fresh-001's Seeing Double was never opened, and would take all the runs played).
"""
import argparse
import json
import multiprocessing as mp
import os
import shutil
import sys
import tempfile
from argparse import Namespace

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, d) for d in ("tools", "train", "harness")]
import play_save  # noqa: E402
import savelist  # noqa: E402
import saves  # noqa: E402

FAILS = []
SAME = ("run", "seed", "back", "stake", "challenge", "phase", "round", "goal", "acts", "desc", "final", "n", "progress", "abandoned", "ticked",
        "unlocked_jokers", "open", "reopen_before", "continue")


def check(name, ok, note=""):
    print(f"{'ok  ' if ok else 'FAIL'} {name}" + (f"  ({note})" if note and not ok else ""), flush=True)
    FAILS.extend([] if ok else [name])


def text(sim):
    return json.dumps(sim.env.kept())


def kept(path):
    """What a snapshot file holds of the profile."""
    with open(saves.snapshot_path(path)) as f:
        return json.dumps({k: v for k, v in json.load(f).items() if k not in ("runs", "sha256")})


def play(a, path, last, loaded=None):
    """play_save.py up to run `last`, in this process, its output beside the save. loaded: play_save.load's result, already at the file's end."""
    log = open(path + ".log", "a")
    os.dup2(log.fileno(), 1)
    os.dup2(log.fileno(), 2)
    if a.open:
        programs = savelist.lock_programs
        savelist.lock_programs = lambda sim: {k: p for k, p in programs(sim).items() if k not in a.open}
    if loaded:
        play_save.load = lambda *_: loaded
        saves.resume = lambda sim, path: len(saves.read(path))
    sys.argv = ["play_save.py", "--src", a.src, "--weights", a.weights, "--save", path, "--temp", "0", "--win-counts", "--last-run", str(last)]
    for w in a.weights_for:
        sys.argv += ["--challenge-weights", w]
    play_save.main()


def start(how, *args):
    p = mp.get_context(how).Process(target=play, args=args)
    p.start()
    return p


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src")
    ap.add_argument("weights")
    ap.add_argument("--save", default=os.path.join(ROOT, "tests", "fixtures", "ghost_dropped.jsonl"))
    ap.add_argument("--marks", type=int, nargs="+", default=[4, 13])
    ap.add_argument("--runs", type=int, default=3)
    ap.add_argument("--weights-for", action="append", default=[])
    ap.add_argument("--open", action="append", default=[])
    a = ap.parse_args()
    import torch
    torch.set_num_threads(1)
    with open(a.save, "rb") as f:
        lines = f.read().splitlines(keepends=True)[:max(a.marks) + 1]
    runs = [json.loads(ln) for ln in lines]
    load = lambda: play_save.load(Namespace(src=a.src, weights=a.weights, temp=0.0), [w.split("=", 1)[1] for w in a.weights_for])
    import hashlib
    live, jobs, after = load(), [], {}

    with tempfile.TemporaryDirectory() as d:
        def put(name, i, n, snap=None):
            """A copy of the file's first i runs in its own folder, under one name (the same seeds), with the snapshot after run n."""
            path = os.path.join(d, f"{name}-{n}", "snapcheck.jsonl")
            os.makedirs(os.path.dirname(path))
            with open(path, "wb") as f:
                f.writelines(lines[:i])
            if snap:
                saves.write_snapshot(snap, path, n, hashlib.sha256(b"".join(lines[:n])).hexdigest())
            return path

        def each(i, run, sim):
            if i - 1 in a.marks:
                after[i - 1] = text(sim)
            if i in a.marks:
                one, two, behind = put("live", i, i), put("restored", i, i, sim), put("behind", min(i + 1, len(lines)), i, sim)
                jobs.append((i, one, two, behind, start("fork", a, one, i + a.runs, live), start("spawn", a, two, i + a.runs),
                             start("spawn", a, behind, i + 1)))
                fresh = load()[1]
                n = saves.resume(fresh, two) if not os.path.getsize(two) == 0 else 0
                same = text(fresh) == text(sim)
                got, want = json.loads(text(fresh)), json.loads(text(sim))
                check(f"1. after run {i}: written, put on a new game, written again: the same bytes ({len(text(sim)):,}); "
                      f"{sum(map(len, sim.env.locked_keys().values()))} locked, {sim.env.dropped_locks()} missing from the unlock list", n == i and same,
                      f"{n} runs; differ: {[k for k in want if got[k] != want[k]]}")
        saves.replay(a.src, runs, sim=live[1], strict=True, each=each, say=lambda m: print(m, flush=True))
        for i, one, two, behind, *ps in jobs:
            for p in ps:
                p.join()
            tail = lambda path: open(path + ".log").read()[-700:]
            check(f"2. after run {i}: both play on", [p.exitcode for p in ps[:2]] == [0, 0], tail(one) + tail(two))
            x, y = saves.read(one)[i:], saves.read(two)[i:]
            differ = [(r["run"], k) for r, q in zip(x, y) for k in SAME if r[k] != q[k]]
            steps = ", ".join(dict.fromkeys(r["phase"] + (" " + r["goal"] if r["goal"] else "") for r in x))
            check(f"2. after run {i}: the next {len(x)} runs ({steps}; {sum(r['n'] for r in x)} moves) are the same",
                  len(x) == len(y) == a.runs and not differ, f"{len(x)} and {len(y)} runs, {differ[:5]}")
            check(f"2. after run {i + len(x)}: the same bytes for the profile", kept(one) == kept(two))
            said = open(two + ".log").read()
            check(f"2. after run {i}: nothing was replayed", f"after {i} runs is loaded, rebuilding it from the other 0 " in said, said[-300:])
            said = open(behind + ".log").read()
            check(f"3. after run {i}, one run more in the file: it alone is replayed, to the same profile",
                  ps[2].exitcode == 0 and f"after {i} runs is loaded, rebuilding it from the other 1 " in said and kept(behind) == after[i], said[-500:])
            p = start("spawn", a, behind, i + 2)
            p.join()
            check(f"3. and play goes on with run {i + 2}", p.exitcode == 0 and len(saves.read(behind)) == i + 2, open(behind + ".log").read()[-500:])

        few = min(a.marks[0], 4)
        for name, spoil in (("another file's", lambda s: s.replace('"sha256": "', '"sha256": "0')), ("a cut off", lambda s: s[:len(s) // 2])):
            path = put(name.split()[-1], few, few)
            shutil.copy(saves.snapshot_path(jobs[0][2]), saves.snapshot_path(path))
            with open(saves.snapshot_path(path)) as f:
                s = json.load(f)
            with open(saves.snapshot_path(path), "w") as f:
                f.write(spoil(json.dumps({**s, "runs": few})))
            p = start("spawn", a, path, few)
            p.join()
            want, _ = saves.replay(a.src, runs[:few])
            check(f"4. {name} snapshot isn't used: all {few} runs are replayed", p.exitcode == 0 and kept(path) == text(want)
                  and f"after 0 runs is loaded, rebuilding it from the other {few} " in open(path + ".log").read(), open(path + ".log").read()[-400:])
    print("ALL PASS" if not FAILS else f"FAILED: {len(FAILS)}")
    raise SystemExit(1 if FAILS else 0)


if __name__ == "__main__":
    main()
