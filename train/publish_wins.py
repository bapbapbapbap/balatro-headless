"""Builds the public record of beaten seeds: one proof per seed, each replayed before it is kept.

    python3 publish_wins.py --src DIR --out wins/ <wins.jsonl ...> [--replay] [--full] [--no-setup] [--replayed]

A proof is the seed, the setup and every move. The game is deterministic, so replaying the moves
from the seed reproduces the run exactly; verify_games.py does that and checks every move, the
step count, the final state and the win. Training already does that replay for every win it saves
(train.py verify_route, the same check) and marks it "verified": true, so those are published as they
are; only wins without that mark are replayed here. --replay replays every one anyway. Writes:
  <out>/routes.jsonl       one line per beaten seed (the proof), everything unlocked
  <out>/setups/<name>.routes.jsonl.gz
                           the same for routes won from a setup (a line's `setup` field names <setups>/<name>.json:
                           a save's profile, or {"lists": ...}); docs/hypotheses-cplusplus.md 2027-01-01, the wins-profiles task
  <out>/beaten_seeds.csv   seed, deck, stake, moves, how it was found, game build, setup
  <out>/near_misses.jsonl  one line per seed that reached the ante-8 boss and lost it (the closest
                           try), from training's near_wins.jsonl; dropped once the seed is won
A route's key is (seed, deck, stake, challenge, setup): a seed won from a setup is a different game from the same seed
unlocked, so each is kept. Routes already in <out> are kept; new ones are added.
--no-setup replays every route with no setup (everything unlocked), whatever its `setup` says, and keeps the ones that
still win as ordinary routes (the P2 and P3 tests). --replayed merges files this script already wrote from a --replay --full
publish (routes replayed on the untouched game) as they are, with their own source.
"""
import argparse
import csv
import glob
import gzip
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

KEEP = ("win_check", "seed", "back", "stake", "challenge", "jokers_held", "found_utc", "actions", "enc", "acts", "desc", "final", "n", "progress", "mode", "iteration",
        "retry", "arm", "commit", "converted_from", "setup")
SETUPS = os.path.join(os.path.dirname(HERE), "wins", "setups")
ROUTES_GZ = ".routes.jsonl.gz"


def key(r):
    return (r["seed"], r["back"], r["stake"], r.get("challenge"), r.get("setup"))


def order(k):
    """Sort order: routes.jsonl's own (seed, deck, stake, challenge), then the setup; None sorts first."""
    return (k[0], k[1], k[2], k[3] or "", k[4] or "")


def read_lines(path):
    op = gzip.open if path.endswith(".gz") else open
    with op(path, "rt") as f:
        for line in f:
            if line.strip():
                yield line


def read_routes(out):
    """Every published route in <out>: routes.jsonl and setups/*.routes.jsonl.gz, by key."""
    have = {}
    paths = [os.path.join(out, "routes.jsonl")] + sorted(glob.glob(os.path.join(out, "setups", "*" + ROUTES_GZ)))
    for p in paths:
        if os.path.exists(p):
            for line in read_lines(p):
                r = json.loads(line)
                have[key(r)] = r
    return have


def write_gz(path, lines):
    """gzip with a fixed header (no name, mtime 0), so the same routes give the same bytes."""
    buf = io.BytesIO()
    with gzip.GzipFile(filename="", mode="wb", fileobj=buf, mtime=0, compresslevel=9) as g:
        g.write("".join(lines).encode())
    with open(path, "wb") as f:
        f.write(buf.getvalue())


def load_setups(d):
    """{name: (kind, value)} from <d>/<name>.json: a profile (has "locked") or {"lists": ...}."""
    out = {}
    for p in sorted(glob.glob(os.path.join(d, "*.json"))):
        name = os.path.basename(p)[:-len(".json")]
        s = json.load(open(p))
        if "locked" in s:
            out[name] = ("unlock_profile", p)
        elif "lists" in s:
            out[name] = ("lists", s["lists"])
        else:
            raise SystemExit(f"{p}: a setup is a profile (\"locked\") or {{\"lists\": ...}}")
    return out


