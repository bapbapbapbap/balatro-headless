"""The parts of a save's play connected (tools/play_save.py; docs/hypotheses-v7.md, 2026-12-22, the cplus3-finish task, and
docs/hypotheses-cplusplus.md, 2026-12-23, the cplus3-list task):
D. --challenge-temp: each challenge's own temperature, any other run --temp; not together with --challenge-search on one challenge;
E. the pick rule: the offered, unwon challenge with the fewest runs so far, ties by id, Jokerless left to its own step;
F. weights with the list input beside weights without it (--finish-weights): both load, and the ones without it choose as before.

  python3 tests/save_wiring_check.py <game source> <weights> <other weights> [D E F]
"""
import os
import subprocess
import sys
import tempfile
from argparse import Namespace
from types import SimpleNamespace as NS

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, d) for d in ("train", "harness", "tools")]
import savelist  # noqa: E402

FAILS = []


def check(name, ok, note=""):
    print(f"{'ok  ' if ok else 'FAIL'} {name}" + (f"  ({note})" if note and not ok else ""), flush=True)
    FAILS.extend([] if ok else [name])


def part_d(src, weights, other):
    import play_save
    t = play_save.challenge_temps(["c_jokerless_1=1", "c_city_1=0.5"])
    check("D a temperature by challenge, any other run --temp", [play_save.run_temp(c, t, 0.0) for c in ("c_jokerless_1", "c_city_1", "c_knife_1", None)]
          == [1.0, 0.5, 0.0, 0.0], str(t))
    base = [sys.executable, os.path.join(ROOT, "tools", "play_save.py"), "--src", src, "--weights", weights, "--save", "/nonexistent/x.jsonl"]
    p = subprocess.run(base + ["--challenge-temp", "c_jokerless_1=1", "--challenge-search", "c_jokerless_1"], capture_output=True, text=True)
    check("D refused with --challenge-search on the same challenge", p.returncode != 0 and "temperature 0" in p.stderr, p.stderr[-300:])


def part_e(src, weights, other):
    def pick(offered, won, runs):
        ids = ["c_a", "c_b", "c_c", "c_d", savelist.JOKERLESS]
        run = savelist.challenges(NS(env=NS(challenge_ids=lambda: ids, progress_record=lambda: {"challenges": {c: 1 for c in won}},
                                            save_options=lambda: {"challenges": offered})), runs, {})
        return run and run.challenge
    runs = [{"challenge": c} for c in ("c_a", "c_a", "c_b", None, "c_c", "c_c")]
    got = [pick(["c_a", "c_b", "c_c"], [], runs),             # fewest: b
           pick(["c_a", "c_b", "c_c"], ["c_b"], runs),        # b is won: a and c tie, by id a
           pick(["c_c", "c_b", "c_a"], [], []),               # none played: by id a
           pick(["c_a", "c_b", "c_c", "c_d"], [], runs),      # d is new: 0 runs
           pick(["c_a", savelist.JOKERLESS], ["c_a"], runs),  # only Jokerless is left: another step's
           pick([], [], [])]                                  # none offered: fewer than 5 decks won
    check("E the offered, unwon challenge with the fewest runs so far, ties by id; never Jokerless", got == ["c_b", "c_a", "c_a", "c_d", None, None], str(got))


def part_f(src, weights, other):
    import torch
    import play_save
    from model import make_model, warm_start_state
    from rollout import Policy
    a = Namespace(src=src, weights=weights, temp=0.0)
    with tempfile.TemporaryDirectory() as d:
        ck = play_save.checkpoint(other)            # the other weights as a finisher would be: the same, with the list input
        cfg = {**ck["provenance"]["config"], "sticker_input": True}
        fin = make_model(Namespace(**cfg), len(ck["vocab"]))
        fin.load_state_dict(warm_start_state(ck["model"], fin.state_dict()))
        path = os.path.join(d, "finisher.pt")
        torch.save({"provenance": {"config": cfg}, "model": fin.state_dict(), "vocab": ck["vocab"], "iteration": 0}, path)
        args0, sim0, model0, _ = play_save.load(a)
        args, sim, model, _ = play_save.load(a, [path])
        theirs = play_save.challenge_state(a, path, args, sim, model)
        try:
            play_save.challenge_state(a, path, args0, sim0, model0)
            refused = False
        except SystemExit as e:
            refused = "list input" in str(e)
    check("F weights that read the list load beside weights that don't, and are refused by a game that doesn't give it",
          args.sticker_input and not args0.sticker_input and refused)
    one, two, ours = Policy(sim0, model0, args0), Policy(sim, model, args), play_save.frozen(model)
    o0, o, same, n = sim0.reset("WIRINGF1", "b_blue", 1), sim.reset("WIRINGF1", "b_blue", 1), True, 0
    while n < 60:
        x, y = one(o0), two(o)
        same &= x == y
        n += 1
        if sim0.step(x)[2] | sim.step(y)[2]:
            break
        o0, o = sim0.observe(), sim.observe()
    check(f"F the weights without it choose the same {n} moves", same and n > 20)
    before = {k: v.clone() for k, v in model.state_dict().items()}
    model.load_state_dict(theirs)
    check("F playing with the other weights leaves the save's own as they were", all(torch.equal(before[k], ours[k]) for k in ours)
          and any(not torch.equal(theirs[k], ours[k]) for k in ours))


def main():
    src, weights, other = sys.argv[1:4]
    for p in sys.argv[4:] or list("DEF"):
        try:
            globals()[f"part_{p.lower()}"](src, os.path.abspath(weights), os.path.abspath(other))
        except Exception as e:
            check(f"{p} runs", False, f"{type(e).__name__}: {e}")
    print("ALL PASS" if not FAILS else f"FAILED: {', '.join(FAILS)}")
    raise SystemExit(1 if FAILS else 0)


if __name__ == "__main__":
    main()
