"""Plays save after save: each from a new profile to Completionist+ (tools/play_save.py), and when one is done the next
new one starts, with several going side by side. Run it again after any stop and it goes on: finished saves are left
alone, an unfinished one is rebuilt from its file and continues.

The number of saves is fixed before the start and every one of them is played to its end. Stopping after so many hours
instead would keep the quick saves and cut off the slow ones, and make the bot look faster than it is.

Save 7 of `--name base` is <dir>/base-007.jsonl. Its seeds come from that name (play_save.py), so no two saves share them
and none is chosen. Its progress is in <dir>/base-007.log. A save whose process fails is started again, twice at most.

With --start-from, save 7 starts as a copy of that set's save 7 up to its Completionist+ run, and is played on for the Gold stickers:
--stickers, --past-cplus, --rehearse, --unlock-runs and --challenge-runs go to play_save.py, and the seeds come from --seed-name,
so two sets can share them. --challenge-weights, --challenge-temp and --challenge-search go to every save's play_save.py. With
--unlocks-only a save is finished when its --unlock-runs are played, whatever else it holds.

Every save makes one save-and-continue while a joker is locked that only that unlocks (play_save.py --continue-locked).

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


def finished(path, last_run=0, past=0, unlocks=0):
    """A Gold win on every deck is in the file, and `past` more runs, `unlocks` of them unlock runs (or it holds --last-run runs)."""
    if not os.path.exists(path):
        return False
    runs = saves.read(path)
    cplus = saves.cplus_run(runs, DECKS)
    return cplus is not None and len(runs) - cplus >= past and saves.unlock_runs(runs) >= unlocks or bool(last_run and len(runs) >= last_run)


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
    ap.add_argument("--last-run", type=int, default=0, help="stop every save after this run (for a short test)")
    ap.add_argument("--start-from", nargs=2, metavar=("DIR", "NAME"), help="play on from the saves of this finished set")
    ap.add_argument("--stickers", default="", help="with --start-from: the deck to play at Gold (play_save.py)")
    ap.add_argument("--past-cplus", type=int, default=0, help="with --start-from: runs to play past Completionist+")
    ap.add_argument("--rehearse", action="store_true", help="with --start-from: rehearse the last boss (train/rehearse.py)")
    ap.add_argument("--seed-name", default="", help="with --start-from: deal seeds from this name, not --name")
    ap.add_argument("--feats", action="store_true", help="the feat check at every hand (play_save.py)")
    ap.add_argument("--unlock-runs", type=int, default=0, help="with --start-from: runs for the locked jokers first (play_save.py)")
    ap.add_argument("--unlock-shop", action="store_true", help="with --unlock-runs: the shop search in them, scored by unlocks (play_save.py)")
    ap.add_argument("--unlocks-only", action="store_true", help="with --unlock-runs, instead of --past-cplus: play those and stop")
    ap.add_argument("--boss-sells", action="store_true", help="with --rehearse: rehearse sales in the last boss (play_save.py)")
    ap.add_argument("--challenge-weights", action="append", default=[], metavar="CHALLENGE=WEIGHTS",
                    help="play that challenge with these weights (play_save.py)")
    ap.add_argument("--challenge-temp", action="append", default=[], metavar="CHALLENGE=T",
                    help="play that challenge at this temperature (play_save.py)")
    ap.add_argument("--challenge-search", action="append", default=[], metavar="CHALLENGE",
                    help="the shop search in this challenge's runs (play_save.py)")
    ap.add_argument("--challenge-runs", type=int, default=0, help="with --start-from: up to this many challenge runs after any "
                    "unlock runs, before the sticker runs (play_save.py)")
    a = ap.parse_args()
    if bool(a.start_from) != bool(a.stickers and (a.past_cplus or a.unlocks_only)):
        raise SystemExit("--start-from goes with --stickers and --past-cplus (or --unlocks-only)")
    if (a.unlocks_only or a.unlock_shop) and not a.unlock_runs or a.unlocks_only and a.past_cplus:
        raise SystemExit("--unlocks-only and --unlock-shop go with --unlock-runs; --unlocks-only replaces --past-cplus")
    unlocks = a.unlock_runs if a.unlocks_only else 0
    if a.challenge_runs and not a.start_from:
        raise SystemExit("--challenge-runs goes with --start-from")
    os.makedirs(a.dir, exist_ok=True)
    every = paths(a.dir, a.name, a.saves)
    more = {p: [] for p in every}
    if a.start_from:
        if os.path.abspath(a.start_from[0]) == os.path.abspath(a.dir) and a.start_from[1] == a.name:
            raise SystemExit("--start-from is the same set: the finished saves would be changed")
        for i, (source, p) in enumerate(zip(paths(*a.start_from, a.saves), every), 1):
            copy_start(source, p)
            more[p] = ["--stickers", a.stickers, "--past-cplus", str(a.past_cplus), "--seed-name",
                       f"{a.seed_name or a.name}-{i:03d}"] + (["--rehearse"] if a.rehearse else []) \
                + (["--unlock-runs", str(a.unlock_runs)] if a.unlock_runs else []) + (["--boss-sells"] if a.boss_sells else []) \
                + (["--challenge-runs", str(a.challenge_runs)] if a.challenge_runs else [])
            more[p] = more[p] + (["--unlock-shop"] if a.unlock_shop else []) + (["--unlocks-only"] if a.unlocks_only else [])
            if a.feats:
                more[p] = more[p] + ["--feats"]
    for p in every:
        more[p] = more[p] + ["--continue-locked"] + [x for t in a.challenge_temp for x in ("--challenge-temp", t)] + [x for w in a.challenge_weights for x in ("--challenge-weights", w)] \
            + [x for c in a.challenge_search for x in ("--challenge-search", c)]
    todo = [p for p in every if not finished(p, a.last_run, a.past_cplus, unlocks)]
    print(f"{a.saves} saves, {a.saves - len(todo)} finished before, {a.workers} side by side", flush=True)
    lock, failed, left = threading.Lock(), [], [len(todo)]
    todo.reverse()

    def play(path):
        cmd = [sys.executable, os.path.join(ROOT, "tools", "play_save.py"), "--src", a.src, "--weights", a.weights,
               "--save", path, "--runs", "100000"] + (["--last-run", str(a.last_run)] if a.last_run else []) + more[path]
        for _ in range(TRIES):
            with open(path[:-len(".jsonl")] + ".log", "a") as log:
                code = subprocess.run(cmd, stdout=log, stderr=subprocess.STDOUT).returncode
            if code == 0:
                with open(path[:-len(".jsonl")] + ".log") as log:       # every sticker earned before the runs ran out
                    end = log.read()[-3000:]
                early = "STOP: every unlocked joker has a Gold sticker" in end or "STOP: the unlock runs are over" in end
                return early or finished(path, a.last_run, a.past_cplus, unlocks)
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
