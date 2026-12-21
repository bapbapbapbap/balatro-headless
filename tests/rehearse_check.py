"""Rehearsing the last boss (train/rehearse.py; docs/hypotheses-cplusplus.md, algorithm 2), with a real policy on real games:
C1. the real game's complete state is the same before and after a rehearsal;
C2. no peeking: with every hidden random stream of the real game replaced and its deck reordered, the choice and every worth are the
    same; C2d (2026-12-21) the direct test: a copy's pack hands and draws don't follow the deck's real order;
C3. the run, with the moves it chose, replays move for move to the same end;
4.  away from the last shop of a Gold run it changes nothing;
5.  a future that loses is worth 0, and taking a sticker is preferred only when it is worth more than leaving;
6.  the schedule past Completionist+: the sticker deck at Gold, until every unlocked joker has a sticker.

  python3 tests/rehearse_check.py <game source> <weights>
"""
import json
import os
import random
import sys
from argparse import Namespace
from types import SimpleNamespace as NS

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, d) for d in ("train", "harness", "tools")]
SEEDS = ["P15GGBHW", "1GGBXA2I", "GVMW37YB"]        # each reaches the last shop with jokers to take

LOCKED = "j_astronomer j_brainstorm j_hit_the_road j_merry_andy j_onyx_agate j_rough_gem j_seeing_double j_stuntman" \
         " j_ticket j_wee v_antimatter v_illusion v_liquidation".split()      # save cplus2u's locks: the seeds' shops depend on them

# test-only: the cards in hand, as a sorted list; the deck put in another order, as a hidden future may have it
TEST_LUA = r"""
local H = ...
function H.hand_now()
  local t = {}
  for _, c in ipairs(G.hand and G.hand.cards or {}) do t[#t + 1] = c.base.suit:sub(1, 1) .. c.base.value end
  table.sort(t)
  return table.concat(t, " ")
end
function H.reorder_deck(s) if G.deck and #G.deck.cards > 1 then G.deck:shuffle("test " .. s) end end
"""


def plain(x):
    return json.loads(json.dumps(x))


def deck_peek(sim, policy, in_a_copy, packs=5, discards=20):
    """C2d, the direct test of the peek: the real game plays on (the policy, Blue Deck at Gold); at each shop, every pack offered, and at
    each hand, the first discard offered, is played in two copies: one as it is (the real cards) and one with H.redeal. Counts, for packs
    that deal a hand and for discards, how often the copy holds the same cards as the real game. Before 2026-12-21: every time."""
    from rehearse import LUA
    if sim.H.redeal is None:
        sim.env.lua.execute(LUA, sim.H)
    n = {"pack": [0, 0], "discard": [0, 0]}

    def after(i, redeal):
        def f():
            if redeal:
                sim.H.redeal(f"peek-{sim.steps}")
            sim.step(i)
            sim.observe()
            return str(sim.H.hand_now())
        return f
    for seed in SEEDS + ["PEEK0001", "PEEK0002", "PEEK0003"]:
        o, done = sim.reset(seed, "b_blue", 8), False
        while not done and sim.steps < 400 and (n["pack"][0] < packs or n["discard"][0] < discards):
            state = sim.H.state_name()
            for i in range(len(o["act"])):
                kind = str(sim.H.action_desc(i + 1)).split()[0]
                key = "pack" if kind == "open_pack" and state == "SHOP" else "discard" if kind == "discard" else None
                if key is None or n[key][0] >= (packs if key == "pack" else discards):
                    continue
                real = in_a_copy(after(i, False))
                if key == "pack" and not real:          # a pack that deals no hand
                    continue
                n[key][0] += 1
                n[key][1] += in_a_copy(after(i, True)) == real
                if key == "discard":
                    break
            _, _, done = sim.step(policy(o))
            if not done:
                o = sim.observe()
        if n["pack"][0] >= packs and n["discard"][0] >= discards:
            break
    return n


