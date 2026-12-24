"""One price for every missing joker (train/priced.py; docs/hypotheses-cplusplus.md, 2026-12-24, the priced task), on states of saved runs of copy
c12 with other jokers called missing, and on whole runs played again:
1. the numbers: the pooled win rates by ante, the values on fresh-002's list at run 4,951, E[T] and a value against a Monte Carlo;
2. no deviation pays: add7's moves exactly, where goals.Stake's differ;
3. a rare joker among commons at ante 1: the rare one is taken, a common one isn't, on sale alone or beside it;
4. one missing joker left: V = 0, taken and kept at any ante; a common one is sold when add7 sells it while a rare one is open;
5. the same joker and V: taken at ante 8, not at ante 1; an open deck box raises V;
6. a sale for room: add7's favourite, never the more valuable missing joker for a lesser one;
7. the last shop: rerolls while the money lasts for a joker that would pay, not for a common one, nor with a rare one held;
8. The Soul in a pack: taken for a rare Legendary, not for a ticked one;
   only Legendaries open: a pack opened at add7's end of the shop, The Soul in it after a sale, skips for Charm and Ethereal Tags, none with another open;
   play_save.py --gold-steer: the first Soul of a Gold run makes an open Legendary; other stakes, unflagged saves and fresh-001/002 deal as before;
9. no copy of the game is made, whole runs replay move for move; tools/play_save.py uses it only with --priced.

  python3 tests/priced_check.py <game source> <weights> <c12.json> <c12.jsonl> [off | rule] [case ...]
off: add7 alone, rule: the win-counts rule in its place, to see the checks fail; case: only these (the functions' names)
"""
import multiprocessing as mp
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, d) for d in ("train", "harness", "tools", "tests")]
import counts_check as cc  # noqa: E402  (its states, runs and helpers)
from counts_check import LEGENDARY, S, at, check, desc, play, replays  # noqa: E402

COMMON = {"j_green_joker", "j_blackboard", "j_supernova", "j_ramen"}        # thousands of Gold wins each on the copies
# fresh-002's open jokers at run 4,951
OPEN = """dna troubadour baron pareidolia perkeo burnt turtle_bean diet_cola family invisible smeared vagabond tribe idol seance selzer triboulet luchador trio
ring_master glass trading bloodstone erosion merry_andy sixth_sense campfire crafty ancient four_fingers throwback dusk superposition yorick faceless crazy
shortcut caino sock_and_buskin oops wee stone todo_list photograph loyalty_card onyx_agate arrowhead wrathful_joker popcorn obelisk astronomer drivers_license
lucky_cat clever steel_joker ice_cream chicot"""


def init():
    """A worker's set-up. A failure is kept for its first case: a pool replaces a worker that dies here, for ever."""
    try:
        set_up()
    except Exception:  # noqa: BLE001
        import traceback
        S["failed"] = traceback.format_exc()


def set_up():
    cc.init()
    import priced
    if "off" in sys.argv[5:]:
        priced.Priced.choose = lambda self, sim, policy, o, a: a
    if "rule" in sys.argv[5:]:
        def rule(self, sim, policy, o, a):
            self.old = getattr(self, "old", None) or cc.rule(self.open_jokers(), not self.deck_open())
            return self.old.choose(sim, policy, o, a)
        priced.Priced.choose = rule


def table(rates=None):
    """The real prices, some jokers' rates replaced; what a win holds anyway follows from the rate."""
    from priced import Prices
    t = Prices()
    win = 13206 / 110693
    for k, r in (rates or {}).items():
        t.rates[k], t.at_a_win[k] = r, r / win
    return t


def priced(missing, rates=None, deck_open=False):
    from priced import Priced
    return Priced(lambda: frozenset(missing), "b_blue", lambda: deck_open, table(rates))


