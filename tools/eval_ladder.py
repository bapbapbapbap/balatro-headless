"""One model on the eval seeds at any deck, stake and eval temperature (docs/hypotheses-v6.md, 2026-11-20: M1,
the stake sweeps of roadmap step 3, the no-ought floors N0/N1).

  python3 tools/eval_ladder.py --src ~/balatro/local/source --weights runs/v6/best.pt --out m1_t0.jsonl \\
      [--temp 0] [--back b_red] [--stake 1] [--games 600] [--workers 12] [--policy model|uniform|untrained]
  python3 tools/eval_ladder.py --summary m1_t0.jsonl

Each game is played exactly as a run's eval plays it (train.play_games, mode "eval": a fixed sampling RNG per
seed), so at temperature 1, Red deck, White stake the checkpoint's own eval is reproduced seed for seed. The seeds
are the eval seeds (common.eval_seeds): --games 600 is the registered set, a larger n extends it (its first 600
are the same); --seed-set NAME plays a named set of fresh seeds instead (common.seed_set). --policy uniform
plays a legal move uniformly at random (N0: no preference); untrained plays a
randomly initialized network of the checkpoint's architecture (N1; --init-seed). The checkpoint gives the game
settings (encoding, action mode, offer and play values) in every case.

Output: one line per game (resumes), with the moves, so every win is a route that replays (wins/README.md).

--challenge ID plays that challenge instead of --back/--stake (stake 1 and the challenge's own deck, as the game's challenge
menu starts it); --challenges all (or a comma list) plays every one, each on the same seeds, into one file whose lines say
their challenge. The summary then gives the wins per challenge; --summary FILE --json prints them as one JSON line (finished,
runs, hours, won, by_challenge) for an experiment's measure.
"""
import argparse
import json
import math
import multiprocessing as mp
import os
import random
import sys
import time
import traceback

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "train"))
G = {}


def build(a):
    import torch
    from argparse import Namespace
    from model import make_model
    from sim import Sim, sim_kwargs
    ck = torch.load(a.weights, map_location="cpu", weights_only=False)
    if str(ck.get("format", "")).startswith("balatro-headless-weights"):   # a released file (export_weights.py)
        ck = {"provenance": ck["trained"]["provenance"], "model": ck["state_dict"], "vocab": ck["vocab"],
              "iteration": ck["trained"].get("iteration") or 0}
    cfg = dict(ck["provenance"]["config"])
    cfg.update(src=a.src, verify_wins=False, save_games="none", eval_temp=a.temp, survive=a.survive, shun_stickers=a.shun_stickers, no_skip=a.no_skip, back=a.back, stake=a.stake,
               backs=[], stakes=[], challenges=[], challenge_share=1.0)     # one_seed sets a game's challenge
    args = Namespace(**cfg)
    sim = Sim(args.src, args.mods, mode=args.actions, enc=args.enc, **sim_kwargs(args))
    if list(sim.vocab) != list(ck["vocab"]):
        raise SystemExit(f"{a.weights}: checkpoint vocabulary differs from this game's")
    if a.profile:                       # a save's unlock state (tools/save_profile.py), re-applied every game
        sim.env.set_profile(json.load(open(a.profile)))
    if a.policy == "uniform":
        model = Uniform()
    else:
        if a.policy == "untrained":
            torch.manual_seed(a.init_seed)
        model = make_model(args, len(sim.vocab))
        if a.policy == "model":
            model.load_state_dict(ck["model"])
    model.eval()
    return {"args": args, "sim": sim, "model": model, "state": model.state_dict(), "it": ck.get("iteration", 0)}


def Uniform():
    import torch

    class _Uniform(torch.nn.Module):
        """Every legal move equally likely; the value is 0 (N0)."""
        def forward(self, kind, vocab, feat, tok_mask, act, act_mask, *member):
            logits = torch.zeros(act_mask.shape, dtype=torch.float32).masked_fill(~act_mask, float("-inf"))
            return logits, torch.zeros(act_mask.shape[0])
    return _Uniform()


