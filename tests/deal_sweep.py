"""The deal sweep (the deal-sweep task, 2026-12-25; docs/hypotheses-cplusplus.md): replays judged attempts from their files and, at every decision
with something hidden (view_hidden other than "0 0" and "0 1"), deals worlds from the player view (harness/view.lua H.deal) and compares each
world's move list with the real game's, both by base form (a play's lead card and Death's copied card aside: tools/cplus3_judge.py moves_now).
Any difference is a world that shows the player something the real game doesn't, the bug behind judged-001's and judged-002's stops.

Each attempt's runs (runs.jsonl) replay in order from a fresh profile, then the run the journal holds past them (the run it stopped in). Every
worker replays all of them and checks every W-th run, so the profile is always the one the run was played on. A worker's result is written when
it ends; run the same line again after a stop and finished workers aren't run again.

    python3 tests/deal_sweep.py --src <game source> --attempt <judged dir> [--attempt ...] --out <dir> [--workers 12] [--deals 20]
        [--root <checkout>]     the checkout whose harness and train code is swept (default: this one), e.g. a worktree of main
"""
import argparse
import json
import multiprocessing as mp
import os
import sys
import time

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SEEN_ONLY = ("0 0", "0 1")

BLIND_LUA = r"""
local H = ...
function H.sweep_blind() return G.GAME.blind and G.GAME.blind.config and G.GAME.blind.config.blind and G.GAME.blind.config.blind.key or "-" end
"""


def base(text):
    return text.split(" lead ", 1)[0].split(" src ", 1)[0]


def attempt_runs(d):
    """(runs from runs.jsonl, the journal's run past them or None): the stopped run as its start record with acts and desc."""
    with open(os.path.join(d, "runs.jsonl")) as f:
        runs = [json.loads(x) for x in f if x.strip()]
    start, acts, desc = None, [], []
    with open(os.path.join(d, "journal.jsonl")) as f:
        for ln in f:
            if not ln.strip():
                continue
            x = json.loads(ln)
            if "start" in x:
                start, acts, desc = x["start"], [], []
            elif "move" in x:
                acts.append(x["move"][0])
                desc.append(x["move"][1])
            elif "end" in x:
                start = None
    cut = dict(start, acts=acts, desc=desc) if start and start["run"] == len(runs) + 1 else None
    return runs, cut


