"""C+++ as one list (train/savelist.py; docs/hypotheses-cplusplus.md, 2026-12-23, the cplus3-list task), on the game:
L. on a new profile and on each save profile given: done + open = 525, and "all done" agrees with the game's own profile bar, also with
   every box ticked and with any one kind's box open;
O. the order: a new profile starts at the climb; on each save profile, and at different points of a save, the table names the right step;
   with any one box made impossible, every other open box still gets its turns; turns are kept over a stop; each step's turn is the registered one,
   in games (2026-12-29), and a turn of N is N runs;
N. what a box needs (2026-12-24, the lock-turns task): a lock past its old turn still gets the next run; a box whose need isn't met isn't
   offered; a needed box goes first in its step, past the step's turn; a step whose open boxes nothing needs yields at its turn;
Q. on a recorded save, at different runs of it, the table names the right step (--save);
P. tools/play_save.py really plays by it: a new save's runs are climbs, its record has what each run ticked, and it replays.
R. each kind of step played by the real tools/play_save.py, on the first 12 runs of tests/fixtures/ghost_dropped.jsonl with the order cut to
   that step: a lock's program opens its lock, a collection run and a Gold run with sticker pay go through, and each save replays.

The parts go side by side.

  python3 tests/savelist_check.py <game source> <weights> [--profiles a.json b.json ...] [--save s.jsonl] [--parts LONQPR] [--jobs 4]
"""
import argparse
import json
import os
import subprocess
import sys
import tempfile
from types import SimpleNamespace as NS

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, d) for d in ("train", "harness", "tools")]
PATHS = sys.path[:3]
import savelist  # noqa: E402

FAILS = []


def check(name, ok, note=""):
    print(f"{'ok  ' if ok else 'FAIL'} {name}" + (f"  ({note})" if note and not ok else ""), flush=True)
    FAILS.extend([] if ok else [name])


def new_save(a):
    from sim import Sim
    return Sim(a.src, save_mode=True, mode="ordered-capped", enc=4)


def wear(s, path):
    """A save's profile on this game. It goes on as a run starts, so one is started (which ticks nothing on a profile past run 1)."""
    prof = json.load(open(path))
    s.env.set_profile(prof, accrue=True)
    s.reset("SAVELIST", "b_red", 1)
    return prof


def set_list(s, still):
    """This list on the profile; an open deck has its win at stake 7, as after the climb."""
    savelist.put(s, still)
    for b in still:
        if b.startswith("deck:"):
            s.env.lua.execute("local k = ...; G.PROFILES[G.SETTINGS.profile].deck_usage[k] = "
                              "{ count = 1, order = G.P_CENTERS[k].order, wins = { [7] = 1 }, losses = {} }", b[5:])


# ---------------- the list ----------------

def part_l(a):
    import saves
    s = new_save(a)
    full = lambda: all(n >= of for n, of in (v for k, v in saves.bar(s).items() if k != "percent"))
    for p in [None] + a.profiles:
        prof = wear(s, p) if p else None
        done, still = len(savelist.done(s)), sum(len(savelist.left(s, k)) for k in savelist.KINDS)
        name = os.path.basename(p) if p else "a new profile"
        check(f"L {name}: {done} done + {still} open = 525; all done {savelist.finished(s)}, the game's bar {saves.bar(s)['percent']}%",
              done + still == 525 == len(savelist.boxes(s)) and savelist.finished(s) == full()
              and (not p or savelist.ticked(s, "joker") == set(prof["jokers_gold"]) and done > 300))
    savelist.put(s, set())
    ok = savelist.finished(s) and full()
    for kind in savelist.KINDS:
        savelist.put(s, {f"{kind}:{sorted(savelist.keys(s, kind))[0]}"})
        ok &= not savelist.finished(s) and not full()
    check("L with every box ticked both say done; with one box of any kind open neither does", ok)


# ---------------- the order ----------------

def turns(sim, played, games, blocked=()):
    """The table played on the profile as it stands, every run winning nothing: {step: runs}. What stands on it is only the turns (in games,
    2026-12-29; each run's 90 s decides nothing)."""
    got = {}
    while len(played) < games:
        run, note = savelist.next_run(sim, played)
        if run is None:
            break
        what = run.challenge or (run.program and run.program.goal) or run.back
        got.setdefault(run.step, []).append(what)
        played.append({"phase": run.step, "round": note, "goal": run.program.goal if run.program else None, "seconds": 90,
                       "back": run.back, "stake": run.stake, "challenge": run.challenge, "progress": {"won": False}})
    return got


