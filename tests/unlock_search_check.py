"""The unlock search (train/unlock_search.py; docs/hypotheses-v7.md, 2026-12-18 10:15 sections), on the real game:
F1. the feat check leaves the game's complete state as it was;
F2. a hand built to hold the cards (five Jacks, a Royal Flush, four 7 of Clubs, five Gold Cards) gets the move found, and that move,
    played in the real game, unlocks the joker; F3. with no such cards, no move is changed;
U1. rehearsing choices for unlocks leaves the real game's complete state as it was; U2. with the real game's hidden streams dealt
    again and its deck reordered, the same choices and worths; U3. a skip is chosen while a win-in-few-rounds joker is locked, and nothing is rehearsed once no joker is locked;
U4. Endless Mode pressed at the win matches Endless Mode set from the start, frame for frame; U5. a run played with the unlock search
    (Endless chosen at the win included) replays move for move on a new profile from its record;
B1. rehearsing a sale in the last boss leaves the state as it was, and with the hidden streams dealt again and the deck reordered
    chooses the same, with the same worths;
B2. a sale of a joker that has its sticker, outside the last boss or below Gold changes nothing; B3. once keep is chosen the joker isn't
    sold in that boss; B4. Gold runs played with both rehearsals replay move for move.

  python3 tests/unlock_search_check.py <game source> <weights>
"""
import json
import os
import random
import sys
from argparse import Namespace

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, d) for d in ("train", "harness", "tools")]

# test-only: the first cards of the hand made into these (rank, suit, enhancement); the game's own Card:set_base / set_ability
PLANTS = {
    "j_hit_the_road": ("discard", [("J", "S"), ("J", "H"), ("J", "C"), ("J", "D"), ("J", "S")]),
    "j_brainstorm": ("discard", [("T", "H"), ("J", "H"), ("Q", "H"), ("K", "H"), ("A", "H")]),
    "j_seeing_double": ("play", [("7", "C"), ("7", "C"), ("7", "C"), ("7", "C")]),
    "j_ticket": ("play", [("2", "S", "m_gold"), ("5", "H", "m_gold"), ("9", "C", "m_gold"), ("K", "D", "m_gold"), ("3", "S", "m_gold")]),
}
# test-only: the deck put in another order, as another hidden future may have it (2026-12-21)
REORDER = r"""
local H = ...
function H.reorder_deck(s) if G.deck and #G.deck.cards > 1 then G.deck:shuffle("test " .. s) end end
"""


def plain(x):
    return json.loads(json.dumps(x))


PLANT = r"""
local H = ...
function H.plant_hand(spec)
  for i, s in ipairs(spec) do
    local c = G.hand.cards[i]
    c:set_base(G.P_CARDS[s[2] .. "_" .. s[1]])
    if s[3] then c:set_ability(G.P_CENTERS[s[3]], nil, true) end
  end
end
"""


def main():
    import torch
    torch.set_num_threads(1)
    import diff_check
    from model import make_model
    from rollout import Policy
    from sim import Sim, sim_kwargs
    from unlock_search import FeatCheck, load_lua
    src, weights = sys.argv[1:3]
    fails = []

    def check(name, ok, note=""):
        print(f"{'ok  ' if ok else 'FAIL'} {name}" + (f"  ({note})" if note and not ok else ""), flush=True)
        fails.extend([] if ok else [name])

    ck = torch.load(weights, map_location="cpu", weights_only=False)
    cfg = dict(ck["provenance"]["config"])
    cfg.update(src=src, unlock_profile=None, sticker_profile=None)
    args = Namespace(**cfg)
    sim = Sim(src, args.mods, mode=args.actions, enc=args.enc, save_mode=True, **sim_kwargs(args))
    sim.env.lua.execute(diff_check.DUMP, sim.H)
    sim.env.lua.execute(PLANT, sim.H)
    model = make_model(args, len(sim.vocab))
    model.load_state_dict(ck["model"])
    model.eval()
    policy = Policy(sim, model, args)
    G = sim.env.lua.globals().G

    def to_hand(seed):
        o = sim.reset(seed, "b_red", 1)
        while sim.H.state_name() != "SELECTING_HAND":
            sim.step(policy(o))
            o = sim.observe()
        return o

    # F3 and F1: an ordinary hand; nothing found, nothing changed
    feats = FeatCheck()
    load_lua(sim)
    unchanged, kept = True, True
    for seed in ("FEAT0001", "FEAT0002", "FEAT0003"):
        o = to_hand(seed)
        for _ in range(6):
            if sim.H.state_name() != "SELECTING_HAND":
                break
            before = sim.H.state_dump()
            a = policy(o)
            b = feats.choose(sim, policy, o, a)
            unchanged &= sim.H.state_dump() == before
            kept &= a == b
            _, _, done = sim.step(b)
            if done:
                break
            o = sim.observe()
    check("F1 the check leaves the game's complete state as it was", unchanged)
    check("F3 with no such cards in hand, the policy's move stands", kept and not feats.log)

    # F2: built hands
    for key, (kind, spec) in PLANTS.items():
        o = to_hand("FEATPLNT")
        sim.H.plant_hand(sim.env.lua.table_from([sim.env.lua.table_from(list(s)) for s in spec]))
        o = sim.observe()
        before = sim.H.state_dump()
        feats = FeatCheck()
        a = feats.choose(sim, policy, o, policy(o))
        same = sim.H.state_dump() == before
        found = feats.log[-1] if feats.log else None
        ok = bool(found) and found["unlocks"] == key and found["move"].split()[0] == kind
        locked = G.P_CENTERS[key].unlocked is False
        sim.step(a)
        check(f"F2 {key}: the {kind} is found ({found and found['move']}), the state is untouched, and in the real game it unlocks",
              ok and same and locked and G.P_CENTERS[key].unlocked is True,
              f"found {found}, same state {same}, locked before {locked}, after {G.P_CENTERS[key].unlocked}")
    part3(src, args, model, check)
    part4(src, args, model, check)
    print("ALL PASS" if not fails else f"FAILED: {', '.join(fails)}")
    sys.exit(1 if fails else 0)


