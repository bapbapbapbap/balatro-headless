"""No part of play reads the run's seed, the game's random state or the deck's hidden order (the cplus3-bench task's fairness audit, 2026-12-24;
the PR that adds this file has the reading, component by component, with file and line).

One real game (add7, Blue Deck at Gold) is played by add7 and fresh-003's own chooser, Priced (steered, as --gold-steer plays it), with the
copy-making choosers beside it: Rehearser (and its last-shop rule), BossSells, ShopSearch, and FeatCheck and a lock program's Runner. At
decisions along the way the game is forked twice. One fork is left as it is; in the other the real seed and every random stream are replaced and
the draw pile is put in another order (the hidden future changed, nothing a player sees). The choosers' own randomness (their made-up futures,
named by the run) is the same in both. Then:

F1. what add7 is given (its observation, offer and play values) is the same in both forks;
F2. the moves the bot makes are the same in both forks, move for move, up to the first move after which the forks show different things
    (a draw, a reroll, a pack: the hidden future coming into view);
F3. every copy path's worth, and every move its copies played, is the same in both forks: Rehearser.value at the last shop, BossSells.worth in the last boss, ShopSearch.worth
    at a shop (each copy deals its own future with H.redeal, so the real one can't come through);
F4. the steer: Priced's only read of the random state (priced.py H.legendary_ahead, whether the Joker4 stream exists) is false exactly when a
    Legendary has been made this run, which the player saw;
D1. documented, not fixed in this task (finding A1 of the audit): a play's action row and play value are worked out from the real cards when a
    selected card lies face down, where the game shows "????" (cardarea.lua parse_highlighted). Reported, not failed.

  python3 tests/fairness_check.py <game source> <add7 weights>
"""
import hashlib
import json
import os
import random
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
EVERY, AHEAD = 4, 40         # probe every 4th decision (and the last shop and last boss until their copies are compared); up to 40 moves

