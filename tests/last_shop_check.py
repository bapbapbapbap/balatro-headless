"""The last-shop rule of train/rehearse.py (docs/hypotheses-cplusplus.md, 2026-12-23, the last-shop task), on saved runs of copy c12, which
were played with DNA the only joker open. Each is played again as it was, with other jokers called needed from the last shop on:
1. up to the first time it would leave the last shop, the moves are the saved run's;
2. with nothing needed held or on sale it rerolls without a rehearsal, past 8 rerolls, until the money can't pay for a needed joker;
3. a needed joker on sale is rehearsed, without rehearsing leaving, and taken if it won in a rehearsal;
4. from there on no needed joker is sold, in the run or in a rehearsal; one held is still held at the end unless the game destroyed it;
5. every such run replays move for move; the real game's complete state is the same before and after a decision;
6. with more than 10 needed, and by default, Rehearser is as before, and tools/play_save.py uses the rule only with --last-shop.

  python3 tests/last_shop_check.py <game source> <weights> <c12.json> <c12.jsonl>
"""
import json
import multiprocessing as mp
import os
import random
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, d) for d in ("train", "harness", "tools")]
# case -> (run, needed, rehearsed rerolls allowed)
CASES = {
    "search": (9148, "j_dna", 2),                # $203 at the last shop, nothing needed held or on sale
    "search again": (9105, "j_dna", 1),          # $56
    "on sale": (9104, "j_lusty_joker", 0),       # $186, on sale for $5, no free slot
    "cheap on sale": (9154, "j_family", 0),      # $118, on sale for $1
    "sold in the boss": (9074, "j_stuntman", 1),        # the saved run sold it there and won
    "sold in the boss, too": (9159, "j_drunkard", 1),   # the same
    "destroyed by the game": (9029, "j_mr_bones", 0),   # it saves the run and is gone; the run is won
}
FEW = 10


def play(case):
    """One case: the run as saved up to the last shop, then the rule. What happened, as plain data."""
    import torch
    torch.set_num_threads(1)
    from argparse import Namespace
    import diff_check
    import goals
    import rehearse
    import rollout
    from play_save import load
    from rewards import REWARDS
    from unlock_search import Chain
    src, weights, profile, runs = sys.argv[1:5]
    number, key, rerolls = CASES[case]
    needs = {key}
    with open(runs) as f:
        old = next(r for r in map(json.loads, f) if r["run"] == number)
    args, sim, model, _ = load(Namespace(weights=weights, src=src, temp=0.0))
    sim.env.lua.execute(diff_check.DUMP, sim.H)
    sim.env.set_profile(json.load(open(profile)))
    out = {"case": case, "key": key, "sold": 0, "sold_in_copies": 0, "gone": [], "decisions": [], "first": None}
    step, copy = sim.step, rehearse.in_a_copy

    def watched_step(i):
        held, desc = sim.env.jokers_held(), str(sim.H.action_desc(i + 1)).split()
        got = step(i)
        if rule.shops:
            if desc[0] == "sell_joker" and held[int(desc[1]) - 1] == key:
                out["sold"] += 1
            elif key in held and key not in sim.env.jokers_held():
                out["gone"].append(desc[0])
        return got

    def watched_copy(fn):
        before = out["sold"]
        got, sold = copy(lambda: [fn(), out["sold"]])
        out["sold_in_copies"] += sold - before
        counts["futures"] += 1
        return got
    counts = {"futures": 0}
    sim.step, rehearse.in_a_copy = watched_step, watched_copy

    class Watched(rehearse.Rehearser):
        def decide(self, sim, policy):
            if out["first"] is None:
                out["first"] = len(sim.route)
            before, counts["futures"], n = sim.H.state_dump(), 0, len(self.log)
            seeds.clear()
            shop = [x[0] for x in rehearse.lines(sim.H.shop_jokers_now())]
            sales = [float(p) for _, p, room in rehearse.lines(sim.H.sales_now()) if room == "1"]
            got = super().decide(sim, policy)
            out["decisions"].append({
                "moves": got, "futures": counts["futures"], "left": any("end_shop" in m for m in seeds), "on_sale": key in shop,
                "held": key in sim.env.jokers_held(), "same": sim.H.state_dump() == before, "money": float(sim.H.money_now()),
                "best_sale": max(sales, default=0), "reroll": float(sim.env.lua.globals().G.GAME.current_round.reroll_cost),
                "log": self.log[n:]})
            return got

        def future(self, sim, policy, moves, seed, needs):
            seeds.append(moves[:1])
            return super().future(sim, policy, moves, seed, needs)
    seeds = []
    rule = Watched(lambda: needs, few=FEW, screen=2, confirm=8, keep=2, rerolls=rerolls)
    dna = {p.joker: p for p in goals.compile_stakes(sim, set(sim.env.joker_keys()) - {"j_dna"}, {}).values()}
    args.back, args.stake, args.chooser = old["back"], old["stake"], Chain([goals.Stake(lambda: dna, 4.0, 0.25), rule])
    ep = rollout.play_games(sim, model, REWARDS[args.reward], random.Random(0), args, 0, (model.state_dict(), [old["seed"]], "eval", 0, 0), set())[0]
    sim.step = step
    first = out["first"]
    out.update(won=bool(ep["progress"]["won"]), held=key in sim.env.jokers_held(), price=float(sim.env.lua.globals().G.P_CENTERS[key].cost),
               same_before=first is not None and ep["desc"][:first] == old["desc"][:first] and old["desc"][first].startswith("end_shop"))
    _, _, final, problems = sim.replay(old["seed"], old["back"], old["stake"], ep["acts"], ep["desc"])
    out["replays"] = not problems and final == ep["final"]
    return out


