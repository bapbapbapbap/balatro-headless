"""The rule of train/counts.py (docs/hypotheses-cplusplus.md, 2026-12-23, the win-counts task), on saved runs of copy c12 with other jokers called
missing, played on from states of those runs or played whole:
1. with the deck's Gold box open, or only Legendaries missing, the moves are goals.Stake's exactly;
2. with a missing joker held they are Stake's, except that none is sold;
3. none held, one on sale or in a Buffoon pack: it sells the joker Stake ranks highest among the sales that make it possible, and takes it; with
   too little money, Stake's move;
4. the last shop: rerolls past 8 while the money test holds, and stops when it doesn't;
5. what a sale leaves (money, a free slot) is what the game then does, Credit Card and Invisible Joker too;
6. a debuffed Perishable joker held at a Gold win gets its sticker;
7. tools/counts_test.py prices boxes by the copies' hours, each price on 10 stickers or more, and counts an arm's sticker hours right;
8. no copy of the game is made; every run replays move for move; tools/play_save.py uses the rule only with --win-counts.

  python3 tests/counts_check.py <game source> <weights> <c12.json> <c12.jsonl> [off]        off: the rule switched off, to see the checks fail
"""
import json
import multiprocessing as mp
import os
import random
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, d) for d in ("train", "harness", "tools")]
RUNS = (9148, 9104, 8942, 8943, 8945)
LEGENDARY = {"j_caino", "j_triboulet", "j_yorick", "j_chicot", "j_perkeo"}
S, OUT = {}, []


def check(name, ok, note=""):
    OUT.append((name, bool(ok), str(note)[:600]))


def init():
    import torch
    torch.set_num_threads(1)
    from argparse import Namespace
    import counts
    import rehearse
    from play_save import load
    src, weights, profile, runs = sys.argv[1:5]

    def no_copy(*_):
        raise AssertionError("a copy of the game was made")
    os.fork = rehearse.in_a_copy = no_copy
    if "off" in sys.argv[5:]:
        counts.Counts.choose = lambda self, *x: self.stake.choose(*x)
    args, sim, model, _ = load(Namespace(weights=weights, src=src, temp=0.0))
    with open(profile) as f:
        sim.env.set_profile(json.load(f))
    sim.env.lua.execute(rehearse.LUA, sim.H)
    sim.env.lua.execute(counts.LUA, sim.H)
    old = {}
    with open(runs) as f:
        for line in f:
            if any(f'"run": {n},' in line for n in RUNS):
                r = json.loads(line)
                old[r["run"]] = r
    S.update(args=args, sim=sim, model=model, old=old, g=sim.env.lua.globals().G)


def stake(missing):
    import goals
    ps = {p.joker: p for p in goals.compile_stakes(S["sim"], set(S["sim"].env.joker_keys()) - set(missing), {}).values()}
    return goals.Stake(lambda: ps, 4.0, 0.25)


def rule(missing, deck_done=True):
    from counts import Counts
    return Counts(stake(missing), lambda: deck_done)


# ---------------- one decision, or a few, from a state of a saved run ----------------

def at(run, step):
    sim, r = S["sim"], S["old"][run]
    sim.reset(r["seed"], r["back"], r["stake"])
    for a in r["acts"][:step]:
        sim.step(a)
        sim.observe()


def moves(missing, n=1, dollars=None):
    """The next n moves with these jokers missing, and what Stake alone would do at the first."""
    from rollout import Policy
    sim, c, out = S["sim"], rule(missing), []
    policy, alone = Policy(sim, S["model"], S["args"]), None
    if dollars is not None:
        S["g"].GAME.dollars = dollars
    for _ in range(n):
        o = sim.observe()
        a = policy(o)
        alone = alone or desc(stake(missing).choose(sim, policy, o, a))
        b = c.choose(sim, policy, o, a)
        out.append(desc(b))
        sim.step(b)
    return out, alone


def desc(i):
    return str(S["sim"].H.action_desc(i + 1))


def favourite(slots):
    """The sale the network likes most, among these slots."""
    from rollout import Policy
    p = Policy(S["sim"], S["model"], S["args"]).probs(S["sim"].observe())
    return max((q, -i, desc(i)) for i, q in enumerate(p) if desc(i) in {f"sell_joker {k}" for k in slots})[2]


