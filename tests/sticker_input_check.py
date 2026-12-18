"""The Gold sticker input and reward (docs/hypotheses-v7.md, 2026-12-15, after chud's 21:17 message), checked on the game:
1. with the input on, every other number the policy sees is the same, and the new one is 1 exactly on the visible jokers
   (held, shop, pack) that the record lacks; a face-down joker shows 0;
2. warm-started from a checkpoint without the input, the model gives the same move scores and values;
3. the jokers the reward counts at a Gold win are the ones the game's own profile adds, in save mode;
4. a seed always draws the same practice record, and the draws cover the range;
5. a PPO update moves the new weights, and the bonus is paid on the winning move only.

  python3 tests/sticker_input_check.py <game source> --ckpt <v7 checkpoint> [--profile <save profile>] [--routes 4]
"""
import argparse
import json
import os
import random
import sys
from types import SimpleNamespace

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "train"))
sys.path.insert(0, os.path.join(ROOT, "harness"))
HELD, SHOP, PACK = 8, 10, 13


def gold_routes(n):
    rs = [json.loads(line) for line in open(os.path.join(ROOT, "wins", "routes.jsonl"))
          if '"ordered-capped"' in line and '"stake": 8' in line]
    return rs[::max(1, len(rs) // n)][:n]


def visible(sim):
    """(kind, key or None if face down) for every joker on screen, straight from the game, in the encoder's order."""
    return [(int(a), b or None) for a, b in (x.split(":") for x in filter(None, sim.env.lua.execute("""
      local out, S = {}, G.STATES
      local function put(kind, area) for _, c in ipairs(area and area.cards or {}) do
        if c.ability.set == 'Joker' then out[#out + 1] = kind .. ':' .. (c.facing == 'back' and '' or c.config.center.key) end end end
      put(8, G.jokers)
      if G.STATE == S.SHOP then put(10, G.shop_jokers) end
      if G.STATE == S.BUFFOON_PACK then put(13, G.pack_cards) end
      return table.concat(out, ' ')""").split(" ")))]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src")
    ap.add_argument("--ckpt", required=True)
    ap.add_argument("--profile", default=None)
    ap.add_argument("--routes", type=int, default=4)
    a = ap.parse_args()
    import torch
    from common import collate
    from model import make_model, warm_start_state
    from ppo import ppo_update
    from rewards import sticker_terms
    from sim import Sim, sticker_draw
    ok = True

    def say(n, good, text):
        nonlocal ok
        ok &= bool(good)
        print(f"{n}. {text}: {'PASS' if good else 'FAIL'}", flush=True)

    prof = a.profile
    if not prof:
        prof = "/tmp/sticker_check_profile.json"
        json.dump({"jokers_gold": ["j_blueprint", "j_egg", "j_half"]}, open(prof, "w"))
    kw = dict(mode="ordered-capped", enc=4, offer_values=True, play_values=True, growth="az-gold-a")
    plain, stick = Sim(a.src, **kw), Sim(a.src, sticker_input=True, sticker_profile=prof, **kw)
    routes = gold_routes(a.routes)

    # 1: both sims walk the same routes
    kept, same, right, seen, states, flipped = [], True, True, 0, 0, 0
    for r in routes:
        p, s = plain.reset(r["seed"], r["back"], 8), stick.reset(r["seed"], r["back"], 8)
        for k, act in enumerate(r["acts"]):
            same &= all(np.array_equal(p[f], s[f]) for f in ("kind", "vocab", "act")) and np.array_equal(p["feat"], s["feat"][:, :-1])
            want = [(kd, bool(key) and key not in stick.gold) for kd, key in visible(stick)]
            rows = [(int(kd), float(x)) for kd, v, x in zip(s["kind"], s["vocab"], s["feat"][:, -1])
                    if kd in (HELD, SHOP, PACK) and (stick.vocab[v].startswith("j_") or (kd == HELD and v == 0))]
            right &= [(kd, float(w)) for kd, w in want] == rows and float(s["feat"][:, -1].sum()) == sum(w for _, w in want)
            seen, states, flipped = seen + len(want), states + 1, flipped + sum(key is None for _, key in visible(stick))
            if k % 25 == 0:
                kept.append((dict(p), dict(s)))
            if k < len(r["acts"]) - 1:
                plain.step(act), stick.step(act)
                p, s = plain.observe(), stick.observe()
    stick.reset(routes[0]["seed"], routes[0]["back"], 8)
    for act in routes[0]["acts"][:len(routes[0]["acts"]) * 3 // 4]:
        stick.observe(), stick.step(act)
    stick.env.lua.execute("for _, c in ipairs(G.jokers.cards) do c.facing = 'back' end")
    o = stick.observe()
    hidden = o["feat"][o["kind"] == HELD]
    say(1, same and right and seen and len(hidden) and not hidden[:, -1].any(),
        f"input: {states} positions, {seen} jokers on screen ({flipped} face down); other inputs unchanged {same}, new one right "
        f"{right}, {len(hidden)} jokers turned face down show 0")

    # 2: warm start plays as the checkpoint
    ck = torch.load(a.ckpt, map_location="cpu", weights_only=False)
    cfg = dict(ck["provenance"]["config"])
    old = make_model(SimpleNamespace(**cfg), len(ck["vocab"]))
    old.load_state_dict(ck["model"])
    new = make_model(SimpleNamespace(**{**cfg, "sticker_input": True}), len(ck["vocab"]))
    new.load_state_dict(warm_start_state(ck["model"], new.state_dict()))
    worst = 0.0
    old.eval(), new.eval()
    with torch.no_grad():
        for m in (0, 1):
            x, y = old(*collate([p | {"member": m} for p, _ in kept])), new(*collate([s | {"member": m} for _, s in kept]))
            legal = torch.isfinite(x[0])
            worst = max(worst, float((x[0][legal] - y[0][legal]).abs().max()), float((x[1] - y[1]).abs().max()))
    assert list(ck["vocab"]) == list(stick.vocab)
    say(2, worst < 1e-4, f"warm start: largest difference in scores and values over {len(kept)} positions {worst:.1e}")

    # 3: the reward's count against the game's own record
    save = Sim(a.src, sticker_input=True, save_mode=True, mode="ordered-capped", enc=4)
    # everything unlocked, as when these routes were won, once: the profile then goes on from game to game as a real save's does
    # (set_locked would put the profile back before every game, as practice games do since 2026-12-18)
    save.H.apply_locked(save.env.lua.table_from([]))
    agree, added, pays, wins = True, 0, True, 0
    args = SimpleNamespace(sticker_bonus=1.0)
    for r in routes:
        for again in (False, True):            # the second time, every joker of this win already has its sticker
            if not again:
                save.env.clear_progress()
            before = {j for j, s in save.env.progress_record()["jokers"].items() if s >= 8}
            o = save.reset(r["seed"], r["back"], 8)
            agree &= save.gold == before
            paid = []
            for act in r["acts"]:
                if act >= len(o["act"]):
                    break
                prev, cur, done = save.step(act)
                paid.append(sticker_terms(prev, cur, args))
                if done:
                    break
                o = save.observe()
            after = {j for j, s in save.env.progress_record()["jokers"].items() if s >= 8}
            if not save.progress["won"]:
                agree = False                  # these are recorded wins
                continue
            wins += 1
            got = set(save.progress["sticker_keys"])
            agree &= got == after - before and bool(got) != again
            pays &= paid[-1] == len(got) and not any(paid[:-1])
            added += len(got)
    say(3, agree and added, f"reward: {wins} Gold wins, {added} first stickers counted, the same as the game's profile added; none the second time")

    # 4: practice records
    J, start = stick._jokers, ["j_blueprint", "j_egg", "j_half"]
    draws = [sticker_draw(f"S{i}", start, J) for i in range(4000)]
    n = [len(d) for d in draws]
    with_dna = sum("j_dna" in d for d in draws) / len(draws)
    say(4, draws[7] == sticker_draw("S7", start, J) and all(set(start) <= d for d in draws) and min(n) == 3 and max(n) == len(J) - 1
        and abs(np.mean(n) - (3 + len(J) - 1) / 2) < 3 and 0.45 < with_dna < 0.55,
        f"practice records: {min(n)} to {max(n)} stickers of {len(J)}, mean {np.mean(n):.0f}; the same seed draws the same")

    # 5: the new weights train
    torch.manual_seed(0), random.seed(0)
    steps = []
    for m in (0, 1):
        for _, s in kept:
            s = s | {"member": m}
            with torch.no_grad():
                lg, v = new(*collate([s]))
            act = int(torch.distributions.Categorical(logits=lg[0]).sample())
            steps.append((s, act, float(torch.log_softmax(lg[0], -1)[act]), float(v[0]), random.random()))
    ep = {"steps": steps, "disc": [(1.0, 0.95, True)] * len(steps)}
    pa = SimpleNamespace(**{**cfg, "target_kl": 0, "epochs": 1, "minibatch": 16, "decisions_done": 0})
    ppo_update(new, torch.optim.Adam(new.parameters(), lr=1e-4), [ep], pa, "cpu")
    moved = [float(net.feat.weight[:, -1].detach().abs().max()) for net in new.nets]
    say(5, min(moved) > 0 and pays, f"training: new weights moved {moved[0]:.1e} (table), {moved[1]:.1e} (shop); bonus paid on "
        f"the winning move only {pays}")
    print("ALL PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
