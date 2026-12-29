"""The order's turns in games (docs/hypotheses-cplusplus.md, 2026-12-29, the turns-in-games task). Under a minute, no replay:
G. machine independence: with the profile held fixed, played lists whose `seconds` are replaced (all 0, all 10^6, random) give the identical next
   run as the original, one run before, at and after each step's turn; each turn is the registered one, and a turn of N is N runs;
R. resume (train/agent_main.py restore): a run with no note gets the step and round an unbroken attempt gave it, from the order on the profile, or
   from a later note's "restored"; the next run is then the unbroken one's;
S. train/priced.py: when every move add7 ranks would sell a joker the rule keeps, add7's own move is played (no StopIteration).

  python3 tests/turns_games_check.py <game source> [--parts GRS]
"""
import argparse
import os
import random
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, d) for d in ("train", "harness", "tools", "tests")]
import savelist  # noqa: E402

FAILS = []
REGISTERED = {"gold": 552, "challenges": 776, "jokerless": 2197, "collection": 67, "stickers": 15088}


def check(name, ok, note=""):
    print(f"{'ok  ' if ok else 'FAIL'} {name}" + (f"  ({note})" if note and not ok else ""), flush=True)
    FAILS.extend([] if ok else [name])


def game(src):
    from savelist_check import new_save
    s = new_save(argparse.Namespace(src=src))
    s.reset("TURNS", "b_red", 1)
    s.H.apply_locked(s.env.lua.table_from([]))
    return s


def on(s, still, offered=20):
    """This list on the profile, everything unlocked, `offered` challenges in the menu."""
    from savelist_check import set_list
    set_list(s, still)
    g = s.env.lua.globals().G
    g.PROFILES[g.SETTINGS.profile].challenges_unlocked = offered


def runs(step, n, rnd=1, rng=None):
    rng = rng or random.Random(0)
    return [{"run": i + 1, "phase": step, "round": rnd, "goal": None, "seconds": round(rng.uniform(1, 12), 1), "back": "b_red", "stake": 8,
             "challenge": None, "progress": {"won": False}} for i in range(n)]


def said(got):
    run, note = got
    return (run.step, run.back, run.stake, run.challenge, run.program and run.program.goal, note) if run else (None, note)


def cases(s):
    """(name, list, step): a list on which `step` plays its free boxes and a later step has something."""
    J, last = "joker:j_joker", "challenge:" + savelist.JOKERLESS
    first = s.env.challenge_ids()[0]
    return [("gold", {J, "deck:b_red"}, "gold"), ("challenges", {"challenge:" + first, last}, "challenges"),
            ("jokerless", {J, last}, "jokerless"), ("collection", {"collect:c_ankh", J}, "collection"), ("stickers", {J}, "stickers")]


def part_g(a):
    s = game(a.src)
    turn = {f.__name__: t for f, t in savelist.ORDER if t is not None}
    check(f"G each turn is the registered one, in games: {turn}", turn == REGISTERED)
    rng = random.Random(1)
    scrambles = {"0 s": lambda r: 0.0, "10^6 s": lambda r: 1e6, "random": lambda r: rng.uniform(0, 1e5)}
    for name, still, step in cases(s):
        on(s, still)
        t = REGISTERED[step]             # the registered turn, so the points are the same whatever unit ORDER is in
        ok, seen = True, []
        for k in (t - 1, t, t + 1):
            played = runs(step, k)
            want = said(savelist.next_run(s, played))
            seen.append(f"{k}: {want[0]} r{want[-1]}")
            for how, f in scrambles.items():
                other = [dict(r, seconds=f(r)) for r in played]
                got = said(savelist.next_run(s, other))
                if got != want:
                    ok = False
                    seen.append(f"{how} -> {got[0]} r{got[-1]}")
        steps = [x.split(": ")[1].split()[0] for x in seen if ": " in x]
        yields = steps[0] == step and steps[1] != step or step == "stickers" and seen[1].endswith("r2")
        check(f"G {name}: the same next run under every scramble ({'; '.join(seen)}); {t} runs is the turn", ok and yields)


