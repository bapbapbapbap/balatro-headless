"""The game's own dead end counts as a loss (docs/hypotheses-v7.md 2026-12-16), checked on the game with the five known
routes (tests/fixtures/immolate_dead_ends.jsonl: Immolate on a five-card hand with a Tarot or Spectral Pack open):
1. each route runs whole and ends at its last move, not before, as a loss marked dead_end;
2. it ends there only because no move is left: every earlier state of the pack with an empty hand goes on;
3. a state with no move that isn't this one is not a dead end (the same state with the pack's cards gone, with a card in
   hand, or in the shop), so it is still kept as a fault;
4. with an unlock profile, the potential is 0 at the end, as after any loss.

  python3 tests/dead_end_check.py <game source>
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "train"))
sys.path.insert(0, os.path.join(ROOT, "harness"))
OTHERS = """function(H)
  local none, legal = {}, H.legal_actions
  local hand, pack, state = G.hand.cards, G.pack_cards.cards, G.STATE
  H.legal_actions = function() return none end          -- no move, whatever the state
  local out = { H.dead_end() }
  G.pack_cards.cards = {}; out[2] = H.dead_end(); G.pack_cards.cards = pack
  G.hand.cards = { G.deck.cards[1] }; out[3] = H.dead_end(); G.hand.cards = hand
  G.STATE = G.STATES.SHOP; out[4] = H.dead_end(); G.STATE = state
  H.legal_actions = legal
  return out[1], out[2], out[3], out[4]
end"""


def main():
    from sim import Sim
    fails = []

    def check(name, ok, note=""):
        print(f"{'ok  ' if ok else 'FAIL'} {name}" + (f"  ({note})" if note else ""), flush=True)
        fails.extend([] if ok else [name])

    sims = {}
    for r in map(json.loads, open(os.path.join(ROOT, "tests", "fixtures", "immolate_dead_ends.jsonl"))):
        key = (r["actions"], r["enc"])
        s = sims[key] = sims.get(key) or Sim(sys.argv[1], mode=r["actions"], enc=r["enc"])
        s.reset(r["seed"], r["back"], r["stake"])
        ended, empty, same = None, 0, True
        for i, act in enumerate(r["acts"]):
            _, p, done = s.step(act)
            same &= s.desc[-1] == r["desc"][i]
            if done:
                ended = i + 1
                break
            empty += s.H.state_name() in ("TAROT_PACK", "SPECTRAL_PACK") and s.env.lua.eval("#G.hand.cards == 0")
            s.observe()
        p = s.progress
        check(f"{r['seed']} {r['back']}: a loss at its last move, {empty} empty-hand moves before it went on",
              same and ended == len(r["acts"]) and p.get("dead_end") is True and not p["won"] and empty > 0)
        check("  and only this state is a dead end", tuple(s.env.lua.eval(OTHERS)(s.H)) == (True, False, False, False))
        _, n, _, problems = s.replay(r["seed"], r["back"], r["stake"], r["acts"], r["desc"])
        check("  and the route replays", not problems and n == len(r["acts"]), str(problems[:1]) if problems else "")
    s = next(iter(sims.values()))
    s.unlock_set = ["j_glass"]
    terms = s._unlock_terms(True)
    check("an ended game's unlock potential is 0", terms["phi_unlock"] == 0.0)
    print("ALL PASS" if not fails else f"{len(fails)} FAILED")
    sys.exit(bool(fails))


if __name__ == "__main__":
    main()
