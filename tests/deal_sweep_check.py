"""Every dealt world offers the player's move list (the deal-sweep task, 2026-12-25; docs/hypotheses-cplusplus.md). A slot keeps what is shown on
it: harness/view.lua H.deal deals the unseen pool to its slots, and a hand slot keeps its forced selection (Cerulean Bell, blind.lua 584) and its
highlight, as it keeps its facing. And the agent never names a move the player isn't offered (train/rollout.py Decision.open masks by base form).

D1. judged-002 (tests/fixtures/deal_sweep_judged002.json: the profile after its 1629 runs and run 1630's 258 moves, all replayed): ante 8, Cerulean
    Bell, 2 cards drawn face down (view_hidden "2 0"), the face-down card in slot 3 forced and highlighted. The real game offers only plays and
    discards holding card 3. Every one of 300 dealt worlds offers the real move list (by base form) with slot 3 forced; undeal puts the real game
    back exactly. Before the fix 295 of 300 worlds offered another list, and the agent sent 'play 2,8', which the judge refused.
D2. The decision, on that state with a deal that loses the forced selection (main's bug, put back on purpose) and a model that wants plays without
    card 3: the move chosen and every move ranked are on the player's list, and close maps it. Without the mask the same decision picks a move the
    player isn't offered (the check bites).

    python3 tests/deal_sweep_check.py <game source>
"""
import json
import os
import sys
import types

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, d) for d in ("train", "harness", "tools")]
FIXTURE = os.path.join(ROOT, "tests", "fixtures", "deal_sweep_judged002.json")
DEALS, SAMPLES = 300, 8

TEST_LUA = r"""
local H = ...
-- the hand as the real game holds it: each card's identity, facing, forced selection and highlight, the hand's highlighted list, and the order of
-- the draw pile and the discards
function H.sweep_print()
  local out = {}
  for _, area in ipairs({ G.hand, G.deck, G.discard }) do
    local t = {}
    for _, c in ipairs(area.cards) do
      t[#t + 1] = c.sort_id .. ":" .. tostring(c.facing) .. ":" .. tostring(c.ability.forced_selection and true or false) .. ":" ..
                  tostring(c.highlighted and true or false) .. ":" .. tostring(c.ability.wheel_flipped and true or false)
    end
    out[#out + 1] = table.concat(t, " ")
  end
  local hl = {}
  for _, c in ipairs(G.hand.highlighted) do hl[#hl + 1] = c.sort_id end
  out[#out + 1] = table.concat(hl, " ")
  return table.concat(out, " | ")
end
-- the hand slots that are forced, and the hand's highlighted slots (from the highlighted list)
function H.sweep_forced()
  local f, h, at = {}, {}, {}
  for i, c in ipairs(G.hand.cards) do at[c] = i; if c.ability.forced_selection then f[#f + 1] = i end end
  for _, c in ipairs(G.hand.highlighted) do h[#h + 1] = at[c] or 0 end
  table.sort(h)
  return table.concat(f, ",") .. " " .. table.concat(h, ",")
end
function H.sweep_blind() return G.GAME.blind and G.GAME.blind.config and G.GAME.blind.config.blind and G.GAME.blind.config.blind.key or "" end
-- main's deal, put back for D2: the forced selection and highlight stay on the card objects wherever they were dealt
function H.sweep_bug(on)
  if on then
    H._fixed_deal = H._fixed_deal or H.deal
    H.deal = function(name)
      H._fixed_deal(name)
      for _, c in ipairs(G.hand.cards) do
        if c.facing == "back" and c.ability.wheel_flipped then c.ability.forced_selection = nil; c.highlighted = false end
      end
      local hl = {}
      for _, c in ipairs(G.hand.cards) do if c.highlighted then hl[#hl + 1] = c end end
      G.hand.highlighted = hl
    end
  elseif H._fixed_deal then
    H.deal = H._fixed_deal
  end
end
"""


def base(text):
    return text.split(" lead ", 1)[0].split(" src ", 1)[0]


