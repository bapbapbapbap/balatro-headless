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
