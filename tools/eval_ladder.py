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
The first line is the header: {"run": the settings, "code": {"commit": the repo's HEAD, "dirty": whether tracked files
differed from it}}. A resume under another commit or dirty state appends a {"code": ..., "resumed_after": N} line,
N the games already in the file. Readers skip both (they take the lines with a seed).

--challenge ID plays that challenge instead of --back/--stake (stake 1 and the challenge's own deck, as the game's challenge
menu starts it); --challenges all (or a comma list) plays every one, each on the same seeds, into one file whose lines say
their challenge. The summary then gives the wins per challenge; --summary FILE --json prints them as one JSON line (finished,
runs, hours, won, by_challenge) for an experiment's measure.

--compare NAME=FILE ... [--pairs NAME=ARM:BASE ...] [--play-log ARM ... --src SRC] compares eval files of the same seeds, as one
JSON line for an experiment's measure (experiments/jokerless-test.toml): each arm's wins, blinds a game and share of games at 12
blinds or more; each pair's difference paired by seed, with 95% intervals; and, for the --play-log arms, what their games show
when their moves are replayed on the game (rerolls, vouchers redeemed, planets used and Observatory by the game's own counters,
the best hand level at the end, the share of plays on the most-played hand), with any game that doesn't replay counted.

--search shop [--search-horizon end|boss] plays with the shop search (train/shop_search.py; docs/hypotheses-v7.md, 2026-12-21, the
jokerless-search task): each game's line then says what it tried and changed. Every game's line has `hardest`, the hardest blind
beaten (3 x (ante - 1) + 1, 2 or 3 for Small, Big, Boss). --compare reports it, seconds a game and the search's counts per arm, and
the paired difference in it; --verify-wins replays every won game's moves on the untouched game (Sim fast=False) and counts the wins
that don't end won.

--list real|practice plays each game with an open C+++ list drawn from its seed (train/savelist.py draw): arms on the same seeds get the same
lists. Each game's line then has `boxes`, the ones it ticked, and how many were open; --compare reports them a game, an hour and by kind, the
paired difference, and all of it again on the lists with 10 or fewer jokers open ("few"). Works for weights with or without the list input.
--stake-reward R plays with goals.Stake at that reward (the plan the cplus3 copies were finished with).
--size FILE BASE prints how many games an arm the test of FILE against BASE should have, from the games played so far: where the test's own
hours equal what it can still miss of a save's sticker hours. --games-from reads that.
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


def code_state(root=ROOT):
    """{"commit": HEAD of the repo at root, "dirty": tracked files differ from it}; None for each where git can't say."""
    import subprocess
    def git(*args):
        r = subprocess.run(["git", "-C", root, *args], capture_output=True, text=True)
        return r.stdout.strip() if r.returncode == 0 else None
    commit = git("rev-parse", "HEAD")
    status = git("status", "--porcelain", "--untracked-files=no")
    return {"commit": commit, "dirty": None if status is None else bool(status)}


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
    cfg.update(lists=a.list, win_boxes=None)      # never the training run's own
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
    if getattr(a, "search", None) == "shop":
        from shop_search import ShopSearch
        G["m"]["args"].chooser = ShopSearch(horizon=a.search_horizon)
    if a.stake_reward:
        G["m"]["args"].chooser = stake_plan(G["m"]["sim"], a.stake_reward)


def stake_plan(sim, reward):
    """goals.Stake for the jokers this game's list has open."""
    import goals
    known = {}

    def programs():
        held = frozenset(b[6:] for b in sim.list_start if b.startswith("joker:"))
        if held not in known:
            known.clear()
            known[held] = {p.joker: p for p in goals.compile_stakes(sim, held, {}).values()}
        return known[held]
    return goals.Stake(programs, reward, 0.25)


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
                "blinds": p["blinds_beaten"], "hardest": p["hardest"], "ante": p["ante"], "capped": bool(ep["capped"]),
                "seconds": round(time.time() - t0, 2), "acts": ep["acts"],
                **({"boxes": p["boxes"], "open": sum(b.startswith("joker:") for b in m["sim"].boxes - m["sim"].list_start)} if "boxes" in p else {}),
                **({"survive": dict(rollout.SURVIVE)} if m["args"].survive else {}),
                **({"stickers": dict(rollout.STICKERS)} if getattr(m["args"], "shun_stickers", 0) else {}),
                **({"no_skip": dict(rollout.NOSKIP)} if getattr(m["args"], "no_skip", 0) else {}),
                **({"search": m["args"].chooser.summary()} if hasattr(getattr(m["args"], "chooser", None), "summary") else {})}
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


