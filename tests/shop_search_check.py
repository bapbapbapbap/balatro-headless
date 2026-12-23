"""The shop search (train/shop_search.py; docs/hypotheses-v7.md, 2026-12-21, the jokerless-search task), on the real game with the
Jokerless specialist:
S1. a search leaves the real game's complete state as it was;
S2. no peeking: with the real game's hidden streams dealt again and its deck reordered, the same choice and the same worths;
S3. it searches only in the shop and in an open pack, never during a hand;
S4. the rule: another move only when its mean gain is above 0 and more than one standard error; with no other move at 3% or more,
    nothing is tried; the worth counts the hardest blind (24 = the ante 8 boss), a win 30;
S5. a game played with the search replays move for move to the same end;
S6. the hardest blind beaten, as the sim counts it, against a count from each step's blind marks and the ante it was played in.

  python3 tests/shop_search_check.py <game source> <weights>
"""
import json
import os
import random
import sys
from argparse import Namespace
from types import SimpleNamespace as NS

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, d) for d in ("train", "harness", "tools")]
SEEDS = ["SHOPSRC1", "SHOPSRC2"]
CH = "c_jokerless_1"
REORDER = r"""
local H = ...
function H.reorder_deck(s) if G.deck and #G.deck.cards > 1 then G.deck:shuffle("test " .. s) end end
"""


def plain(x):
    return json.loads(json.dumps(x))


