"""The parts connected for the cplus3 saves (docs/hypotheses-v7.md, 2026-12-22, the cplus3-finish task):
A. tools/play_save.py --continue-locked: on a new profile the first run makes one save-and-continue, which unlocks the joker whose
   condition is continue_game; the next run makes none; the save replays. tools/play_saves.py passes it to every save;
B. the unlock runs still due are counted by the runs' phase, so raising --unlock-runs on a save that has gone on to challenge and
   sticker runs counts neither; --unlocks-only is finished by the same count;
C. the shop search scored by unlocks: the real game's complete state is left as it was; the same choices and worths with the hidden
   streams dealt again and the deck reordered; it acts in the shop only (an open pack is the unlock search's); a worth is the jokers
   unlocked plus H.unlock_worth; a copy in Endless Mode plays on; an unlock run with both searches replays;
D. --challenge-temp: each challenge's own temperature, any other run --temp; not together with --challenge-search on one challenge;
E. the pick rule: the offered, unwon challenge with the fewest runs so far, ties by id.

  python3 tests/save_wiring_check.py <game source> <weights> [A B C W D E]     (W: the worth, C's second half)
"""
import json
import os
import random
import subprocess
import sys
import tempfile
from argparse import Namespace
from types import SimpleNamespace as NS

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, d) for d in ("train", "harness", "tools")]
import saves  # noqa: E402

FAILS = []
MOVES, CAP = 60, 15          # part C plays this many moves of a run (several shops and packs), its copies this many


def check(name, ok, note=""):
    print(f"{'ok  ' if ok else 'FAIL'} {name}" + (f"  ({note})" if note and not ok else ""), flush=True)
    FAILS.extend([] if ok else [name])


def part_a(src, weights):
    with tempfile.TemporaryDirectory() as d:
        cmd = [sys.executable, os.path.join(ROOT, "tools", "play_saves.py"), "--src", src, "--weights", weights, "--dir", d,
               "--name", "wiring", "--saves", "1", "--workers", "1", "--last-run", "2"]
        p = subprocess.run(cmd, capture_output=True, text=True)
        path = os.path.join(d, "wiring-001.jsonl")
        runs = saves.read(path) if os.path.exists(path) else []
        got = [(r["continue"], r["continued"], "j_throwback" in r["unlocked_jokers"]) for r in runs]
        check("A play_saves: run 1 makes the save-and-continue and unlocks the joker that needs it, run 2 makes none",
              p.returncode == 0 and got == [(True, True, True), (False, False, False)], f"{got} {(p.stdout + p.stderr)[-300:]}")
        if runs:
            _, bad = saves.replay(src, runs)
            check("A the save replays on a new profile", not bad["mismatches"] and not bad["unselectable"], str(bad))


def part_b(src, weights):
    from play_saves import DECKS, finished
    base = [{"back": f"b_{i}", "stake": 8, "progress": {"won": True}} for i in range(DECKS)]
    run = lambda phase: {"back": "b_x", "stake": 1, "progress": {"won": False}, "phase": phase}
    played = base + [run("unlocks")] * 100 + [run("challenges")] * 40 + [run(None)] * 7
    check("B 100 unlock runs, then 47 others: 20 more are due at 120, none at 100, and none before Completionist+",
          saves.unlock_runs_due(played, 120) == 20 and saves.unlock_runs_due(played, 100) == 0
          and saves.unlock_runs_due(played[:5], 120) == 0, str(saves.unlock_runs_due(played, 120)))
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d, "s.jsonl")
        with open(p, "w") as f:
            f.writelines(json.dumps(r) + "\n" for r in played)
        check("B a save played for unlock runs only is finished at that many of them", finished(p, unlocks=100) and not finished(p, unlocks=101))