def right_step(s):
    """What the table should name on a profile, said again from the game's own record."""
    opts = s.env.save_options()
    if min(opts["decks"].values()) < 8:
        return "climb"
    if savelist.lock_programs(s):
        return "locks"
    still = {k: savelist.left(s, k) for k in savelist.KINDS}
    if still["deck"]:
        return "gold"
    if still["challenge"] - {savelist.JOKERLESS} and opts["challenges"]:
        return "challenges"
    return "jokerless" if still["challenge"] else "collection" if still["collect"] else "stickers" if still["joker"] else None


def part_o(a):
    s = new_save(a)
    run, note = savelist.next_run(s, [])
    check(f"O a new profile starts at 1: {run}", (run.step, run.stake, note) == ("climb", 1, 1))
    for p in a.profiles:
        wear(s, p)
        run, _ = savelist.next_run(s, [])
        want = right_step(s)
        check(f"O {os.path.basename(p)}: {run and run.step}{' ' + run.program.goal if run and run.program else ''}, {len(savelist.done(s))}/525 done",
              (run and run.step) == want, f"should be {want}")
        if want == "locks":
            due, got = set(savelist.lock_programs(s)), []
            while savelist.next_run(s, [])[0].step == "locks":
                got.append(savelist.next_run(s, [])[0].program.goal)
                s.H.apply_locked(s.env.lua.table_from([k for ks in s.env.locked_keys().values() for k in ks if k != got[-1]]))
            check(f"O each opened as it is named, the {len(due)} locks all come, Stuntman last ({', '.join(got)})",
                  set(got) == due and len(got) == len(due) and got[-1] == max(due, key=lambda k: k == "j_stuntman"))
    # one list after another on a profile with everything unlocked
    s.H.apply_locked(s.env.lua.table_from([]))
    J, C, last = sorted(savelist.keys(s, "joker")), sorted(savelist.keys(s, "challenge") - {savelist.JOKERLESS}), "challenge:" + savelist.JOKERLESS
    rows = [({"deck:b_red", last, "joker:" + J[0]}, "gold"), ({"challenge:" + C[0], last, "collect:c_ankh"}, "challenges"),
            ({last, "collect:c_ankh", "joker:" + J[0]}, "jokerless"), ({"collect:c_ankh", "joker:" + J[0]}, "collection"),
            ({"joker:" + J[0]}, "stickers"), (set(), None)]
    got = []
    for still, _ in rows:
        set_list(s, still)
        got.append(savelist.next_run(s, [])[0])
    check(f"O with less and less open: {', '.join(r.step if r else 'done' for r in got)}", [r and r.step for r in got] == [w for _, w in rows])
    check("O the collection is on Ghost while a Spectral is open", got[3].back == "b_ghost" and got[3].stake == 1)
    # a locked joker can't be had: not its step, but its lock, plays (2026-12-24, locked-yields; in the same round since the lock-turns task)
    sd = "j_seeing_double"
    set_list(s, {"joker:" + sd, "collect:" + sd})
    s.H.apply_locked(s.env.lua.table_from([sd]))
    spent = [{"phase": "locks", "round": 1, "goal": sd, "seconds": 60, "back": "b_erratic", "stake": 1, "challenge": None, "progress": {"won": False}}]
    first, again = savelist.next_run(s, []), savelist.next_run(s, spent)
    s.H.apply_locked(s.env.lua.table_from([]))
    opened = savelist.next_run(s, spent)
    check(f"O with only a locked joker open: {first[0] and first[0].step} first; its turn spent, {again[0] and again[0].step} in round {again[1]}; "
          f"unlocked, {opened[0] and opened[0].step}",
          first[0] and (first[0].step, first[0].program and first[0].program.goal) == ("locks", sd)
          and again[0] and (again[0].step, again[0].program and again[0].program.goal, again[1]) == ("locks", sd, 1)
          and opened[0] and opened[0].step in ("collection", "stickers"))
    # nothing can be won: every open box still gets its turns. The registered turns (18,680 games a round) are checked as numbers; the rounds are
    # played with turns cut to a few games, the same code
    longest = {f.__name__: g for f, g in savelist.ORDER if g}
    check(f"O each turn is the registered one, in games: {longest}",
          longest == {"gold": 552, "challenges": 776, "jokerless": 2197, "collection": 67, "stickers": 15088})
    registered, short = savelist.ORDER, {"gold": 5, "challenges": 4, "jokerless": 3, "collection": 2, "stickers": 6}
    savelist.ORDER = tuple((f, short.get(f.__name__, g)) for f, g in registered)
    set_list(s, {"deck:b_red", "deck:b_black", "challenge:" + C[0], "challenge:" + C[1], last, "collect:c_ankh", "joker:" + J[0]})
    played = []
    t = turns(s, played, 2 * sum(short.values()) + 3)
    check(f"O with every box impossible, each still gets its turns: {', '.join(f'{k} {len(v)} runs' for k, v in t.items())}",
          set(t) == {"gold", "challenges", "jokerless", "collection", "stickers"} and set(t["gold"]) == {"b_red", "b_black"} and len(set(t["challenges"])) == 2
          and played[-1]["round"] >= 3)
    games = lambda step: sum(r["phase"] == step and r["round"] == 1 for r in played)      # noqa: E731
    check("O a turn of N games is N runs in the round: " + ", ".join(f"{k} {games(k)}" for k in short), all(games(k) == n for k, n in short.items()))
    at = len(played) // 2
    again = json.loads(json.dumps(played[:at]))
    turns(s, again, len(played))
    check("O a stopped save goes on with the same turns", again == played)
    savelist.ORDER = registered


