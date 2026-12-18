"""The unlock search (train/unlock_search.py; docs/hypotheses-v7.md, 2026-12-18 10:15 sections), on the real game:
F1. the feat check leaves the game's complete state as it was;
F2. a hand built to hold the cards (five Jacks, a Royal Flush, four 7 of Clubs, five Gold Cards) gets the move found, and that move,
    played in the real game, unlocks the joker; F3. with no such cards, no move is changed;

  python3 tests/unlock_search_check.py <game source> <weights>
"""
import os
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
    print("ALL PASS" if not fails else f"FAILED: {', '.join(fails)}")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
