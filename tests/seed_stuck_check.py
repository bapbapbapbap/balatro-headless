"""The two trainer fixes of 2026-12-15 (docs/hypotheses-v7.md), without the game: a worker's game seeds never start
over, and a game that offers no move is kept with its route instead of breaking the round.

  python3 tests/seed_stuck_check.py
"""
import os
import pickle
import random
import sys
from argparse import Namespace

import numpy as np
import torch

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "train"))
from common import F, rand_seed  # noqa: E402
from rewards import REWARDS  # noqa: E402
from rollout import NoLegalMove, play_games, play_round, round_rng  # noqa: E402

fails = []


def check(name, ok):
    print(f"{'ok  ' if ok else 'FAIL'} {name}")
    fails.extend([] if ok else [name])


args = Namespace(seed=3)
games = lambda it, wid, gen: [rand_seed(r) for r in [round_rng(args, wid, it, gen)] for _ in range(8)]
dealt = [s for it in range(200) for wid in range(12) for s in games(it, wid, 0)]
check("200 rounds x 12 workers x 8 games: every seed dealt once", len(set(dealt)) == len(dealt))
check("workers restarted at round 140 deal none of the earlier games again",
      not set(dealt) & {s for it in range(140, 170) for wid in range(12) for s in games(it, wid, 1)})
check("the same round, worker and restart count deal the same games", games(7, 3, 0) == games(7, 3, 0))


class H:
    @staticmethod
    def state_name():
        return "SHOP"


class FakeSim:
    """Three moves a decision. Seeds starting with S offer none after 4 moves; the others end after 6."""
    vocab, H = ["", "a"], H
    env = Namespace(stuck_report=lambda: {"state": "SPECTRAL_PACK", "n_hand": 0})

    def reset(self, seed, back, stake, challenge=None):
        self.seed, self.steps, self.route, self.desc = seed, 0, [], []
        self.progress = {"blinds_beaten": 0, "bosses_beaten": 0, "won": False, "ante": 1, "phi": 0.0}
        return self.observe()

    def observe(self):
        n = 0 if self.seed[0] == "S" and self.steps == 4 else 3
        return {"kind": np.zeros(2, np.int8), "vocab": np.zeros(2, np.int16), "feat": np.zeros((2, F), np.float32),
                "act": np.tile(np.array([1] + [-1] * 7 + [0], np.int16), (n, 1))}

    def step(self, a):
        self.route.append(a)
        self.desc.append(f"play {a}")
        self.steps += 1
        prev, self.progress = self.progress, dict(self.progress)
        return prev, self.progress, self.steps >= 6

    def final_hash(self):
        return "x"


class Even(torch.nn.Module):
    def forward(self, kind, vocab, feat, tmask, act, amask):
        return torch.zeros(act.shape[:2]), torch.zeros(act.shape[0])


a = Namespace(seed=3, pin_hand=None, pin_rate=0.0, moe=False, back="b_red", stake=1, backs=[], stakes=[], challenges=[],
              max_steps=100, explore_hands=0, shaping=1.0, gamma=1.0, lam=1.0, stop_ante=0, verify_wins=False)
run = lambda seeds, mode: play_games(FakeSim(), Even(), REWARDS["win"], random.Random(0), a, 0, ({}, seeds, mode, 5, 0), set())
for mode in ("train", "eval"):
    try:
        run(["SAAAAAAA"], mode)
        check(f"{mode}: no legal move raises NoLegalMove by default", False)
    except NoLegalMove as e:
        back = pickle.loads(pickle.dumps(e))
        check(f"{mode}: the error carries the seed, route and state, through a process boundary too",
              back.record["seed"] == "SAAAAAAA" and len(back.record["acts"]) == 4 and back.record["state"]["state"] == "SPECTRAL_PACK")
a.stuck_ends = True
eps = run(["AAAAAAAA", "SAAAAAAA", "BAAAAAAA"], "train")
check("with stuck_ends the round goes on past the stuck game", [bool(e["stuck"]) for e in eps] == [False, True, False])
check("the stuck game keeps its moves and isn't a finished game", len(eps[1]["stuck"]["acts"]) == 4 and eps[1]["capped"])
check("the other games are whole", [e["n"] for e in eps] == [6, 4, 6] and not eps[0]["capped"])


# A Lua error (docs/hypotheses-v7.md 2026-12-16): once = the same round as without it; again = the round fails.
class LuaError(Exception):
    """Stands in for lupa's, which rollout.py knows by its class name."""


class FaultySim(FakeSim):
    def __init__(self, faults):
        self.faults = faults            # shared by the sims made after it: how many errors are still to come
        self.total = 0

    def step(self, a):
        self.total += 1
        if self.total == 9 and self.faults[0]:
            self.faults[0] -= 1
            raise LuaError("attempt to index global 'G' (a nil value)")
        return super().step(a)


def part(faults):
    left = [faults]
    make = lambda: FaultySim(left)
    eps, _ = play_round(make(), make, Even(), REWARDS["win"], a, 2, ({}, [None] * 8, "train", 5, 0), set())
    return eps


clean, once = part(0), part(1)
check("one Lua error: the same games and moves as without it", [(e["seed"], e["acts"]) for e in clean] == [(e["seed"], e["acts"]) for e in once])
check("the retry is reported once, with the error", [bool(e.get("fault")) for e in once] == [True] + [False] * 7
      and "global 'G'" in once[0]["fault"] and not any(e.get("fault") for e in clean))
try:
    part(2)
    check("a Lua error that comes back fails the round", False)
except LuaError:
    check("a Lua error that comes back fails the round", True)
print("ALL PASS" if not fails else f"{len(fails)} FAILED")
sys.exit(bool(fails))
