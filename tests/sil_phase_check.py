"""Self-imitation with the phase split (docs/hypotheses-v7.md, 2026-12-20, v7xs-jokerless): saved Jokerless games replay into
training data and one PPO update runs with that self-imitation data, as train.py does it with --sil-buffer and --phase-split.

  1. The saved games (an eval's games.jsonl, the deepest Jokerless ones) replay through rollout.replay_games with no problem,
     to the blinds they were recorded with.
  2. Every replayed observation carries `member`, the network its game state names (model.phase_member), and both networks
     get decisions.
  3. The replay's rewards are the ones the moves earn with phi_build on (--build-shaping 1), even when the worker's last round
     was an eval (phi_build off): blinds + shaping + build_shaping, step by step.
  4. Two sampled training games (rollout.play_games) and one ppo_update with the replayed games as self-imitation data: it
     runs, the self-imitation term is used, and the weights move.

Before the fix in replay_games, 2 fails and 4 crashes ("PhaseNet.forward() missing 1 required positional argument: 'member'").

  python3 tests/sil_phase_check.py <game source> <checkpoint, e.g. runs/v7xs-add7/best.pt> <challenge games.jsonl> [--n 3]
"""
import argparse
import json
import os
import random
import sys
from argparse import Namespace

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "train"))
sys.path.insert(0, os.path.join(ROOT, "harness"))

CH = "c_jokerless_1"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src")
    ap.add_argument("weights")
    ap.add_argument("games")
    ap.add_argument("--n", type=int, default=3, help="how many of the deepest games")
    a = ap.parse_args()

    import numpy as np
    import torch
    torch.set_num_threads(2)
    import rollout
    from common import game_config
    from model import make_model, phase_member
    from ppo import ppo_update
    from rewards import REWARDS, build_shaping, shaping, step_discount
    from selfimitation import replay_data
    from sim import Sim, sim_kwargs

    ck = torch.load(a.weights, map_location="cpu", weights_only=False)
    cfg = dict(ck["provenance"]["config"])
    # the v7xs-jokerless settings that matter here (configs/v7xs-jokerless.toml)
    cfg.update(src=a.src, challenges=[CH], challenge_share=1.0, back="b_challenge", backs=[], stakes=[], stake=1,
               reward="blinds", shaping=1.0, build_shaping=1, sil_buffer=64, sil_weight=0.2, sil_steps=8, overlap=0,
               unlock_profile=None, unlock_bonus=0.0, unlock_shaping=0.0, verify_wins=False, save_games="none", epochs=1)
    args = Namespace(**cfg)
    assert args.phase_split, "this check is for a phase-split checkpoint"
    sim = Sim(args.src, args.mods, mode=args.actions, enc=args.enc, **sim_kwargs(args))
    assert list(sim.vocab) == list(ck["vocab"]), "checkpoint vocabulary differs from this game's"
    model = make_model(args, len(sim.vocab))
    model.load_state_dict(ck["model"])
    reward_fn = REWARDS[args.reward]
    ok = True

    recs = [json.loads(l) for l in open(a.games) if l.strip()]
    recs = [r for r in recs if r.get("challenge") == CH and not r.get("error")]
    recs = sorted(recs, key=lambda r: (-r["blinds"], r["seed"]))[:a.n]
    assert recs, f"{a.games}: no {CH} games"
    assert all(game_config(r["seed"], args) == ("b_challenge", 1, CH) for r in recs)
    routes, ref, bsum = [], [], 0.0
    for i, r in enumerate(recs):            # the saved moves as a buffer entry (desc and final from the game itself)
        sim.build_phi = True
        o = sim.reset(r["seed"], "b_challenge", 1, CH)
        rw, done = [], False
        for x in r["acts"]:
            prev, cur, done = sim.step(x)
            g_t = step_discount(prev, cur, args)[0]
            b = build_shaping(prev, cur, g_t)
            bsum += abs(b)
            rw.append(reward_fn(prev, cur) + shaping(prev, cur, g_t) + b)
            if not done:
                o = sim.observe()
        assert sim.progress["blinds_beaten"] == r["blinds"], f"{r['seed']}: replays to {sim.progress['blinds_beaten']} blinds"
        routes.append({"key": str(i), "seed": r["seed"], "acts": list(sim.route), "desc": list(sim.desc),
                       "final": sim.final_hash(), "return": r["blinds"], "won": False, "it": 0})
        ref.append(rw)

    sim.build_phi = False                   # as a worker is left after an eval round
    got = rollout.replay_games(sim, reward_fn, args, routes)
    c1 = all(g["problem"] is None and len(g["steps"]) == len(r["acts"]) for g, r in zip(got, routes))
    print(f"1. {len(got)} saved Jokerless games ({', '.join(str(r['blinds']) for r in recs)} blinds) replay: "
          f"{'PASS' if c1 else 'FAIL ' + str([g['problem'] for g in got])}")
    ok &= c1
    if not c1:
        print("FAIL")
        sys.exit(1)

    mem = [s[0].get("member") for g in got for s in g["steps"]]
    want = []
    for r in routes:                        # the state each move was made in, re-read from a fresh replay
        sim.reset(r["seed"], "b_challenge", 1, CH)
        for x in r["acts"]:
            want.append(phase_member(sim.H.state_name()))
            _, _, done = sim.step(x)
            if not done:
                sim.observe()
    c2 = mem == want and len(set(want)) == 2
    print(f"2. member on every replayed observation ({sum(m is None for m in mem)} missing of {len(mem)}), routed as the "
          f"state names: {'PASS' if c2 else 'FAIL'}")
    ok &= c2

    diff = max(abs(s[2] - x) for g, rw in zip(got, ref) for s, x in zip(g["steps"], rw))
    c3 = diff < 1e-6 and bsum > 0
    print(f"3. replay rewards = blinds + shaping + build_shaping with phi_build on (largest gap {diff:.2e}; build_shaping terms sum to {bsum:.2f} in absolute value): "
          f"{'PASS' if c3 else 'FAIL'}")
    ok &= c3

    obs, act, ret = replay_data(got, args.gamma, lambda g: None)
    sil = (obs, np.array(act), np.array(ret, np.float32))
    sim.build_phi = True
    eps = rollout.play_games(sim, model, reward_fn, random.Random(0), args, 0,
                             (model.state_dict(), ["SILCHK01", "SILCHK02"], "train", 1, 0), set())
    before = [p.detach().clone() for p in model.parameters()]
    try:
        st = ppo_update(model.train(), torch.optim.Adam(model.parameters(), lr=args.lr), eps, args, "cpu", sil)
        moved = any(not torch.equal(p, q) for p, q in zip(before, model.parameters()))
        c4 = "sil_pi" in st and moved and np.isfinite(st["sil_pi"]) and np.isfinite(st["sil_v"])
        print(f"4. one PPO update on {sum(len(e['steps']) for e in eps)} training decisions with {len(obs)} self-imitation "
              f"decisions: sil_pi {st.get('sil_pi', float('nan')):.4f}, sil_v {st.get('sil_v', float('nan')):.4f}, "
              f"weights moved {moved}: {'PASS' if c4 else 'FAIL'}")
    except Exception as e:
        c4 = False
        print(f"4. one PPO update with self-imitation data: FAIL ({type(e).__name__}: {e})")
    ok &= c4
    print("ALL PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
