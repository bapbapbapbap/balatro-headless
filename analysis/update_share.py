"""How much of each PPO update ran before the KL stop, by rounds: minibatches done / minibatches planned
(docs/hypotheses-v7.md 2026-12-15).

  python3 analysis/update_share.py <run dir> [<run dir> ...] --rounds 21-30 31-50 35-50
"""
import argparse
import json
import os

ap = argparse.ArgumentParser()
ap.add_argument("runs", nargs="+")
ap.add_argument("--rounds", nargs="+", default=["0-1000000"])
a = ap.parse_args()
for d in a.runs:
    cfg = json.load(open(os.path.join(d, "provenance.json")))["config"]
    recs = {}
    for line in open(os.path.join(d, "metrics.jsonl")):
        r = json.loads(line)
        if "train" in r and r.get("ppo", {}).get("decisions"):
            recs[r["iteration"]] = r                  # a resumed round counts once, as last run
    print(f"{os.path.basename(os.path.normpath(d))}: overlap {cfg.get('overlap')}, lr {cfg.get('lr')}, {len(recs)} rounds")
    for span in a.rounds:
        lo, hi = map(int, span.split("-"))
        x = [r for i, r in recs.items() if lo <= i <= hi]
        if not x:
            print(f"  rounds {span}: none")
            continue
        plan = sum(cfg["epochs"] * -(-r["ppo"]["decisions"] // cfg["minibatch"]) for r in x)
        won, n = sum(r["train"]["wins"] for r in x), sum(r["train"]["games"] for r in x)
        print(f"  rounds {span} ({len(x)}): {sum(r['ppo']['minibatches'] for r in x) / plan:.0%} of planned minibatches, "
              f"stopped early {sum(r['ppo']['early_stop'] for r in x):.0f}, moved {sum(r['ppo']['kl_update'] for r in x) / len(x):.4f} "
              f"a round, won {won}/{n} ({won / n:.1%}), {sum(r['play_seconds'] + r['update_seconds'] for r in x) / len(x):.0f} s a round")