def shops():
    held = S["sim"].env.jokers_held
    # run 8943, step 229: five jokers, no slot free, The Order on sale for $8 in place 1; slots 1, 2 and 5 can be sold, for $3, $2 and $1
    at(8943, 229)
    S["g"].GAME.dollars = 8
    want = favourite((1, 2, 5))
    got, alone = moves({"j_order"}, 2)
    check("slots full, $8 for an $8 joker: sells Stake's favourite and buys it", got == [want, "buy 1"] and "j_order" in held(), (got, want, alone))
    at(8943, 229)
    got, alone = moves({"j_order"}, 2, dollars=5)
    check("$5: only the $3 sale pays for it", got == ["sell_joker 1", "buy 1"] and "j_order" in held(), (got, alone))
    at(8943, 229)
    got, alone = moves({"j_order"}, 1, dollars=4)
    check("$4: no sale pays for it, Stake's move", got == [alone], (got, alone))
    at(8943, 229)
    S["sim"].step(next(i for i in range(len(S["sim"].observe()["act"])) if desc(i) == "sell_joker 5"))
    got, alone = moves({"j_order"}, 2, dollars=5)
    check("a slot free and $5: the $3 sale pays for it", got == ["sell_joker 1", "buy 1"] and "j_order" in held(), (got, alone))
    at(9148, 288)           # the last shop, no slot free, DNA ($8) not on sale, the best sale that frees a slot $3
    edge = float(S["sim"].H.reroll_cost()) + 8 - 3
    got, alone = moves({"j_dna"}, 1, dollars=edge)
    check(f"the last shop with ${edge:g}: the money still pays for DNA after a reroll, so it rerolls", got == ["reroll"], (got, alone))
    at(9148, 288)
    got, alone = moves({"j_dna"}, 1, dollars=edge - 1)
    check("a dollar less: Stake's move", got == [alone] and alone != "reroll", (got, alone))
    at(8943, 229)
    got, alone = moves({"j_baron"}, 1)
    check("nothing missing on sale, not the last shop: Stake's move", got == [alone], (got, alone))


def packs():
    held = S["sim"].env.jokers_held
    at(8945, 217)           # a Buffoon pack, no slot free, Madness in place 2
    want = favourite(range(1, 6))
    got, alone = moves({"j_madness"}, 2)
    check("a pack, slots full: sells Stake's favourite and picks it", got == [want, "pick 2"] and "j_madness" in held(), (got, want, alone))
    at(8942, 218)           # a slot free
    got, alone = moves({"j_8_ball"}, 1)
    check("a pack, a slot free: picks it", got == ["pick 1"] and "j_8_ball" in held(), (got, alone))
    at(9104, 165)           # Matador $7, Faceless $1, Clever $4, no slot free
    got, alone = moves({"j_matador", "j_faceless", "j_clever"}, 1)
    from rollout import Policy
    p = Policy(S["sim"], S["model"], S["args"]).probs(S["sim"].observe())
    want = max((q, -i, desc(i)) for i, q in enumerate(p) if desc(i).startswith("buy "))[2]
    more, _ = moves({"j_matador", "j_faceless", "j_clever"}, 1)
    check("three missing jokers on sale: buys the one Stake ranks highest", got[0].startswith("sell_joker") and more == [want], (got, more, want))


def sales():
    """Each joker sold for real, against what Counts.sales says of it."""
    from counts import Counts
    sim, lua, first = S["sim"], S["sim"].env.lua, None
    r = S["old"][8943]
    first = next(i for i, d in enumerate(r["desc"]) if d.startswith("end_shop"))
    jokers = ["j_credit_card", "j_invisible", "j_joker", "j_egg"]
    for k, key in enumerate(jokers):
        at(8943, first)
        lua.execute("for i = #G.jokers.cards, 1, -1 do G.jokers.cards[i]:remove() end")
        for j in jokers:
            lua.execute(f"local c = create_card('Joker', G.jokers, nil, nil, nil, nil, '{j}'); c:set_eternal(nil); c.ability.rental = nil; c:add_to_deck(); G.jokers:emplace(c)")
        lua.execute("G.jokers.cards[2].ability.invis_rounds = 2; G.jokers.config.card_limit = #G.jokers.cards")
        o = sim.observe()
        i = next((i for i in range(len(o["act"])) if desc(i) == f"sell_joker {k + 1}"), None)
        said = {int(n): (pays, frees) for n, pays, frees in Counts.sales(sim)}.get(k + 1)
        if i is None or said is None or sim.env.jokers_held() != jokers:
            check(f"{key}: a sale is offered", False, (i, said, sim.env.jokers_held()))
            continue
        before = float(sim.H.money_now())
        sim.step(i)
        did = (float(sim.H.money_now()) - before, bool(sim.H.joker_room()))
        check(f"{key} sold: ${did[0]:g} more to spend, {'a' if did[1] else 'no'} slot free, as said", did == said, (did, said))


