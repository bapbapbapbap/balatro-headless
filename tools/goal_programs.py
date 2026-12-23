"""The goal programs on copies of saves (docs/hypotheses-cplusplus.md, 2026-12-22): every joker still locked on a save gets a copy of the save's
profile, and its program (train/goals.py) plays there, run after run as on a save, until the joker unlocks or the time is up.

  python3 tools/goal_programs.py play    --src S --weights W --saves "<folder>/cpp3-0*.jsonl" --out DIR [--minutes 30] [--workers 12]
  python3 tools/goal_programs.py measure --src S --weights W --saves ... --out DIR

play rebuilds each save's profile first (DIR/profiles), then plays (DIR/runs, one run list a copy); run it again to go on after a stop: a copy
that was finished isn't played again, one that was cut off starts over. --profiles takes profiles instead of saves, --only some jokers or
vouchers (locked on the copy if the profile has them unlocked). measure replays every copy that unlocked, fast paths off, and prints one JSON line.
"""
import argparse
import glob
import json
import multiprocessing as mp
import os
import random
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, d) for d in ("tools", "train", "harness")]
W = {}


class Stop(Exception):
    pass


def policy():
    """The policy and its game, loaded once a worker. Not in the pool's initializer: a pool restarts a worker that fails there, for ever."""
    if "load" not in W:
        import torch
        torch.set_num_threads(1)
        from play_save import load
        W["load"] = load(W["a"])
    return W["load"]


def put_on(sim, path, goal):
    """The profile on the sim, as a save's (games change it), with `goal` locked."""
    prof, kind = json.load(open(path)), "Voucher" if goal.startswith("v_") else "Joker"
    prof["locked"][kind] = sorted(set(prof["locked"].get(kind, [])) | {goal})
    sim.env.set_profile(prof, accrue=True)


def locked(sim, goal):
    return not sim.env.lua.globals().G.P_CENTERS[goal].unlocked


def write(path, rows):
    with open(path + ".tmp", "w") as f:
        f.writelines(json.dumps(r) + "\n" for r in rows)
    os.replace(path + ".tmp", path)


def play(task):
    """One copy: the runs its program plays until `goal` unlocks or the minutes are up."""
    import goals
    import saves
    from common import rand_seed
    from rewards import REWARDS
    from rollout import play_games
    path, goal, out = task
    a, (args, sim, model, it) = W["a"], policy()
    name = f"{os.path.basename(path)[:-5]}-{goal}"
    put_on(sim, path, goal)
    p = (goals.compile_vouchers if goal.startswith("v_") else goals.compile_goals)(sim, [goal])[goal]
    args.back, args.stake = p.deck, p.stake
    args.chooser = runner = goals.Runner(p)
    choose, t0, end, rows = runner.choose, time.time(), time.time() + 60 * a.minutes, []

    def watched(s, policy, o, m):
        if not locked(s, goal):
            raise Stop("unlocked")
        if time.time() > end:
            raise Stop("time")
        return choose(s, policy, o, m)
    runner.choose = watched
    done = False
    while not done and time.time() < end:
        t, seed, why = time.time(), rand_seed(random.Random(f"goal-{name}-{len(rows) + 1}")), None
        saves.set_moves(sim, False, p.save_continue)
        try:
            ep = play_games(sim, model, REWARDS[args.reward], random.Random(0), args, 0, (model.state_dict(), [seed], "eval", it, 0), set())[0]
            why = "stuck" if ep["stuck"] else "step cap" if ep["capped"] else None
        except goals.GiveUp:
            why = "given up at the deal"
        except Stop as e:
            why = str(e)
        r = {"seed": seed, "back": p.deck, "stake": p.stake, "challenge": None, "actions": args.actions, "enc": args.enc, "acts": list(sim.route),
             "desc": list(sim.desc), "final": sim.final_hash(), "n": sim.steps, "progress": sim.progress, "run": len(rows) + 1, "abandoned": why,
             "endless": bool(sim.H.endless_entered), "continue": sim.env.continue_next, "menu_after": True, "log": runner.log,
             "best_hand": float(sim.env.lua.globals().G.GAME.round_scores.hand.amt)}
        sim.env.main_menu()
        done = not locked(sim, goal)
        rows.append({**r, "seconds": round(time.time() - t, 2)})
    res = {"save": os.path.basename(path)[:-5], "goal": goal, "unlocked": done, "runs": len(rows), "seconds": round(time.time() - t0, 1),
           "given_up": sum(r["abandoned"] == "given up at the deal" for r in rows), "best_hand": max(r["best_hand"] for r in rows)}
    write(os.path.join(out, "runs", name + ".jsonl"), rows)
    write(os.path.join(out, "runs", name + ".result.json"), [res])
    return res