def main():
    import torch
    import rollout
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

    def bases():
        return sorted({base(t) for t in texts()})

    before_run(sim, run)
    set_moves(sim, run["endless_set"], run["continue_set"])
    sim.reset(run["seed"], run["back"], run["stake"], run["challenge"])
    replayed = True
    for k, (a, d) in enumerate(zip(run["acts"], run["desc"])):
        offered = texts()
        if a >= len(offered) or offered[a] != d:
            replayed = False
            print(f"run 1630 move {k + 1}: saved {d!r}, offered {offered[a] if a < len(offered) else None!r}", flush=True)
            break
        sim.step(a)
    check(f"D1: judged-002's run 1630 replays its {len(run['acts'])} moves", replayed)

    H.view_note()
    real, hidden, forced, blind = bases(), str(H.view_hidden()), str(H.sweep_forced()), str(H.sweep_blind())
    holds3 = all("3" in t.split()[1].split(",") for t in real if t.split()[0] in ("play", "discard"))
    check(f"D1: the stopped state: {blind}, hidden {hidden}, forced and highlighted slots {forced!r}, every play and discard holds card 3, "
          f"'{fx['refused']}' not offered", blind == "bl_final_bell" and hidden == "2 0" and forced == "3 3" and holds3
          and fx["refused"] not in real)
    before = str(H.sweep_print())
    same, forced_ok, lists = 0, 0, {}
    for k in range(DEALS):
        H.deal(f"sweep-d1-{k}")
        try:
            got = bases()
            forced_ok += str(H.sweep_forced()) == forced
        finally:
            H.undeal()
        same += got == real
        if got != real:
            key = f"{len(got)} moves"
            lists[key] = lists.get(key, 0) + 1
    check(f"D1: every one of {DEALS} dealt worlds offers the real move list ({same} of {DEALS}; other lists: {lists})", same == DEALS)
    check(f"D1: slot 3 forced and highlighted in every dealt world ({forced_ok} of {DEALS})", forced_ok == DEALS)
    after = str(H.sweep_print())
    check("D1: undeal puts the real game back exactly (hand, draw pile, discards, highlighted list)", before == after and bases() == real)

    # D2: the decision's mask
    want = {}

    class Model:
        """Wants a play without card 3 (what the dealt world offered on main), else anything."""
        def __call__(self, *a):
            ts = str(H.view_action_texts()).split("\n")
            s = [5.0 if t.startswith("play ") and "3" not in t.split()[1].split(",") else 0.01 * i for i, t in enumerate(ts)]
            want["n"] = len(ts)
            return torch.tensor([s]), torch.tensor([0.0])

    args = types.SimpleNamespace(phase_split=False)
    sim.fair = True
    H.sweep_bug(True)
    real_set = set(real)
    try:
        dec = rollout.Decision(sim, Model(), args, "sweep-d2", SAMPLES)
        try:
            o, _, _ = dec.open()
            a = dec(o)
            text = str(H.action_desc(a + 1))
            ranked = [str(H.action_desc(i + 1)) for i in dec.ranked(o)]
            probs = dec.probs(o)
            off = [base(str(H.action_desc(i + 1))) for i, p in enumerate(probs) if p > 0 and base(str(H.action_desc(i + 1))) not in real_set]
            idx = dec.close(a)
        except BaseException:
            dec.abandon()
            raise
        mapped = texts()[idx] if idx is not None else None
        check(f"D2: with main's deal, the decision picks '{text}', on the player's list; every ranked move is ({len(ranked)}), none off it has a "
              f"probability ({len(off)})", base(text) in real_set and all(base(t) in real_set for t in ranked) and not off and bool(ranked))
        check(f"D2: close maps it to the real game's '{mapped}'", mapped is not None and base(mapped) == base(text))

        bare = rollout.Decision(sim, Model(), args, "sweep-d2", SAMPLES)
        bare.real_bases = lambda: None
        try:
            o, _, _ = bare.open()
            unmasked = str(H.action_desc(bare(o) + 1))
        finally:
            bare.abandon()
        check(f"D2 bites: without the mask the same decision picks '{unmasked}', which the player isn't offered", base(unmasked) not in real_set)
    finally:
        H.sweep_bug(False)
        sim.fair = False
    check("D2: the real game is back after the decisions", str(H.sweep_print()) == before and not H.dealt)
    print("ALL PASS" if not fails else f"FAILED: {', '.join(fails)}")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