def perished():
    sim, r = S["sim"], S["old"][9104]
    at(9104, len(r["acts"]) - 1)
    key = sim.env.jokers_held()[0]
    sim.env.lua.execute("local c = G.jokers.cards[1]; c.ability.eternal = nil; c.ability.perishable = true; c.ability.perish_tally = 0; c:set_debuff(true)")
    sim.H.clear_progress()
    off = bool(S["g"].jokers.cards[1].debuff)
    sim.step(r["acts"][-1])
    check("a debuffed Perishable joker held at a Gold win gets its Gold sticker",
          off and sim.H.game_won and bool(S["g"].jokers.cards[1].debuff) and sim.env.progress_record()["jokers"].get(key) == 8, (key, off))


# ---------------- whole runs ----------------

def play(run, chooser, watch=None):
    import rollout
    from rewards import REWARDS
    sim, args, r = S["sim"], S["args"], S["old"][run]
    args.back, args.stake, args.chooser = r["back"], r["stake"], chooser
    ep = rollout.play_games(sim, S["model"], REWARDS[args.reward], random.Random(0), args, 0, (S["model"].state_dict(), [r["seed"]], "eval", 0, 0), set())[0]
    return ep


def replays(ep, run):
    r = S["old"][run]
    _, _, final, problems = S["sim"].replay(r["seed"], r["back"], r["stake"], ep["acts"], ep["desc"])
    return not problems and final == ep["final"]


class Watched:
    """A chooser that notes Stake's own move, the rule's, and what was held."""

    def __init__(self, inner, missing):
        self.inner, self.missing, self.seen = inner, missing, []
        choose = inner.stake.choose

        def noted(*x):
            self.own = choose(*x)
            return self.own
        inner.stake.choose = noted

    def start(self, run):
        self.inner.start(run)

    def choose(self, sim, policy, o, a):
        held = sim.env.jokers_held()
        b = self.inner.choose(sim, policy, o, a)

        def sells(i):
            d = desc(i).split()
            return d[0] == "sell_joker" and held[int(d[1]) - 1] in self.missing
        self.seen.append({"held": bool(self.missing & set(held)), "same": b == self.own, "own_sells": sells(self.own), "sells": sells(b)})
        return b


def kept():
    """Every joker missing but the ones c12 held at that win: Stake sells some of them on the way."""
    run = 8945
    missing = set(S["sim"].env.joker_keys()) - LEGENDARY
    w = Watched(rule(missing), missing)
    ep = play(run, w)
    held = [x for x in w.seen if x["held"]]
    check(f"one held, {len(held)} moves: Stake's, unless that sells a missing joker", held and all(x["same"] != x["own_sells"] for x in held))
    check(f"one held: Stake would have sold one {sum(x['own_sells'] for x in held)} times, the rule never does", any(x["own_sells"] for x in held) and not any(x["sells"] for x in w.seen))
    check("that run replays move for move", replays(ep, run))


def off_when_open():
    run, missing = 8945, set(S["sim"].env.joker_keys()) - LEGENDARY
    a, c = play(run, stake(missing)), rule(missing, deck_done=False)
    b = play(run, c)
    check("the deck's Gold box open: Stake's moves exactly", a["desc"] == b["desc"] and not c.moves)


def legends():
    run = 9104
    a, c = play(run, stake(LEGENDARY)), rule(LEGENDARY)
    b = play(run, c)
    check("only Legendaries missing: Stake's moves exactly", a["desc"] == b["desc"] and not c.moves)


