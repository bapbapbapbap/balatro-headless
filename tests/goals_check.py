"""C+++ goals compiled into algorithms (train/goals.py), with the game:
1. every joker a new profile starts without has a program, and nothing else does: 45;
2. every joker without a Gold sticker has one: 150 on a new save, and the 40 locked jokers that aren't legendary wait on their unlock program;
3. the collection is the game's own count: what is missing plus what is discovered is 340;
4. Stake at reward 0 plays the policy's own game, move for move;
5. the moves on built states: DIG fires with five Jacks in hand and not with four in the deck, and keeps its last discard; a face-down card is
   never read or fired; no deal is given up, and Strength, Death and The Moon are used where they make the target cards; FIRE sells at $400 and not below; AVOID never plays a Pair, in whole games;
6. 16 voucher, 15 deck and 20 challenge programs; the profile bar is the game's own;
7. Brainstorm's program unlocks Brainstorm, and that run replays from its moves with the sim's fast paths off: locked before, unlocked after.

  python3 tests/goals_check.py <game source> <weights> <save profile.json with Brainstorm locked>
"""
import json
import os
import random
import sys
from argparse import Namespace

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, "train"), os.path.join(ROOT, "harness")]
import goals  # noqa: E402

GOAL, TRIES = "j_brainstorm", 25


class Unlocked(Exception):
    pass


