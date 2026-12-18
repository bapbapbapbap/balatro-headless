"""The unlock search (roadmap step 5; docs/hypotheses-v7.md, 2026-12-18 10:15 sections). Search at play time, no training: each
part is a chooser that rollout.play_games asks at every decision of an eval game (`args.chooser`), and that returns the policy's
move or a better one. A chooser only reads the real game; whatever it tries happens in copies of this process (rehearse.in_a_copy).

    FeatCheck()              part 2: at a hand, a play or discard that the game's own check says unlocks a joker
    Chain([c1, c2, ...])     several choosers on one game, each asked in turn
"""
import os

HARNESS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "harness")


def load_lua(sim):
    """harness/unlock_search.lua on this sim (once)."""
    if sim.H.feat_moves is None:
        with open(os.path.join(HARNESS, "unlock_search.lua")) as f:
            sim.env.lua.execute(f.read(), sim.H)


def lines(text):
    return [x.split() for x in filter(None, str(text or "").split("\n"))]


class FeatCheck:
    """Part 2. At every hand decision: if an offered play or discard fires an unlock (the game's own check_for_unlock against a copy
    of its lock list, unlock_search.lua H.feat_moves), take it: the policy's own move if it is one, else the one it ranks
    highest. Otherwise the policy's move stands."""
    name = "feats"

    def __init__(self):
        self.log = []

    def start(self, run):
        self.log = []

    def choose(self, sim, policy, o, a):
        load_lua(sim)
        hits = {int(i) - 1: key for i, key in lines(sim.H.feat_moves())}
        if not hits:
            return a
        pick = a if a in hits else next(i for i in policy.ranked(o) if i in hits)
        self.log.append({"move": sim.H.action_desc(pick + 1), "unlocks": hits[pick], "policy_move": pick == a})
        return pick


class Chain:
    """Several choosers on one game: each is asked in turn with the move the one before it chose. Its log is each one's, by name."""

    def __init__(self, choosers):
        self.choosers = [c for c in choosers if c is not None]

    def start(self, run):
        for c in self.choosers:
            c.start(run)

    def choose(self, sim, policy, o, a):
        for c in self.choosers:
            a = c.choose(sim, policy, o, a)
        return a

    def after_win(self, sim, policy):
        """True: the run goes on in Endless Mode (a chooser with after_win decides; the first that does)."""
        for c in self.choosers:
            if hasattr(c, "after_win"):
                return c.after_win(sim, policy)
        return False

    @property
    def log(self):
        return {getattr(c, "name", type(c).__name__): c.log for c in self.choosers}


# ---------------- part 3: rehearsing choices for unlocks ----------------

SKIP_STATES = ("BLIND_SELECT",)
PACK_STATES = ("TAROT_PACK", "PLANET_PACK", "SPECTRAL_PACK", "STANDARD_PACK", "BUFFOON_PACK", "SMODS_BOOSTER_OPENED")
FUTURES, KEEP, CAP, EPS = 4, 3, 400, 1e-9


def locked(sim):
    return set(str(sim.H.locked_joker_keys()).split())


