"""Self-imitation (--sil-buffer): the run's best games, kept as routes, replayed each round and learned from again."""
import json
import os
import random

import numpy as np

from common import same_config
from ppo import discounted


def replay_data(games, gamma, problem):
    """Training data from replayed games: observations, the moves made, and the returns that followed.
    problem(game) is called for each game that no longer replays; it gives no data."""
    obs, act, ret = [], [], []
    for g in games:
        if g["problem"]:
            problem(g)
            continue
        for (o, a, _), R in zip(g["steps"], discounted([x[2] for x in g["steps"]], g.get("gammas") or gamma)):
            obs.append(o); act.append(a); ret.append(R)
    return obs, act, ret


class SelfImitation:
    def __init__(self, args, start_it, resumed, alert):
        self.args, self.alert = args, alert
        self.buffer = list(resumed.get("sil_buffer", [])) if resumed else []
        if args.sil_buffer > 0 and args.sil_seed:
            self.fill(args.sil_seed)
        self.rng = random.Random(f"sil-{args.seed}-{start_it}")

    def trim(self):
        self.buffer.sort(key=lambda r: (r["return"], r["it"]), reverse=True)
        del self.buffer[self.args.sil_buffer:]

    def fill(self, paths):
        """Starts the buffer with saved wins of the same kind of run."""
        args = self.args
        have, added = {r["seed"] for r in self.buffer}, 0
        for path in paths:
            if not os.path.exists(path):
                continue
            for line in open(path):
                if not line.strip():
                    continue
                r = json.loads(line)
                if (r.get("mode") != "train" or not r.get("verified") or not same_config(r, args)
                        or r.get("actions", "subsets") != args.actions or r.get("enc", 1) != args.enc
                        or r["seed"] in have):
                    continue
                have.add(r["seed"])
                self.buffer.append({"key": f"seed-{r['seed']}", "seed": r["seed"], "acts": r["acts"], "desc": r["desc"],
                                    "final": r["final"], "return": r["return"], "won": True, "it": r["iteration"]})
                added += 1
        self.trim()
        self.alert(f"self-imitation buffer filled with {added} saved wins ({sum(r['won'] for r in self.buffer)} wins in a "
                   f"buffer of {len(self.buffer)})")

    def add(self, it, eps):
        """Keeps the highest-return training games (return under the reward of record), as routes."""
        if self.args.sil_buffer <= 0:
            return
        for k, e in enumerate(eps):
            if e["capped"]:
                continue
            self.buffer.append({"key": f"{it}-{k}", "seed": e["seed"], "acts": e["acts"], "desc": e["desc"],
                                "final": e["final"], "return": e["return"], "won": e["progress"]["won"], "it": it})
        self.trim()

    def sample(self, it, run_round):
        """(data for the update, what to log): --sil-games of the buffer, replayed by the workers. (None, {}) if off."""
        args = self.args
        if args.sil_buffer <= 0 or not self.buffer:
            return None, {}
        pick = [self.buffer[self.rng.randrange(len(self.buffer))] for _ in range(args.sil_games)]
        got = run_round([pick[w::args.workers] for w in range(args.workers)], "replay", it)
        bad = set()

        def problem(g):
            bad.add(g["key"])
            self.alert(f"saved game {g['key']} no longer replays ({g['problem']}); dropped from the buffer")
        obs, act, ret = replay_data(got, args.gamma, problem)
        if bad:
            self.buffer[:] = [r for r in self.buffer if r["key"] not in bad]
        if not obs:
            return None, {}
        info = {"buffer": len(self.buffer), "buffer_wins": sum(r["won"] for r in self.buffer),
                "buffer_min_return": min(r["return"] for r in self.buffer),
                "replayed_games": len(got) - len(bad), "replayed_steps": len(obs)}
        return (obs, np.array(act), np.array(ret, np.float32)), info
