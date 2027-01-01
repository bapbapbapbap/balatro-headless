"""Routes won from a setup (wins/setups/, docs/hypotheses-cplusplus.md 2027-01-01, the wins-profiles task): kept, stored, counted and
replayed with the setup in their key.

    python3 tests/wins_setups_check.py [--src <game source>]

1. keys: a cplus2 route whose seed, deck and stake already have an unlocked route is kept, in setups/cplus2.routes.jsonl.gz, and
   routes.jsonl is not touched;
2. storage: the largest file in wins/ is under 50 MB, and publishing nothing new leaves wins/routes.jsonl byte for byte;
3. tally: a seed won both ways counts once in the headline, the setup is named with its count, and beaten_seeds.csv ends in `setup`;
4. replay (with --src, about 30 s): the fixture route replays to its win on the untouched game with its setup, and not without it.
Prints PASS or FAIL per check; exit 1 on any FAIL.
"""
import argparse
import csv
import gzip
import json
import os
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIX = os.path.join(ROOT, "tests", "fixtures", "wins_setups")
sys.path.insert(0, os.path.join(ROOT, "train"))
fails = []


def check(name, ok, detail=""):
    print(f"{'PASS' if ok else 'FAIL'} {name}" + (f": {detail}" if detail and not ok else ""))
    if not ok:
        fails.append(name)


def publish(out, *files, extra=()):
    return subprocess.run([sys.executable, os.path.join(ROOT, "train", "publish_wins.py"), "--src", "unused", "--out", out,
                           "--setups", os.path.join(ROOT, "wins", "setups"), *extra, *files], capture_output=True, text=True)


def read_gz(path):
    if not os.path.exists(path):
        return []
    with gzip.open(path, "rt") as f:
        return [json.loads(x) for x in f if x.strip()]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src")
    a = ap.parse_args()
    route = json.loads(open(os.path.join(FIX, "cplus2_route.jsonl")).read())
    unlocked = open(os.path.join(FIX, "unlocked_route.jsonl")).read()
    with tempfile.TemporaryDirectory() as t:
        # 1. keys
        out = os.path.join(t, "out")
        os.makedirs(out)
        open(os.path.join(out, "routes.jsonl"), "w").write(unlocked)
        src = os.path.join(t, "v7xs-unlock")
        os.makedirs(src)
        shutil.copy(os.path.join(FIX, "cplus2_route.jsonl"), os.path.join(src, "wins.jsonl"))
        p = publish(out, os.path.join(src, "wins.jsonl"))
        kept = read_gz(os.path.join(out, "setups", "cplus2.routes.jsonl.gz"))
        check("keys: a setup route on an unlocked route's seed, deck and stake is kept",
              p.returncode == 0 and len(kept) == 1 and kept[0]["seed"] == route["seed"] and kept[0].get("setup") == "cplus2",
              (p.stdout + p.stderr)[-400:])
        check("keys: routes.jsonl gets no setup route", open(os.path.join(out, "routes.jsonl")).read() == unlocked)
        p2 = publish(out, os.path.join(src, "wins.jsonl"))
        check("keys: published again, it isn't added twice",
              len(read_gz(os.path.join(out, "setups", "cplus2.routes.jsonl.gz"))) == 1 and "0 seeds added" in p2.stdout, p2.stdout[-300:])
        # 3. tally, on the same folder
        readme = os.path.join(out, "README.md")
        open(readme, "w").write("<!-- tally:start -->\n<!-- tally:end -->\n")
        import tally
        got = tally.count_all(out)
        check("tally: a seed won both ways counts once", got["total"] == 1, str(got["total"]))
        check("tally: the setup is counted by name", got["setups"] == {"cplus2": 1}, str(got["setups"]))
        rows = list(csv.reader(open(os.path.join(out, "beaten_seeds.csv"))))
        check("tally: beaten_seeds.csv ends in setup, one row per route",
              rows[0][-1] == "setup" and sorted(r[-1] for r in rows[1:]) == ["", "cplus2"], str(rows[:3]))
        # 2. storage
        wins = os.path.join(ROOT, "wins")
        big = max((os.path.getsize(os.path.join(d, f)), os.path.join(d, f)) for d, _, fs in os.walk(wins) for f in fs)
        check("storage: the largest file in wins/ is under 50 MB", big[0] < 50 * 2 ** 20, f"{big[1]} {big[0]:,} bytes")
        copy = os.path.join(t, "wins")
        shutil.copytree(wins, copy)
        p = publish(copy, os.devnull)
        same = open(os.path.join(copy, "routes.jsonl"), "rb").read() == open(os.path.join(wins, "routes.jsonl"), "rb").read()
        check("storage: publishing nothing new leaves routes.jsonl byte for byte", p.returncode == 0 and same, (p.stdout + p.stderr)[-300:])
        # 4. replay
        if a.src:
            from sim import Sim
            import publish_wins
            setups = publish_wins.load_setups(os.path.join(ROOT, "wins", "setups"))
            args = (route["seed"], route["back"], route["stake"], route["acts"], route["desc"], route.get("challenge"))
            for name, kw in (("with its setup", publish_wins.sim_setup(setups, "cplus2")), ("without it", {})):
                prog, n, final, problems = Sim(a.src, fast=False, mode=route["actions"], enc=route["enc"], **kw).replay(*args)
                won = not problems and n == route["n"] and final == route["final"] and prog["won"]
                check(f"replay: {route['seed']} reaches its win {name}" if name.startswith("with ") else
                      f"replay: {route['seed']} doesn't reach its win {name}",
                      won if name.startswith("with ") else not won, f"{problems[:1]} n={n} won={prog['won']}")
        else:
            print("skip replay (no --src)")
    print("ALL PASS" if not fails else f"{len(fails)} FAILED")
    raise SystemExit(1 if fails else 0)


if __name__ == "__main__":
    main()