def part_n(a):
    """Each list is on a profile with everything unlocked but the locks named; `games`: the runs the steps have had in this round."""
    s = new_save(a)
    s.reset("SAVELIST", "b_red", 1)
    p = s.env.lua.globals().G
    p = p.PROFILES[p.SETTINGS.profile]
    J, menu, last = "joker:j_joker", s.env.challenge_ids(), "challenge:" + savelist.JOKERLESS

    def nxt(still, locked=(), offered=20, **games):
        s.H.apply_locked(s.env.lua.table_from(list(locked)))
        set_list(s, still)
        p.challenges_unlocked = offered
        played = [{"phase": step, "round": 1, "goal": locked[0] if locked else None, "seconds": 90, "back": "b_red", "stake": 8,
                   "challenge": None, "progress": {"won": False}} for step, n in games.items() for _ in range(n)]
        run, turn = savelist.next_run(s, played)
        return run and (run.step, run.program.goal if run.program else run.challenge or run.back, turn)

    def says(name, got, want):
        check(f"N {name}: {got}", got == want, f"should be {want}")
    sd = "j_seeing_double"
    says("a lock past its old turn still gets the next run", nxt({"joker:" + sd, "collect:" + sd, last}, [sd], locks=60), ("locks", sd, 1))
    says("a voucher's lock too", nxt({"collect:v_petroglyph", last}, ["v_petroglyph"], locks=60), ("locks", "v_petroglyph", 1))
    says("a sticker isn't offered before Blue's Gold win, whatever Gold has had", nxt({J, "deck:b_blue"}, gold=600), ("gold", "b_blue", 1))
    says("Blue goes first at Gold while a sticker is open", nxt({J, "deck:b_blue", "deck:b_abandoned"}), ("gold", "b_blue", 1))
    says("nothing needs Blue with no sticker open", nxt({"deck:b_blue", "deck:b_abandoned"}), ("gold", "b_abandoned", 1))
    says("another deck yields at the step's turn", [nxt({J, "deck:b_red"}, gold=n) for n in (551, 552)], [("gold", "b_red", 1), ("stickers", "b_blue", 1)])
    says("a challenge that opens others has no turn", nxt({"challenge:" + c for c in menu} | {"collect:c_ankh"}, offered=5, challenges=800),
         ("challenges", min(menu[:5]), 1))
    says("one that opens none yields", nxt({"challenge:" + menu[0], last}, challenges=776), ("jokerless", savelist.JOKERLESS, 1))
    says("Jokerless yields at its turn", [nxt({J, last}, jokerless=n) for n in (2196, 2197)], [("jokerless", savelist.JOKERLESS, 1), ("stickers", "b_blue", 1)])
    says("a Legendary, unlocked as it is picked up, is played for while locked", nxt({"joker:j_perkeo"}, ["j_perkeo"]), ("stickers", "b_blue", 1))
    says("so is a joker that a career count unlocks", nxt({"joker:j_mr_bones", "collect:j_mr_bones"}, ["j_mr_bones"], collection=67), ("stickers", "b_blue", 1))


def part_q(a):
    """At the run where each phase of a recorded save began: the table names the right step."""
    import saves
    if not a.save:
        return
    runs = saves.read(a.save)
    marks = [i for i in (5, 15, 30) if i <= len(runs)]
    seen = []

    def each(i, run, sim):
        if i in marks:
            got, want = savelist.next_run(sim, []), right_step(sim)
            seen.append((i, got[0] and got[0].step, want))
    saves.replay(a.src, runs[:marks[-1]], each=each)
    check(f"O {os.path.basename(a.save)} at {len(seen)} points: {', '.join(f'run {i} {g}' for i, g, _ in seen)}",
          seen and all(g == w for _, g, w in seen), str([x for x in seen if x[1] != x[2]]))


