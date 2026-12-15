"""Does playing a round with weights one update old (train.py --overlap 1) make updates hit the KL stop?
Registered in docs/hypotheses-v7.md (2026-12-15, 08:52 section). No game and no sims: the repo's own Net and
ppo_update on a synthetic game. Each game is 40 decisions; each offers 10 cards, a hidden function scores them, and
the game is won with a probability set by the average score picked. The policy starts pretrained on that function
(partly), as a run warm-starts from imitation; the critic gets its own rounds first.

  python3 analysis/overlap_toy.py --overlap 1 --lr 5e-5 --seed 0 --fresh 30 --out toy.jsonl
"""
import argparse
import json
import os
import random
import sys
from argparse import Namespace

import numpy as np
import torch

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "train"))
from common import F, collate  # noqa: E402
from model import Net  # noqa: E402
from ppo import ppo_update  # noqa: E402

K, STEPS, NF = 10, 40, 8                  # cards offered, decisions per game, features in use


class Toy:
    def __init__(self, seed):
        r = np.random.default_rng(1000 + seed)
        self.A, self.B = r.normal(size=(2 * NF, 32)) / np.sqrt(2 * NF) * 1.5, r.normal(size=32) / np.sqrt(32) * 2
        self.r = np.random.default_rng(2000 + seed)

    def score(self, x):                   # x: (games, 1 + K, F); card scores given the global token's features
        g = np.repeat(x[:, :1, :NF], K, 1)
        return np.tanh(np.concatenate([x[:, 1:, :NF], g], -1) @ self.A) @ self.B

    def states(self, n, t, total):
        x = np.zeros((n, 1 + K, F), np.float32)
        x[:, :, :NF] = self.r.normal(size=(n, 1 + K, NF))
        x[:, 0, NF], x[:, 0, NF + 1] = t / STEPS, total / STEPS
        return x


ACT = np.array([[1, i + 1, -1, -1, -1, -1, -1, -1, 0] for i in range(K)], np.int16)
KIND, VOCAB = np.array([0] + [1] * K, np.int8), np.zeros(1 + K, np.int16)


def obs(x):
    return {"kind": KIND, "vocab": VOCAB, "feat": x, "act": ACT}


def play(toy, model, games):
    model.eval()
    eps = [{"steps": []} for _ in range(games)]
    total, phi = np.zeros(games), np.zeros(games)
    for t in range(STEPS):
        x = toy.states(games, t, total)
        s = toy.score(x)
        with torch.no_grad():
            lg, v = model(*collate([obs(x[i]) for i in range(games)]))
        p = torch.softmax(lg, -1).numpy().astype(np.float64)
        a = [min(int(np.searchsorted(np.cumsum(p[i]), toy.r.random() * p[i].sum())), K - 1) for i in range(games)]
        got = s[np.arange(games), a]
        total += got
        new_phi = toy.r.random(games) * 0.3 if t < STEPS - 1 else np.zeros(games)     # shaping noise, sums to 0
        r = new_phi - phi
        phi = new_phi
        if t == STEPS - 1:
            won = toy.r.random(games) < 1 / (1 + np.exp(-2.0 * (total / STEPS - 1.0)))
            r = r + won
        for i in range(games):
            eps[i]["steps"].append((obs(x[i]), a[i], float(np.log(max(p[i, a[i]], 1e-30))), float(v[i]), float(r[i])))
    return eps, float(total.mean() / STEPS)


def pretrain(toy, model, steps):
    opt = torch.optim.Adam(model.parameters(), lr=3e-4)
    for _ in range(steps):
        x = toy.states(64, toy.r.integers(STEPS), toy.r.normal(size=64) * STEPS * 0.3)
        lg, _ = model(*collate([obs(y) for y in x]))
        q = torch.softmax(torch.tensor(toy.score(x) * 2.0, dtype=torch.float32), -1)
        loss = -(q * torch.log_softmax(lg, -1)).sum(-1).mean()
        opt.zero_grad(); loss.backward(); opt.step()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--overlap", type=int, default=1)
    ap.add_argument("--lr", type=float, default=5e-5)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--rounds", type=int, default=40)
    ap.add_argument("--critic-rounds", type=int, default=3)
    ap.add_argument("--games", type=int, default=160)
    ap.add_argument("--fresh", type=int, default=-1, help="overlap: this round is played with the current weights")
    ap.add_argument("--pretrain", type=int, default=600)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    torch.set_num_threads(1)
    torch.manual_seed(a.seed); random.seed(a.seed); np.random.seed(a.seed)
    toy, model = Toy(a.seed), Net(2, d=96, layers=2, heads=4)
    pretrain(toy, model, a.pretrain)
    opt = torch.optim.Adam(model.parameters(), lr=a.lr)
    args = Namespace(gamma=1.0, lam=0.95, epochs=3, minibatch=64, target_kl=0.04, clip=0.2, vf=0.5, grad_clip=0.5,
                     ent=0.01, sil_steps=32, phase_split=False, moe=False)
    stale = None
    out = open(a.out, "a")
    for it in range(-a.critic_rounds, a.rounds):
        now = {k: v.clone() for k, v in model.state_dict().items()}
        use = now if (not a.overlap or stale is None or it == a.fresh) else stale
        model.load_state_dict(use)
        eps, q = play(toy, model, a.games)
        model.load_state_dict(now)
        stale = now                       # the next round is sent before this update (train.py)
        st = ppo_update(model, opt, eps, args, "cpu", critic_only=it < 0)
        planned = args.epochs * -(-st["decisions"] // args.minibatch)
        out.write(json.dumps({"overlap": a.overlap, "lr": a.lr, "seed": a.seed, "fresh": a.fresh, "it": it, "quality": round(q, 4),
                              "share": round(st["minibatches"] / planned, 3), "kl": st["kl"], "kl_update": st["kl_update"],
                              "entropy": st["entropy"], "v_loss": st["v_loss"]}) + "\n")
        out.flush()


if __name__ == "__main__":
    main()