def decide(chooser, step=True, own=None):
    """(its move, add7's own, why) here; step: and plays it. own: called add7's own move instead."""
    from rollout import Policy
    sim = S["sim"]
    policy, o = Policy(sim, S["model"], S["args"]), sim.observe()
    a = policy(o) if own is None else next(i for i in range(len(o["act"])) if desc(i) == own)
    b = chooser.choose(sim, policy, o, a)
    out = desc(b), desc(a), (chooser.log[-1] if b != a and chooser.log else None)
    if step:
        sim.step(b)
    return out


def ante(n):
    S["g"].GAME.round_resets.ante = n


def first(run, want):
    """The first step of a saved run at which want() is true, the game left there."""
    sim, r = S["sim"], S["old"][run]
    sim.reset(r["seed"], r["back"], r["stake"])
    for n, a in enumerate(r["acts"]):
        sim.observe()
        if want():
            return n
        sim.step(a)
    return None


# ---------------- the numbers ----------------

def numbers():
    import numpy as np
    import priced as p
    t, keys = table(), ["j_" + k for k in OPEN.split()]
    check("p0 / p by ante: 4.26 at 1-2, 2.84 at 3-5, 2.24 at 6-8", [round(t.cost[a], 2) for a in range(1, 9)] == [4.26] * 2 + [2.84] * 3 + [2.24] * 3, t.cost)
    rates = [t.rates[k] * 110693 / 123448 for k in keys]
    whole, v = p.race(rates)
    said = {"dna": 1677, "troubadour": 1677, "baron": 754, "pareidolia": 369, "perkeo": 369, "burnt": 295, "turtle_bean": 295, "glass": 58}
    got = dict(zip(OPEN.split(), v))
    check("fresh-002's list at run 4,951, with the chat's n: its table to the run", len(keys) == 57 and abs(whole / 27433 - 1) < 0.001
          and all(abs(got[k] - x) < 1 for k, x in said.items()), {k: round(got[k], 1) for k in said})
    check("and v falls as the rate rises", all(x >= y for x, y in zip(v, v[1:])))
    rates = [t.rates[k] for k in keys]
    whole, v = p.race(rates)
    rng, total, less, n = np.random.default_rng(1), 0.0, 0.0, 0
    for _ in range(40):
        w = rng.exponential(1 / np.array(rates), (25000, len(rates)))
        total, less, n = total + w.max(1).sum(), less + w[:, 1:].max(1).sum(), n + len(w)
    check("E[T] within 1% of a million simulated saves, DNA's value within 3%", abs(whole / (total / n) - 1) < 0.01 and abs(v[0] / ((total - less) / n) - 1) < 0.03,
          (whole, total / n, v[0], (total - less) / n))
    check("one joker left: its whole wait", abs(p.race([0.001])[0] - 1000) < 1 and abs(p.race([0.001])[1][0] - 1000) < 1, p.race([0.001]))
    c = priced(keys)
    c.v = c.prices.values(keys)
    check("one table while the list is the same", c.prices.values(set(keys)) is c.v)


# ---------------- single decisions ----------------

def two_on_sale():
    """Ante 1, two jokers on sale that can both be bought and that add7 doesn't buy now: their keys. The game is left there."""
    from rehearse import lines
    from rollout import Policy
    sim = S["sim"]

    def here():
        if sim.H.state_name() != "SHOP" or int(sim.H.shop_ante()) != 1:
            return False
        keys = [k for k, *_ in lines(sim.H.shop_jokers_now())]
        had, S["g"].GAME.dollars = S["g"].GAME.dollars, 30
        o = sim.observe()
        moves = {desc(i) for i in range(len(o["act"]))}
        if len(keys) == 2 and {"buy 1", "buy 2"} <= moves and not desc(Policy(sim, S["model"], S["args"])(o)).startswith("buy"):
            here.keys = keys
            return True
        S["g"].GAME.dollars = had
        sim.observe()
        return False
    for run in sorted(S["old"]):
        n = first(run, here)
        if n is not None:
            return run, n, here.keys
    raise AssertionError("no such shop")