def init(a):
    import torch
    torch.set_num_threads(1)
    import train as T
    from rewards import REWARDS
    G["T"], G["R"], G["m"] = T, REWARDS, build(a)


def one_seed(job):
    """job: a seed, or (seed, challenge id)."""
    seed, ch = job if isinstance(job, tuple) else (job, None)
    try:
        T, m = G["T"], G["m"]
        t0 = time.time()
        m["args"].challenges = [ch] if ch else []      # common.game_config: share 1.0, so always this challenge
        import rollout
        rollout.SURVIVE.update(filtered=0, changed=0)
        rollout.STICKERS.update(filtered=0, changed=0)
        rollout.NOSKIP.update(filtered=0, changed=0)
        ep = T.play_games(m["sim"], m["model"], G["R"][m["args"].reward], random.Random(0), m["args"], 0,
                          (m["state"], [seed], "eval", m["it"], 0), set())[0]
        p = ep["progress"]
        assert ep["challenge"] == ch, f"played challenge {ep['challenge']}, asked for {ch}"
        return {"seed": seed, **({"challenge": ch} if ch else {}), "won": bool(p["won"]), "near_win": bool(p.get("near_win")),
                "blinds": p["blinds_beaten"], "ante": p["ante"], "capped": bool(ep["capped"]),
                "seconds": round(time.time() - t0, 2), "acts": ep["acts"],
                **({"survive": dict(rollout.SURVIVE)} if m["args"].survive else {}),
                **({"stickers": dict(rollout.STICKERS)} if getattr(m["args"], "shun_stickers", 0) else {}),
                **({"no_skip": dict(rollout.NOSKIP)} if getattr(m["args"], "no_skip", 0) else {})}
    except Exception as e:
        return {"seed": seed, **({"challenge": ch} if ch else {}), "error": traceback.format_exc()[-3000:],
                **({"stuck": e.record} if hasattr(e, "record") else {})}


def by_challenge(path):
    """The games of a --challenge/--challenges file, per challenge, as one dict (the --json summary)."""
    recs = [json.loads(l) for l in open(path) if l.strip()]
    run = recs[0]["run"] if recs and "run" in recs[0] else {}
    chs = run.get("challenges")
    if not chs:
        raise SystemExit(f"{path}: not a challenge eval (no challenges in its first line)")
    games = {(r["seed"], r["challenge"]): r for r in recs if "seed" in r and not r.get("error")}.values()
    per = {}
    for c in chs:
        g = [r for r in games if r["challenge"] == c]
        w = sum(r["won"] for r in g)
        lo, hi = wilson(w, len(g)) if g else (None, None)
        per[c] = {"games": len(g), "won": w, "rate": round(w / len(g), 4) if g else None,
                  "low95": None if lo is None else round(lo, 4), "high95": None if hi is None else round(hi, 4),
                  "ante": round(sum(r["ante"] for r in g) / len(g), 2) if g else None}
    n, w = sum(p["games"] for p in per.values()), sum(p["won"] for p in per.values())
    return {"finished": all(p["games"] >= run["games"] for p in per.values()), "runs": n, "won": w,
            "rate": round(w / n, 4) if n else None, "hours": round(sum(r["seconds"] for r in games) / 3600, 3),
            "errors": sum(1 for r in recs if r.get("error")), "challenges": len(chs),
            "challenges_won": sum(p["won"] > 0 for p in per.values()), "never_won": [c for c in chs if not per[c]["won"]],
            "at_least_half": sum(p["rate"] is not None and p["rate"] >= 0.5 for p in per.values()),
            "best_rate": max((p["rate"] for p in per.values() if p["rate"] is not None), default=None), "by_challenge": per}


