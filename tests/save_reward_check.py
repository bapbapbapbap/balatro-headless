"""--reward save and what goes with it (docs/hypotheses-cplusplus.md, 2026-12-23, the cplus3-list task's second PR), on the game:
I. the list input is 1 exactly on the visible cards that would tick an open box, and every other number the policy sees is unchanged; a
   face-down joker shows 0; in a challenge nothing shows, since the game credits neither there;
W. warm-started from weights without the input, the network gives the same move scores and values; with --critic-scale the scores stay
   and the values are scaled;
R. the reward: over recorded Gold wins, 1 for each box the game's own profile gains and none the second time, and the blinds of a win add up
   to what a win ticks (Gold) or 1 (a challenge);
D. the lists: the same seed draws the same; practice has 1 to 111 jokers open, each number as likely, from cpp3-006's stickers; real ones fall
   where the copies' hours did; the decks are ticked, Jokerless open in Jokerless games only;
S. shaping: over recorded games the move that beats a blind nets above 0 on average, and a Gold win that ticks boxes nets more than the same
   win that ticks none; with shaping made for a blind worth 1 (tried.diff's fault) the first fails;
C. the critics: explained_variance is 1 for right values, 0 for a constant, below 0 for the old reward's scale; a critic-only update moves
   the value heads and nothing else;
P. play: weights trained with this reward play through eval_ladder.py (with a drawn list, and Jokerless) and play_save.py, where nothing is
   paid for blinds, and every game's line has its boxes;
T. the tools: a round has --round-games games on any number of workers; still_learning's slope; the test's size, and its comparison: every pair under its own name, the boxes and hours counted right.

  python3 tests/save_reward_check.py <game source> <weights> [--parts IWRDSCPT] [--jobs 4]
"""
import argparse
import json
import os
import random
import subprocess
import sys
import tempfile
from types import SimpleNamespace as NS

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, d) for d in ("train", "harness", "tools")]
import savelist  # noqa: E402

KW = dict(mode="ordered-capped", enc=4, offer_values=True, play_values=True, growth="az-gold-a")
WIN = 0.5174            # configs/v7xs-finisher.toml win_boxes
FAILS = []


def check(name, ok, note=""):
    print(f"{'ok  ' if ok else 'FAIL'} {name}" + (f"  ({note})" if note and not ok else ""), flush=True)
    FAILS.extend([] if ok else [name])