def run_args(args, **kw):
    a = Namespace(**vars(args))
    a.__dict__.update(verify_wins=False, save_games="none", eval_temp=0.0, survive=0, shun_stickers=0, no_skip=0, backs=[], stakes=[],
                      challenges=[], stuck_ends=True, chooser=None, **kw)
    return a


def play(sim, model, a, seed):
    import rollout
    from rewards import REWARDS
    return rollout.play_games(sim, model, REWARDS[a.reward], random.Random(0), a, 0, (model.state_dict(), [seed], "eval", 0, 0), set())[0]


def part3(src, args, model, check):
    import diff_check
    import saves
    from rehearse import in_a_copy
    from rollout import Policy
    from sim import Sim, sim_kwargs
    from unlock_search import UnlockRehearser

    def new():
        s = Sim(src, args.mods, mode=args.actions, enc=args.enc, save_mode=True, **sim_kwargs(args))
        s.env.lua.execute(diff_check.DUMP, s.H)
        s.env.lua.execute(REORDER, s.H)
        return s
    seen = {"n": 0, "same_state": 0, "same_choice": 0, "picks": []}

    class Checked(UnlockRehearser):
        def weigh(self, sim, choices, mine, horizon, at):
            def again():
                # another hidden future: the streams and the deck's order (2026-12-21: a copy could draw the real hidden cards)
                sim.H.reorder_deck("another hidden order")
                sim.H.redeal("another hidden future")
                k = len(self.log)
                return [UnlockRehearser.weigh(self, sim, choices, mine, horizon, at), self.log[k:]]
            before, n, log = sim.H.state_dump(), self.n, list(self.log)
            got = UnlockRehearser.weigh(self, sim, choices, mine, horizon, at)
            after = self.n, list(self.log)
            self.n, self.log = n, log
            seen["same_choice"] += in_a_copy(again) == plain([got, after[1][len(log):]])     # the same choice, and every worth
            self.n, self.log = after
            seen["n"] += 1
            seen["same_state"] += sim.H.state_dump() == before
            seen["picks"].append(" ".join(choices[got]))
            return got

    # U4: Endless pressed at the win = Endless from the start
    a = run_args(args, back="b_red", stake=1)
    sim = new()
    policy = Policy(sim, model, a)
    won = None
    for seed in ("ENDLSS01", "ENDLSS02", "ENDLSS03", "ENDLSS04"):
        o, done = sim.reset(seed, "b_red", 1), False
        while not done and sim.steps < 3000:
            _, _, done = sim.step(policy(o))
            if not done:
                o = sim.observe()
        if sim.H.game_won:
            won = seed
            break
    if won is None:
        check("U4 a won run to press Endless Mode in", False)
    else:
        sim.go_endless()
        for _ in range(60):
            o = sim.observe()
            if not len(o["act"]):
                break
            _, _, done = sim.step(policy(o))
            if done:
                break
        acts, desc, end = list(sim.route), list(sim.desc), sim.H.state_dump()
        b = new()
        b.env.endless = True
        b.reset(won, "b_red", 1)
        ok = True
        for i, d in zip(acts, desc):
            b.observe()
            ok &= str(b.H.action_desc(i + 1)) == d
            b.step(i)
        check(f"U4 Endless Mode pressed at the win ({won}) matches Endless Mode from the start, {len(acts)} moves",
              ok and b.H.state_dump() == end)

    # U1-U3, U5: a run with the unlock search on a new save; then the same run replayed on another new save from its record
    sim = new()
    a.chooser = Checked(futures=1, keep=1)
    played = []
    for seed in ("UNLKSRC1", "UNLKSRC2"):
        ep = play(sim, model, a, seed)
        played.append({"seed": ep["seed"], "back": ep["back"], "stake": ep["stake"], "acts": ep["acts"], "desc": ep["desc"],
                       "final": ep["final"], "n": ep["n"], "progress": ep["progress"], "endless": bool(sim.H.endless_entered),
                       "actions": args.actions, "enc": args.enc})
        if ep["progress"]["won"]:
            break
    n = seen["n"]
    check(f"U1 {n} rehearsals leave the real game's complete state as it was", n >= 3 and seen["same_state"] == n, str(seen))
    check("U2 with the hidden streams dealt again and the deck reordered, the same choices and worths", seen["same_choice"] == n,
          str(seen))
    check("U3 a skip is chosen while Merry Andy and Wee Joker are locked", "skip_blind" in seen["picks"], str(seen["picks"][:20]))
    other = new()
    problems = [(i, saves.replay_run(other, r)) for i, r in enumerate(played, 1)]
    problems = [x for x in problems if x[1]]
    check(f"U5 the runs ({', '.join(('won' if r['progress']['won'] else 'lost') + (' in Endless' if r['endless'] else '') for r in played)})"
          " replay move for move, in order, on a new save", not problems, str(problems[:2]))
    G = sim.env.lua.globals().G
    for k in sim.env.joker_keys():
        G.P_CENTERS[k].unlocked = True
    a.chooser = UnlockRehearser(futures=1, keep=1)
    ep = play(sim, model, a, "UNLKSRC3")
    check("U3 with no joker locked, nothing is rehearsed", not a.chooser.log, str(a.chooser.log[:2]))