class UnlockRehearser:
    """Part 3 (docs/hypotheses-v7.md, 2026-12-18 10:15, part 3). At the Small and Big Blind (play or skip), in an open pack (each pick,
    or Skip), with a Tarot held (each use, once per decision point) and at a win (stop, or go on in Endless Mode): a screen first,
    each choice's move made in a copy and worth read at once; if one differs from the policy's move, each of the best choices is
    played out by the policy in copies with re-dealt random streams, to the end of the ante. Worth: jokers unlocked, plus the progress
    of every joker still locked (H.unlock_worth; a run that ended keeps only the discoveries)."""
    name = "unlocks"

    def __init__(self, futures=FUTURES, keep=KEEP, cap=CAP, tag="unlock-rehearsal"):
        self.futures, self.keep, self.cap, self.tag = futures, keep, cap, tag
        self.run, self.n, self.log, self.tarot_seen = None, 0, [], set()

    def start(self, run):
        self.run, self.n, self.log, self.tarot_seen = run, 0, [], set()

    def _lua(self, sim):
        load_lua(sim)
        if sim.H.redeal is None:
            from rehearse import LUA
            sim.env.lua.execute(LUA, sim.H)

    # ---------------- the choices at this decision ----------------

    def options(self, sim, o, a):
        """[move text] to weigh against each other here (the policy's own move among them), or [] for none."""
        st = sim.H.state_name()

        def desc():
            return [sim.H.action_desc(i + 1) for i in range(len(o["act"]))]
        if st in SKIP_STATES:
            d = desc()
            return [x for x in d if x in ("select_blind", "skip_blind")] if "skip_blind" in d else []
        if st in PACK_STATES:
            return [x for x in desc() if x.split()[0] in ("pick", "skip_pack")]
        uses = lines(sim.H.tarot_uses())
        if uses:
            key = str(sim.H.decision_key())
            if key in self.tarot_seen:
                return []
            self.tarot_seen.add(key)
            d = desc()
            return [d[a]] + [d[int(i) - 1] for i, _ in uses if d[int(i) - 1] != d[a]]
        return []

    # ---------------- a choice, played out in a copy ----------------

    def worth(self, sim, moves, seed, horizon):
        """What `moves` then the policy to the horizon are worth, in one copy with re-dealt streams. horizon: None = right after the
        moves; else the ante whose start ends it. None: a move isn't offered."""
        from rehearse import Rehearser, in_a_copy
        policy = self.policy

        def play():
            sim.H.redeal(seed)
            before = locked(sim)
            o, done = sim.observe(), False
            for text in moves:
                if text == "endless":
                    sim.go_endless()
                else:
                    i = Rehearser.find(sim, o, text)
                    if i is None:
                        return None
                    _, _, done = sim.step(i)
                if done:
                    break
                o = sim.observe()
            n = 0
            while horizon is not None and not done and n < self.cap and len(o["act"]) and int(sim.H.ante_now()) < horizon:
                _, _, done = sim.step(policy(o))
                n += 1
                if not done:
                    o = sim.observe()
            return len(before - locked(sim)) + float(sim.H.unlock_worth(not done))
        return in_a_copy(play)

    def mean(self, sim, moves, stage, horizon, n):
        got = []
        for k in range(n):
            v = self.worth(sim, moves, f"{self.tag}-{self.run}-{self.n}-{stage}-{k}", horizon)
            if v is None:
                return None
            got.append(v)
        return sum(got) / len(got)

    def weigh(self, sim, choices, mine, horizon, at):
        """The best of `choices` (lists of moves; `mine` is the policy's), or `mine` when none is better. Logged."""
        self.n += 1
        now = {i: self.mean(sim, m, "screen", None, 1) for i, m in enumerate(choices)}
        now = {i: v for i, v in now.items() if v is not None}
        if mine not in now or all(abs(v - now[mine]) <= EPS for v in now.values()):
            return mine
        best = sorted((i for i in now if i != mine), key=lambda i: (-now[i], i))[:self.keep]
        full = {i: self.mean(sim, choices[i], "future", horizon, self.futures) for i in [mine] + best}
        full = {i: v for i, v in full.items() if v is not None}
        pick = max(full, key=lambda i: (full[i] - (EPS if i != mine else 0), -i))
        self.log.append({"at": at, "ante": int(sim.H.ante_now()), "mine": " ".join(choices[mine]),
                         "worth": {" ".join(choices[i]): round(v, 4) for i, v in full.items()}, "pick": " ".join(choices[pick])})
        return pick

    # ---------------- the chooser ----------------

    def choose(self, sim, policy, o, a):
        self._lua(sim)
        if not locked(sim):
            return a
        opts = self.options(sim, o, a)
        mine_text = sim.H.action_desc(a + 1)
        if len(opts) < 2 or mine_text not in opts:
            return a
        self.policy = policy
        ante = int(sim.H.ante_now())
        horizon = ante + 1
        k = self.weigh(sim, [[t] for t in opts], opts.index(mine_text), horizon, sim.H.state_name())
        from rehearse import Rehearser
        i = Rehearser.find(sim, o, opts[k])
        return a if i is None else i

    def after_win(self, sim, policy):
        """At a win: go on in Endless Mode if playing on to the end of the next ante is worth more than stopping."""
        self._lua(sim)
        if not locked(sim):
            return False
        self.policy = policy
        stop = float(sim.H.unlock_worth(False))         # stopping ends the run: only what outlives it counts
        self.n += 1
        go = self.mean(sim, ["endless"], "endless", int(sim.H.ante_now()) + 1, self.futures)
        self.log.append({"at": "win", "ante": int(sim.H.ante_now()), "worth": {"stop": round(stop, 4), "endless": round(go or 0, 4)},
                         "pick": "endless" if go is not None and go > stop + EPS else "stop"})
        return self.log[-1]["pick"] == "endless"


