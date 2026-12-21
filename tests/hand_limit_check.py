"""A hand bigger than 24 cards (docs/hypotheses-v7.md, 2026-12-21, the unlock-rehearsal memory crash), in the action set and encoding
the saves are played with (ordered-capped, encoding 4, and the Sim options of the weights given: add7 scores every play):
1. a game given 30 cards in hand builds its legal moves and its observation with the Lua heap under 400 MB, and offers exactly the plays
   and discards of the sets of 1 to 5 of the first 24 cards (before the fix the copy building them died at LuaJIT's ceiling, as unl-001's
   rehearsal copy did);
2. hands of 8 (a new game's) to 24 cards are offered every set of 1 to 5 cards, to play and to discard, as before the fix;
3. a card the game forces into the selection (The Cerulean Bell) is offered wherever it sits: at position 27 of 30, every play and
   discard holds it, with the sets of 0 to 4 of the first 24 beside it;
4. a play from the limited list is made and the game goes on.

  python3 tests/hand_limit_check.py <game source> <weights>
"""
import os
import sys
import time
from math import comb

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, d) for d in ("train", "harness")]
LIMIT, HEAP_KB = 24, 400 * 1024

GROW = """function(n)
  G.hand.config.card_limit = n
  while #G.hand.cards < n and #G.deck.cards > 0 do
    local c = G.deck.cards[#G.deck.cards]
    G.deck:remove_card(c)
    G.hand:emplace(c)
  end
  return #G.hand.cards
end"""
# distinct card sets offered to play and to discard, and the highest hand position in any of them
COUNT = """function(H)
  local plays, discards, seen, top = 0, 0, {}, 0
  for _, a in ipairs(H.legal_actions()) do
    if a.type == "play" or a.type == "discard" then
      local key = a.type .. table.concat(a.cards, ",")
      for _, i in ipairs(a.cards) do if i > top then top = i end end
      if not seen[key] then
        seen[key] = true
        if a.type == "play" then plays = plays + 1 else discards = discards + 1 end
      end
    end
  end
  return plays, discards, top
end"""


def sets(n):
    return sum(comb(n, k) for k in range(1, 6))


def main():
    import torch
    from argparse import Namespace
    from rehearse import in_a_copy
    from sim import Sim, sim_kwargs
    src, weights = sys.argv[1:3]
    cfg = dict(torch.load(weights, map_location="cpu", weights_only=False)["provenance"]["config"])
    kw = sim_kwargs(Namespace(**cfg))
    kw.update(unlock_profile=None, sticker_profile=None)
    fails = []

    def check(name, ok, note=""):
        print(f"{'ok  ' if ok else 'FAIL'} {name}" + (f"  ({note})" if note and not ok else ""), flush=True)
        fails.extend([] if ok else [name])

    sim = Sim(src, mode=cfg["actions"], enc=cfg["enc"], **kw)
    print(f"Sim: {cfg['actions']}, encoding {cfg['enc']}, {kw}", flush=True)

    def to_hand(seed):
        """A new White Red Deck game at its first hand; returns the moves made."""
        sim.reset(seed, "b_red", 1)
        o = sim.observe()
        i = next(k for k in range(len(o["act"])) if sim.H.action_desc(k + 1) == "select_blind")
        sim.step(i)
        return [i]

    def grown(n):
        held = sim.env.lua.eval(GROW)(n)
        sim.env.lua.execute('collectgarbage("collect")')
        return held

    def thirty():
        held = grown(30)
        # the heap at its highest while the moves are built: sampled every 100,000 Lua instructions (compiled code calls no hook)
        sim.env.lua.execute("""jit.off(); jit.flush(); HEADLESS_PEAK = 0
          debug.sethook(function() local k = collectgarbage("count"); if k > HEADLESS_PEAK then HEADLESS_PEAK = k end end, "", 100000)""")
        t = time.time()
        o = sim.observe()
        secs = round(time.time() - t, 1)
        sim.env.lua.execute("debug.sethook()")
        heap = max(float(sim.env.lua.eval("HEADLESS_PEAK")), float(sim.env.lua.eval('collectgarbage("count")')))
        plays, discards, top = sim.env.lua.eval(COUNT)(sim.H)
        return {"held": held, "peak_kb": round(heap), "plays": plays, "discards": discards, "top": top, "acts": len(o["act"]), "seconds": secs}

    to_hand("HANDLIM1")
    try:
        got = in_a_copy(thirty)
    except RuntimeError as e:
        got = {"died": str(e)}
    want = sets(LIMIT)
    check(f"30 cards in hand: the moves and observation are built, the heap at most {HEAP_KB // 1024} MB, the plays and discards of the first "
          f"{LIMIT} cards ({want:,} each)",
          got.get("held") == 30 and got.get("peak_kb", 1e12) < HEAP_KB and got.get("plays") == want and got.get("discards") == want
          and got.get("top") == LIMIT, str(got))
    print(f"     {got}", flush=True)

    for n in (8, 12, 20, LIMIT):
        to_hand(f"HANDLIM{n}")
        held = grown(n)
        sim.observe()
        plays, discards, top = sim.env.lua.eval(COUNT)(sim.H)
        check(f"{n} cards in hand: every set of 1 to 5 to play and to discard ({sets(n):,} each), as before",
              held == n and plays == discards == sets(n) and top == n, f"held {held}, plays {plays}, discards {discards}, top {top}")

    to_hand("HANDLIM3")
    grown(30)
    sim.env.lua.execute("G.hand.cards[27].ability.forced_selection = true")
    sim.observe()
    plays, discards, top = sim.env.lua.eval(COUNT)(sim.H)
    every = sim.env.lua.eval("""function(H)
      for _, a in ipairs(H.legal_actions()) do
        if a.type == "play" or a.type == "discard" then
          local has = false
          for _, i in ipairs(a.cards) do if i == 27 then has = true end end
          if not has then return false end
        end
      end
      return true
    end""")(sim.H)
    want = sum(comb(LIMIT, k) for k in range(0, 5))
    check(f"a forced card at position 27 of 30: in every play and discard, {want:,} of each", every and plays == discards == want and top == 27,
          f"plays {plays}, discards {discards}, top {top}, all hold it {every}")

    # a play from the limited list, then the game goes on
    to_hand("HANDLIM2")
    grown(30)
    o = sim.observe()
    k = next(i for i in range(len(o["act"])) if sim.H.action_desc(i + 1).startswith("play "))
    _, _, done = sim.step(k)
    after = len(sim.observe()["act"])
    check("a play from a 30-card hand is made and the game goes on", not done and after > 0, f"done {done}, {after} moves after")
    print("ALL PASS" if not fails else f"FAILED: {', '.join(fails)}")
    raise SystemExit(1 if fails else 0)


if __name__ == "__main__":
    main()