def main():
    import torch
    torch.set_num_threads(1)
    import diff_check
    import rollout
    from model import make_model
    from play_save import next_run
    from rehearse import Rehearser, in_a_copy
    from rewards import REWARDS
    from saves import cplus_run
    from sim import Sim, sim_kwargs
    src, weights = sys.argv[1:3]
    fails = []

    def check(name, ok, note=""):
        print(f"{'ok  ' if ok else 'FAIL'} {name}" + (f"  ({note})" if note and not ok else ""), flush=True)
        fails.extend([] if ok else [name])

    ck = torch.load(weights, map_location="cpu", weights_only=False)
    cfg = dict(ck["provenance"]["config"])
    cfg.update(src=src, verify_wins=False, save_games="none", eval_temp=0.0, survive=0, shun_stickers=0, no_skip=0, back="b_blue",
               stake=8, backs=[], stakes=[], challenges=[], stuck_ends=True, unlock_profile=None, sticker_profile=None)
    args = Namespace(**cfg)
    sim = Sim(src, args.mods, mode=args.actions, enc=args.enc, **sim_kwargs(args))
    sim.env.lua.execute(diff_check.DUMP, sim.H)
    sim.env.set_locked(LOCKED)
    model = make_model(args, len(sim.vocab))
    model.load_state_dict(ck["model"])
    model.eval()
    sim.env.lua.execute(TEST_LUA, sim.H)
    seen = {"shops": 0, "same_state": 0, "same_choice": 0, "moves": []}

    class Checked(Rehearser):
        def decide(self, sim, policy):
            def again():
                # another hidden future: the streams and the deck's order (2026-12-21: a copy could draw the real hidden cards)
                sim.H.reorder_deck("another hidden order")
                sim.H.redeal("another hidden future")
                return [Rehearser.decide(self, sim, policy), self.log[-1]]
            before, acts = sim.H.state_dump(), len(sim.route)
            rolled, log = self.rolled, list(self.log)
            got = Rehearser.decide(self, sim, policy)
            seen["shops"] += 1
            seen["same_state"] += sim.H.state_dump() == before and len(sim.route) == acts
            after = self.rolled, self.log
            self.rolled, self.log = rolled, log
            seen["same_choice"] += in_a_copy(again) == plain([got, after[1][-1]])     # the same choice, and every worth the same
            self.rolled, self.log = after
            seen["moves"] += got
            return got

    def play(seed, chooser, stake=8):
        args.chooser, args.stake = chooser, stake
        return rollout.play_games(sim, model, REWARDS[args.reward], random.Random(0), args, 0, (model.state_dict(), [seed], "eval", 0, 0), set())[0]

    needs = {"j_zany", "j_ice_cream", "j_four_fingers", "j_wrathful_joker"}        # on sale in those shops, held in none of them
    few = dict(screen=3, confirm=6, keep=3)
    eps = [play(s, Checked(lambda: needs, rerolls=r, **few)) for s, r in zip(SEEDS, (0, 1, 0))]
    n = seen["shops"]
    check(f"C1: {n} rehearsals leave the real game's complete state as it was", n >= 3 and seen["same_state"] == n, str(seen))
    check("C2: with the hidden streams replaced and the deck reordered, the same choices and worths", seen["same_choice"] == n, str(seen))
    check("the rehearsals chose to take jokers", any(m.startswith("buy") for m in seen["moves"]), str(seen["moves"]))
    again = [sim.replay(e["seed"], e["back"], e["stake"], e["acts"], e["desc"]) for e in eps]
    check("C3: the runs replay move for move to the same end", all(not p and f == e["final"] for (_, _, f, p), e in zip(again, eps)),
          str([p for *_, p in again]))
    got = deck_peek(sim, rollout.Policy(sim, model, args), in_a_copy)
    check(f"C2d: a copy's cards don't follow the deck's real order: a pack that deals a hand, the same hand in {got['pack'][1]} of "
          f"{got['pack'][0]}; a discard, the same draw in {got['discard'][1]} of {got['discard'][0]}",
          all(t >= m and s <= t // 5 for (t, s), m in zip((got["pack"], got["discard"]), (5, 20))), str(got))

    class Never(Rehearser):
        def decide(self, *_):
            raise AssertionError("rehearsed outside a Gold run")
    check("at White it never rehearses and plays as before", play(SEEDS[0], Never(lambda: needs), 1)["acts"] == play(SEEDS[0], None, 1)["acts"])

    class Told(Rehearser):
        def __init__(self, worth):
            super().__init__(lambda: {"j_x"}, rerolls=0)
            self.worth, self.run = worth, "t"

        def choices(self, *_):
            return [(["buy 1"], {"take": "j_x", "sell": None})]

        def future(self, sim, policy, moves, seed, needs):
            return self.worth[moves[0].split()[0]]
    pick = [Told({"buy": b, "end_shop": e}).decide(None, None) for b, e in ((1, 0), (1, 1), (0, 1), (None, 0))]
    check("more stickers wins; a tie, a worse choice or a move not offered leaves", pick == [["buy 1"], [], [], []], str(pick))

    def stand_in(gold_decks, need, locked):
        decks = ["b_blue", "b_red"]
        return NS(env=NS(save_options=lambda: {"decks": dict.fromkeys(decks, 8)}, deck_keys=lambda: decks, joker_keys=lambda: ["j_a", "j_b"],
                         locked_keys=lambda: {"Joker": locked},
                         progress_record=lambda: {"decks": dict.fromkeys(gold_decks, 8), "jokers": {j: 8 for j in ("j_a", "j_b") if j not in need}}))
    rows = [((["b_blue"], ["j_a"], []), ("b_red", 8)), ((["b_blue", "b_red"], ["j_a"], []), ("b_blue", 8)),
            ((["b_blue", "b_red"], ["j_a"], ["j_a"]), None), ((["b_blue", "b_red"], [], []), None)]
    check("the schedule: the last decks first, then the sticker deck, until no unlocked joker needs one",
          all(next_run(stand_in(*x), (), "b_blue")[0] == want for x, want in rows)
          and next_run(stand_in(["b_blue", "b_red"], ["j_a"], []))[0] is None)
    won = [{"stake": 8, "back": b, "progress": {"won": w}} for b, w in (("b_a", True), ("b_b", False), ("b_a", True), ("b_b", True), ("b_a", True))]
    check("Completionist+ is dated to the last deck's first Gold win", cplus_run(won, 2) == 4 and cplus_run(won, 3) is None)
    print("ALL PASS" if not fails else f"FAILED: {', '.join(fails)}")
    raise SystemExit(1 if fails else 0)


if __name__ == "__main__":
    main()
