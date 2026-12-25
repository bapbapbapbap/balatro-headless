"""Play reads only the player view (docs/hypotheses-cplusplus.md: the cplus3-bench task's fairness audit, 2026-12-24, and the player-view task's
rule the same day: whatever the view doesn't hold is dealt from the view).

Three real games (Blue Deck: two at Gold, one at White) are played as a save plays them, in fair play: every decision is made in worlds dealt
from the player view (train/rollout.py Decision, harness/view.lua), by add7 and fresh-003's own chooser, Priced (steered, as --gold-steer plays
it), with the copy-making choosers beside it: Rehearser (and its last-shop rule), BossSells, FeatCheck. At decisions along the way the game is
forked twice. One fork is left as it is; in the other, everything a player doesn't see is changed: the real seed and every random stream, the
draw pile's order, which of the unseen cards lie face down in hand (the deck screen's pool dealt to its slots again) and the order of face-down
jokers (among the slots showing the same sell button and price, which a face-down joker still shows). The agent's own randomness (its dealt
worlds and its copies' futures, named by the attempt, the run and the decision) is the same in both.

F1. the decision's observation (sample 1) and its averaged move scores are the same in both forks;
F2. the moves are the same in both forks, move for move, up to the first move after which the forks show different things (a draw, a reroll,
    a pack: the hidden future coming into view);
F3. every copy path's worth, and every move its copies played, is the same in both forks: Rehearser.value at the last shop, BossSells.worth in
    the last boss, ShopSearch.worth at a shop;
F4. Priced's "the run's first Legendary is still to come" (harness/view.lua H.legendary_ahead, from the view's memory) is false exactly when a
    Legendary has been made this run (the game's own used_jokers);
D1. finding A1, now fixed: hand cards turned face down as the game does it (facing and the wheel_flipped mark, cardarea.lua 41), then other cards
    of the unseen pool dealt into those slots: the decision is the same. Its sensitivity: with the view's face-down handling taken out of the
    deal (H.view_hides = false), the same change changes the decision at least once;
D2. finding A3: the jokers turned face down (as Amber Acorn does), all showing the same sell button, and put in another order: the decision is
    the same. (A face-down joker still shows its sell button and price, card.lua 1640, so jokers showing different ones aren't moved.)

  python3 tests/fairness_check.py <game source> <add7 weights>
"""
import hashlib
import json
import os
import sys
import time
from argparse import Namespace

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, d) for d in ("train", "harness", "tools")]
SEED = "P15GGBHW"            # tests/rehearse_check.py: reaches the last shop with jokers to take
GAMES = [(SEED, 8), ("1GGBXA2I", 8), (SEED, 1)]      # Blue Deck: two at Gold (Priced plays), one at White (it reaches the last shop and boss)
LOCKED = "j_astronomer j_brainstorm j_hit_the_road j_merry_andy j_onyx_agate j_rough_gem j_seeing_double j_stuntman" \
         " j_ticket j_wee v_antimatter v_illusion v_liquidation".split()
NEEDS = {"j_zany", "j_ice_cream", "j_four_fingers", "j_wrathful_joker", "j_joker", "j_greedy_joker", "j_jolly", "j_droll"}
QUIET = {"buy", "sell_joker", "sell_consumable", "move_joker"}     # moves that draw nothing and show nothing new
EVERY, AHEAD, SAMPLES, D1_TRIALS, D2_TRIALS, MAX_STEPS = 4, 40, 4, 8, 4, 1500