def part_r(a):
    import agent_main
    import play_save as ps
    s = game(a.src)
    J = "joker:j_joker"
    on(s, {J, "deck:b_red", "collect:c_ankh"})
    pick = lambda p: ps.pick(s, p)       # noqa: E731
    played = []
    while len(played) < 760:            # through Gold's turn (552), collection's (67) and into stickers
        nxt, _, note = pick(played)
        played.append({"run": len(played) + 1, "phase": nxt.step, "round": note, "goal": None, "seconds": 2.0, "back": nxt.back,
                       "stake": nxt.stake, "challenge": nxt.challenge, "progress": {"won": False}})
    seq = [(r["phase"], r["round"]) for r in played]
    blank = lambda i: {"run": i + 1, "back": None, "stake": 0, "challenge": None, "progress": {"won": False}, "round": None,   # noqa: E731
                       "phase": None, "seconds": 0.0, "goal": None}
    ok, notes = True, []
    for cut in (300, 551, 552, 618, 619, 700):           # inside Gold, its last run, the first after it, collection's last, stickers
        resumed = [dict(r) for r in played[:cut]] + [blank(cut)]
        back = agent_main.restore(resumed, pick)
        good = [(r["phase"], r["round"]) for r in resumed] == seq[:cut + 1] and back == {str(cut + 1): list(seq[cut])}
        good &= said(savelist.next_run(s, resumed)) == said(savelist.next_run(s, played[:cut + 1]))
        ok &= good
        notes.append(f"run {cut + 1} {resumed[-1]['phase']} r{resumed[-1]['round']}{'' if good else ' WRONG'}")
    check(f"R a run with no note gets the unbroken attempt's step and round: {', '.join(notes)}", ok)
    # a second restart: the run restored at the first is in the middle; the note of a later run says what it was
    resumed = [dict(r) for r in played[:560]]
    resumed[551] = blank(551)
    resumed[555]["restored"] = {"552": list(seq[551])}
    other = lambda p: (savelist.Run("stickers", "b_blue"), None, 9)       # noqa: E731  (the profile now would say something else)
    back = agent_main.restore(resumed, other)
    check(f"R a later note's \"restored\" wins over the profile as it is now: run 552 {resumed[551]['phase']} r{resumed[551]['round']}",
          (resumed[551]["phase"], resumed[551]["round"]) == seq[551] and back == {"552": list(seq[551])})


class _H:
    """The player view of a blind select with two jokers, add7's move a sale (what Priced.choose reads)."""
    game_won = False

    def __init__(self, moves):
        self.moves = moves

    def state_name(self):
        return "BLIND_SELECT"

    def action_desc(self, i):
        return self.moves[i - 1]

    def view_jokers(self):
        return "j_a j_b"

    def shop_ante(self):
        return 3


class _Table:
    """Prices for two open jokers, each worth keeping."""
    at_a_win = {"j_a": 0.0, "j_b": 0.0}
    decks = {"b_red": 1.0}

    def values(self, jokers):
        return {k: 5.0 for k in jokers}

    def ratio(self, ante):
        return 1.0


def part_s(a):
    import types
    import priced
    sim = types.SimpleNamespace(stake=8, challenge=None, H=_H(["sell_joker 1", "sell_joker 2"]), steps=0)
    policy = types.SimpleNamespace(ranked=lambda o: [1, 0])
    c = priced.Priced(lambda: {"j_a", "j_b"}, "b_red", lambda: True, table=_Table())
    try:
        got, note = c.choose(sim, policy, {"act": [0, 0]}, 0), ""
    except StopIteration:
        got, note = "StopIteration", "raised"
    check(f"S every ranked move sells a joker the rule keeps: add7's own move is played ({got})", got == 0, note)
    sim.H = _H(["sell_joker 1", "end_shop"])
    check("S with a move that keeps both, the rule still plays it (keep)", c.choose(sim, policy, {"act": [0, 0]}, 0) == 1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src")
    ap.add_argument("--parts", default="GRS")
    a = ap.parse_args()
    import torch
    torch.set_num_threads(1)
    for p in a.parts:
        try:
            globals()[f"part_{p.lower()}"](a)
        except Exception as e:  # noqa: BLE001  (a part that can't run on this code fails)
            check(f"{p} ran", False, f"{type(e).__name__}: {e}")
    print("ALL PASS" if not FAILS else f"FAILED: {', '.join(FAILS)}")
    raise SystemExit(1 if FAILS else 0)


if __name__ == "__main__":
    main()