# --compare: several eval files of the same seeds, paired by seed (docs/hypotheses-v7.md, 2026-12-20, v7xs-jokerless and
# jokerless-test). --play-log replays each game's moves on the game and reads its own counters at the end.
LOG_LUA = """function()
  local g = G.GAME or {}
  local u = g.consumeable_usage_total or {}
  local lvl, top, all = 1, 0, 0
  for _, h in pairs(g.hands or {}) do
    if h.level and h.level > lvl then lvl = h.level end
    local p = h.played or 0
    all = all + p
    if p > top then top = p end
  end
  local obs = (g.used_vouchers or {}).v_observatory and 1 or 0
  return (u.planet or 0) .. "|" .. obs .. "|" .. lvl .. "|" .. top .. "|" .. all
end"""


def init_log(src, actions, enc, fast=True):
    from sim import Sim
    G["sim"] = Sim(src, None, fast=fast, mode=actions, enc=enc)
    G["log_lua"] = G["sim"].env.lua.eval(LOG_LUA)


def play_log(job):
    """One game's moves replayed: rerolls, vouchers redeemed, planets used (the game's own count), Observatory redeemed,
    the best hand level at the end, and the share of plays on the most-played hand."""
    seed, back, stake, ch, acts, blinds = job
    sim = G["sim"]
    try:
        o, done, rerolls, redeems = sim.reset(seed, back, stake, ch), False, 0, 0
        for k, a in enumerate(acts):
            if done or a >= len(o["act"]):
                return {"seed": seed, "mismatch": f"step {k}"}
            kind = str(sim.H.action_desc(a + 1)).split(" ")[0]
            rerolls += kind == "reroll"
            redeems += kind == "redeem"
            _, _, done = sim.step(a)
            if not done:
                o = sim.observe()
        planets, obs, lvl, top, all_ = (float(x) for x in str(G["log_lua"]()).split("|"))
        if sim.progress["blinds_beaten"] != blinds:
            return {"seed": seed, "mismatch": f"{sim.progress['blinds_beaten']} blinds, recorded {blinds}"}
        return {"seed": seed, "won": bool(sim.progress["won"]), "rerolls": rerolls, "vouchers": redeems, "planets": planets, "observatory": obs,
                "top_level": lvl, "top_share": top / all_ if all_ else 0.0}
    except Exception:
        return {"seed": seed, "mismatch": traceback.format_exc()[-500:]}


def paired(xs, z=1.96, digits=4):
    """Mean of paired differences and its 95% interval (normal approximation)."""
    n = len(xs)
    if n < 2:
        return None, None, None
    m = sum(xs) / n
    sd = math.sqrt(sum((x - m) ** 2 for x in xs) / (n - 1))
    return tuple(round(x, digits) for x in (m, m - z * sd / math.sqrt(n), m + z * sd / math.sqrt(n)))


def mean(xs):
    return round(sum(xs) / len(xs), 4) if xs else None


from rehearse import FEW  # noqa: E402  (jokers open: the last-shop rule's limit, train/rehearse.py)
STICKER_HOURS = 16.8        # a save's mean sticker hours from cpp3-006's 39 (docs/hypotheses-cplusplus.md 2026-12-23)


def box_counts(games):
    """What games with a list ticked, and the time they took (one worker's hours)."""
    games = list(games)
    kinds, t = [b.split(":")[0] for r in games for b in r["boxes"]], sum(r["seconds"] for r in games) / 3600
    return {"boxes": len(kinds), "boxes_mean": round(len(kinds) / max(len(games), 1), 6), "hours": round(t, 3),
            "boxes_per_hour": round(len(kinds) / t, 4) if t else None, "boxes_by_kind": {b: kinds.count(b) for b in sorted(set(kinds))},
            "open_mean": mean([r["open"] for r in games]), "games": len(games)}