def sim_setup(setups, name):
    """The Sim arguments that start every game from setup `name` (None: everything unlocked)."""
    if name is None:
        return {}
    if name not in setups:
        raise SystemExit(f"setup {name!r} isn't defined (no {name}.json in the setups folder)")
    kind, value = setups[name]
    return {kind: value}


def game(text, setup):
    """The game a route was won on: --game's text, whose "all unlocked" becomes the setup for a setup route."""
    if setup is None:
        return text
    return text.replace("all unlocked", f"from setup {setup} (wins/setups/{setup}.json)")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="+")
    ap.add_argument("--src", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--full", action="store_true", help="replay on the untouched game (slower)")
    ap.add_argument("--replay", action="store_true",
                    help="replay every win, including ones training already verified")
    ap.add_argument("--setups", default=SETUPS, help="where <setup>.json files are (default: the repo's wins/setups)")
    ap.add_argument("--no-setup", action="store_true", help="replay with no setup, whatever the route's setup field says")
    ap.add_argument("--replayed", action="store_true", help="the files are routes this script wrote from a --replay --full publish")
    ap.add_argument("--game", default="Balatro 1.0.1o-FULL (Balatro.exe sha256 "
                    "0D75FE164ACCF3312734D4B37AC98788DD15F0B8E4F9BB8B7F90C4E59DE93F47), unmodded, all unlocked")
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    setups = load_setups(args.setups)
    rpath = os.path.join(args.out, "routes.jsonl")
    have = read_routes(args.out)
    npath = os.path.join(args.out, "near_misses.jsonl")
    near = {}
    if os.path.exists(npath):
        for line in open(npath):
            if line.strip():
                r = json.loads(line)
                near[key(r)] = r
    near_new = 0
    cands = {}
    for f in args.files:
        if not os.path.exists(f):
            print(f"skip {f}: not found")
            continue
        for line in read_lines(f):
            try:
                r = json.loads(line)
            except json.JSONDecodeError:      # a line training is still writing; next publish gets it
                continue
            if args.no_setup:
                r.pop("setup", None)
            k = key(r)
            # Near wins (reached the ante-8 boss, lost it), saved by training with the corrected check:
            # posted to near_misses.jsonl, one per seed (the closest), unless the seed is already won.
            p = r["progress"]
            if p.get("near_win") and r.get("win_check") == 2 and r.get("verified") is True and k not in have:
                frac = p["boss_chips"] / p["boss_target"] if p.get("boss_target") else 0.0
                old = near.get(k)
                ofrac = (old.get("recount", {}).get("end", {}) if old else {})
                ofrac = ofrac.get("chips", 0) / ofrac["target"] if ofrac.get("target") else -1
                if old is None or frac > ofrac:
                    near[k] = {x: r[x] for x in KEEP if x in r} | {
                        "source": os.path.join(os.path.basename(os.path.dirname(os.path.abspath(f))), os.path.basename(f)),
                        "game": args.game, "recount": {"won": False, "end": {
                            "state": "GAME_OVER", "chips": p["boss_chips"], "target": p["boss_target"]},
                            "why": "reached the ante-8 boss and lost it (logged by training)"}}
                    near_new += old is None
                continue
            if not r["progress"]["won"] or not r.get("verified", True):
                continue
            if k in have:
                continue
            if k[4] is not None and k[4] not in setups:
                raise SystemExit(f"{f}: setup {k[4]!r} isn't defined in {args.setups}")
            if args.replayed and not (r.get("win_check") == 2 and r.get("game") and r.get("source")):
                raise SystemExit(f"{f}: --replayed takes routes this script wrote (win_check 2, game, source); seed {r['seed']} isn't one")
            if k not in cands or r["n"] < cands[k]["n"]:      # several wins on one seed: keep the shortest
                src = r["source"] if args.replayed else os.path.join(os.path.basename(os.path.dirname(os.path.abspath(f))), os.path.basename(f))
                cands[k] = dict(r, source=src)
    sims, added, bad, trusted = {}, 0, 0, 0
    for k, r in sorted(cands.items(), key=lambda kv: order(kv[0])):
        if args.replayed:
            have[k] = {x: r[x] for x in KEEP if x in r} | {"source": r["source"], "game": r["game"]}
            added += 1
            trusted += 1
            continue
        # Trusted without a replay only if training checked it with the corrected win test
        # (win_check 2, 2026-11-03). Older wins.jsonl lines include final-boss losses (G.GAME.won is
        # set on those too), so they are replayed here and published only if the boss was beaten.
        if r.get("verified") is True and r.get("win_check") == 2 and not args.replay:
            have[k] = {x: r[x] for x in KEEP if x in r} | {"source": r["source"], "game": game(args.game, k[4])}
            added += 1
            trusted += 1
            continue
        mode, enc, setup = r.get("actions", "subsets"), r.get("enc", 1), k[4]
        if (mode, enc, setup) not in sims:
            from sim import Sim
            sims[(mode, enc, setup)] = Sim(args.src, fast=not args.full, mode=mode, enc=enc, **sim_setup(setups, setup))
        prog, n, final, problems = sims[(mode, enc, setup)].replay(r["seed"], r["back"], r["stake"], r["acts"], r["desc"], r.get("challenge"))
        if problems or n != r["n"] or final != r["final"] or not prog["won"]:
            bad += 1
            why = problems[:1] or [f"{n} moves (saved {r['n']}), final state {'same' if final == r['final'] else 'differs'}"]
            print(f"NOT PUBLISHED {r['seed']}{f' ({setup})' if setup else ''}: replay {'won' if prog['won'] else 'lost'} {why}")
            continue
        have[k] = {x: r[x] for x in KEEP if x in r} | {"source": r["source"], "game": game(args.game, setup), "win_check": 2}
        added += 1
    for k in [k for k in near if k in have]:      # a near miss that has since been won is a win now
        del near[k]
    with open(npath, "w") as f:
        for k in sorted(near, key=order):
            f.write(json.dumps(near[k]) + "\n")
    with open(rpath, "w") as f:
        for k in sorted((k for k in have if k[4] is None), key=order):
            f.write(json.dumps(have[k]) + "\n")
    names = sorted({k[4] for k in have if k[4] is not None})
    if names:
        os.makedirs(os.path.join(args.out, "setups"), exist_ok=True)
    for name in names:
        write_gz(os.path.join(args.out, "setups", name + ROUTES_GZ),
                 [json.dumps(have[k]) + "\n" for k in sorted((k for k in have if k[4] == name), key=order)])
    with open(os.path.join(args.out, "beaten_seeds.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["seed", "deck", "stake", "moves", "found_in", "round", "retry", "action_list", "game", "setup"])
        for k in sorted(have, key=order):
            r = have[k]
            w.writerow([r["seed"], r["back"], r["stake"], r["n"], r.get("mode"), r.get("iteration"),
                        bool(r.get("retry")), r.get("actions", "subsets"), r["game"], r.get("setup") or ""])
    by_setup = {}
    for k in have:
        by_setup[k[4]] = by_setup.get(k[4], 0) + 1
    print(f"{added} seeds added ({trusted} {'merged as replayed' if args.replayed else 'verified by training'}, "
          f"{added - trusted} replayed here), {bad} not published; {len(have)} beaten seeds in {args.out}"
          + "".join(f" ({n} from setup {s})" for s, n in sorted(by_setup.items(), key=lambda x: x[0] or "") if s) +
          f"; {near_new} new final-boss near misses, {len(near)} in near_misses.jsonl")
    raise SystemExit(1 if bad else 0)


if __name__ == "__main__":
    main()
