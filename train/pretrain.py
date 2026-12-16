"""What a fresh run can do before reinforcement learning: behavior cloning on saved games (--bc) and imitation of a teacher
(--imitate, train/imitate.py), and the agreement with that teacher measured at every eval."""
import json
import os
import random
import shutil
import time

import numpy as np
import torch

from common import collate, same_config
from pool import Stop
from selfimitation import replay_data


def saved_routes(args):
    routes = []
    for path in args.bc:
        for line in open(path):
            if not line.strip():
                continue
            try:
                r = json.loads(line)
            except json.JSONDecodeError:
                continue                      # a file still being written can end mid-line
            if (r.get("actions", "subsets") != args.actions or r.get("enc", 1) != args.enc
                    or not same_config(r, args)):
                continue
            routes.append({"key": f"bc-{len(routes)}", "seed": r["seed"], "acts": r["acts"], "desc": r["desc"],
                           "final": r["final"]})
    return routes


def clone(t):
    """Behavior cloning: replays the --bc games into exact training data (observation, the move
    that was made, the reward) and trains the policy to make that move (cross-entropy) and the
    critic to predict the game's actual discounted return. Runs before RL on a fresh model. t: the Trainer."""
    args, model, opt, device, alert = t.args, t.model, t.opt, t.device, t.run.alert
    routes = saved_routes(args)
    if not routes:
        alert("behavior cloning: no usable games in --bc; skipped")
        return
    chunk = args.bc_chunk or 4 * args.workers
    total = int(len(routes) * args.bc_epochs)
    rng = random.Random(f"bc-{args.seed}")
    order = []
    while len(order) < total:
        o = list(range(len(routes)))
        rng.shuffle(o)
        order += o
    order = order[:total]
    alert(f"behavior cloning: {len(routes):,} games x {args.bc_epochs} epochs = {total:,} game replays")
    model.train()
    done, t0, stats = 0, time.time(), {"loss": 0.0, "acc": 0.0, "v": 0.0, "n": 0}
    for c in range(0, total, chunk):
        if t.stop_requested:
            raise Stop(t.stop_requested[0])
        pick = [routes[i] for i in order[c:c + chunk]]
        got = t.run_round([pick[w::args.workers] for w in range(args.workers)], "replay", -1)
        obs, act, ret = replay_data(got, args.gamma, lambda g: alert(
            f"behavior cloning: game {g['key']} didn't replay ({g['problem']}); skipped"))
        idx = np.argsort([len(o["act"]) for o in obs])
        batches = [idx[i:i + args.minibatch] for i in range(0, len(idx), args.minibatch)]
        rng.shuffle(batches)
        for b in batches:
            batch = collate([obs[i] for i in b], device)
            logits, value = model(*batch)
            a = torch.tensor([act[i] for i in b], device=device)
            R = torch.tensor([ret[i] for i in b], device=device)
            ce = torch.nn.functional.cross_entropy(logits, a)
            v_loss = 0.5 * (value - R).pow(2).mean()
            loss = ce + args.vf * v_loss
            opt.zero_grad()
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), args.grad_clip)
            opt.step()
            with torch.no_grad():
                stats["loss"] += ce.item(); stats["v"] += v_loss.item(); stats["n"] += 1
                stats["acc"] += (logits.argmax(-1) == a).float().mean().item()
        done += len(pick)
        if stats["n"] and (c // chunk) % 10 == 0:
            n = stats["n"]
            print(f"[bc] {done:,}/{total:,} games  move loss {stats['loss'] / n:.3f}  "
                  f"same move as saved {stats['acc'] / n:.1%}  value loss {stats['v'] / n:.2f}  "
                  f"{(time.time() - t0) / 60:.1f} min", flush=True)
            t.run.write_metrics({"bc": {"games": done, "ce": stats["loss"] / n, "acc": stats["acc"] / n,
                                        "v_loss": stats["v"] / n}})
            t.write_health(status="running: behavior cloning", bc_games=done, bc_total=total)
            stats = {"loss": 0.0, "acc": 0.0, "v": 0.0, "n": 0}
    model.eval()
    t.save(-1, "bc")
    alert(f"behavior cloning done: {total:,} game replays in {(time.time() - t0) / 60:.1f} min; saved bc.pt")


def imitate(t):
    """Model v6, stage 1 (train/imitate.py): passes over the teacher's games, keeping the weights with the lowest
    held-out move loss; the agreement set is fixed in the run folder for every later eval. t: the Trainer."""
    from imitate import train_imitation

    def log(line, metric=None, health=None):
        print(line, flush=True)
        if metric:
            t.run.write_metrics(metric)
        if health:
            t.write_health(status="running: imitation", **health)
    try:
        summary = train_imitation(t.model, t.args, t.device, t.run.out, log, t.why_stop)
    except KeyboardInterrupt as e:
        raise Stop(str(e) or "interrupted during imitation")
    k = summary["kept"]
    t.run.alert(f"imitation done: kept pass {k['pass']} (held-out move loss {k['heldout_ce']:.3f}, agreement "
                f"{k['agreement']:.1%}) of {len(summary['passes'])}; {summary['train_games']:,} games trained on, "
                f"{summary['held_out_games']:,} held out")
    t.save(-1, "imitate_ckpt")


class Agreement:
    """Top-1 agreement with the teacher on the run's fixed agreement set (v6)."""

    def __init__(self, args, run):
        self.args, self.run, self.decisions = args, run, None

    def measure(self, model, device):
        """The agreement as eval metrics, or {} for a run without a teacher."""
        args, ref = self.args, self.run.path("agreement_set.json")
        teacher = args.imitate or args.agreement_from      # v6g: the set scored without imitation
        if teacher and not os.path.exists(ref) and args.agreement_set:
            shutil.copyfile(args.agreement_set, ref)
        if not teacher or not os.path.exists(ref):
            return {}
        from imitate import decisions_of, score, where
        if self.decisions is None:
            self.decisions = decisions_of(where(teacher), [tuple(r) for r in json.load(open(ref))])
        r = score(model, self.decisions, device, args.minibatch)
        return {"agreement": round(r["agree"], 4), "agreement_table": round(r["agree_table"], 4),
                "agreement_shop": round(r["agree_shop"], 4), "agreement_n": r["n"]}