def test_size(new, base, workers):
    """Games an arm where the test costs what it can still miss: 2 N s / W = STICKER_HOURS x 1.96 d / (m sqrt N) hours, with s seconds a
    game, d the standard deviation of the paired difference in boxes and m the base's boxes a game."""
    read = lambda p: {r["seed"]: r for r in map(json.loads, open(p)) if "boxes" in r}
    x, y = read(new), read(base)
    both = sorted(set(x) & set(y))
    diff = [len(x[s]["boxes"]) - len(y[s]["boxes"]) for s in both]
    mu, m = sum(diff) / len(diff), sum(len(y[s]["boxes"]) for s in both) / len(both)
    d = math.sqrt(sum((v - mu) ** 2 for v in diff) / (len(diff) - 1))
    s = sum(r["seconds"] for g in (x, y) for r in g.values()) / (len(x) + len(y))
    if not m or not d:
        raise SystemExit(f"{len(both)} pairs ticked too little to size the test (base {m} boxes a game)")
    n = math.ceil((STICKER_HOURS * 1.96 * d / m * 3600 * workers / (2 * s)) ** (2 / 3))
    return {"games": max(n, len(both)), "from_pairs": len(both), "base_boxes_mean": round(m, 5), "diff_sd": round(d, 5), "seconds": round(s, 2),
            "test_hours": round(2 * n * s / workers / 3600, 2), "margin_share": round(1.96 * d / m / math.sqrt(n), 3)}


