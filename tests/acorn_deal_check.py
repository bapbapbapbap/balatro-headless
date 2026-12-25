"""Dealt worlds show what a face-down joker shows (the acorn-deal task, 2026-12-25; docs/hypotheses-cplusplus.md). A face-down joker still shows
its sell button and price (Card:highlight builds the buttons with no facing check, card.lua ~4587; the button is off for an eternal joker,
Card:can_sell_card, card.lua 1640), so harness/view.lua H.deal deals each face-down joker only among the face-down slots showing the same.

A1. judged-001 (tests/fixtures/acorn_deal_judged001.json: the profile after its 126 runs and run 127's 282 moves, all replayed): ante 8, Amber Acorn
    has turned its 3 jokers over (view_hidden "0 3"). Every one of 300 dealt worlds offers exactly the real game's sell moves (sell_joker 1 and 3;
    the eternal Blueprint in slot 2 has none). Before the fix 2 of 3 dealt worlds offered the sell of slot 2, which the judge refused.
A2. At every decision of that run with 2+ jokers held, the jokers turned face down (as Amber Acorn does, blind.lua 190): each of 20 dealt worlds
    offers the same move list as the real game, ignoring the play and discard variants of face-down hand cards (tools/cplus3_judge.py moves_now).
    It bites: some of those states show 2+ different sell buttons, and the deal still moves jokers where several show the same.

    python3 tests/acorn_deal_check.py <game source>
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, d) for d in ("train", "harness", "tools")]
FIXTURE = os.path.join(ROOT, "tests", "fixtures", "acorn_deal_judged001.json")
A1_DEALS, A2_DEALS = 300, 20

TEST_LUA = r"""
local H = ...
-- every joker turned face down, as Amber Acorn does (blind.lua 190)
function H.acorn_down()
  for _, c in ipairs(G.jokers.cards) do c.facing, c.sprite_facing = "back", "back" end
  return #G.jokers.cards
end
-- the jokers in slot order, by identity
function H.acorn_order()
  local out = {}
  for _, c in ipairs(G.jokers.cards) do out[#out + 1] = c.sort_id end
  return table.concat(out, " ")
end
-- how many different sell buttons the face-down jokers show
function H.acorn_buttons()
  local seen, n = {}, 0
  for _, c in ipairs(G.jokers.cards) do
    if c.facing == "back" then
      local key = tostring(c.ability.eternal and true or false) .. " " .. tostring(c.sell_cost)
      if not seen[key] then seen[key] = true; n = n + 1 end
    end
  end
  return n
end
"""


def base(text):
    return text.split(" lead ", 1)[0].split(" src ", 1)[0]


def main():
    from rehearse import in_a_copy
    from saves import before_run, set_moves
    from sim import Sim
    src = sys.argv[1]
    fails = []

    def check(name, ok, note=""):
        print(f"{'ok  ' if ok else 'FAIL'} {name}" + (f"  ({note})" if note and not ok else ""), flush=True)
        fails.extend([] if ok else [name])

    with open(FIXTURE) as f:
        fx = json.load(f)
    run = fx["run"]
    sim = Sim(src, fast=True, mode=run["actions"], enc=run["enc"], save_mode=True)
    sim.env.put_kept(fx["kept"])
    sim.env.lua.execute(TEST_LUA, sim.H)
    H = sim.H

    def texts():
        n = int(H.view_actions())
        return str(H.view_action_texts()).split("\n") if n else []

    def moves():
        out = []
        for t in texts():
            if base(t) not in out:
                out.append(base(t))
        return out

    def dealt(name, read):
        H.deal(name)
        try:
            return read()
        finally:
            H.undeal()

    def a2():
        """In a copy: the jokers turned face down; (states checked, worlds the same, buttons shown, deals that moved a joker)."""
        H.acorn_down()
        H.view_note()
        real, order = moves(), str(H.acorn_order())
        same, moved = 0, 0
        for k in range(A2_DEALS):
            got = dealt(f"acorn-a2-{sim.steps}-{k}", lambda: (moves(), str(H.acorn_order())))
            same += got[0] == real
            moved += got[1] != order
        return {"same": same, "buttons": int(H.acorn_buttons()), "moved": moved}

    before_run(sim, run)
    set_moves(sim, run["endless_set"], run["continue_set"])
    sim.reset(run["seed"], run["back"], run["stake"], run["challenge"])
    seen = {"states": 0, "worlds": 0, "same": 0, "split": 0, "moved": 0}
    replayed = True
    for k, (a, d) in enumerate(zip(run["acts"], run["desc"])):
        H.view_note()
        offered = texts()
        if a >= len(offered) or offered[a] != d:
            replayed = False
            print(f"run 127 move {k + 1}: saved {d!r}, offered {offered[a] if a < len(offered) else None!r}", flush=True)
            break
        if len(str(H.view_jokers()).split()) >= 2 or int(str(H.view_hidden()).split()[1]) >= 2:
            r = in_a_copy(a2)
            seen["states"] += 1
            seen["worlds"] += A2_DEALS
            seen["same"] += r["same"]
            seen["split"] += r["buttons"] >= 2
            seen["moved"] += r["moved"]
        sim.step(a)
    check(f"A1: judged-001's run 127 replays its {len(run['acts'])} moves", replayed)
    H.view_note()
    real = [t for t in texts() if t.startswith("sell_joker")]
    hidden = str(H.view_hidden())
    check(f"A1: the stopped state: 3 jokers face down ({hidden}), the real game's sells {real}", hidden == "0 3" and real == fx["real_sells"])
    sells = {}
    for k in range(A1_DEALS):
        got = " ".join(dealt(f"acorn-a1-{k}", lambda: [t for t in texts() if t.startswith("sell_joker")]))
        sells[got] = sells.get(got, 0) + 1
    check(f"A1: every one of {A1_DEALS} dealt worlds offers the real sells (sell sets dealt: {sells})", sells == {" ".join(real): A1_DEALS})
    check(f"A2: jokers turned face down at {seen['states']} decisions: every dealt world offers the real game's moves "
          f"({seen['same']} of {seen['worlds']})", seen["states"] >= 50 and seen["same"] == seen["worlds"])
    check(f"A2 bites: {seen['split']} of those states show 2+ different sell buttons; {seen['moved']} deals moved a joker",
          seen["split"] >= 10 and seen["moved"] >= 1)
    print("ALL PASS" if not fails else f"FAILED: {', '.join(fails)}")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