def part4(src, args, model, check):
    import diff_check
    from rehearse import in_a_copy
    from rollout import Policy
    from sim import Sim, sim_kwargs
    from unlock_search import BossSells, Chain, load_lua
    from rehearse import Rehearser
    sim = Sim(src, args.mods, mode=args.actions, enc=args.enc, **sim_kwargs(args))
    sim.env.lua.execute(diff_check.DUMP, sim.H)
    sim.env.lua.execute(REORDER, sim.H)
    a = run_args(args, back="b_blue", stake=8)
    policy = Policy(sim, model, a)
    load_lua(sim)
    everything = set(sim.env.joker_keys())
    found = None
    for seed in ("P15GGBHW", "1GGBXA2I", "GVMW37YB"):          # tests/rehearse_check.py's: each reaches the last shop
        o, done = sim.reset(seed, "b_blue", 8), False
        while not done and sim.steps < 3000 and not sim.H.in_last_boss():
            _, _, done = sim.step(policy(o))
            if not done:
                o = sim.observe()
        sells = [i for i in range(len(o["act"])) if str(sim.H.action_desc(i + 1)).startswith("sell_joker")] if not done else []
        if sells:
            found = (seed, o, sells[0])
            break
    if found is None:
        check("B1 a last boss with a joker to sell", False)
        return
    seed, o, sell = found
    b = BossSells(lambda: everything, futures=6)
    b.start("t")
    before = sim.H.state_dump()
    got = b.choose(sim, policy, o, sell)
    same = sim.H.state_dump() == before

    def again():
        sim.H.reorder_deck("another hidden order")      # the deck too (2026-12-21): in the boss every draw is from it
        sim.H.redeal("another hidden future")
        c = BossSells(lambda: everything, futures=6)
        c.start("t")
        return [c.choose(sim, policy, o, sell), c.log]
    other = in_a_copy(again)
    check(f"B1 {seed}: the sale rehearsed ({b.log[-1] if b.log else None}); state as it was; the same choice and worths with the "
          "streams dealt again and the deck reordered", bool(b.log) and same and other == plain([got, b.log]), str(other))
    held = sim.env.jokers_held()
    key = BossSells.sold(sim, sell, held)
    none = BossSells(lambda: everything - {key})
    none.start("t")
    sim.stake = 1
    low = BossSells(lambda: everything).choose(sim, policy, o, sell)
    sim.stake = 8
    check("B2 a joker with its sticker, or a run below Gold: the sale stands", none.choose(sim, policy, o, sell) == sell and low == sell
          and not none.log)
    b.kept.add(key)
    check("B3 once keep is chosen, the joker isn't sold in that boss", BossSells.sold(sim, b.choose(sim, policy, o, sell), held) != key)
    eps, again = [], []
    for s in ("P15GGBHW", "1GGBXA2I"):
        a.chooser = Chain([Rehearser(lambda: everything, screen=2, confirm=3, keep=2, rerolls=0), BossSells(lambda: everything, futures=4)])
        e = play(sim, model, a, s)
        eps.append(e)
        again.append(sim.replay(e["seed"], e["back"], e["stake"], e["acts"], e["desc"]))
    check("B4 Gold runs with both rehearsals replay move for move", all(not p and f == e["final"] for (_, _, f, p), e in zip(again, eps)),
          str([p for *_, p in again]))


if __name__ == "__main__":
    main()