def setup(src, weights):
    """A save-mode game with add7 (and the test-only state dump and deck reorder), for parts C and W."""
    import torch
    torch.set_num_threads(1)
    import diff_check
    from model import make_model
    from sim import Sim, sim_kwargs
    ck = torch.load(weights, map_location="cpu", weights_only=False)
    cfg = dict(ck["provenance"]["config"])
    cfg.update(src=src, verify_wins=False, save_games="none", eval_temp=0.0, survive=0, shun_stickers=0, no_skip=0, back="b_red", stake=1,
               backs=[], stakes=[], challenges=[], stuck_ends=True, unlock_profile=None, sticker_profile=None, max_steps=MOVES)
    args = Namespace(**cfg)

    def new():
        s = Sim(src, args.mods, mode=args.actions, enc=args.enc, save_mode=True, **sim_kwargs(args))
        s.env.lua.execute(diff_check.DUMP, s.H)
        s.env.lua.execute("local H = ... function H.reorder_deck(s) if G.deck and #G.deck.cards > 1 then "
                          "G.deck:shuffle('test ' .. s) end end", s.H)
        return s
    sim = new()
    model = make_model(args, len(sim.vocab))
    model.load_state_dict(ck["model"])
    model.eval()
    return new, sim, model, args


def part_c(src, weights):
    import rollout
    from rehearse import in_a_copy
    from rewards import REWARDS
    from shop_search import ShopSearch
    from unlock_search import PACK_STATES, Chain, UnlockRehearser
    new, sim, model, args = setup(src, weights)
    seen = {"tried": 0, "same_state": 0, "again": 0, "same_again": 0, "pack_asked": 0, "pack_tried": 0, "states": []}

    class Checked(ShopSearch):
        def choose(self, sim, policy, o, a):
            state, before, k, n, s = sim.H.state_name(), sim.H.state_dump(), len(self.log), self.n, self.seen
            got = ShopSearch.choose(self, sim, policy, o, a)
            seen["pack_asked"] += state in PACK_STATES
            if len(self.log) == k:
                return got
            seen["tried"] += 1
            seen["states"].append(state)
            seen["pack_tried"] += state in PACK_STATES
            seen["same_state"] += sim.H.state_dump() == before
            if seen["again"] < 3:
                after = self.log, self.n, self.seen

                def again():
                    sim.H.reorder_deck("another hidden order")
                    sim.H.redeal("another hidden future")
                    self.log, self.n, self.seen = self.log[:k], n, s
                    return [ShopSearch.choose(self, sim, policy, o, a), self.log[k:]]
                other = in_a_copy(again)
                self.log, self.n, self.seen = after
                seen["again"] += 1
                seen["same_again"] += other == json.loads(json.dumps([got, self.log[k:]]))
            return got

    search = Checked(futures=2, horizon="boss", value="unlocks", states=("SHOP",), cap=CAP)
    args.chooser = Chain([search, UnlockRehearser(futures=1, keep=1, cap=CAP)])
    ep = rollout.play_games(sim, model, REWARDS[args.reward], random.Random(0), args, 0,
                            (model.state_dict(), ["WIRINGC1"], "eval", 0, 0), set())[0]
    t = seen["tried"]
    check(f"C {t} shop searches scored by unlocks leave the real game's complete state as it was", t >= 3 and seen["same_state"] == t, str(seen))
    check(f"C no peeking: the same choices and worths, {seen['again']} searched again", seen["again"] >= 1 and seen["same_again"] == seen["again"], str(seen))
    check(f"C the shop only: asked in {seen['pack_asked']} pack decisions, tried in none", seen["pack_asked"] > 0 and seen["pack_tried"] == 0
          and set(seen["states"]) == {"SHOP"}, str(seen))
    check("C its log has its own name beside the unlock search's", set(args.chooser.log) == {"shop_unlocks", "unlocks"}, str(set(args.chooser.log)))
    run = {"seed": ep["seed"], "back": ep["back"], "stake": ep["stake"], "acts": ep["acts"], "desc": ep["desc"], "final": ep["final"],
           "n": ep["n"], "progress": ep["progress"], "endless": bool(sim.H.endless_entered), "actions": args.actions, "enc": args.enc}
    problems = saves.replay_run(new(), run)
    check(f"C an unlock run with both searches ({ep['n']} moves, ante {ep['progress']['ante']}) replays", not problems, str(problems))