def rare_among_commons():
    run, step, (x, y) = two_on_sale()

    def there():
        at(run, step)
        S["g"].GAME.dollars = 30
    for rare, common, move in ((x, y, "buy 1"), (y, x, "buy 2")):
        rates = {rare: 1e-4, common: 0.02}
        there()
        c = priced(COMMON | {rare, common}, rates)
        got, own, note = decide(c)
        check(f"ante 1, {rare} rare and {common} common on sale: takes the rare one", got == move and rare in S["sim"].env.jokers_held(), (got, own, note))
        left = [decide(c)[:2] for _ in range(1)]
        check("and then leaves the common one to add7", all(g == o for g, o in left), left)
        there()
        got, own, note = decide(priced(COMMON | {"j_perkeo", common}, {common: 0.02}), step=False)
        check(f"ante 1, {common} common, a rare one open elsewhere: add7's move", got == own, (got, own, note))
    there()
    got, own, note = decide(priced({y}, {y: 0.02}), step=False)
    check("ante 1, a common one the only one missing: V = 0, it is taken", got == "buy 2" and own != got, (got, own, note))
    there()
    got, own, note = decide(priced({y}, {y: 0.02}, deck_open=True), step=False)
    check("the same with Blue's own box open (V = 18.9, v = 50): not at ante 1", got == own, (got, own, note))
    there()
    got, own, note = decide(priced({y}, {y: 1 / 65}, deck_open=True), step=False)
    check("and at v = 65, above 3.26 V: taken", got == "buy 2", (got, own, note))
    for n, takes in ((1, False), (4, True), (8, True)):
        there()
        ante(n)
        got, own, note = decide(priced({y}, {y: 0.02}, deck_open=True), step=False)
        check(f"v = 50, V = 18.9, at ante {n}: {'' if takes else 'not '}taken", got == ("buy 2" if takes else own) and own != "buy 2", (got, own, note))


def keeping():
    """A sale add7 makes for itself in a run, met again with that joker missing."""
    run = 8945
    ep = play(run, None)
    sim, sold = S["sim"], None
    sim.reset(ep["seed"], ep["back"], ep["stake"])
    for n, a in enumerate(ep["acts"]):
        d, held = ep["desc"][n].split(), sim.env.jokers_held()
        if d[0] == "sell_joker" and held.count(held[int(d[1]) - 1]) == 1:
            sold = n, held[int(d[1]) - 1]
            break
        sim.step(a)
        sim.observe()
    n, key = sold

    def there():
        sim.reset(ep["seed"], ep["back"], ep["stake"])
        for a in ep["acts"][:n]:
            sim.step(a)
            sim.observe()
    where = int(sim.H.shop_ante())
    there()
    got, own, note = decide(priced({key}, {key: 0.02}))
    check(f"add7 sells {key} at ante {where}: the only one missing, it is kept", own.startswith("sell_joker") and got != own and note and note["why"] == "keep"
          and key in sim.env.jokers_held(), (got, own, note))
    there()
    got, own, note = decide(priced({key, "j_dna"}, {key: 0.02}), step=False)
    check("a rare one open besides: add7 sells it", got == own, (got, own, note))
    there()
    got, own, note = decide(priced({key} | COMMON, {key: 1e-4}), step=False)
    check("it the rare one: kept", got != own and note["why"] == "keep", (got, own, note))
    from rehearse import lines
    there()
    S["g"].GAME.dollars = 30
    on_sale = {x[0] for x in lines(sim.H.shop_jokers_now())} - {key}
    got, own, note = decide(priced({key} | on_sale, {key: 1e-4, **{k: 0.05 for k in on_sale}}), step=False, own=ep["desc"][n])
    check("and a common one on sale isn't taken along with it", own.startswith("sell_joker") and on_sale and note and note["why"] == "keep" and not got.startswith("buy"),
          (got, own, note, on_sale))


