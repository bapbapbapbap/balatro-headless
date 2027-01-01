"""Picks the training wins played from a set profile (docs/hypotheses-cplusplus.md 2027-01-01, the wins-profiles task) and splits them
into chunks for train/publish_wins.py --replay --full, each replayed on the untouched game from its setup (wins/setups/<name>.json).

    python3 tools/wins_profiles.py --work ~/balatro-work --out ~/balatro-work/wins-profiles

Picks every checked win (win_check 2, verified, won, with moves) of the five runs below, adds `setup`, keeps the shortest win of each
(seed, deck, stake, challenge, setup), and drops those already published (wins/routes.jsonl and wins/setups/*.routes.jsonl.gz). Writes
  <out>/src/<run>/chunk_NNN.jsonl   150 routes a chunk, in a folder named for its run (the tally names the model by it)      P1
  <out>/p2/chunk_NN.jsonl           200 cplus2 routes drawn with random.Random("wins-profiles-p2"), in 12 chunks: replayed with no setup   P2
  <out>/p3/chunk_NN.jsonl           every practice-lists route, in 12 chunks: replayed with no setup                          P3
"""
import argparse
import json
import os
import random
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "train"))
from publish_wins import key, order, read_routes  # noqa: E402

# run folder: the setup every game of it started from (the configs' unlock_profile or lists)
RUNS = {"v7xs-unlock": "cplus2", "v7xs-fresh": "cplus2", "v7xs-noent": "cplus2", "v7xs-winonly": "cplus2",
        "v7xs-stickers": "practice-lists"}
CHUNK = 150
P2_N = 200


def write_chunks(d, lines, size=None, parts=None):
    os.makedirs(d, exist_ok=True)
    if parts:
        size = max(1, -(-len(lines) // parts))
    for i in range(0, len(lines), size):
        with open(os.path.join(d, f"chunk_{i // size:03d}.jsonl"), "w") as f:
            f.writelines(lines[i:i + size])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--repo", default=REPO)
    a = ap.parse_args()
    have = read_routes(os.path.join(a.repo, "wins"))
    best = {}          # key with the setup: (run, record)
    for run, setup in RUNS.items():
        f = os.path.join(a.work, "runs", run, "wins.jsonl")
        if not os.path.exists(f):
            raise SystemExit(f"{f}: not found")
        n = 0
        for line in open(f):
            try:
                r = json.loads(line)
            except json.JSONDecodeError:
                continue
            if not (r.get("win_check") == 2 and r.get("verified") is True and r["progress"]["won"] and r.get("acts")):
                continue
            n += 1
            r["setup"] = setup
            k = key(r)
            if k in have:
                continue
            if k not in best or r["n"] < best[k][1]["n"]:
                best[k] = (run, r)
        print(f"{run}: {n} checked wins")
    picked = {run: [] for run in RUNS}
    for k in sorted(best, key=order):
        run, r = best[k]
        picked[run].append(json.dumps(r) + "\n")
    for run, lines in picked.items():
        write_chunks(os.path.join(a.out, "src", run), lines, size=CHUNK)
        print(f"{run}: {len(lines)} to replay ({RUNS[run]})")
    cplus2 = [json.dumps(best[k][1]) + "\n" for k in sorted(best, key=order) if k[4] == "cplus2"]
    practice = [json.dumps(best[k][1]) + "\n" for k in sorted(best, key=order) if k[4] == "practice-lists"]
    write_chunks(os.path.join(a.out, "p2"), random.Random("wins-profiles-p2").sample(cplus2, min(P2_N, len(cplus2))), parts=12)
    write_chunks(os.path.join(a.out, "p3"), practice, parts=12)
    print(f"total {len(best)} to replay from their setup; P2 {min(P2_N, len(cplus2))} cplus2 and P3 {len(practice)} practice-lists "
          "to replay with no setup")


if __name__ == "__main__":
    main()
