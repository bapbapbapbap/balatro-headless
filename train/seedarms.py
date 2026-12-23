"""Which seeds a training round plays: fresh ones, and lost ones again (--retry), shared out by how often each kind wins."""
import math
import random

ARMS = ["fresh"] + [str(a) for a in range(1, 9)]      # fresh seeds, then lost seeds by the best ante reached


class SeedArms:
    def __init__(self, args, start_it, resumed):
        r = resumed or {}
        self.args = args
        # ante -> {seed: {"attempts", "best_blinds", "first_it"}}
        self.pools = {a: dict(v) for a, v in r.get("retry_pools", {}).items()}
        for a in ARMS[1:]:
            self.pools.setdefault(a, {})
        self.arms = dict(r.get("arms", {}))           # wins and games per arm
        for a in ARMS:
            self.arms.setdefault(a, {"games": 0, "wins": 0})
        self.beaten = set(r.get("beaten_seeds", []))
        self.rng = random.Random(f"arms-{args.seed}-{start_it}")

    def deal(self):
        """Splits this round's games across the arms. Fresh keeps at least --fresh-min; every other
        slot goes to the arm with the highest draw from Beta(1 + wins, prior + losses), among arms
        with seeds waiting. Within an arm, seeds with the fewest attempts go first.
        Returns (seeds per worker, None = a fresh one; {retried seed: its arm})."""
        args, pools = self.args, self.pools
        n = getattr(args, "round_games", 0) or args.workers * args.games_per_worker
        if not args.retry:
            return [[None] * len(range(w, n, args.workers)) for w in range(args.workers)], {}
        floor = int(math.ceil(n * args.fresh_min))
        left = {a: len(pools[a]) for a in ARMS[1:]}
        alloc = {a: 0 for a in ARMS}
        alloc["fresh"] = floor
        for _ in range(n - floor):
            best, bv = "fresh", -1.0
            for a in ARMS:
                if a != "fresh" and alloc[a] >= left[a]:
                    continue
                st = self.arms[a]
                v = self.rng.betavariate(1 + st["wins"], args.arm_prior + st["games"] - st["wins"])
                if v > bv:
                    best, bv = a, v
            alloc[best] += 1
        source = {}
        flat = []
        for a in ARMS[1:]:
            order = sorted(pools[a].items(), key=lambda kv: (kv[1]["attempts"], -kv[1]["best_blinds"]))
            for sd, _ in order[:alloc[a]]:
                flat.append(sd)
                source[sd] = a
        flat += [None] * (n - len(flat))
        return [flat[w::args.workers] for w in range(args.workers)], source

    def entries(self, source):
        """The pools' entries of the retried seeds, as they stand when the round is dealt."""
        return {sd: dict(self.pools[a][sd]) for sd, a in source.items()}

    def settle(self, it, eps, source):
        """Books a round's games: wins and games per arm, beaten seeds, and which lost seeds wait for another try."""
        args, pools, arms = self.args, self.pools, self.arms
        for e in eps:
            sd, p = e["seed"], e["progress"]
            arm = source.get(sd, "fresh")
            e["arm"] = arm
            # this game's attempt on its seed in this run: 1 = first sight (fresh); the pool's "attempts" counts retries
            e["attempt"] = 1 if arm == "fresh" else (e.get("_prev_entry") or {}).get("attempts", 0) + 2
            arms[arm]["games"] += 1
            arms[arm]["wins"] += int(p["won"])
            if arm != "fresh":
                pools[arm].pop(sd, None)
            if p["won"]:
                self.beaten.add(sd)
                continue
            if sd in self.beaten:
                continue
            prev = None if arm == "fresh" else e.get("_prev_entry")
            attempts = (prev or {}).get("attempts", 0) + (0 if arm == "fresh" else 1)
            if arm != "fresh" and attempts >= args.retry_max:
                continue
            # best ante reached so far; a Hieroglyph voucher can end a game at ante 0, kept with ante 1
            a = str(max(int(arm) if arm != "fresh" else 1, min(max(p["ante"], 1), 8)))
            pools[a][sd] = {"attempts": attempts, "best_blinds": max(p["blinds_beaten"], (prev or {}).get("best_blinds", 0)),
                            "first_it": (prev or {}).get("first_it", it)}
            if len(pools[a]) > args.retry_pool:     # full: drop the most-tried, then the oldest
                worst = max(pools[a].items(), key=lambda kv: (kv[1]["attempts"], -kv[1]["first_it"]))[0]
                del pools[a][worst]