def compare(arms, pairs, logged, src, workers, verify=False):
    """arms: {name: games file}; pairs: {name: (arm, arm it is compared with)}; logged: arms whose games are replayed for the
    play log. One dict: finished, runs, hours, each arm's results, and each pair's differences, paired by seed."""
    import torch
    files = {k: [json.loads(l) for l in open(p) if l.strip()] for k, p in arms.items()}
    runs = {k: v[0]["run"] for k, v in files.items()}
    games = {k: {r["seed"]: r for r in v[1:] if "seed" in r and not r.get("error")} for k, v in files.items()}
    out = {"finished": all(len(games[k]) >= runs[k]["games"] for k in arms), "runs": sum(len(g) for g in games.values()),
           "hours": round(sum(r["seconds"] for g in games.values() for r in g.values()) / 3600, 3), "arms": {}, "pairs": {}}
    for k, g in games.items():
        n, w = len(g), sum(r["won"] for r in g.values())
        b = [r["blinds"] for r in g.values()]
        lo, hi = wilson(w, n) if n else (None, None)
        out["arms"][k] = {"games": n, "won": w, "rate": round(w / n, 6) if n else None,
                          "rate_low95": round(lo, 6) if n else None, "rate_high95": round(hi, 6) if n else None,
                          "blinds_mean": round(sum(b) / n, 4) if n else None,
                          "share12": round(sum(x >= 12 for x in b) / n, 4) if n else None,
                          "best": max(b, default=None), "errors": sum(1 for r in files[k][1:] if r.get("error")),
                          "hardest_mean": mean([r["hardest"] for r in g.values() if "hardest" in r]),
                          "seconds_mean": mean([r["seconds"] for r in g.values()]),
                          "challenge": (runs[k].get("challenges") or [None])[0], "back": runs[k]["back"],
                          "stake": runs[k]["stake"]}
    for k, g in games.items():
        s = [r["search"] for r in g.values() if "search" in r]
        if s:
            seen, tried, changed = (sum(x[f] for x in s) for f in ("seen", "tried", "changed"))
            out["arms"][k]["search"] = {"horizon": s[0]["horizon"], "decisions": seen, "tried": tried, "changed": changed,
                                        "changed_share": round(changed / seen, 4) if seen else None,
                                        "changed_per_game": round(changed / len(s), 4), "games_changed": sum(x["changed"] > 0 for x in s)}
        if any("boxes" in r for r in g.values()):
            out["arms"][k].update(box_counts(g.values()), few=box_counts([r for r in g.values() if r["open"] <= FEW]))
    if verify:
        jobs = [(k, s, runs[k]["back"], runs[k]["stake"], r.get("challenge"), r["acts"], r["blinds"])
                for k in arms for s, r in sorted(games[k].items()) if r["won"]]
        cfg = torch.load(runs[next(iter(arms))]["weights"], map_location="cpu", weights_only=False)["provenance"]["config"] if jobs else {}
        got = []
        if jobs:
            with mp.Pool(min(workers, len(jobs)), initializer=init_log, initargs=(src, cfg["actions"], cfg["enc"], False)) as pool:
                got = pool.map(play_log, [j[1:] for j in jobs])
        for k in arms:
            mine = [x for j, x in zip(jobs, got) if j[0] == k]
            out["arms"][k]["wins_replayed"] = {"wins": len(mine), "replayed_won": sum("mismatch" not in x and x.get("won") for x in mine),
                                               "bad": [x["seed"] for x in mine if "mismatch" in x or not x.get("won")]}
    logs = {}
    if logged:
        cfg = torch.load(runs[logged[0]]["weights"], map_location="cpu", weights_only=False)["provenance"]["config"]
        jobs = [(s, runs[k]["back"], runs[k]["stake"], r.get("challenge"), r["acts"], r["blinds"])
                for k in logged for s, r in sorted(games[k].items())]
        with mp.Pool(workers, initializer=init_log, initargs=(src, cfg["actions"], cfg["enc"])) as pool:
            got = pool.map(play_log, jobs, chunksize=8)
        i = 0
        for k in logged:
            logs[k] = {}
            for s in sorted(games[k]):
                logs[k][s] = got[i]
                i += 1
            ok = [x for x in logs[k].values() if "mismatch" not in x]
            out["arms"][k]["log"] = {m: round(sum(x[m] for x in ok) / len(ok), 4) if ok else None
                                     for m in ("rerolls", "vouchers", "planets", "observatory", "top_level", "top_share")}
            out["arms"][k]["log"]["mismatches"] = len(logs[k]) - len(ok)
    for name, (a, b) in pairs.items():
        seeds = sorted(set(games[a]) & set(games[b]))
        d, lo, hi = paired([games[a][s]["blinds"] - games[b][s]["blinds"] for s in seeds])
        wd, wlo, whi = paired([int(games[a][s]["won"]) - int(games[b][s]["won"]) for s in seeds])
        hs = [s for s in seeds if "hardest" in games[a][s] and "hardest" in games[b][s]]
        hd, hlo, hhi = paired([games[a][s]["hardest"] - games[b][s]["hardest"] for s in hs])
        p = {"games": len(seeds), "blinds_diff": d, "blinds_low95": lo, "blinds_high95": hi,
             "won_diff": wd, "won_low95": wlo, "won_high95": whi,
             "hardest_games": len(hs), "hardest_diff": hd, "hardest_low95": hlo, "hardest_high95": hhi,
             "better": sum(games[a][s]["blinds"] > games[b][s]["blinds"] for s in seeds),
             "worse": sum(games[a][s]["blinds"] < games[b][s]["blinds"] for s in seeds)}
        ls = [s for s in seeds if "boxes" in games[a][s] and "boxes" in games[b][s]]
        if ls:
            for part, some in (("", ls), ("few_", [s for s in ls if games[a][s]["open"] <= FEW])):
                bd, blo, bhi = paired([len(games[a][s]["boxes"]) - len(games[b][s]["boxes"]) for s in some], digits=6)
                x, y = (box_counts([games[k][s] for s in some])["boxes_per_hour"] for k in (a, b))
                p.update({part + "boxes_diff": bd, part + "boxes_low95": blo, part + "boxes_high95": bhi,
                          part + "per_hour_ratio": round(x / y, 3) if x and y else None,
                          part + "per_hour_diff": round(x - y, 3) if x is not None and y is not None else None})
        if a in logs and b in logs:
            both = [s for s in seeds if "mismatch" not in logs[a].get(s, {"mismatch": 1})
                    and "mismatch" not in logs[b].get(s, {"mismatch": 1})]
            p["log"] = {m: round(sum(logs[a][s][m] - logs[b][s][m] for s in both) / len(both), 4) if both else None
                        for m in ("rerolls", "vouchers", "planets", "observatory", "top_level", "top_share")}
        out["pairs"][name] = p
    return out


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
    ap.add_argument("--list", default=None, choices=["real", "practice"], help="play with open C+++ lists drawn from the seeds; counts the "
                    "boxes each game ticks")
    ap.add_argument("--size", nargs=2, metavar=("FILE", "BASE"), help="print the games an arm this test should have, as one JSON line (also written to --out)")
    ap.add_argument("--games-from", metavar="FILE", help="take --games from this file (--size's output)")
    ap.add_argument("--stake-reward", type=float, default=0.0, help="with --list: play with goals.Stake at this reward")
    ap.add_argument("--back", default="b_red")
    ap.add_argument("--stake", type=int, default=1, help="1 White ... 8 Gold")
    ap.add_argument("--challenge", default=None, help="play this challenge (an id, tests/list_game.py --challenges) instead of "
                    "--back and --stake")
    ap.add_argument("--challenges", default=None, help="'all', or ids joined by commas: each challenge on the same seeds, one file")
    ap.add_argument("--json", action="store_true", help="with --summary on a challenge eval: one JSON line")
    ap.add_argument("--search", default=None, choices=["shop"], help="play with the shop search (train/shop_search.py)")
    ap.add_argument("--search-horizon", default="end", choices=["end", "boss"], help="--search shop: each copy plays to the end of "
                    "the run, or to the end of the next ante's boss plus phi_build / 10")
    ap.add_argument("--verify-wins", action="store_true", help="with --compare (and --src): replay every won game on the untouched game")
    ap.add_argument("--games", type=int, default=600)
    ap.add_argument("--seed-set", default=None, help="score on a named set of fresh seeds (common.seed_set), drawn "
                    "once per registration and shared by its arms; default: the fixed eval seeds")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--out")
    ap.add_argument("--summary")
    ap.add_argument("--compare", nargs="*", default=[], metavar="NAME=FILE",
                    help="eval files of the same seeds: one JSON line (finished, runs, hours, arms, pairs), paired by seed")
    ap.add_argument("--pairs", nargs="*", default=[], metavar="NAME=ARM:BASE",
                    help="with --compare: ARM minus BASE on the seeds both played (blinds and wins, with 95%% intervals)")
    ap.add_argument("--play-log", nargs="*", default=[], metavar="ARM",
                    help="with --compare (and --src): replay these arms' games for rerolls, vouchers, planets used, "
                         "Observatory, the best hand level and the share of plays on the most-played hand")
    a = ap.parse_args()
    if a.compare:
        arms = dict(x.split("=", 1) for x in a.compare)
        pairs = {k: tuple(v.split(":")) for k, v in (x.split("=", 1) for x in a.pairs)}
        bad = [x for x in list(a.play_log) + [y for p in pairs.values() for y in p] if x not in arms]
        if bad or ((a.play_log or a.verify_wins) and not a.src):
            ap.error(f"--pairs and --play-log name arms of --compare ({', '.join(bad)}); --play-log needs --src")
        print(json.dumps(compare(arms, pairs, a.play_log, a.src, a.workers, a.verify_wins)), flush=True)
        return
    if a.summary:
        if a.json:
            print(json.dumps(by_challenge(a.summary)), flush=True)
        else:
            summarize(a.summary)
        return
    if a.size:
        got = json.dumps(test_size(*a.size, a.workers))
        print(got)
        if a.out:
            with open(a.out, "w") as f:
                f.write(got + "\n")
        return
    if a.games_from:
        a.games = json.load(open(a.games_from))["games"]
    if not (a.src and a.weights and a.out):
        ap.error("--src, --weights and --out are needed to play")
    if a.stake_reward and not a.list or a.list and a.profile or a.stake_reward and a.search:
        ap.error("--stake-reward goes with --list; --list not with --profile, --stake-reward not with --search")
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
    if a.list:                          # likewise
        run.update(list=a.list, stake_reward=a.stake_reward)
    if a.search:                        # likewise
        run.update(search=a.search, search_horizon=a.search_horizon)
    if chs:                             # likewise; the challenge sets the deck and stake
        run.update(back="b_challenge", stake=1, challenges=chs)
    key = (lambda r: (r["seed"], r.get("challenge"))) if chs else (lambda r: r["seed"])
    code = code_state()
    done = set()
    if os.path.exists(a.out):
        lines = [json.loads(l) for l in open(a.out) if l.strip()]
        if lines and "run" in lines[0] and lines[0]["run"] != {**run, "games": lines[0]["run"]["games"]}:
            raise SystemExit(f"{a.out} holds another run: {lines[0]['run']}")
        done = {key(r) for r in lines if "seed" in r and not r.get("error")}
        last = next((r["code"] for r in reversed(lines) if "code" in r), None)
        if last != code:
            with open(a.out, "a") as f:
                f.write(json.dumps({"code": code, "resumed_after": sum(1 for r in lines if "seed" in r)}) + "\n")
    else:
        with open(a.out, "w") as f:
            f.write(json.dumps({"run": run, "code": code}) + "\n")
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
