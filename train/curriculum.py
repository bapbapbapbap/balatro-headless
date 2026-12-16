"""Model v4's backward curriculum: training games that start at the first shop of ante 4, 5 or 6 of a saved game."""

import json
import os
import random
import sys


HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from common import eval_seeds, rand_seed  # noqa: E402


# ---------------- curriculum (model v4; docs/hypotheses.md, 2026-11-09 amendment, change 1) ----------------
# A share of training games start at the first shop of ante 4, 5 or 6 of a saved game, reached by
# replaying that game's moves from its seed (Sim.fast_forward). Starts come from published wins (whole
# routes, replayed until that shop) and from this run's own games (the exact moves up to it).

CURRICULUM_ANTES = (4, 5, 6)


def curriculum_entry(src, rec, ante, acts=None, desc=None):
    """A start: a published win (src 'published', replayed until the shop) or one of this run's games
    (src 'own', its moves up to that shop)."""

    e = {"from": src, "seed": rec["seed"], "back": rec.get("back", "b_red"), "stake": rec.get("stake", 1),
         "challenge": rec.get("challenge"), "ante": ante,
         "acts": list(acts if acts is not None else rec["acts"]), "desc": list(desc if desc is not None else rec["desc"])}
    if src == "published":
        e["until_ante"] = ante
    return e


def published_starts(args, n, banned):
    """n published wins (wins/routes.jsonl) on this run's action list, Red Deck White Stake, no challenge,
    none on a held-out seed, chosen by a fixed RNG: one start per ante each."""
    path = os.path.join(HERE, "..", "wins", "routes.jsonl")
    rs = []
    for line in open(path):
        r = json.loads(line)
        if (r.get("actions") == args.actions and r.get("back", "b_red") == "b_red" and r.get("stake", 1) == 1
                and not r.get("challenge") and r["seed"] not in banned):
            rs.append(r)
    rs.sort(key=lambda r: r["seed"])
    rs = random.Random("curriculum-published").sample(rs, min(n, len(rs)))
    return {a: [curriculum_entry("published", r, a) for r in rs] for a in CURRICULUM_ANTES}


def held_out_seeds():
    """Seeds no curriculum start may come from: the eval 600 and every registered paired-test tag."""
    sys.path.insert(0, os.path.join(HERE, "..", "analysis"))
    from compare_models import TAGS, seed_list
    banned = set(eval_seeds(600))
    for t in TAGS:
        banned |= set(seed_list(t, 2000, rand_seed, set(eval_seeds(600))))
    return banned


class MidRunStarts:
    """The starts training draws from: published ones, fixed at launch, and this run's own (the most recent
    --curriculum-keep per ante). With --curriculum 0 it does nothing."""

    def __init__(self, args, start_it, resumed):
        self.args = args
        self.published = {a: [] for a in CURRICULUM_ANTES}
        self.own = {a: [] for a in CURRICULUM_ANTES}
        self.rng = random.Random(f"curriculum-{args.seed}-{start_it}")
        if args.curriculum > 0:
            self.published = published_starts(args, args.curriculum_published, held_out_seeds())
            for a, v in ((resumed or {}).get("curriculum_own") or {}).items():
                self.own[int(a)] = list(v)
            print(f"curriculum: {args.curriculum:.0%} of training games start at the first shop of ante "
                  f"{'/'.join(map(str, CURRICULUM_ANTES))}, from {len(self.published[CURRICULUM_ANTES[0]])} published wins and "
                  f"this run's games ({sum(len(v) for v in self.own.values())} kept so far)", flush=True)

    def add(self, seeds):
        """Puts --curriculum of the round's games on curriculum starts, in fresh-game slots: an ante drawn
        uniformly among antes with starts, then a start drawn uniformly from that ante's."""
        if self.args.curriculum <= 0:
            return seeds
        n = sum(len(w) for w in seeds)
        want = int(round(n * self.args.curriculum))
        slots = [(w, i) for i in range(max(len(x) for x in seeds)) for w in range(len(seeds))
                 if i < len(seeds[w]) and seeds[w][i] is None]
        for w, i in slots[:want]:
            antes = [a for a in CURRICULUM_ANTES if self.published[a] or self.own[a]]
            if not antes:
                break
            a = self.rng.choice(antes)
            starts = self.published[a] + self.own[a]
            seeds[w][i] = starts[self.rng.randrange(len(starts))]
        return seeds

    def harvest(self, eps):
        """This run's games as curriculum starts: each game's moves up to the first shop of each ante."""
        if self.args.curriculum <= 0:
            return
        for e in eps:
            if e.get("curriculum"):
                continue
            for a, i in (e.get("shop_at") or {}).items():
                self.own[a].append(curriculum_entry("own", e, a, e["acts"][:i], e["desc"][:i]))
                del self.own[a][:-self.args.curriculum_keep]

    def report(self, eps):
        """What the round's curriculum games did and cost, for metrics.jsonl (None when off)."""
        if self.args.curriculum <= 0:
            return None
        cur = [e for e in eps if e.get("curriculum")]
        # the cost: replaying to each start, against all of this round's play time
        t_all = sum(e.get("t_model", 0) + e.get("t_sim", 0) + e.get("t_replay", 0) for e in eps)
        t_rep = sum(e.get("t_replay", 0) for e in eps)
        return {"games": len(cur), "wins": sum(e["progress"]["won"] for e in cur),
                "by_ante": {str(a): sum(e["curriculum"]["ante"] == a for e in cur) for a in CURRICULUM_ANTES},
                "replay_seconds": round(t_rep, 2), "replay_share_of_play": round(t_rep / max(t_all, 1e-9), 4),
                "own_starts": {str(a): len(v) for a, v in self.own.items()}}