def main():
    import torch
    torch.set_num_threads(1)
    import diff_check
    import rollout
    from model import make_model
    from rehearse import in_a_copy
    from rewards import REWARDS
    from shop_search import STATES, WIN, ShopSearch, hardest_after
    from sim import Sim, sim_kwargs
    src, weights = sys.argv[1:3]
    fails = []

    def check(name, ok, note=""):
        print(f"{'ok  ' if ok else 'FAIL'} {name}" + (f"  ({note})" if note and not ok else ""), flush=True)
        fails.extend([] if ok else [name])

    ck = torch.load(weights, map_location="cpu", weights_only=False)
    cfg = dict(ck["provenance"]["config"])
    cfg.update(src=src, verify_wins=False, save_games="none", eval_temp=0.0, survive=0, shun_stickers=0, no_skip=0, back="b_challenge",
               stake=1, backs=[], stakes=[], challenges=[CH], challenge_share=1.0, stuck_ends=True, unlock_profile=None,
               lists=None, win_boxes=None)
    args = Namespace(**cfg)
    sim = Sim(src, args.mods, mode=args.actions, enc=args.enc, **sim_kwargs(args))
    sim.env.lua.execute(diff_check.DUMP, sim.H)
    sim.env.lua.execute(REORDER, sim.H)
    model = make_model(args, len(sim.vocab))
    model.load_state_dict(ck["model"])
    model.eval()
    seen = {"tried": 0, "same_state": 0, "again": 0, "same_again": 0, "states": set(), "asked_in_hand": 0, "tried_in_hand": 0}

    class Checked(ShopSearch):
        def choose(self, sim, policy, o, a):
            state, before, k, n, s = sim.H.state_name(), sim.H.state_dump(), len(self.log), self.n, self.seen
            got = ShopSearch.choose(self, sim, policy, o, a)
            seen["asked_in_hand"] += state == "SELECTING_HAND"
            if len(self.log) == k:
                return got
            seen["tried"] += 1
            seen["states"].add(state)
            seen["tried_in_hand"] += state not in STATES
            seen["same_state"] += sim.H.state_dump() == before
            if seen["again"] < 3:
                after = self.log, self.n, self.seen

                def again():
                    sim.H.reorder_deck("another hidden order")
                    sim.H.redeal("another hidden future")
                    self.log, self.n, self.seen = self.log[:k], n, s
                    return [ShopSearch.choose(self, sim, policy, o, a), self.log[k:]]
                other = in_a_copy(again)
                self.log, self.n, self.seen = after
                seen["again"] += 1
                seen["same_again"] += other == plain([got, self.log[k:]])
            return got

    def play(seed, chooser):
        args.chooser = chooser
        return rollout.play_games(sim, model, REWARDS[args.reward], random.Random(0), args, 0,
                                  (model.state_dict(), [seed], "eval", 0, 0), set())[0]

    eps = [play(s, Checked(futures=2, horizon="boss")) for s in SEEDS]
    t = seen["tried"]
    check(f"S1 {t} searches leave the real game's complete state as it was", t >= 3 and seen["same_state"] == t, str(seen))
    check(f"S2 with the hidden streams dealt again and the deck reordered, the same choices and worths ({seen['again']} searched again)",
          seen["again"] >= 1 and seen["same_again"] == seen["again"], str(seen))
    check(f"S3 searches only in the shop and in open packs (tried in {sorted(seen['states'])}; asked {seen['asked_in_hand']} times during"
          " a hand)", seen["tried_in_hand"] == 0 and seen["asked_in_hand"] > 0 and seen["states"] <= set(STATES), str(seen))
    again = [sim.replay(e["seed"], e["back"], e["stake"], e["acts"], e["desc"], e["challenge"]) for e in eps]
    check("S5 the games played with the search replay move for move to the same end",
          all(not p and f == e["final"] for (_, _, f, p), e in zip(again, eps)), str([p for *_, p in again]))

    # S4: the rule, with the futures' worths given
    class Told(ShopSearch):
        def __init__(self, table, probs):
            super().__init__(futures=4)
            self.table, self.p = table, probs
            self.start("t")

        def worth(self, sim, policy, text, seed):
            return self.table[text][int(seed.rsplit("-", 1)[1])]
    texts = ["end_shop", "buy 1", "buy 2"]
    stub = NS(H=NS(state_name=lambda: "SHOP", action_desc=lambda i: texts[i - 1], redeal=lambda s: None), progress={"ante": 2})
    pol = NS(probs=None)

    def pick(table, probs):
        s = Told(table, probs)
        pol.probs = lambda o: probs
        return s.choose(stub, pol, {"act": [0, 0, 0]}, 0), s.log
    base = [4, 5, 4, 5]
    rows = [({"buy 1": [5, 6, 5, 6], "buy 2": [4, 5, 4, 5]}, [0.6, 0.3, 0.1], 1),       # +1 every time: taken
            ({"buy 1": [4, 8, 4, 5], "buy 2": [4, 5, 4, 5]}, [0.6, 0.3, 0.1], 0),       # +0.75, standard error 0.75: kept
            ({"buy 1": [5, 6, 5, 6], "buy 2": [6, 7, 6, 7]}, [0.6, 0.3, 0.1], 2),       # the larger gain
            ({"buy 1": [9, 9, 9, 9], "buy 2": [9, 9, 9, 9]}, [0.98, 0.01, 0.01], 0),    # no other move at 3%: nothing tried
            ({"buy 1": [3, 4, 3, 4], "buy 2": [4, 5, 4, 5]}, [0.6, 0.3, 0.1], 0)]       # worse or equal: kept
    got = [pick({"end_shop": base, **t}, p) for t, p, _ in rows]
    check("S4 another move only when its mean gain is above 0 and more than one standard error; the larger gain; nothing tried "
          "without another move at 3%", [g for g, _ in got] == [w for *_, w in rows] and not got[3][1] and all(g[1] for g in got[:3]),
          str([g for g, _ in got]))
    check("S4 the worth: the ante 8 boss is 24, Small of ante 1 is 1, a win 30",
          hardest_after(8, "Boss") == 24 and hardest_after(1, "Small") == 1 and hardest_after(3, "Big") == 8 and WIN == 30)

    # S6: the sim's count against one from the blind marks, step by step
    args.chooser = None
    policy = rollout.Policy(sim, model, args)
    ok, games = True, 0
    for seed in SEEDS + ["SHOPSRC3", "SHOPSRC4"]:
        o, done, mine, marks = sim.reset(seed, "b_challenge", 1, CH), False, 0, {}
        while not done and sim.steps < 2000:
            ante = sim.progress["ante"]
            _, p, done = sim.step(policy(o))
            now = dict(zip(("Small", "Big", "Boss"), sim.H.blind_marks()))
            for k, v in now.items():
                if v == "Defeated" and marks.get(k) != "Defeated":
                    mine = max(mine, hardest_after(ante, k))
            marks = now
            ok &= p["hardest"] == mine
            if not done:
                o = sim.observe()
        games += 1
    check(f"S6 the hardest blind beaten, step by step in {games} games, is the count from the blind marks", ok)
    print("ALL PASS" if not fails else f"FAILED: {', '.join(fails)}")
    raise SystemExit(1 if fails else 0)


if __name__ == "__main__":
    main()
