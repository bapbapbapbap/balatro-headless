"""Plays save after save: each from a new profile to Completionist+ (tools/play_save.py), and when one is done the next
new one starts, with several going side by side. Run it again after any stop and it goes on: finished saves are left
alone, an unfinished one is rebuilt from its file and continues.

The number of saves is fixed before the start and every one of them is played to its end. Stopping after so many hours
instead would keep the quick saves and cut off the slow ones, and make the bot look faster than it is.

Save 7 of `--name base` is <dir>/base-007.jsonl. Its seeds come from that name (play_save.py), so no two saves share them
and none is chosen. Its progress is in <dir>/base-007.log. A save whose process fails is started again, twice at most.

usage: python3 tools/play_saves.py --src ~/balatro/local/source --weights runs/v7xs-add7/best.pt --dir saves/base \\
                                   --name base --saves 36 --workers 12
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


def paths(folder, name, n):
    return [os.path.join(folder, f"{name}-{i:03d}.jsonl") for i in range(1, n + 1)]


def finished(path, last_run=0):
    """A Gold win on every deck is in the file (or it holds --last-run runs)."""
    if not os.path.exists(path):
        return False
    runs = saves.read(path)
    gold = {r["back"] for r in runs if r["stake"] == saves.GOLD and r["progress"]["won"]}
    return len(gold) == DECKS or bool(last_run and len(runs) >= last_run)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", required=True)
    ap.add_argument("--weights", required=True)
    ap.add_argument("--dir", required=True, help="folder for the saves and their logs")
    ap.add_argument("--name", required=True, help="the saves' name; their seeds come from it")
    ap.add_argument("--saves", type=int, required=True, help="how many saves to play to the end")
    ap.add_argument("--workers", type=int, default=12, help="saves going side by side")
    ap.add_argument("--last-run", type=int, default=0, help="stop every save after this run (for a short test)")
    a = ap.parse_args()
    os.makedirs(a.dir, exist_ok=True)
    todo = [p for p in paths(a.dir, a.name, a.saves) if not finished(p, a.last_run)]
    print(f"{a.saves} saves, {a.saves - len(todo)} finished before, {a.workers} side by side", flush=True)
    lock, failed, left = threading.Lock(), [], [len(todo)]
    todo.reverse()

    def play(path):
        cmd = [sys.executable, os.path.join(ROOT, "tools", "play_save.py"), "--src", a.src, "--weights", a.weights,
               "--save", path, "--runs", "100000"] + (["--last-run", str(a.last_run)] if a.last_run else [])
        for _ in range(TRIES):
            with open(path[:-len(".jsonl")] + ".log", "a") as log:
                code = subprocess.run(cmd, stdout=log, stderr=subprocess.STDOUT).returncode
            if code == 0:
                return finished(path, a.last_run)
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