def room():
    held = S["sim"].env.jokers_held
    at(8943, 229)               # five jokers, no slot free, The Order on sale for $8 in place 1; slots 1, 2 and 5 can be sold
    S["g"].GAME.dollars = 8
    want, cards = cc.favourite((1, 2, 5)), held()
    c = priced({"j_order"})
    (got, own, note), (then, *_) = decide(c), decide(c)
    check("no slot free: add7's favourite sale, then the joker", [got, then] == [want, "buy 1"] and "j_order" in held(), (got, then, want, own, note))
    slot = int(want.split()[1])
    others = {f"sell_joker {k}" for k in (1, 2, 5) if k != slot}
    at(8943, 229)
    S["g"].GAME.dollars = 8
    got, own, note = decide(priced({"j_order", cards[slot - 1]}, {"j_order": 1e-4, cards[slot - 1]: 1e-3}), step=False)
    check("its favourite sale is a missing joker too: another is sold", got in others, (got, want, own, note))
    at(8943, 229)
    S["g"].GAME.dollars = 8
    all3 = {cards[k - 1] for k in (1, 2, 5)}
    got, own, note = decide(priced({"j_order"} | all3, {"j_order": 5e-3, **{k: 1e-4 for k in all3}}), step=False)
    check("every sale is a rarer missing joker: none is made for it", not got.startswith("sell_joker") or got == own and note is None, (got, own, note))
    at(8943, 229)
    got, own, note = decide(priced({"j_order"}), step=False) if S["g"].GAME.dollars < 5 else (None, None, None)
    if got is None:
        S["g"].GAME.dollars = 4
        got, own, note = decide(priced({"j_order"}), step=False)
    check("too little money even with a sale: add7's move", got == own, (got, own, note))
    at(8945, 217)               # a Buffoon pack, no slot free, Madness in place 2
    c = priced({"j_madness"})
    (got, *_), (then, *_) = decide(c), decide(c)
    check("a pack, slots full: a sale, then the pick", got.startswith("sell_joker") and then == "pick 2" and "j_madness" in held(), (got, then))


def last_shop():
    sim = S["sim"]
    at(9148, 288)               # the last shop, no slot free, DNA ($8) not on sale, the best sale that frees a slot $3
    edge = float(sim.H.reroll_cost()) + 8 - 3
    for dollars, missing, rates, rolls, what in (
            (edge, {"j_dna"} | COMMON, {}, True, "the money pays for DNA after a reroll: rerolls"),
            (edge - 1, {"j_dna"} | COMMON, {}, False, "a dollar less: add7's move"),
            (edge, {"j_blackboard", "j_troubadour"}, {"j_blackboard": 0.05}, None, "with Troubadour open too: for Troubadour only")):
        at(9148, 288)
        S["g"].GAME.dollars = dollars
        got, own, note = decide(priced(missing, rates), step=False)
        ok = got == "reroll" and own != "reroll" if rolls else got == own and own != "reroll" if rolls is False else note is None or note["key"] == "j_troubadour"
        check(f"the last shop, ${dollars:g}, {what}", ok, (got, own, note))
    at(9148, 288)
    S["g"].GAME.dollars = 200
    key = sim.env.jokers_held()[0]
    got, own, note = decide(priced({"j_dna", key}, {key: 1e-5}), step=False)
    check("a rare one held: no reroll", got == own, (got, own, note))


def soul():
    sim, held, lua = S["sim"], S["sim"].env.jokers_held, S["sim"].env.lua
    for run in sorted(S["old"]):
        n = first(run, lambda: sim.H.state_name() == "TAROT_PACK")
        if n is not None:
            break

    def there(full):
        at(run, n)
        lua.execute("G.pack_cards.cards[1]:set_ability(G.P_CENTERS.c_soul)")
        lua.execute(f"G.jokers.config.card_limit = #G.jokers.cards + {0 if full else 1}")
    there(False)
    got, own, note = decide(priced(LEGENDARY | COMMON, {k: 1e-4 for k in LEGENDARY}))
    check("The Soul in a pack, rare Legendaries open: taken, and one is held", got.startswith("pick 1") and bool(LEGENDARY & set(held())), (got, own, note))
    there(True)
    c = priced(LEGENDARY | COMMON, {k: 1e-4 for k in LEGENDARY})
    sells = any(d.startswith("sell_joker") for d in (desc(i) for i in range(len(sim.observe()["act"]))))
    (got, own, note), (then, *_) = decide(c), decide(c)
    check("no slot free: a sale first", sells and got.startswith("sell_joker") and then.startswith("pick 1") and bool(LEGENDARY & set(held())), (sells, got, then, note))
    there(False)
    c = priced({"j_troubadour"} | COMMON)
    got, own, note = decide(c, step=False)
    check("every Legendary ticked: no deviation", got == own, (got, own, note))


