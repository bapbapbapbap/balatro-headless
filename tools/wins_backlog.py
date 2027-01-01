"""Picks the training wins that were never published and fit wins/'s format, and splits them into chunks for
train/publish_wins.py --replay --full (every one replayed on the untouched game with the corrected win check).

    python3 tools/wins_backlog.py --work ~/balatro-work --out ~/balatro-work/wins-backlog/src

Fits: everything unlocked (no save profile), a whole run from its deal, a deck at a stake or a challenge. Left out:
- runs trained from a save's profile (v7xs-unlock, -fresh, -noent, -winonly, -stickers): a route in wins/ assumes
  everything unlocked, so these need a profile field first;
- curriculum_wins (games started mid-run), smoke runs, seeds already in wins/routes.jsonl, and old-check lines (before
  2026-11-03) on seeds already posted in wins/near_misses.jsonl as the losses they were.
Each chunk sits in a folder named for its run, so the tally (train/tally.py) names the model.
"""
import argparse
import json
import os

RUNS = ["runs/v4b", "runs/v6", "runs/v6d-r1", "runs/v6dt", "runs/v6e", "runs/v6eb", "runs/v6gd", "runs/v7m", "runs/v7s",
        "runs/v7xs", "runs/v7xs-add7", "runs/v7xs-ctl", "runs/v7xs-jokerless", "runs/v1",
        "archive/runs/moe", "archive/runs/v4", "archive/runs/v4c", "archive/runs/v5", "archive/runs/v6c450",
        "archive/runs/v6c900", "archive/runs/v6m2", "archive/ab/high", "archive/ab/low", "archive/ab2/off", "archive/ab2/on"]
EXTRA = {"resolve": "archive/resolve/resolve_1.0_wins.jsonl"}
CHUNK = 150


def keys(path):
    out = set()
    if os.path.exists(path):
        for line in open(path):
            if line.strip():
                r = json.loads(line)
                out.add((r["seed"], r["back"], r["stake"], r.get("challenge")))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--repo", default=os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    a = ap.parse_args()
    have = keys(os.path.join(a.repo, "wins/routes.jsonl"))
    near = keys(os.path.join(a.repo, "wins/near_misses.jsonl"))
    seen = set()          # across runs: a seed won in two runs is replayed once
    files = {os.path.basename(r): os.path.join(a.work, r, "wins.jsonl") for r in RUNS}
    files.update({k: os.path.join(a.work, v) for k, v in EXTRA.items()})
    total = 0
    for run, f in files.items():
        if not os.path.exists(f):
            print(f"{run}: no file, skipped")
            continue
        picked = []
        for line in open(f):
            try:
                r = json.loads(line)
            except json.JSONDecodeError:
                continue
            k = (r["seed"], r["back"], r["stake"], r.get("challenge"))
            # an old-check line (before win_check 2) on a seed already posted as a near miss is that loss, not a win
            if k in have or k in seen or not r.get("acts") or (r.get("win_check") != 2 and k in near):
                continue
            seen.add(k)
            picked.append(line if line.endswith("\n") else line + "\n")
        d = os.path.join(a.out, run)
        os.makedirs(d, exist_ok=True)
        for i in range(0, len(picked), CHUNK):
            with open(os.path.join(d, f"chunk_{i // CHUNK:03d}.jsonl"), "w") as fh:
                fh.writelines(picked[i:i + CHUNK])
        total += len(picked)
        print(f"{run}: {len(picked)} to replay")
    print(f"total {total}")


if __name__ == "__main__":
    main()