def units(check):
    """The rule's edges, without a game."""
    from rehearse import Rehearser

    class H:
        def __init__(self, money, shop, sales, reroll=5, prices="j_a 8", room=False, held=("j_x",)):
            self.t = money, shop, sales, reroll, prices, room
            self.view_jokers = lambda: " ".join(held)        # the player view's jokers (harness/view.lua)
        money_now = lambda s: s.t[0]
        shop_jokers_now = lambda s: s.t[1]
        sales_now = lambda s: s.t[2]
        reroll_cost = lambda s: s.t[3]
        shop_prices = lambda s: s.t[4]
        joker_room = lambda s: s.t[5]

    class Sim:
        def __init__(self, held=("j_x",), **k):
            self.H, self.env = H(held=held, **k), self
            self.jokers_held = lambda: list(held)

    class Told(Rehearser):
        def __init__(self, needs, worth, few=FEW):
            super().__init__(lambda: needs, few=few, screen=1, confirm=1, rerolls=1)
            self.worth, self.run, self.tried = worth, "t", []

        def future(self, sim, policy, moves, seed, needs):
            self.tried.append(moves)
            return self.worth.get(moves[0].split()[0], 0)

    def go(needs, worth, few=FEW, **sim):
        r = Told(needs, worth, few)
        return r.decide(Sim(**sim), None), len(r.tried), r
    full, room = "j_a 1 8 0", "j_a 1 8 1"
    got, n, _ = go({"j_a"}, {}, money=17, shop="", sales="1 1 1", reroll=10)
    check("$17, a $10 reroll, a $1 sale, an $8 joker: rerolls", got == ["reroll"] and n == 0, str(got))
    got, n, _ = go({"j_a"}, {}, money=16, shop="", sales="1 1 1", reroll=10)
    check("a dollar less: leaves, nothing rehearsed", got == [] and n == 0, str(got))
    got, n, _ = go({"j_a"}, {}, money=99, shop="", sales="1 1 1", prices="")
    check("no needed joker in the game's pool: leaves", got == [] and n == 0, str(got))
    got, n, _ = go({"j_a"}, {"sell_joker": 0}, money=99, shop=full, sales="1 1 1")
    check("on sale, but no rehearsal wins with it: rerolls on", got == ["reroll"] and n == 2, str((got, n)))
    got, _, r = go({"j_a"}, {"sell_joker": 1}, money=99, shop=full, sales="1 1 1")
    check("on sale and won with: taken; leaving isn't rehearsed", got == ["sell_joker 1", "buy 1"] and ["end_shop"] not in r.tried, str(got))
    got, _, _ = go({"j_a"}, {"sell_joker": 1}, money=5, shop=room, sales="1 3 0", room=True)
    check("a free slot and $5 for an $8 joker: the $3 sale pays for it", got == ["sell_joker 1", "buy 1"], str(got))
    got, _, _ = go({"j_a"}, {}, money=99, shop="", sales="1 3 0")
    check("no free slot and only a Negative joker to sell, which makes no room: leaves", got == [], str(got))
    got, _, r = go({"j_a"}, {"end_shop": 1}, money=99, shop="", sales="1 1 1", held=("j_a",))
    check("one held: leaving is rehearsed, as before", ["end_shop"] in r.tried, str(got))
    many = {"j_a"} | {f"j_{i}" for i in range(FEW)}
    for name, needs, few in (("11 needed", many, FEW), ("by default", {"j_a"}, 0)):
        got, _, r = go(needs, {}, few=few, money=99, shop="", sales="1 1 1")
        check(f"{name}: as before, a reroll is rehearsed against leaving", ["end_shop"] in r.tried and ["reroll", "end_shop"] in r.tried, str(got))
    from argparse import Namespace
    from play_save import last_boss
    use = {(re, ls, n): last_boss(Namespace(rehearse=re, last_shop=ls), lambda: set(range(n))) for re in (False, True) for ls in (False, True) for n in (0, 10, 11)}
    check("a save uses the rule only with --last-shop and 1 to 10 open; --rehearse stays as it was",
          {k for k, r in use.items() if r and r.ruled(range(k[2]))} == {(False, True, 10), (True, True, 10)}
          and all(bool(r) == (k[0] or k == (False, True, 10)) for k, r in use.items()), str(use))