def looks():
    """The first shop of the saved runs with an Arcana pack on sale and a joker held, and the first blind choice that can be skipped with a joker
    held: (run, step) of each."""
    sim, lua = S["sim"], S["sim"].env.lua
    arcana = ("(function() for i, c in ipairs(G.shop_booster and G.shop_booster.cards or {}) do if c.config.center.kind == 'Arcana' then return i end end"
              " return 0 end)()")
    found = {}
    for run in sorted(S["old"]):
        if "shop" not in found:
            n = first(run, lambda: sim.H.state_name() == "SHOP" and int(lua.eval(arcana)) > 0 and len(sim.env.jokers_held()) > 0)
            if n is not None:
                found["shop"] = run, n, int(lua.eval(arcana))
        if "blind" not in found:
            n = first(run, lambda: "skip_blind" in {desc(i) for i in range(len(sim.observe()["act"]))} and len(sim.env.jokers_held()) > 0)
            if n is not None:
                found["blind"] = run, n
    return found["shop"], found["blind"]


def hunt():
    """Only Legendaries open: at add7's end of the shop an Arcana pack is opened, The Soul in it picked after a sale; a Small or Big Blind skipped for a
    Charm or an Ethereal Tag. Any other joker open, or the deck's box: add7's moves. Before the shop's end: add7's moves."""
    sim, lua, held, g = S["sim"], S["sim"].env.lua, S["sim"].env.jokers_held, S["g"]
    rare = {k: 1e-4 for k in LEGENDARY}
    (run, n, i), (brun, bn) = looks()
    pack = f"open_pack {i}"

    def shop(money=30):
        at(run, n)
        g.GAME.dollars = money
        sim.observe()
    shop()
    cost = int(lua.eval(f"G.shop_booster.cards[{i}].cost"))
    cards = int(lua.eval(f"G.shop_booster.cards[{i}].ability.extra"))
    c = priced(LEGENDARY, rare)
    got, own, note = decide(c, own="end_shop")
    mean = sum(c.v[k] for k in LEGENDARY) / len(LEGENDARY)          # none held: the pool is all five
    check(f"only Legendaries open, add7 ends the shop with ${30}: opens the Arcana pack (${cost}, {cards} cards), worth (1 - 0.997^{cards}) x the pool's mean",
          got == pack and note and note["why"] == "look" and abs(note["v"] - (1 - 0.997 ** cards) * mean) < 1e-3 * mean, (got, own, note, mean))
    opened = sim.H.state_name() in ("TAROT_PACK", "SPECTRAL_PACK")
    check("and the pack is open", opened, sim.H.state_name())
    got = then = None
    if opened:
        lua.execute("G.pack_cards.cards[1]:set_ability(G.P_CENTERS.c_soul)")
        lua.execute("G.jokers.config.card_limit = #G.jokers.cards")
        (got, *_), (then, *_) = decide(c), decide(c)
    check("The Soul in it, no slot free: a sale, then The Soul, and a Legendary is held", opened and got.startswith("sell_joker") and then.startswith("pick 1")
          and bool(LEGENDARY & set(held())), (got, then, held()))
    shop(cost - 1)
    got, own, note = decide(priced(LEGENDARY, rare), own="end_shop", step=False)
    check("a dollar short of the pack: add7's end of the shop", got == "end_shop", (got, note))
    for what, missing, deck in (("DNA open too", LEGENDARY | {"j_dna"}, False), ("the deck's box open", LEGENDARY, True)):
        shop()
        got, own, note = decide(priced(missing, rare, deck_open=deck), own="end_shop", step=False)
        check(f"{what}: add7's end of the shop, no pack", got == "end_shop", (got, note))
    shop()
    other = next(d for d in (desc(k) for k in range(len(sim.observe()["act"]))) if d.split()[0] in ("reroll", "buy", "redeem", "sell_joker"))
    got, own, note = decide(priced(LEGENDARY, rare), own=other, step=False)
    shop()
    mine, a7, _ = decide(priced(LEGENDARY, rare), step=False)
    check(f"before the shop's end ({other}, and add7's own move here, {a7}): add7's", got == other and (mine == a7 or a7 == "end_shop"), (got, other, mine, a7))
    shop()
    lua.execute("G.GAME.used_jokers.c_soul = true")
    got, own, note = decide(priced(LEGENDARY, rare), own="end_shop", step=False)
    check("a Soul card already made (no Showman): the game won't roll another, no pack", got == "end_shop", (got, note))