TEST_LUA = r"""
local H = ...
-- the test's own generator (the game's shuffles reseed math.random)
local function gen(name)
  local s = math.floor(pseudohash("fairness " .. name) * 2147483645) + 1
  return function(n) s = (s * 16807) % 2147483647; return 1 + (s % n) end
end
-- another hidden world, the same screen: the real seed and every random stream replaced, the deck screen's unseen pool dealt to its slots in
-- another order (the draw pile, face-down hand cards, face-down discards; each slot keeps its facing), face-down jokers in another order
function H.other_world(name)
  local rnd = gen(name)
  local pr = G.GAME.pseudorandom
  for k in pairs(pr) do if k ~= "seed" and k ~= "hashed_seed" then pr[k] = pseudohash(k .. name) end end
  pr.seed, pr.hashed_seed = name, pseudohash(name)
  local slots, pool = {}, {}
  for _, area in ipairs({ G.deck, G.hand, G.discard }) do
    for i, c in ipairs(area and area.cards or {}) do
      if area == G.deck or c.ability.wheel_flipped then
        slots[#slots + 1] = { area = area, i = i, facing = c.facing, sprite_facing = c.sprite_facing, wf = c.ability.wheel_flipped }
        pool[#pool + 1] = c
      end
    end
  end
  for i = #pool, 2, -1 do local j = rnd(i); pool[i], pool[j] = pool[j], pool[i] end
  for k, s in ipairs(slots) do
    local c = pool[k]
    s.area.cards[s.i] = c
    c.area, c.facing, c.sprite_facing, c.ability.wheel_flipped = s.area, s.facing, s.sprite_facing, s.wf
  end
  for _, area in ipairs({ G.deck, G.hand, G.discard }) do if area then area:set_ranks() end end
  -- face-down jokers in another order among the slots showing the same sell button (a face-down joker still shows it: card.lua 1640)
  local groups = {}
  for i, c in ipairs(G.jokers.cards) do
    if c.facing == "back" then
      local key = tostring(c.ability.eternal and true or false) .. " " .. tostring(c.sell_cost)
      groups[key] = groups[key] or { at = {}, down = {} }
      local g = groups[key]; g.at[#g.at + 1] = i; g.down[#g.down + 1] = c
    end
  end
  local keys = {}
  for key in pairs(groups) do keys[#keys + 1] = key end
  table.sort(keys)
  for _, key in ipairs(keys) do
    local at, down = groups[key].at, groups[key].down
    for i = #down, 2, -1 do local j = rnd(i); down[i], down[j] = down[j], down[i] end
    for k, i in ipairs(at) do G.jokers.cards[i] = down[k] end
  end
  G.jokers:set_ranks()
end
-- what lies face down, by identity: changes when other_world moved anything a player can't see there
function H.hidden_ids()
  local out = {}
  for _, c in ipairs(G.hand.cards) do if c.facing == "back" then out[#out + 1] = c.sort_id end end
  out[#out + 1] = "|"
  for _, c in ipairs(G.jokers.cards) do if c.facing == "back" then out[#out + 1] = c.sort_id end end
  return table.concat(out, " ")
end
function H.legendary_made()
  for k, v in pairs(G.GAME.used_jokers or {}) do if v and G.P_CENTERS[k] and G.P_CENTERS[k].rarity == 4 then return true end end
  return false
end
-- D1: hand cards turned face down as a flipping boss draws them (cardarea.lua 41: facing and the wheel_flipped mark)
function H.turn_down(positions)
  for _, i in ipairs(positions) do
    local c = G.hand.cards[i]
    if c then c.facing, c.sprite_facing, c.ability.wheel_flipped = "back", "back", true end
  end
end
-- D2: every joker turned face down, as Amber Acorn does (blind.lua 190), each showing the same sell button: none eternal, all at the highest sell
-- price (through extra_value, so Card:set_cost keeps it), so a world can put them in another order with the same screen
function H.jokers_down()
  local top = 0
  for _, c in ipairs(G.jokers.cards) do top = math.max(top, c.sell_cost) end
  for _, c in ipairs(G.jokers.cards) do
    c.facing, c.sprite_facing = "back", "back"
    c.ability.eternal = nil
    c.ability.extra_value = (c.ability.extra_value or 0) + top - c.sell_cost
    c.sell_cost = top
  end
  return #G.jokers.cards
end
"""


def digest(o):
    h = hashlib.sha1()
    for k in sorted(o):
        v = o[k]
        h.update(k.encode())
        h.update(v.tobytes() if hasattr(v, "tobytes") else json.dumps(v, sort_keys=True, default=str).encode())
    return h.hexdigest()[:16]