def summarize(path):
    recs = [json.loads(l) for l in open(path) if l.strip()]
    head = recs[0] if recs and "run" in recs[0] else {}
    games = [r for r in recs if "seed" in r and not r.get("error")]
    errors = sum(1 for r in recs if r.get("error"))
    n, w = len(games), sum(r["won"] for r in games)
    if not n:
        print(f"{path}: no games yet ({errors} errors)")
        return
    if head.get("run", {}).get("challenges"):
        b = by_challenge(path)
        print(f"{path}: {head['run']}")
        print(f"  {b['runs']} games ({b['errors']} errors), won {b['won']}; {b['challenges_won']} of {b['challenges']} challenges won "
              f"at least once, {b['at_least_half']} at least half the time")
        for c, p in b["by_challenge"].items():
            print(f"  {c:24} {p['won']:4}/{p['games']:<4}" + (f" {p['rate']:6.1%} (95% {p['low95']:.1%}-{p['high95']:.1%}), "
                                                              f"mean ante {p['ante']}" if p["games"] else ""))
        return
    p = w / n
    lo, hi = wilson(w, n)
    ends = {}
    for r in games:
        if not r["won"]:
            ends[r["ante"]] = ends.get(r["ante"], 0) + 1
    print(f"{path}: {head.get('run', '')}")
    print(f"  {n} games ({errors} errors): won {w} ({p:.1%}, 95% {lo:.1%}-{hi:.1%}), "
          f"{sum(r['blinds'] for r in games) / n:.2f} blinds/game, near wins {sum(r['near_win'] for r in games)}, "
          f"capped {sum(r['capped'] for r in games)}, {sum(r['seconds'] for r in games) / n:.1f} s/game")
    print("  losses by ante: " + ", ".join(f"{k}:{ends[k]}" for k in sorted(ends)))
    st = [r["stickers"] for r in games if "stickers" in r]
    if st:      # test X: how often the filter acted, and in how many games it removed the model's own move
        print(f"  stickers: {sum(s['filtered'] for s in st)} decisions filtered, model's move removed "
              f"{sum(s['changed'] for s in st)} times in {sum(1 for s in st if s['changed'])} games")
    if w == 0:
        print(f"  no win: the win rate is below {3 / n:.2%} (95%, rule of three)")