def gold_routes(n):
    rs = [json.loads(line) for line in open(os.path.join(ROOT, "wins", "routes.jsonl")) if '"ordered-capped"' in line and '"stake": 8' in line]
    return rs[::max(1, len(rs) // n)][:n]


def practice(a, **kw):
    from sim import Sim
    return Sim(a.src, **{**dict(sticker_input=True, lists="practice", win_boxes=WIN), **KW, **kw})


# ---------------- the input ----------------

CARDS = """
  local out, S, inside = {}, G.STATES, { [G.STATES.TAROT_PACK] = 1, [G.STATES.PLANET_PACK] = 1, [G.STATES.SPECTRAL_PACK] = 1, [G.STATES.BUFFOON_PACK] = 1 }
  local function put(area) for _, c in ipairs(area and area.cards or {}) do
    if c.ability.set ~= 'Default' and c.ability.set ~= 'Enhanced' then out[#out + 1] = c.facing == 'back' and '' or c.config.center.key end end end
  put(G.jokers) put(G.consumeables)
  if G.STATE == S.SHOP then put(G.shop_jokers) put(G.shop_vouchers) put(G.shop_booster) end
  if inside[G.STATE] then put(G.pack_cards) end
  return table.concat(out, ' ')"""


def walk(a, n):
    """Gold wins walked by a sim without the input and one with it: pairs of observations, and what the checks of part I need."""
    from sim import Sim
    plain, stick = Sim(a.src, **KW), practice(a)
    kept, same, right, lit, states = [], True, True, 0, 0
    for r in gold_routes(n):
        p, s = plain.reset(r["seed"], r["back"], 8), stick.reset(r["seed"], r["back"], 8)
        for k, act in enumerate(r["acts"]):
            same &= all(np.array_equal(p[f], s[f]) for f in ("kind", "vocab", "act")) and np.array_equal(p["feat"], s["feat"][:, :-1])
            still = {b.split(":", 1)[1] for b in savelist.boxes(stick) - savelist.done(stick) if b.split(":")[0] in ("joker", "collect")}
            want = sum(c in still for c in str(stick.env.lua.execute(CARDS)).split(" "))
            got = float(s["feat"][:, -1].sum())
            right &= got == want
            lit, states = lit + want, states + 1
            if k % 25 == 0:
                kept.append((dict(p), dict(s)))
            if k < len(r["acts"]) - 1:
                plain.step(act), stick.step(act)
                p, s = plain.observe(), stick.observe()
    return kept, same, right, lit, states, stick


def part_i(a):
    _, same, right, lit, states, stick = walk(a, 3)
    check(f"I {states} positions: the input is 1 on the {lit} cards that would tick an open box; every other number unchanged",
          same and right and lit > 0, f"same {same}, right {right}, lit {lit}")
    r = gold_routes(1)[0]
    stick.reset(r["seed"], r["back"], 8)
    for act in r["acts"][:len(r["acts"]) * 3 // 4]:
        stick.observe(), stick.step(act)
    stick.env.lua.execute("for _, c in ipairs(G.jokers.cards) do c.facing = 'back' end")
    o = stick.observe()
    held = o["feat"][o["kind"] == 8]
    check(f"I {len(held)} held jokers turned face down show 0", len(held) and not held[:, -1].any())
    stick.reset("SAVELIST", "b_challenge", 1, savelist.JOKERLESS)
    check("I nothing can show in a challenge", not stick._needs.any() and stick.boxes - stick.list_done >= {"challenge:" + savelist.JOKERLESS})


def models(a, extra):
    """(the weights' own network, the same warm-started into one with `extra` settings, the config)."""
    import torch
    from model import make_model, warm_start_state
    ck = torch.load(a.weights, map_location="cpu", weights_only=False)
    cfg = dict(ck["provenance"]["config"])
    old, new = (make_model(NS(**{**cfg, **e}), len(ck["vocab"])) for e in ({}, extra))
    old.load_state_dict(ck["model"])
    new.load_state_dict(warm_start_state(ck["model"], new.state_dict()))
    return old.eval(), new.eval(), cfg


def part_w(a):
    import torch
    from common import collate
    kept = walk(a, 2)[0]
    old, new, _ = models(a, {"sticker_input": True})
    worst = 0.0
    with torch.no_grad():
        for m in (0, 1):
            for k in range(0, len(kept), 16):
                x = old(*collate([p | {"member": m} for p, _ in kept[k:k + 16]]))
                y = new(*collate([s | {"member": m} for _, s in kept[k:k + 16]]))
                legal = torch.isfinite(x[0])
                worst = max(worst, float((x[0][legal] - y[0][legal]).abs().max()), float((x[1] - y[1]).abs().max()))
    check(f"W padded weights play as before: largest difference over {len(kept)} positions {worst:.1e}", worst < 1e-4)
    from begin import scale_critics
    x = [new(*collate([s | {"member": m} for _, s in kept[:12]])) for m in (0, 1)]
    scale_critics(new, 0.023)
    y = [new(*collate([s | {"member": m} for _, s in kept[:12]])) for m in (0, 1)]
    check("W --critic-scale: the same scores, the values times it, both networks", all(torch.equal(p[0], q[0]) and torch.allclose(p[1] * 0.023, q[1], atol=1e-6)
                                                                                      and float(p[1].abs().max()) > 0 for p, q in zip(x, y)))


# ---------------- the reward ----------------

def part_r(a):
    from rewards import save
    from sim import Sim
    s = Sim(a.src, save_mode=True, mode="ordered-capped", enc=4, sticker_input=True, win_boxes=WIN)
    s.H.apply_locked(s.env.lua.table_from([]))          # as when these routes were won
    agree, blinds, added, wins = True, True, 0, 0
    for r in gold_routes(4):
        s.env.clear_progress()
        for again in (False, True):
            before, paid = savelist.done(s), 0.0
            s.reset(r["seed"], r["back"], 8)
            for act in r["acts"]:
                s.observe()
                prev, cur, done = s.step(act)
                paid += save(prev, cur)
                if done:
                    break
            new = savelist.done(s) - before
            wins += s.progress["won"]
            agree &= s.progress["won"] and set(s.progress["boxes"]) == new and bool([b for b in new if b.startswith("joker:")]) != again
            blinds &= abs(paid - len(new) - WIN) < 1e-9
            added += len(new)
    check(f"R {wins} Gold wins: 1 for each of the {added} boxes the game's record gained, no sticker twice", agree and added > 0)
    check(f"R and their 24 blinds add up to the {WIN} boxes a Gold win ticks", blinds)
    p = lambda hardest, beaten: {"boxes": [], "pay": 1 / 24, "hardest": hardest, "blinds_beaten": beaten}
    check("R a blind of an ante played again (Hieroglyph) pays nothing", save(p(9, 9), p(9, 10)) == 0 and abs(save(p(9, 12), p(10, 13)) - 1 / 24) < 1e-12)
    s.reset("REWARDS1", "b_challenge", 1, savelist.JOKERLESS)
    check("R in a challenge a blind pays 1/24", s.progress["pay"] == 1 / 24)


def part_d(a):
    s = practice(a)
    jokers, (start, all_moments) = savelist.keys(s, "joker"), savelist.moments()
    names = lambda d, kind: {b.split(":", 1)[1] for b in d if b.startswith(kind + ":")}
    draws = {k: [savelist.draw(k, f"S{i}", jokers) for i in range(6000)] for k in ("practice", "real")}
    n = {k: np.array([len(names(d, "joker")) for d in v]) for k, v in draws.items()}
    check("D the same seed draws the same; no deck or challenge open; cpp3-006's 39 stickers always held",
          all(v[7] == savelist.draw(k, "S7", jokers) and not any(names(d, "deck") | names(d, "challenge") or names(d, "joker") & set(start) for d in v)
              for k, v in draws.items()) and len(start) == 39)
    p = n["practice"]
    check(f"D practice: {p.min()} to {p.max()} jokers open, mean {p.mean():.1f}, a quarter of the games in each quarter",
          (p.min(), p.max()) == (1, 111) and abs(p.mean() - 56) < 1.5 and all(abs(np.mean((p > lo) & (p <= lo + 111 / 4)) - 0.25) < 0.02 for lo in (0, 111 / 4, 111 / 2, 333 / 4)))
    r, col = n["real"], {k: np.mean([bool(names(d, "collect")) for d in v]) for k, v in draws.items()}
    check(f"D real: {np.mean(r <= 3):.0%} with 3 or fewer open, {np.mean(r <= 10):.0%} with 10 or fewer, as the copies' hours (42%, 67%)",
          abs(np.mean(r <= 3) - 0.418) < 0.02 and abs(np.mean(r <= 10) - 0.672) < 0.02 and r.min() >= 1)
    check(f"D something is left to collect in {col['practice']:.1%} and {col['real']:.1%} of them (the copies' hours: 5.5%), never more than 3",
          all(abs(c - 0.055) < 0.01 for c in col.values()) and max(len(names(d, "collect")) for v in draws.values() for d in v) == 3)
    ok = all(k in savelist.keys(s, "collect") for m in all_moments for k in m[2]) and all(j in jokers for m in all_moments for j in m[1])
    for ch in (None, savelist.JOKERLESS):
        s.reset("SAVELIST", "b_challenge" if ch else "b_blue", 1 if ch else 8, ch)
        ok &= s.boxes - s.list_done == savelist.draw("practice", "SAVELIST", jokers, ch) and bool(savelist.left(s, "challenge")) == bool(ch)
    check("D the game's own record is the drawn list; Jokerless is open in Jokerless games only", ok)


def nets(s, routes, fault=False):
    """Per recorded game with the shaping as trained, or made for a blind worth 1 (fault): (the reward of each move that beat a blind, the last move's when it won)."""
    from rewards import build_shaping, save, shaping, step_discount
    args, out = NS(gamma=1.0, lam=0.95, gamma_blind=0.95, lam_blind=0.95), []
    for r, still in routes:
        savelist.draw, real = (lambda *_, still=still: still), savelist.draw
        s.reset(r["seed"], r["back"], 8)
        savelist.draw, beat, last = real, [], 0.0
        for act in r["acts"]:
            s.observe()
            prev, cur, done = s.step(act)
            g = step_discount(prev, cur, args)[0]
            last = save(prev, cur) + (24 / WIN if fault else 1) * (shaping(prev, cur, g) + build_shaping(prev, cur, g))
            if cur["hardest"] > prev["hardest"]:
                beat.append(last)
            if done:
                break
        out.append((beat, last if cur["won"] else None, len(cur["boxes"])))
    return out


def part_s(a):
    s = practice(a, build_phi=True)
    rs = gold_routes(3)
    everything = {f"joker:{j}" for j in savelist.keys(s, "joker")}
    got = nets(s, [(r, set()) for r in rs])
    beat = np.mean([x for b, _, _ in got for x in b])
    check(f"S the move that beats a blind nets {beat:+.4f} on average, above 0", beat > 0)
    tick = nets(s, [(r, everything) for r in rs])
    check(f"S a Gold win that ticks boxes nets {np.mean([w for _, w, _ in tick]):+.2f}, one that ticks none {np.mean([w for _, w, _ in got]):+.4f}",
          all(n > 0 and w2 > w1 for (_, w2, n), (_, w1, _) in zip(tick, got)) and not any(n for _, _, n in got))
    fault = np.mean([x for b, _, _ in nets(s, [(r, set()) for r in rs[:2]], fault=True) for x in b])
    check(f"S with shaping made for a blind worth 1 it nets {fault:+.2f}: this check catches tried.diff's fault", fault < 0)


# ---------------- the critic ----------------

def part_c(a):
    import torch
    from ppo import explained_variance, ppo_update
    rng = random.Random(0)

    def episodes(value):
        eps = []
        for _ in range(40):
            rs = [rng.random() < 0.1 for _ in range(30)]
            ret, x = [], 0.0
            for r in reversed(rs):
                x = r + 0.9 * x
                ret.insert(0, x)
            eps.append({"steps": [({"member": i % 2}, 0, 0.0, value(ret[i]), float(rs[i]), 0.0) for i in range(30)],
                        "disc": [(0.9, 0.95, False)] * 30, "capped": False})
        return eps
    right, mean, big = (explained_variance(episodes(f)) for f in (lambda r: r, lambda r: 1.0, lambda r: 100 * r))
    vals = lambda d: list(d.values())
    check(f"C explained variance: right values {right}, a constant {mean}, 100 times too big {big}",
          len(right) == 2 and min(vals(right)) > 0.999 and max(map(abs, vals(mean))) < 1e-6 and max(vals(big)) < 0)
    _, new, cfg = models(a, {"sticker_input": True})
    kept, steps = walk(a, 1)[0][:12], []
    for m in (0, 1):
        steps += [(s | {"member": m}, 0, -1.0, 0.0, rng.random()) for _, s in kept]
    before = {k: v.clone() for k, v in new.state_dict().items()}
    pa = NS(**{**cfg, "target_kl": 0, "epochs": 1, "minibatch": 16, "decisions_done": 0})
    ppo_update(new, torch.optim.Adam(new.parameters(), lr=1e-3), [{"steps": steps, "disc": [(1.0, 0.95, True)] * len(steps)}], pa, "cpu",
               critic_only=True)
    moved = {k for k, v in new.state_dict().items() if not torch.equal(v, before[k])}
    check("C a critic-only update moves the value heads and nothing else", moved and all(".value." in k for k in moved), str(sorted(moved)[:5]))


# ---------------- play ----------------

def part_p(a):
    import torch
    _, new, cfg = models(a, {"sticker_input": True})
    ck = torch.load(a.weights, map_location="cpu", weights_only=False)
    ck["model"] = new.state_dict()
    ck["provenance"]["config"] = {**cfg, "sticker_input": True, "reward": "save", "lists": "practice", "win_boxes": WIN}
    with tempfile.TemporaryDirectory() as d:
        path, lad, sav = (os.path.join(d, x) for x in ("w.pt", "games.jsonl", "save.jsonl"))
        torch.save(ck, path)
        run = lambda *cmd: subprocess.run([sys.executable, *cmd], cwd=ROOT, capture_output=True, text=True)
        for name, extra in (("a drawn list", ["--back", "b_blue", "--stake", "8", "--list", "real"]), ("Jokerless", ["--challenge", savelist.JOKERLESS])):
            out = run("tools/eval_ladder.py", "--src", a.src, "--weights", path, "--temp", "0", "--games", "2", "--workers", "1", "--out", lad + name[0], *extra)
            games = [r for r in map(json.loads, open(lad + name[0])) if "seed" in r]
            check(f"P eval_ladder.py plays such weights: {name}", len(games) == 2 and all("boxes" in r and not r.get("error") for r in games),
                  (games[0].get("error") or out.stderr)[-300:] if games else out.stderr[-300:])
        out = run("tools/play_save.py", "--src", a.src, "--weights", path, "--save", sav, "--runs", "2")
        runs = [json.loads(x) for x in open(sav)] if os.path.exists(sav) else []
        check("P play_save.py plays a save with such weights", len(runs) == 2 and out.returncode == 0, out.stderr[-300:])


# ---------------- the tools ----------------

def part_t(a):
    from eval_ladder import STICKER_HOURS, compare, test_size
    from seedarms import SeedArms
    from still_learning import slope
    sizes = []
    for workers in (10, 12):
        for retry in (0, 1):
            args = NS(workers=workers, games_per_worker=8, round_games=96, retry=retry, seed=1, fresh_min=0.5, arm_prior=20)
            sizes.append([len(x) for x in SeedArms(args, 0, None).deal()[0]])
    check(f"T a round is 96 games on 10 workers and on 12 ({sizes[0]})", all(sum(x) == 96 and max(x) - min(x) <= 1 for x in sizes))
    rng = random.Random(0)
    up, flat = ([(t, k * t + rng.gauss(0, 0.1)) for t in range(100, 200) for _ in range(40)] for k in (0.001, 0.0))
    check("T still_learning: a rising return is seen, a flat one isn't", slope(up)[1] > 0 and abs(slope(up)[0] - 0.001) < 2e-4 and slope(flat)[1] <= 0)
    with tempfile.TemporaryDirectory() as d:
        for name, p in (("x", 0.012), ("y", 0.012)):
            with open(os.path.join(d, name), "w") as f:
                f.writelines(json.dumps({"seed": i, "boxes": ["joker:j"] * (rng.random() < p), "open": 1, "seconds": 4.0}) + "\n" for i in range(20000))
        got = test_size(os.path.join(d, "x"), os.path.join(d, "y"), 12)
    with tempfile.TemporaryDirectory() as d:
        arms = {k: os.path.join(d, k) for k in ("new", "old")}
        for k, path in arms.items():
            with open(path, "w") as f:      # 4 games of half an hour: new ticks in games 0 and 3, old in game 0; games 0 and 1 have a short list
                f.write(json.dumps({"run": {"games": 4, "back": "b_blue", "stake": 8}}) + "\n")
                f.writelines(json.dumps({"seed": i, "won": False, "blinds": 5, "seconds": 1800, "open": 5 if i < 2 else 50,
                                         "boxes": ["joker:j"] * (i == 0 or i == 3 and k == "new")}) + "\n" for i in range(4))
        r = compare(arms, {"first": ("new", "old"), "second": ("old", "new")}, [], None, 1)["pairs"]
    check("T the comparison: every pair by its name, its boxes a game and an hour, in all and on short lists",
          set(r) == {"first", "second"} and [r[k]["boxes_diff"] for k in ("first", "second")] == [0.25, -0.25]
          and (r["first"]["per_hour_diff"], r["first"]["few_per_hour_diff"], r["first"]["few_boxes_diff"]) == (0.5, 0.0, 0.0), str(set(r)))
    miss = STICKER_HOURS * got["margin_share"]
    check(f"T the test's size: {got}, so {got['test_hours']} h of testing against {miss:.2f} h it can miss", abs(got["test_hours"] - miss) < 0.05 * miss or got["games"] == 20000)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src")
    ap.add_argument("weights")
    ap.add_argument("--parts", default="IWRDSCPT")
    ap.add_argument("--jobs", type=int, default=4, help="parts going side by side")
    a = ap.parse_args()
    if len(a.parts) > 1 and a.jobs > 1:
        from concurrent.futures import ThreadPoolExecutor
        base = [sys.executable, os.path.abspath(__file__), a.src, a.weights, "--parts"]
        with ThreadPoolExecutor(a.jobs) as pool:
            outs = list(pool.map(lambda p: subprocess.run(base + [p], capture_output=True, text=True), a.parts))
        for p, o in zip(a.parts, outs):
            print("\n".join(o.stdout.strip().split("\n")[:-1]) + ("" if o.returncode == 0 else "\n" + o.stderr[-1500:]), flush=True)
            FAILS.extend([p] if o.returncode else [])
    else:
        import torch
        torch.set_num_threads(1)
        for p in a.parts:
            globals()[f"part_{p.lower()}"](a)
    print("ALL PASS" if not FAILS else f"FAILED: {', '.join(FAILS)}")
    raise SystemExit(1 if FAILS else 0)


if __name__ == "__main__":
    main()