def main():
    import torch
    torch.set_num_threads(1)
    import rollout
    from common import rand_seed
    from env import BalatroEnv
    from model import make_model
    from rewards import REWARDS
    from sim import Sim, sim_kwargs
    from unlock_search import load_lua
    src, weights, profile = sys.argv[1:4]
    fails = []

    def check(name, ok, note=""):
        print(f"{'ok  ' if ok else 'FAIL'} {name}" + (f"  ({note})" if note and not ok else ""), flush=True)
        fails.extend([] if ok else [name])
    ck = torch.load(weights, map_location="cpu", weights_only=False)
    cfg = dict(ck["provenance"]["config"])
    cfg.update(src=src, mods=None, verify_wins=False, save_games="none", eval_temp=0.0, survive=0, shun_stickers=0, no_skip=0, back="b_blue", stake=8,
               backs=[], stakes=[], challenges=[], stuck_ends=True, unlock_profile=None, lists=None, win_boxes=None)
    args = Namespace(**cfg)
    prof = json.load(open(profile))
    prof["locked"]["Joker"] = sorted(set(prof["locked"]["Joker"]) | {"j_duo", "j_satellite"})     # a program stops once its joker is unlocked

    def new_sim(fast=True):
        s = Sim(src, None, fast=fast, mode=args.actions, enc=args.enc, count_progress=True, **(sim_kwargs(args) if fast else {}))
        s.env.set_profile(prof)
        load_lua(s)
        return s
    sim = new_sim()
    model = make_model(args, len(sim.vocab))
    model.load_state_dict(ck["model"])
    model.eval()
    new = set(BalatroEnv(src, save_mode=True).locked_keys()["Joker"])
    locks = goals.compile_goals(sim, new)
    check("every joker locked on a new profile has a program", len(new) == 45 and set(locks) == new, str(len(locks)))
    stakes = goals.compile_stakes(sim, set(), new)
    check("150 sticker programs; 40 wait on an unlock program", len(stakes) == 150 and sum(p.after is not None for p in stakes.values()) == 40)
    sim.reset("AAAAAAAA", "b_blue", 1)
    missing = goals.compile_collection(sim)
    sim.env.lua.execute("set_discover_tallies()")
    t = sim.env.lua.globals().G.DISCOVER_TALLIES.total
    check("the collection is the game's own count", t.of == 340 and len(missing) == t.of - t.tally, f"{len(missing)} missing, the game says {t.tally}/{t.of}")

    def play(seed, chooser):
        args.chooser = chooser
        return rollout.play_games(sim, model, REWARDS[args.reward], random.Random(0), args, 0, (ck["model"], [seed], "eval", 0, 0), set())[0]
    rng = random.Random("goals-check")
    open_ = goals.compile_stakes(sim, set(prof["jokers_gold"]), set(prof["locked"]["Joker"]))
    seeds = [rand_seed(rng) for _ in range(3)]
    check("Stake at reward 0 is the policy's own game", all(play(s, None)["acts"] == play(s, goals.Stake(lambda: open_, 0))["acts"] for s in seeds))

    # ---- the moves, on built states
    from rollout import Policy
    policy = Policy(sim, model, args)
    G = sim.env.lua.globals().G

    def deal(jacks, discards=3, back="b_blue"):
        """The first hand of a run, its first `jacks` cards made Jacks and every other Jack in the deck a Two."""
        sim.reset("AAAAAAAA", back, 1)
        i = next(i for i in range(9) if sim.H.action_desc(i + 1) == "select_blind")
        sim.step(i)
        sim.env.lua.execute("""local n, d = ...
          local at = {}
          for i, c in ipairs(G.hand.cards) do at[c] = i end
          for _, c in pairs(G.playing_cards) do
            local jack = at[c] and at[c] <= n
            if jack or c:get_id() == 11 then c:set_base(G.P_CARDS[jack and "H_J" or "H_2"]) end end
          G.GAME.current_round.discards_left = d""", jacks, discards)
        return sim.observe()

    def move(goal, o):
        return str(sim.H.action_desc(goals.Runner(locks[goal]).choose(sim, policy, o, policy(o)) + 1))
    check("DIG fires on five Jacks in hand", move("j_hit_the_road", deal(5)) == "discard 1,2,3,4,5")
    o = deal(4)
    r = goals.Runner(locks["j_hit_the_road"])
    check("and leaves the policy's move with four Jacks in the deck", r.choose(sim, policy, o, policy(o)) == policy(o) and not r.log)
    o = deal(5)
    sim.env.lua.execute("G.hand.cards[1].facing = 'back'")
    cards = str(sim.H.g_cards()).split("\n")
    check("a face-down card isn't read, only counted in the deck", cards[0] == "h 0 ? ?" and len(cards) == 53 and sum(c.startswith("d 11 ") for c in cards) == 1)
    check("nor fired", move("j_hit_the_road", o) != "discard 1,2,3,4,5")
    o = deal(4, discards=1)
    sim.env.lua.execute("G.deck.cards[1]:set_base(G.P_CARDS['H_J'])")
    check("a discard goal digs with plays when one discard is left", move("j_hit_the_road", o).startswith("play "))

    def gives_up(program):
        o = sim.reset("AAAAAAAA", "b_blue", 1)
        try:
            goals.Runner(program).choose(sim, policy, o, 0)
        except goals.GiveUp:
            return True
        return False
    erratic = [k for k, p in locks.items() if p.deck == "b_erratic"]
    check(f"no deal is given up (no Erratic reroll): the {len(erratic)} Erratic programs ({', '.join(sorted(erratic))}) play a deal of 13 Diamonds "
          "and no Jacks, and ask for no cards dealt", len(erratic) >= 5 and not any(gives_up(locks[k]) for k in erratic)
          and not any(locks[k].deal for k in locks))

    def hold(key, ranks):
        """deal(0)'s hand made Twos of Spades but for these positions (game card keys), with `key` held."""
        o = deal(0)
        sim.env.lua.execute("""local key, at = ...
          for i, c in ipairs(G.hand.cards) do c:set_base(G.P_CARDS[at[i] or 'S_2']) end
          local c = create_card('Tarot', G.consumeables, nil, nil, nil, nil, key); c:add_to_deck(); G.consumeables:emplace(c)""",
                            key, sim.env.lua.table_from(ranks))
        return sim.observe()
    m = move("j_hit_the_road", hold("c_strength", {4: "H_T", 5: "S_T"}))
    check(f"Hit the Road makes Jacks: Strength on two Tens ({m})", m == "use_consumable 1 4,5")
    m = move("j_hit_the_road", hold("c_death", {3: "C_J"}))
    check(f"and Death copies a Jack ({m})", m.startswith("use_consumable 1 ") and m.endswith(" src 3") and "3" in m.split()[2].split(","))
    m = move("j_seeing_double", hold("c_moon", {2: "H_7", 6: "D_7"}))
    check(f"Seeing Double makes 7s of Clubs: The Moon on the other 7s ({m})", m.startswith("use_consumable 1 ")
          and {"2", "6"} <= set(m.split()[2].split(",")))
    o = deal(0)
    sim.env.lua.execute("local c = create_card('Joker', G.jokers, nil, nil, nil, nil, 'j_egg'); c:add_to_deck(); G.jokers:emplace(c); G.GAME.dollars = 399")
    o = sim.observe()
    check("FIRE sells when that makes $400", move("j_satellite", o) == "sell_joker 1")
    G.GAME.dollars = 100
    check("and not at $100", not move("j_satellite", o).startswith("sell"))
    args.back, args.stake, pairs, wins = "b_checkered", 1, 0, 0
    for _ in range(3):
        wins += play(rand_seed(rng), goals.Runner(locks["j_duo"]))["progress"]["won"]
        pairs += int(sim.H.g_played("Pair"))
    check("AVOID plays no Pair in 3 games", pairs == 0, f"{pairs} Pairs, {wins} won")
    args.back, args.stake = "b_blue", 8

    new_env = BalatroEnv(src, save_mode=True)
    check("16 voucher programs, 15 decks, 20 challenges", len(goals.compile_vouchers(sim, new_env.locked_keys()["Voucher"])) == 16
          and len(goals.compile_decks(sim, set())) == 15 and len(goals.compile_challenges(sim, set())) == 20)
    import saves
    s3 = new_sim()
    s3.reset("AAAAAAAA", "b_blue", 1)
    bar = saves.bar(s3)
    check("the bar's four parts", bar["collection"] == [281, 340] and bar["deck_stakes"] == [120, 120] and bar["joker_stickers"][1] == 1200
          and bar["challenges"][1] == 20, str(bar))

    def locked(s):
        return GOAL in str(s.H.locked_joker_keys()).split()
    p, route = locks[GOAL], None
    args.back, args.stake = p.deck, p.stake
    runner = goals.Runner(p)
    choose = runner.choose

    def watched(s, policy, o, a):
        if not locked(s):
            raise Unlocked
        return choose(s, policy, o, a)
    runner.choose = watched
    for n in range(1, TRIES + 1):
        seed = rand_seed(rng)
        try:
            play(seed, runner)
        except goals.GiveUp:
            continue
        except Unlocked:
            route = list(sim.route), list(sim.desc)
            break
    check(f"{GOAL}'s program unlocks it within {TRIES} runs", route is not None)
    if route:
        s2 = new_sim(fast=False)
        o = s2.reset(seed, p.deck, p.stake)
        before, same = locked(s2), True
        for a, d in zip(*route):
            same = same and s2.H.action_desc(a + 1) == d
            _, _, done = s2.step(a)
            if not done:
                o = s2.observe()  # noqa: F841
        check(f"that run (the {n}th) replays with the fast paths off: locked before, unlocked after", same and before and not locked(s2))
    print("ALL PASS" if not fails else f"FAILED: {', '.join(fails)}")
    raise SystemExit(1 if fails else 0)


if __name__ == "__main__":
    main()
