"""Plays save after save: each from a new profile to C+++ (tools/play_save.py; all 525 boxes of train/savelist.py), or to Completionist+
with --to-cplus, and when one is done the next new one starts, with several going side by side. Run it again after any stop and it goes
on: finished saves are left alone, an unfinished one is rebuilt from its file and continues.

The number of saves is fixed before the start and every one of them is played to its end. Stopping after so many hours
instead would keep the quick saves and cut off the slow ones, and make the bot look faster than it is.

Save 7 of `--name base` is <dir>/base-007.jsonl; with --first 4 the saves are base-004 on, and those before it are never opened. Its seeds come from that name (play_save.py), so no two saves share them
and none is chosen. Its progress is in <dir>/base-007.log. A save whose process fails is started again, twice at most.

With --start-from, save 7 starts as a copy of that set's save 7 up to its Completionist+ run and is played on from there, for --past-cplus
runs or to C+++; the seeds come from --seed-name, so two sets can share them. Everything after `--` goes to every play_save.py
(--finish-weights, --rehearse, --feats, --challenge-weights ...).

usage: python3 tools/play_saves.py --src ~/balatro/local/source --weights runs/v7xs-add7/best.pt --dir saves/base \\
                                   --name base --saves 36 --workers 12 [-- --finish-weights runs/v7xs-finisher/final.pt]
"""
import argparse
import os
import subprocess
import sys
import threading
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "train"))
import saves  # noqa: E402

DECKS = 15      # the game's decks; what the record says in the end is checked by tools/measure_saves.py
TRIES = 3


def paths(folder, name, n, first=1):
    return [os.path.join(folder, f"{name}-{i:03d}.jsonl") for i in range(first, first + n)]


def finished(path, last_run=0, to_cplus=False, past=0):
    """Every box of the list is ticked (play_save.py's "open"); or Completionist+ (to_cplus); or as many runs as asked for."""
    runs = saves.read(path) if os.path.exists(path) else []
    cplus = saves.cplus_run(runs, DECKS)
    return bool(runs and runs[-1].get("open") == 0 or to_cplus and cplus or past and cplus and len(runs) - cplus >= past
                or last_run and len(runs) >= last_run)


def copy_start(source, path):
    """path = source's runs up to Completionist+. A save that is there already is left alone."""
    if os.path.exists(path):
        return
    runs = saves.read(source) if os.path.exists(source) else []
    cplus = saves.cplus_run(runs, DECKS)
    if cplus is None:
        raise SystemExit(f"{source} hasn't reached Completionist+: nothing to play on from")
    with open(path + ".part", "w") as f, open(source) as s:
        f.writelines([x for x in s if x.strip()][:cplus])
    os.replace(path + ".part", path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", required=True)
    ap.add_argument("--weights", required=True)
    ap.add_argument("--dir", required=True, help="folder for the saves and their logs")
    ap.add_argument("--name", required=True, help="the saves' name; their seeds come from it")
    ap.add_argument("--saves", type=int, required=True, help="how many saves to play to the end")
    ap.add_argument("--workers", type=int, default=12, help="saves going side by side")
    ap.add_argument("--first", type=int, default=1, help="the number of the first save (--first 4: <name>-004 on; the saves before it "
                    "aren't opened)")
    ap.add_argument("--last-run", type=int, default=0, help="stop every save after this run (for a short test)")
    ap.add_argument("--start-from", nargs=2, metavar=("DIR", "NAME"), help="play on from the saves of this finished set")
    ap.add_argument("--past-cplus", type=int, default=0, help="with --start-from: stop after this many runs past Completionist+")
    ap.add_argument("--to-cplus", action="store_true", help="stop every save at Completionist+ (Gold on all 15 decks), not C+++")
    ap.add_argument("--seed-name", default="", help="with --start-from: deal seeds from this name, not --name")
    ap.add_argument("play", nargs="*", metavar="-- play_save.py options", help="for every save")
    a = ap.parse_args()
    if (a.past_cplus or a.seed_name) and not a.start_from or a.to_cplus and a.start_from:
        raise SystemExit("--past-cplus and --seed-name go with --start-from; --to-cplus doesn't")
    os.makedirs(a.dir, exist_ok=True)
    if a.first < 1 or a.first > 1 and a.start_from:
        raise SystemExit("--first: 1 or more, and not with --start-from")
    every = paths(a.dir, a.name, a.saves, a.first)
    more = {p: list(a.play) + (["--to-cplus"] if a.to_cplus else []) + (["--last-run", str(a.last_run)] if a.last_run else []) for p in every}
    if a.start_from:
        if os.path.abspath(a.start_from[0]) == os.path.abspath(a.dir) and a.start_from[1] == a.name:
            raise SystemExit("--start-from is the same set: the finished saves would be changed")
        for i, (source, p) in enumerate(zip(paths(*a.start_from, a.saves), every), 1):
            copy_start(source, p)
            more[p] += ["--seed-name", f"{a.seed_name or a.name}-{i:03d}"]
            if a.past_cplus:
                more[p] += ["--last-run", str(saves.cplus_run(saves.read(p), DECKS) + a.past_cplus)]
    todo = [p for p in every if not finished(p, a.last_run, a.to_cplus, a.past_cplus)]
    print(f"{a.saves} saves, {a.saves - len(todo)} finished before, {a.workers} side by side", flush=True)
    lock, failed, left = threading.Lock(), [], [len(todo)]
    todo.reverse()

    def play(path):
        cmd = [sys.executable, os.path.join(ROOT, "tools", "play_save.py"), "--src", a.src, "--weights", a.weights,
               "--save", path, "--runs", "100000"] + more[path]
        for _ in range(TRIES):
            with open(path[:-len(".jsonl")] + ".log", "a") as log:
                code = subprocess.run(cmd, stdout=log, stderr=subprocess.STDOUT).returncode
            if code == 0:
                return finished(path, a.last_run, a.to_cplus, a.past_cplus)
        return False

    def worker():
        while True:
            with lock:
                if not todo:
                    return
                path = todo.pop()
            t = time.time()
            ok = play(path)
            with lock:
                left[0] -= 1
                n = len(saves.read(path)) if os.path.exists(path) else 0
                if not ok:
                    failed.append(path)
                print(f"{time.strftime('%T')} {os.path.basename(path)}: {'done' if ok else 'NOT FINISHED (see its .log)'}, {n} runs, "
                      f"{(time.time() - t) / 60:.0f} min; {left[0]} saves to go", flush=True)

    threads = [threading.Thread(target=worker, daemon=True) for _ in range(min(a.workers, len(todo)))]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    if failed:
        raise SystemExit(f"{len(failed)} saves didn't finish: {', '.join(os.path.basename(p) for p in sorted(failed))}")
    print(f"all {a.saves} saves are finished", flush=True)


if __name__ == "__main__":
    main()