def wilson(k, n, z=1.96):
    p = k / n
    c = (p + z * z / (2 * n)) / (1 + z * z / n)
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return max(0.0, c - h), min(1.0, c + h)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src")
    ap.add_argument("--weights", help="a trainer checkpoint (runs/<run>/best.pt): the model and the game settings")
    ap.add_argument("--policy", default="model", choices=["model", "uniform", "untrained"])
    ap.add_argument("--init-seed", type=int, default=0, help="--policy untrained: the initialization's seed")
    ap.add_argument("--temp", type=float, default=1.0, help="eval temperature; 0 = the most likely move")
    ap.add_argument("--survive", type=int, default=0, help="test G: remove plays that leave the round unwinnable "
                    "when a safe play exists (docs/hypotheses-v6.md, 2026-11-21 23:42)")
    ap.add_argument("--shun-stickers", type=int, default=0, help="test X: never buy or pick a joker with a "
                    "Perishable or Rental sticker (eval only)")
    ap.add_argument("--no-skip", type=int, default=0, help="skip test: never skip a blind (every skip_blind move "
                    "removed; counts filtered decisions and changed moves)")
    ap.add_argument("--profile", default=None, help="a save's profile (tools/save_profile.py JSON): play with its "
                    "locked centers locked, re-applied before every game. Default: everything unlocked")
    ap.add_argument("--back", default="b_red")
    ap.add_argument("--stake", type=int, default=1, help="1 White ... 8 Gold")
    ap.add_argument("--challenge", default=None, help="play this challenge (an id, tests/list_game.py --challenges) instead of "
                    "--back and --stake")
    ap.add_argument("--challenges", default=None, help="'all', or ids joined by commas: each challenge on the same seeds, one file")
    ap.add_argument("--json", action="store_true", help="with --summary on a challenge eval: one JSON line")
    ap.add_argument("--games", type=int, default=600)
    ap.add_argument("--seed-set", default=None, help="score on a named set of fresh seeds (common.seed_set), drawn "
                    "once per registration and shared by its arms; default: the fixed eval seeds")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--out")
    ap.add_argument("--summary")
    a = ap.parse_args()
    if a.summary:
        if a.json:
            print(json.dumps(by_challenge(a.summary)), flush=True)
        else:
            summarize(a.summary)
        return
    if not (a.src and a.weights and a.out):
        ap.error("--src, --weights and --out are needed to play")
    if a.challenge and a.challenges:
        ap.error("--challenge or --challenges, not both")
    chs = [a.challenge] if a.challenge else []
    if a.challenges:
        sys.path.insert(0, os.path.join(ROOT, "harness"))
        from env import BalatroEnv
        ids = BalatroEnv(a.src).challenge_ids()
        chs = ids if a.challenges == "all" else a.challenges.split(",")
        unknown = set(chs) - set(ids)
        if unknown:
            raise SystemExit(f"--challenges: no such challenge: {', '.join(sorted(unknown))} (the game's: {', '.join(ids)})")
    from common import seed_set
    seeds = seed_set(a.seed_set, a.games)
    run = {"weights": os.path.abspath(a.weights), "policy": a.policy, "temp": a.temp, "survive": a.survive, "shun_stickers": a.shun_stickers, "no_skip": a.no_skip, "back": a.back,
           "stake": a.stake, "games": a.games, "init_seed": a.init_seed if a.policy == "untrained" else None}
    if a.seed_set:                      # only when set, so earlier eval files still resume
        run["seed_set"] = a.seed_set
    if a.profile:                       # likewise
        run["profile"] = os.path.abspath(a.profile)
    if chs:                             # likewise; the challenge sets the deck and stake
        run.update(back="b_challenge", stake=1, challenges=chs)
    key = (lambda r: (r["seed"], r.get("challenge"))) if chs else (lambda r: r["seed"])
    done = set()
    if os.path.exists(a.out):
        lines = [json.loads(l) for l in open(a.out) if l.strip()]
        if lines and "run" in lines[0] and lines[0]["run"] != {**run, "games": lines[0]["run"]["games"]}:
            raise SystemExit(f"{a.out} holds another run: {lines[0]['run']}")
        done = {key(r) for r in lines if "seed" in r and not r.get("error")}
    else:
        with open(a.out, "w") as f:
            f.write(json.dumps({"run": run}) + "\n")
    jobs = [(s, c) for c in chs for s in seeds] if chs else seeds
    todo = [j for j in jobs if j not in done]
    print(f"{a.weights} ({a.policy}), " + (f"{len(chs)} challenges" if chs else f"{a.back} stake {a.stake}")
          + f", temperature {a.temp}: {len(seeds)} eval seeds{' each' if chs else ''} ({len(done)} done), {a.workers} workers",
          flush=True)
    t0 = time.time()
    with mp.Pool(a.workers, initializer=init, initargs=(a,)) as pool, open(a.out, "a") as f:
        for i, rec in enumerate(pool.imap_unordered(one_seed, todo), 1):
            f.write(json.dumps(rec) + "\n")
            f.flush()
            if rec.get("error"):
                print(f"seed {rec['seed']}: error: {rec['error'].strip().splitlines()[-1]}", flush=True)
            if i % 50 == 0 or i == len(todo):
                print(f"{time.strftime('%H:%M:%S')}  {i} of {len(todo)}  "
                      f"{i / max(time.time() - t0, 1e-9) * 3600:,.0f} games/h", flush=True)
    summarize(a.out)


if __name__ == "__main__":
    main()