TEST_LUA = r"""
local H = ...
-- another hidden future: the real seed and every random stream replaced, the draw pile put in another order (test only)
function H.other_future(seed)
  local pr = G.GAME.pseudorandom
  for k in pairs(pr) do if k ~= "seed" and k ~= "hashed_seed" then pr[k] = pseudohash(k .. seed) end end
  pr.seed, pr.hashed_seed = seed, pseudohash(seed)
  if G.deck and G.deck.cards and #G.deck.cards > 1 then G.deck:shuffle("other " .. seed) end
end
function H.legendary_made()
  for k, v in pairs(G.GAME.used_jokers or {}) do if v and G.P_CENTERS[k] and G.P_CENTERS[k].rarity == 4 then return true end end
  return false
end
-- D1: two hand cards of different rank put face down; then their faces swapped. A player knows face-down cards only as a set (the full deck
-- less the draw pile less the cards face up), so nothing shown changes; only which slot holds which
function H.other_rank(i)
  for j, c in ipairs(G.hand.cards) do if j ~= i and c.base.id ~= G.hand.cards[i].base.id then return j end end
  return 0
end
function H.face_down(i) G.hand.cards[i].facing = "back" end
function H.swap_identity(i, j)
  local a, b = G.hand.cards[i], G.hand.cards[j]
  a.base, b.base = b.base, a.base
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
    from rehearse import LUA as REHEARSE_LUA, Rehearser, in_a_copy
    from rewards import REWARDS
    from shop_search import ShopSearch
    from sim import Sim, sim_kwargs
    from unlock_search import BossSells, Chain, FeatCheck, load_lua
    src, weights = sys.argv[1:3]
    fails = []

    def check(name, ok, note=""):
        print(f"{'ok  ' if ok else 'FAIL'} {name}" + (f"  ({note})" if note and not ok else ""), flush=True)
        fails.extend([] if ok else [name])

    ck = torch.load(weights, map_location="cpu", weights_only=False)
    cfg = dict(ck["provenance"]["config"])
    cfg.update(src=src, verify_wins=False, save_games="none", eval_temp=0.0, survive=0, shun_stickers=0, no_skip=0, back="b_blue",
               stake=8, backs=[], stakes=[], challenges=[], stuck_ends=True, unlock_profile=None, lists=None, win_boxes=None)
    args = Namespace(**cfg)
    sim = Sim(src, args.mods, mode=args.actions, enc=args.enc, **sim_kwargs(args))
    sim.env.set_locked(LOCKED)
    model = make_model(args, len(sim.vocab))
    model.load_state_dict(ck["model"])
    model.eval()
    sim.env.lua.execute(TEST_LUA, sim.H)
    sim.env.lua.execute(REHEARSE_LUA, sim.H)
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
    load_lua(sim)
    policy = rollout.Policy(sim, model, args)
    few = dict(screen=1, confirm=2, keep=1, rerolls=1)
    parts = [FeatCheck(), Priced(lambda: frozenset(NEEDS), "b_blue", lambda: True, steered=True),
             Rehearser(lambda: NEEDS, few=10, **few), BossSells(lambda: NEEDS, futures=2)]
    chain = Chain(parts)
    seen = {"probes": 0, "obs_same": 0, "moves": 0, "moves_same": 0, "worths": {}, "worths_same": {}, "diverged_at": []}

    def ahead(other):
        """In a fork: (the observation digests and moves of the bot for up to AHEAD moves), with the hidden future changed if other."""
        def f():
            if other:
                sim.H.other_future("another real seed")
            out, done = [], False
            for _ in range(AHEAD):
                if done or sim.H.game_won:
                    break
                o = sim.observe()
                a = chain.choose(sim, policy, o, policy(o))
                out.append([digest(o), str(sim.H.action_desc(a + 1))])
                _, _, done = sim.step(a)
                if out[-1][1].split()[0] not in QUIET:
                    break           # a move that can bring hidden things into view: the forks may differ from here, by design
            return out
        return f

    def worths(o, state):
        """In a fork, for each copy path that can be asked here and hasn't been twice: [its worth, a digest of the moves its copies played]
        (the hidden future changed or not is the caller's)."""
        out, want = {}, {k for k in ("Rehearser.value", "ShopSearch.worth", "BossSells.worth") if seen["worths"].get(k, 0) < 2}

        def ask(name, f):
            del traces[:]
            v = f()
            out[name] = [v, digest({"t": json.dumps(traces)}), sum(map(len, traces))]
        if "Rehearser.value" in want and sim.H.final_shop(8):
            ask("Rehearser.value", lambda: parts[2].value(sim, policy, ["end_shop"], NEEDS, "fair", 2))
        if "ShopSearch.worth" in want and state == "SHOP":
            ss = ShopSearch(futures=2, horizon="boss")
            ss.start("fairness")
            ask("ShopSearch.worth", lambda: ss.worth(sim, policy, "end_shop", "fair-0"))
        if "BossSells.worth" in want and state == "SELECTING_HAND" and sim.H.in_last_boss():
            held = sim.env.jokers_held()
            sells = [i for i in range(len(o["act"])) if str(sim.H.action_desc(i + 1)).startswith("sell_joker")]
            if sells:
                bs = parts[3]
                bs.start("fairness")
                ask("BossSells.worth", lambda: bs.worth(sim, policy, sells[0], set(), set(held), "fair-0"))
        return out

    def compare_worths(o, state):
        def f(other):
            def g():
                if other:
                    sim.H.other_future("another real seed")
                return worths(o, state)
            return g
        a, b = in_a_copy(f(False)), in_a_copy(f(True))
        for k in a:
            seen["worths"][k] = seen["worths"].get(k, 0) + 1
            seen["worths_same"][k] = seen["worths_same"].get(k, 0) + (a[k] == b.get(k))
            seen["copy_moves"] = seen.get("copy_moves", 0) + a[k][2]

    class Probe:
        name = "probe"
        log = []

        def __init__(self):
            self.n = 0

        def start(self, run):
            chain.start(run)
            self.n = 0

        def choose(self, s, pol, o, a):
            self.n += 1
            state = str(sim.H.state_name())
            key = sim.H.final_shop(8) or (state == "SELECTING_HAND" and sim.H.in_last_boss())
            key = key and any(seen["worths"].get(k, 0) < 2 for k in ("Rehearser.value", "BossSells.worth"))
            if key or self.n % EVERY == 0:
                seen["probes"] += 1
                same, other = in_a_copy(ahead(False)), in_a_copy(ahead(True))
                seen["obs_same"] += bool(same and other and same[0][0] == other[0][0])
                for (d1, m1), (d2, m2) in zip(same, other):
                    if d1 != d2:
                        seen["diverged_at"].append(m1)
                        break
                    seen["moves"] += 1
                    seen["moves_same"] += m1 == m2
                if any(seen["worths"].get(k, 0) < 2 for k in ("Rehearser.value", "ShopSearch.worth", "BossSells.worth")):
                    compare_worths(o, state)
            return chain.choose(sim, policy, o, a)

    for seed, stake in GAMES:
        args.chooser, args.stake = Probe(), stake
        ep = rollout.play_games(sim, model, REWARDS[args.reward], random.Random(0), args, 0, (model.state_dict(), [seed], "eval", 0, 0), set())[0]
        print(f"a game: {seed} {ep['back']} stake {ep['stake']}, ante {ep['progress']['ante']}, {'won' if ep['progress']['won'] else 'lost'}, "
              f"{len(ep['acts'])} moves; {seen['probes']} probes so far ({time.strftime('%T')})", flush=True)
    check(f"F1: add7's observation, offer and play values the same in both forks ({seen['obs_same']} of {seen['probes']} probes)",
          seen["probes"] >= 100 and seen["obs_same"] == seen["probes"], str(seen["probes"]))
    check(f"F2: the bot's moves the same up to the next reveal ({seen['moves_same']} of {seen['moves']} moves compared)",
          seen["moves"] >= 100 and seen["moves_same"] == seen["moves"], json.dumps({k: seen[k] for k in ("moves", "moves_same")}))
    for k in ("Rehearser.value", "ShopSearch.worth", "BossSells.worth"):
        n, same = seen["worths"].get(k, 0), seen["worths_same"].get(k, 0)
        check(f"F3: {k}, its worth and every move its copies played, the same in both forks ({same} of {n})", n >= 1 and same == n,
              json.dumps(seen["worths"]))
    print(f"     ({seen.get('copy_moves', 0)} moves played in those copies)", flush=True)

    # F4: the steer's read of the random state against the history a player saw, over every Spectral/Arcana pick of a few games
    agree, n = 0, 0
    for seed in ("SOULFAIR", "P15GGBHW", "1GGBXA2I"):
        o, done = sim.reset(seed, "b_ghost", 8), False
        while not done and sim.steps < 200:
            if sim.H.legendary_ahead is None:
                sim.env.lua.execute(__import__("priced").SOUL_LUA, sim.H)
            n += 1
            agree += bool(sim.H.legendary_ahead()) == (not sim.H.legendary_made())
            _, _, done = sim.step(policy(o))
            if not done:
                o = sim.observe()
    check(f"F4: legendary_ahead() is 'no Legendary made yet this run' ({agree} of {n} states)", n > 0 and agree == n)

    # D1: documented finding A1 (face-down hand cards): reported, not failed
    o, done = sim.reset(SEED, "b_blue", 1), False
    while not done and sim.H.state_name() != "SELECTING_HAND":
        _, _, done = sim.step(policy(o))
        o = sim.observe()
    def d1():
        j = int(sim.H.other_rank(1))
        sim.H.face_down(1)
        sim.H.face_down(j)
        before = sim.observe()
        sim.H.swap_identity(1, j)
        after = sim.observe()
        tokens = all((before[k] == after[k]).all() for k in ("kind", "vocab", "feat"))
        return [bool(tokens), bool((before["act"] == after["act"]).all())]
    tokens_same, acts_same = in_a_copy(d1)
    print(f"D1 (finding A1, not fixed here): two face-down hand cards with their faces swapped: what a player sees "
          f"{'unchanged' if tokens_same else 'CHANGED'}, add7's play rows {'unchanged' if acts_same else 'changed: the play rows read the hidden card'}",
          flush=True)
    print("ALL PASS" if not fails else f"FAILED: {', '.join(fails)}")
    raise SystemExit(1 if fails else 0)


if __name__ == "__main__":
    main()