def main():
    import torch
    torch.set_num_threads(1)
    import rollout
    from model import make_model
    from priced import Priced
    from rehearse import Rehearser, in_a_copy
    from shop_search import ShopSearch
    from sim import Sim, sim_kwargs
    from unlock_search import BossSells, Chain, FeatCheck
    src, weights = sys.argv[1:3]
    fails = []
    t0 = time.time()

    def check(name, ok, note=""):
        print(f"{'ok  ' if ok else 'FAIL'} {name}" + (f"  ({note})" if note and not ok else ""), flush=True)
        fails.extend([] if ok else [name])

    ck = torch.load(weights, map_location="cpu", weights_only=False)
    cfg = dict(ck["provenance"]["config"])
    cfg.update(src=src, verify_wins=False, save_games="none", eval_temp=0.0, survive=0, shun_stickers=0, no_skip=0, back="b_blue",
               stake=8, backs=[], stakes=[], challenges=[], stuck_ends=True, unlock_profile=None, lists=None, win_boxes=None,
               fair=True, view_samples=SAMPLES)
    args = Namespace(**cfg)
    sim = Sim(src, args.mods, mode=args.actions, enc=args.enc, **sim_kwargs(args))
    sim.fair = True
    sim.env.set_locked(LOCKED)
    model = make_model(args, len(sim.vocab))
    model.load_state_dict(ck["model"])
    model.eval()
    sim.env.lua.execute(TEST_LUA, sim.H)
    # every copy a chooser makes also hands back the moves it played, so F3 compares what the copies did, not only their (coarse) worths
    import rehearse
    traces = []

    def traced(fn):
        def g():
            n0 = len(sim.desc)
            return {"r": fn(), "t": list(sim.desc[n0:])}
        got = in_a_copy(g)
        traces.append(got["t"])
        return got["r"]
    rehearse.in_a_copy = traced
    policy = rollout.Policy(sim, model, args)
    few = dict(screen=1, confirm=2, keep=1, rerolls=1)
    parts = [FeatCheck(), Priced(lambda: frozenset(NEEDS), "b_blue", lambda: True, steered=True),
             Rehearser(lambda: NEEDS, few=10, **few), BossSells(lambda: NEEDS, futures=2)]
    chain = Chain(parts)
    seen = {"probes": 0, "obs_same": 0, "moves": 0, "moves_same": 0, "worths": {}, "worths_same": {}, "hidden_probes": 0,
            "d1": 0, "d1_same": 0, "d1_moved": 0, "d1_open_changed": 0, "d2": 0, "d2_same": 0, "d2_moved": 0}

    def decide():
        """One fair decision, as train/rollout.py makes it at temperature 0: (digest of sample 1's observation and the averaged scores, the move
        played in the real game as text, its index there), or None with no move."""
        dec = rollout.Decision(sim, model, args, f"view-{args.agent_run}-{sim.steps}", SAMPLES)
        o, _, _ = dec.open()
        if not len(o["act"]):
            dec.close(None)
            return None
        a = chain.choose(sim, dec, o, int(dec.score.argmax()))
        d = digest(dict(o, score=dec.score.numpy()))
        real = dec.close(a)
        return d, str(sim.H.action_desc(real + 1)), real

    def ahead(other):
        """In a fork: the bot's (decision digest, move) for up to AHEAD moves, in another hidden world if other."""
        def f():
            if other:
                sim.H.other_world("another real world")
            out = []
            for _ in range(AHEAD):
                if sim.H.game_won:
                    break
                r = decide()
                if r is None:
                    break
                out.append([r[0], r[1]])
                _, _, done = sim.step(r[2])
                if done or r[1].split()[0] not in QUIET:
                    break           # a move that can bring hidden things into view: the forks may differ from here, by design
            return out
        return f

    def worths(state):
        """In a fork, in a world dealt from the view (as a decision reads it), for each copy path that can be asked here and hasn't been twice:
        [its worth, a digest of the moves its copies played]."""
        out, want = {}, {k for k in ("Rehearser.value", "ShopSearch.worth", "BossSells.worth") if seen["worths"].get(k, 0) < 2}
        sim.H.deal(f"worths-{sim.steps}")
        o = sim.observe()

        def ask(name, f):
            del traces[:]
            v = f()
            out[name] = [v, digest({"t": json.dumps(traces)}), sum(map(len, traces))]
        if "Rehearser.value" in want and sim.H.final_shop(8):
            parts[2].start("fairness")
            ask("Rehearser.value", lambda: parts[2].value(sim, policy, ["end_shop"], NEEDS, "fair", 2))
        if "ShopSearch.worth" in want and state == "SHOP":
            ss = ShopSearch(futures=2, horizon="boss")
            ss.start("fairness")
            ask("ShopSearch.worth", lambda: ss.worth(sim, policy, "end_shop", "fair-0"))
        if "BossSells.worth" in want and state == "SELECTING_HAND" and sim.H.in_last_boss():
            held = str(sim.H.view_jokers()).split()
            sells = [i for i in range(len(o["act"])) if str(sim.H.action_desc(i + 1)).startswith("sell_joker")]
            if sells:
                bs = parts[3]
                bs.start("fairness")
                ask("BossSells.worth", lambda: bs.worth(sim, policy, sells[0], set(), set(held), "fair-0"))
        return out

    def compare_worths(state):
        def f(other):
            def g():
                if other:
                    sim.H.other_world("another real world")
                return worths(state)
            return g
        a, b = in_a_copy(f(False)), in_a_copy(f(True))
        for k in a:
            seen["worths"][k] = seen["worths"].get(k, 0) + 1
            seen["worths_same"][k] = seen["worths_same"].get(k, 0) + (a[k] == b.get(k))
            seen["copy_moves"] = seen.get("copy_moves", 0) + a[k][2]

    def turned(fn_down, hides=True):
        """Things turned face down (fn_down), then in two forks: (the decision, whether a hidden identity moved), as it is and in another
        hidden world."""
        def side(other):
            def g():
                sim.H.view_hides = hides
                fn_down()
                before = str(sim.H.hidden_ids())
                if other:
                    sim.H.other_world(f"turned {sim.steps}")
                r = decide()
                return [r and list(r[:2]), before != str(sim.H.hidden_ids())]
            return g
        return in_a_copy(side(False)), in_a_copy(side(True))

    def d1():
        down = lambda: sim.H.turn_down(sim.env.lua.table_from([1, 3, 5]))
        (a, _), (b, moved) = turned(down)
        seen["d1"] += 1
        seen["d1_same"] += a == b
        seen["d1_moved"] += moved
        (a, _), (b, moved) = turned(down, hides=False)
        seen["d1_open_changed"] += bool(moved and a != b)

    def d2():
        (a, _), (b, moved) = turned(lambda: sim.H.jokers_down())
        seen["d2"] += 1
        seen["d2_same"] += a == b
        seen["d2_moved"] += moved

    for seed, stake in GAMES:
        sim.reset(seed, "b_blue", stake)
        args.agent_run = f"fairness-{seed}-{stake}"
        chain.start(args.agent_run)
        n, done = 0, False
        while not done and sim.steps < MAX_STEPS and not sim.H.game_won:
            n += 1
            state = str(sim.H.state_name())
            hidden = str(sim.H.view_hidden()) != "0 0"
            key = sim.H.final_shop(8) or (state == "SELECTING_HAND" and sim.H.in_last_boss())
            key = key and any(seen["worths"].get(k, 0) < 2 for k in ("Rehearser.value", "BossSells.worth"))
            if key or hidden or n % EVERY == 0:
                seen["probes"] += 1
                seen["hidden_probes"] += hidden
                same, other = in_a_copy(ahead(False)), in_a_copy(ahead(True))
                seen["obs_same"] += bool(same and other and same[0][0] == other[0][0])
                for (d1_, m1), (d2_, m2) in zip(same, other):
                    if d1_ != d2_:
                        break
                    seen["moves"] += 1
                    seen["moves_same"] += m1 == m2
                if any(seen["worths"].get(k, 0) < 2 for k in ("Rehearser.value", "ShopSearch.worth", "BossSells.worth")):
                    compare_worths(state)
            if state == "SELECTING_HAND" and not hidden and seen["d1"] < D1_TRIALS and n % 5 == 0:
                d1()
            if state in ("SELECTING_HAND", "SHOP") and not hidden and seen["d2"] < D2_TRIALS and n % 7 == 0 \
                    and len(str(sim.H.view_jokers()).split()) >= 2:
                d2()
            r = decide()
            if r is None:
                break
            _, _, done = sim.step(r[2])
        print(f"a game: {seed} b_blue stake {stake}, ante {sim.progress['ante']}, {'won' if sim.progress['won'] else 'lost'}, "
              f"{sim.steps} moves; {seen['probes']} probes so far ({time.strftime('%T')})", flush=True)
    check(f"F1: the decision's observation and averaged scores the same in both forks ({seen['obs_same']} of {seen['probes']} probes, "
          f"{seen['hidden_probes']} with something face down)", seen["probes"] >= 100 and seen["obs_same"] == seen["probes"], str(seen["probes"]))
    check(f"F2: the bot's moves the same up to the next reveal ({seen['moves_same']} of {seen['moves']} moves compared)",
          seen["moves"] >= 100 and seen["moves_same"] == seen["moves"], json.dumps({k: seen[k] for k in ("moves", "moves_same")}))
    for k in ("Rehearser.value", "ShopSearch.worth", "BossSells.worth"):
        n, same = seen["worths"].get(k, 0), seen["worths_same"].get(k, 0)
        check(f"F3: {k}, its worth and every move its copies played, the same in both forks ({same} of {n})", n >= 1 and same == n,
              json.dumps(seen["worths"]))
    print(f"     ({seen.get('copy_moves', 0)} moves played in those copies)", flush=True)

    # F4: the view's memory against the game's own record, over a few games of decisions (Ghost Deck: Spectral cards, so The Soul comes up)
    agree, n = 0, 0
    for seed in ("SOULFAIR", "P15GGBHW", "1GGBXA2I"):
        sim.reset(seed, "b_ghost", 8)
        args.agent_run = f"fairness-soul-{seed}"
        chain.start(args.agent_run)
        done = False
        while not done and sim.steps < 200:
            r = decide()
            if r is None:
                break
            n += 1
            agree += bool(sim.H.legendary_ahead()) == (not sim.H.legendary_made())
            _, _, done = sim.step(r[2])
    check(f"F4: legendary_ahead() (the view's memory) is 'no Legendary made yet this run' ({agree} of {n} decisions)", n > 0 and agree == n)

    check(f"D1: hand cards turned face down, other unseen cards dealt into their slots: the same decision ({seen['d1_same']} of {seen['d1']}; "
          f"a face-down card's identity moved in {seen['d1_moved']})",
          seen["d1"] >= 4 and seen["d1_same"] == seen["d1"] and seen["d1_moved"] == seen["d1"])
    check(f"D1's sensitivity: with the view's face-down handling taken out (H.view_hides = false), the decision changes "
          f"({seen['d1_open_changed']} of {seen['d1']})", seen["d1_open_changed"] >= 1)
    check(f"D2: jokers turned face down and put in another order: the same decision ({seen['d2_same']} of {seen['d2']}; moved in {seen['d2_moved']})",
          seen["d2"] >= 1 and seen["d2_same"] == seen["d2"] and seen["d2_moved"] >= 1)
    print(f"({time.time() - t0:.0f} s)")
    print("ALL PASS" if not fails else f"FAILED: {', '.join(fails)}")
    raise SystemExit(1 if fails else 0)


if __name__ == "__main__":
    main()