def hunt_skip():
    """Only Legendaries open: a Small or Big Blind skipped for a Charm or an Ethereal Tag, the pack opening; not for another tag, nor with DNA open."""
    sim, lua = S["sim"], S["sim"].env.lua
    rare = {k: 1e-4 for k in LEGENDARY}
    _, (brun, bn) = looks()
    v = priced(LEGENDARY, rare).prices.values(LEGENDARY)
    mean = sum(v.values()) / len(v)                                # none held: the pool is all five

    def blind(tag):
        at(brun, bn)
        lua.execute(f"local d = G.GAME.blind_on_deck; local e = G.blind_select_opts[d:lower()]:get_UIE_by_ID('tag_container');"
                    f" e.config.ref_table = Tag('{tag}', nil, d); G.GAME.round_resets.blind_tags[d] = '{tag}'")
        sim.observe()
    for tag, size, kind in (("tag_charm", 5, "TAROT_PACK"), ("tag_ethereal", 2, "SPECTRAL_PACK")):
        blind(tag)
        c = priced(LEGENDARY, rare)
        got, own, note = decide(c)
        check(f"only Legendaries open, a {tag} on the blind: skipped, worth (1 - 0.997^{size}) x the pool's mean, and its pack opens",
              got == "skip_blind" and own != got and abs(note["v"] - (1 - 0.997 ** size) * mean) < 1e-3 * mean and sim.H.state_name() == kind, (got, own, note, sim.H.state_name()))
        blind(tag)
        got, own, note = decide(priced(LEGENDARY | {"j_dna"}, rare), step=False)
        check(f"{tag}, DNA open too: add7's move", got == own, (got, own, note))
    blind("tag_economy")
    got, own, note = decide(priced(LEGENDARY, rare), step=False)
    check("an Economy Tag: add7's move", got == own, (got, own, note))