def part_p(a):
    import saves
    with tempfile.TemporaryDirectory() as d:
        path = os.path.join(d, "listcheck.jsonl")
        cmd = [sys.executable, os.path.join(ROOT, "tools", "play_save.py"), "--src", a.src, "--weights", a.weights, "--save", path, "--last-run"]
        outs = [subprocess.run(cmd + [n], capture_output=True, text=True) for n in ("2", "3")]
        runs = saves.read(path) if os.path.exists(path) else []
        check("P a new save's first 3 runs, one stop between, are climbs in round 1 with what each ticked",
              all(p.returncode == 0 for p in outs) and [(r["phase"], r["round"]) for r in runs] == [("climb", 1)] * 3 and any(r["ticked"] for r in runs),
              (outs[-1].stdout + outs[-1].stderr)[-600:])
        if runs:
            sim, bad = saves.replay(a.src, runs)
            new = len(savelist.done(new_save(a)))
            check("P it replays, and the boxes its runs ticked are the record's", not bad["mismatches"] and not bad["unselectable"]
                  and len(savelist.done(sim)) - new == sum(len(r["ticked"]) for r in runs) and runs[-1]["open"] == 525 - len(savelist.done(sim)), str(bad))


PLAY = """
import sys
sys.path[:0] = {paths!r}
import savelist, play_save
def gold(*_): return savelist.Run("gold", "b_red", 8)      # no deck is at Gold on these 12 runs
savelist.ORDER = ((dict(locks=savelist.locks, collection=savelist.collection, gold=gold)[{step!r}], None),)
sys.argv = ["play_save.py"] + sys.argv[1:]
play_save.main()
"""


def part_r(a):
    import saves
    from concurrent.futures import ThreadPoolExecutor
    start = open(os.path.join(ROOT, "tests", "fixtures", "ghost_dropped.jsonl")).readlines()[:12]
    with tempfile.TemporaryDirectory() as d:
        def play(step, n):
            path = os.path.join(d, step + ".jsonl")
            with open(path, "w") as f:
                f.writelines(start)
            p = subprocess.run([sys.executable, "-c", PLAY.format(paths=PATHS, step=step), "--src", a.src, "--weights", a.weights, "--save", path,
                                "--last-run", str(12 + n)], capture_output=True, text=True)
            return p, saves.read(path)
        steps = {"locks": 5, "collection": 2, "gold": 2}
        with ThreadPoolExecutor(3) as pool:
            got = dict(zip(steps, pool.map(lambda s: play(s, steps[s]), steps)))
        for step, (p, runs) in got.items():
            new = runs[12:]
            say = "; ".join(f"{r['goal'] or r['back']} {r['abandoned'] or 'ended'}" + (f", unlocked {'+'.join(r['unlocked_jokers'])}" if r["unlocked_jokers"] else "")
                            for r in new)
            ok = p.returncode == 0 and len(new) == steps[step] and all(r["phase"] == step for r in new)
            if step == "locks":
                ok &= any(r["abandoned"] == "its lock opened" and r["goal"] in r["unlocked_jokers"] for r in new)
            check(f"R {step}: {say}", ok, (p.stdout + p.stderr)[-900:])
            _, bad = saves.replay(a.src, runs)
            check(f"R {step}: the save replays", not bad["mismatches"], str(bad["mismatches"])[:400])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src")
    ap.add_argument("weights")
    ap.add_argument("--profiles", nargs="*", default=[], help="save profiles (tools/save_profile.py)")
    ap.add_argument("--save", default="", help="a save's run list, for the order at different points of it")
    ap.add_argument("--parts", default="LONQPR")
    ap.add_argument("--jobs", type=int, default=4, help="parts going side by side")
    a = ap.parse_args()
    a.profiles = [os.path.abspath(p) for p in a.profiles]
    if len(a.parts) > 1 and a.jobs > 1:
        from concurrent.futures import ThreadPoolExecutor
        base = [sys.executable, os.path.abspath(__file__), a.src, a.weights, "--save", a.save, "--profiles", *a.profiles, "--parts"]
        with ThreadPoolExecutor(a.jobs) as pool:
            outs = list(pool.map(lambda p: subprocess.run(base + [p], capture_output=True, text=True), a.parts))
        for p, o in zip(a.parts, outs):
            print("\n".join(o.stdout.strip().split("\n")[:-1]) + ("" if o.returncode == 0 else "\n" + o.stderr[-1500:]), flush=True)
            FAILS.extend([p] if o.returncode else [])
    else:
        import torch
        torch.set_num_threads(1)
        for p in a.parts:
            globals()[f"part_{p.lower()}"](a)
    print("ALL PASS" if not FAILS else f"FAILED: {', '.join(FAILS)}")
    raise SystemExit(1 if FAILS else 0)


if __name__ == "__main__":
    main()
