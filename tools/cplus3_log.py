"""A run list (tools/play_save.py) as a C+++ attempt log (docs/cplus3-log.md): every run's seed and its moves in plain words.

    python3 tools/cplus3_log.py --src <game source> --save <run list> --out <log> --agent NAME --link URL --harness TAG
        [--hardware TEXT] [--workers N] [--attempts N]

Fields the run list doesn't hold and no flag gives are written "not recorded", never estimated. sim_steps is the sum of the runs' own
counts (play_save.py writes "sim_steps" from 2026-12-24 on, search copies included); if any run lacks one, "not recorded". wall_hours is
from the run list's timestamps: the last run's end minus the first run's start.
"""
import argparse
import calendar
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, "train")]

import cplus3log  # noqa: E402

NR = cplus3log.NOT_RECORDED


def utc(s):
    return calendar.timegm(time.strptime(s, "%Y-%m-%dT%H:%M:%SZ"))


def wall_hours(runs):
    if not runs or not all(r.get("found_utc") for r in (runs[0], runs[-1])) or runs[0].get("seconds") is None:
        return NR
    return round((utc(runs[-1]["found_utc"]) - utc(runs[0]["found_utc"]) + runs[0]["seconds"]) / 3600, 3)


def convert(runs, head):
    """(header, lines) for these runs; head: cplus3log.header's arguments but the counts, which come from the runs."""
    steps = [r.get("sim_steps") for r in runs]
    head = cplus3log.header(**head, sim_steps=sum(steps) if runs and None not in steps else NR, wall_hours=wall_hours(runs))
    return head, [cplus3log.run_line(n, r) for n, r in enumerate(runs, 1)]


def main():
    import saves
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--src", required=True, help="the game source the runs were played on (for its build hash)")
    ap.add_argument("--save", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--agent", required=True)
    ap.add_argument("--link", required=True)
    ap.add_argument("--harness", required=True, help="the harness release the agent ran on, e.g. balatro-headless v7.1")
    ap.add_argument("--hardware", default=NR)
    ap.add_argument("--workers", type=int)
    ap.add_argument("--attempts", type=int, help="attempts that shared the machine, this one included")
    a = ap.parse_args()
    runs = saves.read(a.save)
    head, lines = convert(runs, dict(game_build=cplus3log.build_hash(a.src), harness=a.harness, agent=a.agent, link=a.link,
                                     hardware=a.hardware, workers=a.workers or NR, attempts=a.attempts or NR))
    cplus3log.write(a.out, head, lines)
    print(f"{len(lines)} runs, {sum(len(x['moves']) for x in lines)} moves -> {a.out}")


if __name__ == "__main__":
    main()