def last_shop():
    from counts import Counts
    sim, run, tests = S["sim"], 9148, []
    c = rule({"j_dna"})
    choose = c.choose

    def noted(sim, policy, o, a):
        last = sim.H.state_name() == "SHOP" and bool(sim.H.final_shop(8)) and "j_dna" not in sim.env.jokers_held()
        if last:
            room = bool(sim.H.joker_room())
            pays = [p for _, p, frees in Counts.sales(sim) if room or frees] + [0.0] * room
            prices = [float(x.split()[1]) for x in str(sim.H.shop_prices()).split("\n") if x.startswith("j_dna ")]
            on_sale = "j_dna " in str(sim.H.shop_jokers_now())
            enough = bool(prices and pays) and float(sim.H.money_now()) - float(sim.H.reroll_cost()) + max(pays) >= prices[0]
        b = choose(sim, policy, o, a)
        if last and not on_sale:
            tests.append((enough, desc(b) == "reroll", float(sim.H.money_now())))
        return b
    c.choose = noted
    ep = play(run, c)
    old, rolls = S["old"][run], sum(m["why"] == "reroll" for m in c.moves)
    first = next(i for i, d in enumerate(old["desc"]) if d != ep["desc"][i]) if ep["desc"] != old["desc"] else None
    check("before the last shop, the saved run's moves", first is not None and first >= old["desc"].index("cash_out", 260), first)
    check(f"the last shop, $203 and more: {rolls} rerolls, past 8", rolls > 8, tests)
    check("it rerolls exactly while the money test holds", all(x[1] for x in tests if x[0]) and rolls == sum(x[0] for x in tests), tests)
    check("and stops with one held, or when the money test fails", any(m["why"] == "take" for m in c.moves) or not tests[-1][0], tests[-1:])
    check("that run replays move for move", replays(ep, run))


def wiring():
    from argparse import Namespace
    from counts import Counts
    from play_save import sticker_pay
    sim = S["sim"]
    sim.reset("AAAAAAAA", "b_blue", 8)
    on, no = (sticker_pay(Namespace(win_counts=w, priced=False), sim, "b_blue") for w in (True, False))
    check("a save: the rule only with --win-counts, on once Blue has its Gold win", isinstance(on, Counts) and on.deck_done() and not isinstance(no, Counts))
    check("a save: the missing jokers are the record's", set(on.stake.programs()) == set(no.programs()) and len(on.stake.programs()) == 150 - len(__import__("savelist").ticked(sim, "joker")))


def measure():
    import counts_test as t
    ps = t.pools()
    check("prices: the copies' 121.6 h and 1,322 stickers, each on 10 or more, every count from 1 to 111 in one",
          abs(sum(p[2] for p in ps) - 121.6) < 0.01 and sum(p[3] for p in ps) == 1322 and min(p[3] for p in ps) >= 10
          and ps[0][0] == 1 and ps[-1][1] == 111 and all(a[1] + 1 == b[0] for a, b in zip(ps, ps[1:])), ps)
    lo, _, hours, n = ps[0]
    check("a game's score: its boxes at their price, less its hours", abs(t.score(ps, {"open": lo, "rule": {"boxes": ["a", "b"], "seconds": 36}}, "rule") - (2 * hours / n - 0.01)) < 1e-9)
    recs = [{"open": p[0], "stake": {"boxes": ["x"] * 5, "seconds": 10}, "rule": {"boxes": ["x"] * 10, "seconds": 10}} for p in ps for _ in range(2)]
    got = t.sticker_hours(ps, recs)
    check("twice the boxes an hour at every count: half the sticker hours", got["ratio"] == 0.5 and abs(got["stake"] - 121.6 / 12) < 0.01, got["ratio"])
    recs[0]["rule"]["boxes"] = []
    s = t.size(recs, 10)
    miss = 16.8 * 1.96 * s["diff_sd"] / s["stake_worth_mean"] / s["games"] ** 0.5
    check("the size: the test's hours are what it can still miss", s["games"] == s["from_pairs"] or abs(miss / (2 * s["games"] * s["seconds"] / 36000) - 1) < 0.05, s)


CASES = (last_shop, kept, off_when_open, legends, shops, packs, sales, perished, wiring, measure)


def run_case(i):
    OUT.clear()
    try:
        CASES[i]()
    except BaseException as e:  # noqa: BLE001
        import traceback
        check(CASES[i].__name__, False, traceback.format_exc()[-600:])
    return list(OUT)


def main():
    fails = 0
    with mp.get_context("spawn").Pool(2, initializer=init) as pool:
        for got in pool.imap(run_case, range(len(CASES))):
            for name, ok, note in got:
                print(f"{'ok  ' if ok else 'FAIL'} {name}" + (f"  ({note})" if note and not ok else ""), flush=True)
                fails += not ok
    print("ALL PASS" if not fails else f"FAILED: {fails}")
    raise SystemExit(1 if fails else 0)


if __name__ == "__main__":
    main()