def part_w(src, weights):
    import rollout
    from rehearse import in_a_copy
    from shop_search import ShopSearch
    _, sim, model, args = setup(src, weights)
    # the worth itself, against the unlock search's own reads; and in Endless Mode, where the sim's game_won stays true
    policy = rollout.Policy(sim, model, args)
    o = sim.reset("WIRINGC2", "b_red", 1)
    while sim.H.state_name() != "SHOP":
        sim.step(policy(o))
        o = sim.observe()
    text = sim.H.action_desc(policy(o) + 1)
    one = ShopSearch(horizon="boss", value="unlocks", states=("SHOP",), cap=1)
    one.start("t")
    one._lua(sim)

    def direct():
        sim.H.redeal("w")
        sim.observe()
        sim.step(policy(o))
        return float(sim.H.unlock_worth(True))
    check("C the worth after one move with no unlock is H.unlock_worth", abs(one.worth(sim, policy, text, "w") - in_a_copy(direct)) < 1e-9)

    steps = {}

    def endless(flag):
        def go():
            sim.H.game_won, sim.H.endless_entered = flag, flag
            real, n = sim.step, [0]

            def step(i):
                n[0] += 1
                return real(i)
            sim.step = step
            s = ShopSearch(horizon="boss", value="unlocks", states=("SHOP",), cap=5)
            s.start("t")
            import rehearse
            rehearse.in_a_copy = lambda fn: fn()        # already in a copy
            s.worth(sim, policy, text, "w")
            return n[0]
        return in_a_copy(go)
    steps = {f: endless(f) for f in (False, True)}
    check("C a copy in Endless Mode plays on as any other", steps[True] == steps[False] == 5, str(steps))


def part_d(src, weights):
    import play_save
    t = play_save.challenge_temps(["c_jokerless_1=1", "c_city_1=0.5"])
    check("D a temperature by challenge, any other run --temp", [play_save.run_temp(c, t, 0.0) for c in ("c_jokerless_1", "c_city_1", "c_knife_1", None)]
          == [1.0, 0.5, 0.0, 0.0], str(t))
    base = [sys.executable, os.path.join(ROOT, "tools", "play_save.py"), "--src", src, "--weights", weights, "--save", "/nonexistent/x.jsonl"]
    p = subprocess.run(base + ["--challenge-temp", "c_jokerless_1=1", "--challenge-search", "c_jokerless_1"], capture_output=True, text=True)
    check("D refused with --challenge-search on the same challenge", p.returncode != 0 and "temperature 0" in p.stderr, p.stderr[-300:])


def part_e(src, weights):
    def sim(offered, won):
        ids = ["c_a", "c_b", "c_c", "c_d"]
        return NS(env=NS(challenge_ids=lambda: ids, progress_record=lambda: {"challenges": {c: 1 for c in won}},
                         save_options=lambda: {"challenges": offered}))
    runs = [{"challenge": c} for c in ("c_a", "c_a", "c_b", None, "c_c", "c_c")]
    got = [saves.next_challenge(sim(["c_a", "c_b", "c_c"], []), runs)[0],            # fewest: b
           saves.next_challenge(sim(["c_a", "c_b", "c_c"], ["c_b"]), runs)[0],       # b is won: a and c tie, by id a
           saves.next_challenge(sim(["c_c", "c_b", "c_a"], []), [])[0],              # none played: by id a
           saves.next_challenge(sim(["c_a", "c_b", "c_c", "c_d"], []), runs)[0]]     # d is new: 0 runs
    check("E the offered, unwon challenge with the fewest runs so far, ties by id", got == ["c_b", "c_a", "c_a", "c_d"], str(got))


def main():
    src, weights = sys.argv[1:3]
    for p in sys.argv[3:] or list("ABCWDE"):
        try:
            globals()[f"part_{p.lower()}"](src, os.path.abspath(weights))
        except Exception as e:
            check(f"{p} runs", False, f"{type(e).__name__}: {e}")
    print("ALL PASS" if not FAILS else f"FAILED: {', '.join(FAILS)}")
    raise SystemExit(1 if FAILS else 0)


if __name__ == "__main__":
    main()