# ---------------- part 4: rehearsing a sale in the last boss ----------------

BOSS_FUTURES, BOSS_MOVES, GOLD = 20, 400, 8


class BossSells:
    """Part 4 (docs/hypotheses-v7.md, 2026-12-18 10:15, part 4). In the ante 8 Boss Blind of a Gold run, when the policy sells a joker
    that still needs its sticker: the sale against keeping it (the policy's best move that doesn't sell it, and no sale of it for the
    rest of the boss), each played out by the policy to the end of the run in 20 copies with re-dealt streams. Worth: new stickers held
    at the win, 0 on a loss. A tie goes to the sale."""
    name = "boss_sells"

    def __init__(self, needs, futures=BOSS_FUTURES, tag="boss-sell"):
        self.needs, self.futures, self.tag = needs, futures, tag
        self.run, self.n, self.log, self.kept = None, 0, [], set()

    def start(self, run):
        self.run, self.n, self.log, self.kept = run, 0, [], set()

    @staticmethod
    def sold(sim, a, held):
        """The joker key move `a` sells, or None."""
        d = str(sim.H.action_desc(a + 1)).split()
        return held[int(d[1]) - 1] if d[0] == "sell_joker" else None

    @staticmethod
    def instead(sim, policy, o, keep, held):
        """The policy's highest-ranked move that sells none of `keep`."""
        return next(i for i in policy.ranked(o) if BossSells.sold(sim, i, held) not in keep)

    def worth(self, sim, policy, first, keep, needs, seed):
        from rehearse import in_a_copy

        def play():
            sim.H.redeal(seed)
            o, done, n = sim.observe(), False, 0
            a = first
            while not done and n < BOSS_MOVES and len(o["act"]):
                if n:
                    a = policy(o)
                    if keep and sim.H.in_last_boss():
                        held = sim.env.jokers_held()
                        if self.sold(sim, a, held) in keep:
                            a = self.instead(sim, policy, o, keep, held)
                _, _, done = sim.step(a)
                n += 1
                if sim.H.game_won:
                    break
                if not done:
                    o = sim.observe()
            return len(set(sim.env.jokers_held()) & needs) if sim.H.game_won else 0
        return in_a_copy(play)

    def choose(self, sim, policy, o, a):
        if sim.stake != GOLD:
            return a
        load_lua(sim)
        if not sim.H.in_last_boss():
            return a
        held = sim.env.jokers_held()
        key = self.sold(sim, a, held)
        if key is None:
            return a
        if key in self.kept:                     # keep was chosen for it in this boss: the rule holds
            return self.instead(sim, policy, o, self.kept, held)
        needs = set(self.needs())
        if key not in needs:
            return a
        from rehearse import LUA
        if sim.H.redeal is None:
            sim.env.lua.execute(LUA, sim.H)
        self.n += 1
        alt = self.instead(sim, policy, o, {key}, held)
        seeds = [f"{self.tag}-{self.run}-{self.n}-{k}" for k in range(self.futures)]
        sell = sum(self.worth(sim, policy, a, set(), needs, s) for s in seeds) / self.futures
        keep = sum(self.worth(sim, policy, alt, {key}, needs, s) for s in seeds) / self.futures
        pick = "keep" if keep > sell else "sell"
        self.log.append({"joker": key, "sell": round(sell, 3), "keep": round(keep, 3), "pick": pick,
                         "instead": sim.H.action_desc(alt + 1)})
        if pick == "keep":
            self.kept.add(key)
            return alt
        return a