def check(task):
    """A copy that unlocked, replayed from its profile with the fast paths off: what differs ([] = same, and the last run unlocks it)."""
    import saves
    path, goal, out = task
    runs = saves.read(os.path.join(out, "runs", f"{os.path.basename(path)[:-5]}-{goal}.jsonl"))
    sim, bad = saves.new_sim(W["a"].src, runs[0], fast=False), []
    put_on(sim, path, goal)
    for i, r in enumerate(runs, 1):
        bad += [f"run {i}: {x}" for x in saves.replay_run(sim, r)]
        if locked(sim, goal) != (i < len(runs)):
            bad.append(f"run {i}: the lock isn't as played")
    return {"save": os.path.basename(path)[:-5], "goal": goal, "bad": bad[:3]}


def set_args(a):
    W["a"] = a


def profile(task):
    src, save, out = task
    if not os.path.exists(out):
        with open(out[:-5] + ".log", "w") as log:
            subprocess.run([sys.executable, os.path.join(ROOT, "tools", "save_profile.py"), "--src", src, "--save", save, "--out", out],
                           check=True, stdout=log, stderr=subprocess.STDOUT)
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("do", choices=["play", "measure"])
    ap.add_argument("--src", required=True)
    ap.add_argument("--weights", required=True)
    ap.add_argument("--saves", default="", help="the saves' run lists (a pattern)")
    ap.add_argument("--profiles", nargs="*", default=[], help="save profiles, instead of --saves")
    ap.add_argument("--only", default="", help="joker+joker: these goals only")
    ap.add_argument("--minutes", type=float, default=30)
    ap.add_argument("--workers", type=int, default=12)
    ap.add_argument("--out", required=True)
    ap.add_argument("--temp", type=float, default=0.0)
    a = ap.parse_args()
    for d in ("profiles", "runs"):
        os.makedirs(os.path.join(a.out, d), exist_ok=True)
    ctx, files = mp.get_context("spawn"), sorted(glob.glob(a.saves)) if a.saves else []
    if not files and not a.profiles:
        raise SystemExit("no save matches --saves")
    profs = [os.path.join(a.out, "profiles", os.path.basename(f)[:-6] + ".json") for f in files] + a.profiles
    if a.do == "play" and files:
        with ctx.Pool(a.workers) as pool:
            for p in pool.imap_unordered(profile, [(a.src, f, p) for f, p in zip(files, profs)]):
                print(f"profile {os.path.basename(p)}", flush=True)
    only = a.only.split("+") if a.only else None
    # the longest goals first, so none is left running alone at the end
    slow = ("j_stuntman", "j_rough_gem", "j_onyx_agate", "j_satellite")
    tasks = sorted(((p, g, a.out) for p in profs for g in only or json.load(open(p))["locked"].get("Joker", [])), key=lambda t: (t[1] not in slow, t))
    result = {t: os.path.join(a.out, "runs", f"{os.path.basename(t[0])[:-5]}-{t[1]}.result.json") for t in tasks}
    if a.do == "play":
        left = [t for t in tasks if not os.path.exists(result[t])]
        print(f"{len(tasks)} copies, {len(tasks) - len(left)} finished before", flush=True)
        with ctx.Pool(min(a.workers, max(1, len(left))), initializer=set_args, initargs=(a,)) as pool:
            for r in pool.imap_unordered(play, left, chunksize=1):
                print(f"{r['save']} {r['goal']}: {'UNLOCKED' if r['unlocked'] else 'still locked'}, {r['runs']} runs ({r['given_up']} given up "
                      f"at the deal), {r['seconds']} s, best hand {r['best_hand']:,.0f}", flush=True)
        return
    res = [json.load(open(result[t])) for t in tasks if os.path.exists(result[t])]
    with ctx.Pool(a.workers, initializer=set_args, initargs=(a,)) as pool:
        bad = [c for c in pool.imap_unordered(check, [t for t in tasks if os.path.exists(result[t]) and json.load(open(result[t]))["unlocked"]], chunksize=1) if c["bad"]]
    for c in bad:
        print(f"{c['save']} {c['goal']} doesn't replay: {c['bad']}", flush=True)
    by = {}
    for g in sorted({t[1] for t in tasks}):
        rs = [r for r in res if r["goal"] == g]
        by[g] = {"copies": len(rs), "unlocked": sum(r["unlocked"] for r in rs), "runs": sum(r["runs"] for r in rs), "given_up": sum(r["given_up"] for r in rs),
                 "seconds": round(sum(r["seconds"] for r in rs)), "best_hand": max((r["best_hand"] for r in rs), default=0)}
    print(json.dumps({"finished": len(res) == len(tasks), "copies": len(tasks), "unlocked": sum(r["unlocked"] for r in res),
                      "unlocked_share": round(sum(r["unlocked"] for r in res) / max(1, len(tasks)), 4),
                      "jokers_unlocked_somewhere": sum(v["unlocked"] > 0 for v in by.values()), "jokers": len(by), "runs": sum(r["runs"] for r in res),
                      "hours": round(sum(r["seconds"] for r in res) / 3600, 2), "mismatches": len(bad), "by_joker": by}), flush=True)


if __name__ == "__main__":
    main()