def worker(job):
    root, src, attempts, k, workers, deals, out = job
    path = os.path.join(out, f"w{k:02d}.json")
    if os.path.exists(path):
        return path
    sys.path[:0] = [os.path.join(root, d) for d in ("train", "harness", "tools")]
    import saves
    log = open(os.path.join(out, f"w{k:02d}.log"), "a")
    res = {"worker": k, "root": root, "attempts": {}}
    t0 = time.time()
    for d in attempts:
        name = os.path.basename(os.path.normpath(d))
        runs, cut = attempt_runs(d)
        allruns = runs + ([cut] if cut else [])
        a = {"runs": len(allruns), "checked_runs": 0, "decisions": 0, "worlds": 0, "mismatches": 0, "mismatched_decisions": 0,
             "by": {}, "examples": [], "replay_problems": []}
        res["attempts"][name] = a
        sim = saves.new_sim(src, allruns[0])
        sim.env.lua.execute(BLIND_LUA, sim.H)
        H = sim.H

        def moves():
            n = int(H.view_actions())
            return frozenset(base(t) for t in str(H.view_action_texts()).split("\n")) if n else frozenset()

        for i, r in enumerate(allruns, 1):
            mine = (i - 1) % workers == k
            step = [0]

            def watch(r=r, i=i, step=step):
                s = step[0]
                step[0] += 1
                hidden = str(H.view_hidden())
                if hidden in SEEN_ONLY:
                    return
                real = moves()
                if not real:
                    return
                bad = 0
                for w in range(deals):
                    H.deal(f"sweep-{name}-{i}-{s}-{w}")
                    try:
                        got = moves()
                    finally:
                        H.undeal()
                    if got != real:
                        bad += 1
                        if len(a["examples"]) < 20:
                            a["examples"].append({"run": i, "step": s, "world": w, "hidden": hidden, "blind": str(H.sweep_blind()),
                                                  "challenge": r.get("challenge"), "only_dealt": sorted(got - real)[:6],
                                                  "only_real": sorted(real - got)[:6]})
                key = f"{H.sweep_blind()} | {r.get('challenge') or '-'} | hidden {hidden}"
                b = a["by"].setdefault(key, {"decisions": 0, "worlds": 0, "mismatches": 0})
                b["decisions"] += 1
                b["worlds"] += deals
                b["mismatches"] += bad
                a["decisions"] += 1
                a["worlds"] += deals
                a["mismatches"] += bad
                a["mismatched_decisions"] += bad > 0

            w = watch if mine else None
            a["checked_runs"] += mine
            if r is cut:
                saves.before_run(sim, r)
                saves.set_moves(sim, r.get("endless_set"), r.get("continue_set"))
                kept = sim.build_phi, sim.offer_values, sim.play_values
                sim.build_phi = sim.offer_values = sim.play_values = False
                try:
                    _, _, _, problems = sim.replay(r["seed"], r["back"], r["stake"], r["acts"], r["desc"], r.get("challenge"), w)
                finally:
                    sim.build_phi, sim.offer_values, sim.play_values = kept
            else:
                saves.before_run(sim, r)
                problems = saves.replay_run(sim, r, watch=w, before=False)
            if problems:
                a["replay_problems"].append([i, problems[:2]])
            if i % 100 == 0 or i == len(allruns):
                print(f"{time.strftime('%H:%M:%S')} {name} run {i}/{len(allruns)}: {a['decisions']} decisions, {a['mismatches']} mismatches "
                      f"({time.time() - t0:.0f} s)", file=log, flush=True)
    res["seconds"] = round(time.time() - t0, 1)
    with open(path + ".tmp", "w") as f:
        json.dump(res, f)
    os.replace(path + ".tmp", path)
    return path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", required=True)
    ap.add_argument("--attempt", action="append", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--workers", type=int, default=12)
    ap.add_argument("--deals", type=int, default=20)
    ap.add_argument("--root", default=HERE)
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    jobs = [(os.path.abspath(args.root), args.src, [os.path.abspath(d) for d in args.attempt], k, args.workers, args.deals, args.out)
            for k in range(args.workers)]
    t0 = time.time()
    with mp.get_context("spawn").Pool(args.workers) as pool:
        paths = pool.map(worker, jobs, chunksize=1)
    total = {}
    for p in paths:
        with open(p) as f:
            r = json.load(f)
        for name, a in r["attempts"].items():
            t = total.setdefault(name, {"runs": a["runs"], "decisions": 0, "worlds": 0, "mismatches": 0, "mismatched_decisions": 0, "by": {},
                                        "examples": [], "replay_problems": []})
            for key in ("decisions", "worlds", "mismatches", "mismatched_decisions"):
                t[key] += a[key]
            for key, b in a["by"].items():
                tb = t["by"].setdefault(key, {"decisions": 0, "worlds": 0, "mismatches": 0})
                for x in tb:
                    tb[x] += b[x]
            t["examples"] += a["examples"][:5]
            t["replay_problems"] += a["replay_problems"]
    summary = {"root": os.path.abspath(args.root), "deals": args.deals, "workers": args.workers, "seconds": round(time.time() - t0, 1),
               "attempts": total, "mismatches": sum(t["mismatches"] for t in total.values())}
    with open(os.path.join(args.out, "summary.json"), "w") as f:
        json.dump(summary, f, indent=1)
    for name, t in total.items():
        print(f"{name}: {t['runs']} runs, {t['decisions']} decisions with something hidden, {t['worlds']} worlds, {t['mismatches']} mismatches "
              f"({t['mismatched_decisions']} decisions); replay problems: {len(t['replay_problems'])}")
        for key, b in sorted(t["by"].items(), key=lambda kv: (-kv[1]["mismatches"], kv[0])):
            print(f"    {key}: {b['decisions']} decisions, {b['worlds']} worlds, {b['mismatches']} mismatches")
    print(f"TOTAL mismatches: {summary['mismatches']}  ({summary['seconds']} s)")
    sys.exit(1 if summary["mismatches"] else 0)


if __name__ == "__main__":
    main()