def main():
    fails = []

    def check(name, ok, note=""):
        print(f"{'ok  ' if ok else 'FAIL'} {name}" + (f"  ({note[:600]})" if note and not ok else ""), flush=True)
        fails.extend([] if ok else [name])
    try:
        units(check)
    except Exception as e:  # noqa: BLE001
        check("the rule's edges", False, repr(e))
    with mp.get_context("spawn").Pool(len(CASES), maxtasksperchild=1) as pool:
        got = {r["case"]: r for r in pool.imap_unordered(play, CASES)}
    for case, r in got.items():
        d, note = r["decisions"], json.dumps({k: v for k, v in r.items() if k != "decisions"}) + json.dumps(r["decisions"][-1:])
        check(f"{case}: the moves before it would leave the last shop are the saved run's", r["same_before"], note)
        check(f"{case}: {len(d)} decisions leave the real game's complete state as it was", all(x["same"] for x in d), note)
        check(f"{case}: no needed joker sold after that, in the run or a rehearsal", not r["sold"] and not r["sold_in_copies"], note)
        check(f"{case}: replays move for move", r["replays"], note)
        idle = [x for x in d if not x["on_sale"] and not x["held"]]
        check(f"{case}: {len(idle)} looks with nothing needed held or on sale, no rehearsal", not any(x["futures"] for x in idle), note)
        check(f"{case}: leaving isn't rehearsed with none held", not any(x["left"] for x in d if not x["held"]), note)
    rolls = sum(x["moves"] == ["reroll"] for x in got["search"]["decisions"])
    check(f"search: {rolls} rerolls, more than 8", rolls > 8)
    for case in ("search", "search again"):
        x = got[case]["decisions"][-1]
        check(f"{case}: ends with the needed joker held, or with too little money to go on",
              x["held"] or x["on_sale"] or x["money"] - x["reroll"] + x["best_sale"] < got[case]["price"], json.dumps(x))
    for case in ("on sale", "cheap on sale"):
        x = got[case]["decisions"][0]
        check(f"{case}: rehearsed at the first look", x["futures"] > 0, json.dumps(x))
        check(f"{case}: taken, exactly if a rehearsal won with it", (x["moves"][-1:] != ["reroll"] and bool(x["moves"])) == (x["log"][0].get("value", 0) > 0), json.dumps(x))
    for case in ("sold in the boss", "sold in the boss, too"):
        r = got[case]
        check(f"{case}: the joker the saved run sold is held at the end", r["held"] or bool(r["gone"]), json.dumps(r)[:600])
    r = got["destroyed by the game"]
    check("destroyed by the game: Mr. Bones is gone at the win, and that is allowed", r["won"] and not r["held"] and r["gone"] == ["play"] and not r["sold"], json.dumps(r)[:600])
    print("ALL PASS" if not fails else f"FAILED: {len(fails)}: {'; '.join(fails)}")
    raise SystemExit(1 if fails else 0)


if __name__ == "__main__":
    main()