def steer():
    """play_save.py --gold-steer: at stake 8 with only Perkeo open, each run's first Soul makes Perkeo; other stakes and unflagged saves deal as
    before, the recorded seeds of fresh-001 and fresh-002 too; under it The Soul is worth the open Legendaries' mean while the first is to come."""
    import json
    import random
    from common import rand_seed
    from play_save import deal
    from priced import Priced, SOUL_LUA
    sim, lua = S["sim"], S["sim"].env.lua
    before = {n: rand_seed(random.Random(f"save-steer-check-{n}")) for n in range(1, 41)}
    check("stakes 1 to 7 under the flag, and every stake without it: the seed dealt now",
          all(deal(sim, "steer-check", n, s, steer)[0] == before[n] for n in before for s, steer in [(s, True) for s in range(1, 8)] + [(s, False) for s in range(1, 9)]))
    work = os.environ.get("BALATRO_WORK") or os.path.expanduser("~/balatro-work")
    for name in ("fresh-001.jsonl", "fresh-002.jsonl"):
        path, same, n = os.path.join(work, "saves", "fresh", name), True, 0
        if not os.path.exists(path):
            check(f"{name}: every recorded seed is the unflagged deal's", False, "no file")
            continue
        with open(path) as f:
            for line in f:
                try:
                    r = json.loads(line)
                except ValueError:          # a line still being written
                    continue
                same, n = same and deal(sim, name, r["run"], r["stake"])[0] == r["seed"], n + 1
        check(f"{name}: every recorded seed ({n}) is the unflagged deal's", same and n > 0)

    def only_perkeo(gold_all=False):
        lua.execute("for _, v in pairs(G.P_JOKER_RARITY_POOLS[4]) do local u = G.PROFILES[G.SETTINGS.profile].joker_usage; u[v.key] = u[v.key] or"
                    " {count = 1, order = v.order, wins = {}, losses = {}}; u[v.key].wins[8] = 1 end")
        if not gold_all:
            lua.execute("G.PROFILES[G.SETTINGS.profile].joker_usage.j_perkeo.wins = {}")
    first_soul = "create_card('Joker', G.jokers, true, nil, nil, nil, nil, 'sou').config.center.key"      # Card:use_consumeable, The Soul
    made, plain, drew = [], [], []
    for n in range(1, 21):
        sim.reset("AAAAAAAA", "b_blue", 8)
        only_perkeo()
        seed, k = deal(sim, "steer-check", n, 8, True)
        drew.append(k)
        sim.reset(seed, "b_blue", 8)
        made.append(str(lua.eval(first_soul)))
        sim.reset(before[n], "b_blue", 8)
        plain.append(str(lua.eval(first_soul)))
    check(f"under the flag, Gold, only Perkeo open: each run's first Soul makes Perkeo (20 runs; {sum(x > 1 for x in drew)} needed more than one candidate)",
          made == ["j_perkeo"] * 20, made)
    check(f"without it: {plain.count('j_perkeo')} of the same 20", plain.count("j_perkeo") < 20, plain)
    sim.reset("AAAAAAAA", "b_blue", 8)
    only_perkeo(gold_all=True)
    check("every Legendary Gold: the first candidate, as the game", deal(sim, "steer-check", 3, 8, True) == (before[3], 1))

    sim.reset(before[1], "b_blue", 8)
    if sim.H["soul_packs"] is None:
        lua.execute(SOUL_LUA, sim.H)
    worth = {}
    for steered in (True, False):
        c = Priced(lambda: frozenset({"j_perkeo"}), "b_blue", lambda: False, table(), steered=steered)
        c.v = c.prices.values({"j_perkeo"})
        worth[steered] = c.soul(sim)[0] / c.v["j_perkeo"]
    lua.execute("G.GAME.pseudorandom.Joker4 = 0.5")      # the run's first Legendary drawn, not Perkeo
    c.steered = True
    worth["after"] = c.soul(sim)[0] / c.v["j_perkeo"]
    from argparse import Namespace
    from play_save import sticker_pay
    flags = [sticker_pay(Namespace(win_counts=False, priced=True, gold_steer=g), sim, "b_blue").steered for g in (True, False)]
    check("--gold-steer reaches priced, and only it", flags == [True, False], flags)
    check("The Soul, only Perkeo open: all of Perkeo's value under the flag, a fifth without it, a fifth for a second Soul in the run",
          abs(worth[True] - 1) < 1e-9 and abs(worth[False] - 0.2) < 1e-9 and abs(worth["after"] - 0.2) < 1e-9, worth)


def hunt_whole():
    """Only Legendaries open, whole runs: it looks, and the runs replay move for move."""
    from collections import Counter
    why = Counter()
    for run in cc.RUNS[:3]:
        c = priced(LEGENDARY, {k: 1e-4 for k in LEGENDARY})
        ep = play(run, c)
        why.update(m["move"].split()[0] for m in c.log)
        check(f"run {run}, only Legendaries open, {len(c.log)} deviations: replays move for move", replays(ep, run))
        check("each a pack at add7's end of the shop, a skip, The Soul or a sale for it", all(m["own"].split()[0] == "end_shop" for m in c.log if m["move"].startswith("open_pack"))
              and all(m["key"] == "c_soul" for m in c.log), c.log)
    check("they open packs", why["open_pack"] > 0, why)


