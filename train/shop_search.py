"""The shop search (docs/hypotheses-v7.md, 2026-12-21, the jokerless-search task): search at play time, no training. A chooser beside
the others (`args.chooser`, asked by rollout.play_games at every decision of an eval game; tools/eval_ladder.py --search shop,
tools/play_save.py --challenge-search).

In the shop and in an open pack (never during a hand), the policy's own move and up to 2 others it gives at least 3% are each played,
then the policy plays on, in copies of this process (rehearse.in_a_copy) whose random streams and deck are dealt again from made-up
seeds (rehearse.LUA H.redeal); the same 8 seeds for every choice of one decision. A future is worth the hardest blind it beat,
3 x (ante - 1) + 1, 2 or 3 for Small, Big and Boss (sim progress "hardest"), or 30 for a win. Another move is taken only when its
mean gain over the policy's move is above 0 and more than one standard error of the paired differences.

    s = ShopSearch(horizon="end")      # "end": each copy plays to the end of the run; "boss": to the end of the next ante's boss,
                                       # plus phi_build / 10
    a = s.choose(sim, policy, o, a)    # policy: rollout.Policy (policy(o), policy.probs(o))

Scored by unlocks (docs/hypotheses-v7.md, 2026-12-22, the cplus3-finish task; tools/play_save.py --unlock-shop):
ShopSearch(horizon="boss", value="unlocks", states=("SHOP",)) keeps the choices, futures and rule, and takes the unlock search's worth
instead: jokers unlocked in the copy, plus H.unlock_worth where the copy stopped (a run that was lost keeps only its discoveries; at
the win Endless Mode is still open, so it counts as going on). In an open pack the unlock search decides alone, so this one leaves packs.

The real game is only read here; everything tried happens in a copy that is thrown away.
"""
import math

from unlock_search import PACK_STATES, load_lua, locked

STATES = ("SHOP",) + PACK_STATES
CHOICES, FLOOR, FUTURES, CAP, WIN = 3, 0.03, 8, 1500, 30.0
HORIZONS = ("end", "boss")
VALUES = {"hardest": "shop_search", "unlocks": "shop_unlocks"}      # what a future is worth, and the search's name in a run's record


def hardest_after(ante, blind):
    """The hardest-blind count of beating `blind` (Small, Big, Boss) of `ante`: 24 is the ante 8 boss."""
    return 3 * (int(ante) - 1) + {"Small": 1, "Big": 2, "Boss": 3}[blind]


class ShopSearch:
    def __init__(self, choices=CHOICES, floor=FLOOR, futures=FUTURES, horizon="end", cap=CAP, tag="shop-search", value="hardest",
                 states=STATES):
        if horizon not in HORIZONS or value not in VALUES:
            raise ValueError(f"horizon: one of {HORIZONS}; value: one of {tuple(VALUES)}")
        self.value, self.states, self.name = value, states, VALUES[value]
        self.choices, self.floor, self.futures, self.horizon, self.cap, self.tag = choices, floor, futures, horizon, cap, tag
        self.start(None)

    def start(self, run):
        """A new run: run names it, so its made-up futures are its own and the same every time."""
        self.run, self.n, self.seen, self.log = run, 0, 0, []

    def _lua(self, sim):
        if sim.H.redeal is None:
            from rehearse import LUA
            sim.env.lua.execute(LUA, sim.H)
        if self.value == "unlocks":
            load_lua(sim)

    # ---------------- one choice, played out in a copy ----------------

    def worth(self, sim, policy, text, seed):
        """What playing `text` now, then the policy, is worth in one future. None: the move isn't offered."""
        from rehearse import Rehearser, in_a_copy
        horizon, cap, unlocks = self.horizon, self.cap, self.value == "unlocks"

        def play():
            sim.H.redeal(seed)
            sim.build_phi = False           # phi_build is read once at the end, if at all
            before = locked(sim) if unlocks else None
            o = sim.observe()
            i = Rehearser.find(sim, o, text)
            if i is None:
                return None
            stop = hardest_after(sim.progress["ante"] + 1, "Boss")       # the boss of the next ante
            n, done = 0, False
            while True:
                _, p, done = sim.step(i)
                n += 1
                # in Endless Mode game_won stays true from the win on: there only the run's end (done) stops an unlock copy
                if done or (sim.H.game_won and not unlocks) or n >= cap or (horizon == "boss" and p["hardest"] >= stop):
                    break
                o = sim.observe()
                if not len(o["act"]):
                    break
                i = policy(o)
            if unlocks:
                going = not done or bool(sim.H.game_won and not sim.H.endless_entered)
                return len(before - locked(sim)) + float(sim.H.unlock_worth(going))
            if sim.H.game_won:
                return WIN
            v = float(p["hardest"])
            if horizon == "boss" and not done:
                if not sim.phi_loaded:
                    raise RuntimeError("the boss horizon adds phi_build: this sim has no build_phi.lua")
                v += float(sim.H.build_power()[0]) / 10
            return v
        return in_a_copy(play)

    # ---------------- the chooser ----------------

    def choose(self, sim, policy, o, a):
        """The move for this decision: the policy's own, except where the search found a better one."""
        state = sim.H.state_name()
        if state not in self.states:
            return a
        self.seen += 1
        p = policy.probs(o)
        others = [i for i in sorted(range(len(p)), key=lambda i: (-p[i], i)) if i != a and p[i] >= self.floor][:self.choices - 1]
        if not others:
            return a
        self._lua(sim)
        if self.value == "unlocks" and not locked(sim):
            return a
        self.n += 1
        texts = [str(sim.H.action_desc(i + 1)) for i in [a] + others]
        seeds = [f"{self.tag}-{self.run}-{self.n}-{k}" for k in range(self.futures)]
        base = [self.worth(sim, policy, texts[0], s) for s in seeds]
        worth, pick, best = {texts[0]: sum(base) / len(base)}, a, 0.0
        for i, t in zip(others, texts[1:]):
            got = [self.worth(sim, policy, t, s) for s in seeds]
            if None in got:
                continue
            d = [x - y for x, y in zip(got, base)]
            mu = sum(d) / len(d)
            se = math.sqrt(sum((x - mu) ** 2 for x in d) / (len(d) - 1) / len(d)) if len(d) > 1 else float("inf")
            worth[t] = sum(got) / len(got)
            if mu > 0 and mu > se and mu > best:
                pick, best = i, mu
        self.log.append({"state": state, "ante": int(sim.progress["ante"]), "from": texts[0], "to": str(sim.H.action_desc(pick + 1)),
                         "p": {t: round(float(p[i]), 4) for i, t in zip([a] + others, texts)},
                         "worth": {t: round(v, 4) for t, v in worth.items()}})
        return pick

    def summary(self):
        """For a game's record: decisions in the shop or a pack, decisions tried, moves changed, and the log."""
        return {"horizon": self.horizon, "seen": self.seen, "tried": len(self.log),
                "changed": sum(x["from"] != x["to"] for x in self.log), "log": self.log}