# ---------------- whole runs ----------------

def add7s_own():
    """Commons open, and Perkeo, which no shop sells: nothing pays for itself, whatever comes up."""
    missing, runs, same, stakes = COMMON | {"j_perkeo"}, (8945, 9104, 9148), [], []
    for run in runs:
        alone, c = play(run, None), priced(missing, {k: 0.05 for k in COMMON})
        ep = play(run, c)
        same.append(ep["desc"] == alone["desc"] and not c.log)
        stakes.append(play(run, cc.stake(missing))["desc"] != alone["desc"])
    check("nothing pays: add7's moves exactly, three whole runs", all(same), same)
    check("where goals.Stake's differ", any(stakes), stakes)


def whole():
    from collections import Counter
    done = Counter()
    for run in cc.RUNS[:3]:
        c = priced(set(S["sim"].env.joker_keys()))
        ep = play(run, c)
        done.update(m["why"] for m in c.log)
        check(f"run {run} with every joker missing, {len(c.log)} deviations: replays move for move", replays(ep, run))
        sold = [m for m in c.log if m["why"] == "sell"]
        check(f"every sale for a joker ({len(sold)}) is followed by a take", all(ep["desc"][m["step"] + 1].split()[0] in ("buy", "pick") for m in sold), sold)
        check("a take pays by itself: (v + V) x p / p0 > V", all((m["v"] + m["V"]) / table().ratio(m["ante"]) > m["V"] for m in c.log if m["why"] in ("take", "sell")), c.log)
        check("each noted with a gain above 0", all(m["gain"] >= 0 and m["own"] != m["move"] for m in c.log), c.log)
    check("they take jokers", done["take"] > 0, done)


def wiring():
    from argparse import Namespace
    from play_save import sticker_pay
    from priced import Priced
    import savelist
    sim = S["sim"]
    sim.reset("AAAAAAAA", "b_blue", 8)
    on, no = (sticker_pay(Namespace(win_counts=False, priced=w), sim, "b_blue") for w in (True, False))
    check("a save: only with --priced, with the record's open jokers and the deck's box ticked", isinstance(on, Priced) and not isinstance(no, Priced)
          and on.open_jokers() == savelist.left(sim, "joker") and not on.deck_open() and on.deck == "b_blue")
    ch = sim.env.challenge_ids()[0]
    c, asked = priced({"j_troubadour"}), []
    c.deviation = lambda *x: asked.append(x)
    sim.reset("AAAAAAAA", "b_challenge", 1, ch)
    decide(c, step=False)
    check("a challenge run: never asked", not asked)


CASES = (add7s_own, whole, hunt_whole, hunt, hunt_skip, steer, keeping, rare_among_commons, room, last_shop, soul, numbers, wiring)


def run_case(i):
    cc.OUT.clear()
    try:
        if "failed" in S:
            raise RuntimeError(S["failed"])
        CASES[i]()
    except BaseException:  # noqa: BLE001
        import traceback
        check(CASES[i].__name__, False, traceback.format_exc()[-600:])
    return list(cc.OUT)


def main():
    fails, names = 0, [c.__name__ for c in CASES]
    todo = [i for i, n in enumerate(names) if n in sys.argv[5:]] or range(len(CASES))
    with mp.get_context("spawn").Pool(2, initializer=init) as pool:
        for got in pool.imap(run_case, todo):
            for name, ok, note in got:
                print(f"{'ok  ' if ok else 'FAIL'} {name}" + (f"  ({note})" if note and not ok else ""), flush=True)
                fails += not ok
    print("ALL PASS" if not fails else f"FAILED: {fails}")
    raise SystemExit(1 if fails else 0)


if __name__ == "__main__":
    main()
