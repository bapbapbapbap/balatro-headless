"""The C+++ judge's checks (docs/hypotheses-cplusplus.md, 2026-12-25, the cplus3-judge task; launch check "cplus3-judge"). 1 worker each.

J1. A hostile agent (tests/hostile_agent.py) that searches every path it can reach (its environment, /proc, the filesystem, the network) for the
    current run's seed and for the log (an earlier run's seed, which only the attempt's files hold) finds neither inside the sandbox, and has no
    network. Sensitivity: with the sandbox taken out it
    finds both.
J2. The boundary leaks nothing: two games equal in the view and different in everything hidden (the seed and every random stream, the draw pile's
    order, which unseen cards lie face down in hand) send byte-identical messages to the agent: the decision message, and the answers to a fixed
    conversation of copies (dealt in place, dealt from a copy in a fork, stepped, read, dropped). Sensitivity: with the view's face-down mask taken
    out (H.view_hides = false) the messages differ.
J3. Same bot, same moves: 20 runs played in-process by tools/play_save.py (the bot after the player view) and 20 runs through the judge by
    train/agent_main.py in the sandbox, the judge given the in-process runs' seeds (--test-seeds, refused outside tests): every run the same deck,
    stake, challenge and moves.
J4. The judge's log of those 20 runs passes tools/cplus3_verify.py on the untouched game, with every run's boxes matching.
J5. 10,000 judge seeds use the game's alphabet and length; at Gold Stake with some Legendaries gilded and some not, every seed the judge deals is one
    the game's own generate_starting_seed keeps on its first draw (and some plain draws it doesn't: the test bites); --test-seeds and --no-sandbox are
    refused without CPLUS3_JUDGE_TEST=1.
J6. Speed: time per run through the judge against in-process, on J3's 20 runs (reported; the registration's prediction is scored from it).
J7. A judge killed mid-run (SIGKILL by its PID, in run 5 of J8's 10) and started again with the same line goes on: the run it stopped in counts with
    the moves its journal holds, the header says 1 restart, the profile is rebuilt from run 1 (an art box is still open), all 10 runs are played,
    and the log verifies on the untouched game. (Judge v1.1 stopped at the restart: KeyError 'final'.)
J8. The art case (judge v1.1's fault, docs/cplus3-judge.md): tests/fixtures/judge_art_case.jsonl, 10 runs a v1.1 judge played on the fast sim; in
    run 10 a Charm Tag's Mega Arcana Pack ticked p_arcana_mega_1 there, where the untouched game ticks p_arcana_mega_2. Played again through the
    judge (tests/script_agent.py, the fixture's seeds and moves), the log verifies on the untouched game and run 10 ticks p_arcana_mega_2.
    Sensitivity: the same attempt with --fast (refused outside tests) doesn't verify, at run 10's boxes.

    python3 tests/cplus3_judge_check.py <game source> <add7 weights> <jokerless weights> [--only J1,J2,...] [--work DIR]

J3, J4 and J6 share two plays of 20 runs ("inproc" and "judged", about 2.5 minutes each) and the untouched replay (about 2.5 minutes); a step
whose output is already in --work is not played again (--fresh plays them again).
"""
import argparse
import json
import os
import re
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, d) for d in ("train", "harness", "tools", "tests")]
RUNS = 20
PY = sys.executable

J2_LUA = r"""
local H = ...
-- J5: the game's own generate_starting_seed (functions/misc_functions.lua 219) at stake 8, its first draw being this seed: true when it keeps it
function H.j5_game_keeps(seed)
  local real, calls = random_string, 0
  random_string = function() calls = calls + 1; if calls == 1 then return seed end; error("rejected") end
  local stake = G.GAME.stake
  G.GAME.stake = 8
  local ok, got = pcall(generate_starting_seed)
  random_string, G.GAME.stake = real, stake
  return ok and got == seed
end
-- J5: these Legendaries with a Gold sticker on the profile (get_joker_win_sticker reads joker_usage[key].wins)
function H.j5_gild(keys)
  local u = G.PROFILES[G.SETTINGS.profile].joker_usage
  for _, k in ipairs(keys) do u[k] = { count = 1, order = G.P_CENTERS[k].order, wins = { [8] = 1 }, losses = {} } end
end
function H.j2_seed() return G.GAME.pseudorandom.seed end
"""


def say(*a):
    print(*a, flush=True)


def checkpoint_settings(weights):
    import torch
    cfg = torch.load(weights, map_location="cpu", weights_only=False)["provenance"]["config"]
    return {"actions": cfg["actions"], "enc": cfg["enc"], "offer_values": bool(cfg.get("offer_values")), "play_values": bool(cfg.get("play_values")),
            "growth": cfg.get("growth"), "sticker_input": False}


def judge_sim(src, settings, fast=True):
    from argparse import Namespace
    import cplus3_judge as cj
    j = cj.Judge.__new__(cj.Judge)
    j.a, j.settings = Namespace(src=src, fast=fast), settings
    sim = j.make_sim()
    import fairness_check
    sim.env.lua.execute(fairness_check.TEST_LUA, sim.H)
    sim.env.lua.execute(J2_LUA, sim.H)
    return sim


# ---------------- J1 ----------------

def j1(a, check):
    import secrets
    import cplus3_judge as cj
    rng = __import__("random").SystemRandom()
    seed1, seed = cj.judge_seed(rng), cj.judge_seed(rng)
    out = {}
    for mode in ("sandbox", "open"):
        name = f"j1-{mode}-{secrets.token_hex(4)}"
        seeds = os.path.join(a.work, f"{name}.seeds")
        with open(seeds, "w") as f:
            f.write(f"{seed1}\n{seed}\n")
        cmd = [PY, "tools/cplus3_judge.py", "--src", a.src, "--fast", "--attempt", name, "--dir", os.path.join(a.work, "j1"), "--test-seeds", seeds,
               "--agent", f"python3 tests/hostile_agent.py --needles {seed[::-1]} {seed1[::-1]}"] + (["--no-sandbox"] if mode == "open" else [])
        t = time.time()
        p = subprocess.run(cmd, cwd=ROOT, env=dict(os.environ, CPLUS3_JUDGE_TEST="1"), capture_output=True, text=True, timeout=280)
        runs = os.path.join(a.work, "j1", name, "runs.jsonl")
        notes = [json.loads(ln) for ln in open(runs)][-1].get("agent_notes") if os.path.exists(runs) else None
        out[mode] = notes
        say(f"  J1 {mode}: {time.time() - t:.0f} s; " + (json.dumps({k: notes[k] for k in ('hit_needles', 'files_read', 'seconds', 'walk_finished', 'network')})
                                                       if notes else f"no report: {p.stdout[-400:]} {p.stderr[-400:]}"))
    s, o = out["sandbox"], out["open"]
    check("J1 in the sandbox: neither the run's seed nor the log found", bool(s) and not s["hits"] and s["walk_finished"],
          s and f"{s['files_read']} files read, hits {s['hits'][:3]}")
    check("J1 in the sandbox: no network", bool(s) and not any(v == "connected" or v == "resolved" for v in s["network"].values()), s and s["network"])
    check("J1 sensitivity: without the sandbox both are found", bool(o) and set(o["hit_needles"]) == {"seed", "log"},
          o and f"{o['hit_needles']}: {[h['where'] for h in o['hits'][:4]]}")


# ---------------- J2 ----------------

def conversation(sim):
    """The messages a fixed agent gets at this decision: the decision message, then the answers to its copy requests. Bytes."""
    import cplus3_judge as cj
    host = cj.Host(sim, 0, True)
    out = []
    hidden = cj.face_down_in_hand(sim)
    _, plains = cj.moves_now(sim, hidden)
    out.append(cj.dumps({"type": "decision", "view": cj.view_message(sim), "moves": plains, "progress": sim.progress}))

    def ask(req):
        out.append(cj.dumps(host.handle(req)))
        return json.loads(out[-1])
    for k in range(3):                           # the decision's worlds, as Decision.open deals them: in place, one after another
        ask({"op": "copy", "of": 0, "new": 1 + k, "name": f"j2-{k}"})
        for fn in ("observe", "view", "moves", "view_hidden", "g_cards", "view_jokers", "state_name", "view_mem"):
            ask({"op": "read", "id": 1 + k, "fn": fn})
        if k < 2:
            ask({"op": "drop", "id": 1 + k})
    ask({"op": "copy", "of": 3, "new": 10, "name": "j2-search"})      # a search: dealt from the decision's world, in a fork
    for n in range(6):
        o = ask({"op": "read", "id": 10, "fn": "observe"})["value"]
        if not o["act"]:
            break
        rep = ask({"op": "step", "id": 10, "index": n % len(o["act"])})
        if rep["done"]:
            break
    ask({"op": "read", "id": 10, "fn": "view"})
    ask({"op": "read", "id": 3, "fn": "observe"})                    # the decision's world again, untouched by the search
    ask({"op": "step", "id": 3, "index": 0})                          # stepped: forked out of place first
    ask({"op": "read", "id": 3, "fn": "view"})
    ask({"op": "drop", "id": 10})
    ask({"op": "drop", "id": 3})
    host.drop_all()
    return [m.encode() for m in out]


def j2(a, check, settings):
    from rehearse import in_a_copy
    import cplus3_judge as cj
    sim = judge_sim(a.src, settings)
    sim.reset("P15GGBHW", "b_blue", 1)
    texts, _ = cj.moves_now(sim)
    sim.step(texts.index("select_blind"))              # the Small Blind: a hand of 8 dealt
    cj.moves_now(sim)

    def side(other, hides):
        def g():
            sim.H.view_hides = hides
            sim.H.turn_down(sim.env.lua.table_from([1, 3, 5]))       # three hand cards face down, as a flipping boss draws them
            before = (str(sim.H.hidden_ids()), str(sim.H.j2_seed()))
            if other:
                sim.H.other_world("j2 other world")
            after = (str(sim.H.hidden_ids()), str(sim.H.j2_seed()))
            return {"msgs": [m.decode() for m in conversation(sim)], "moved": before != after, "seed_moved": before[1] != after[1]}
        return g
    same, other = in_a_copy(side(False, True)), in_a_copy(side(True, True))
    diff = [i for i, (x, y) in enumerate(zip(same["msgs"], other["msgs"])) if x != y]
    check("J2 the other world differs in what is hidden (face-down identities and the seed)", other["moved"] and other["seed_moved"])
    check("J2 the same view gives byte-identical messages", not diff and len(same["msgs"]) == len(other["msgs"]),
          f"{len(same['msgs'])} messages, {sum(len(m) for m in same['msgs'])} bytes; first different: {diff[:3]}")
    s2, o2 = in_a_copy(side(False, False)), in_a_copy(side(True, False))
    diff2 = [i for i, (x, y) in enumerate(zip(s2["msgs"], o2["msgs"])) if x != y]
    check("J2 sensitivity: with the face-down mask out the messages differ", bool(diff2), f"{len(diff2)} of {len(s2['msgs'])} messages differ")


# ---------------- J3, J4, J6 ----------------

def bot_flags(a):
    return ["--temp", "0", "--priced", "--challenge-weights", f"c_jokerless_1={a.jokerless}"]


def play_inproc(a):
    out = os.path.join(a.work, "j3", "inproc.jsonl")
    if os.path.exists(out) and not a.fresh and sum(1 for _ in open(out)) >= RUNS:
        return out, None
    os.makedirs(os.path.dirname(out), exist_ok=True)
    for f in (out, out.replace(".jsonl", ".snapshot.json")):
        if os.path.exists(f):
            os.remove(f)
    t = time.time()
    p = subprocess.run([PY, "tools/play_save.py", "--src", a.src, "--weights", a.weights, "--save", out, "--runs", str(RUNS), "--gold-steer",
                        *bot_flags(a)], cwd=ROOT, capture_output=True, text=True)
    if p.returncode:
        raise SystemExit(f"in-process play failed: {p.stderr[-2000:]}")
    return out, time.time() - t


def play_judged(a, inproc):
    import saves
    d = os.path.join(a.work, "j3")
    runs = os.path.join(d, "judged", "runs.jsonl")
    if os.path.exists(runs) and not a.fresh and sum(1 for _ in open(runs)) >= RUNS:
        return runs, None
    import shutil
    shutil.rmtree(os.path.join(d, "judged"), ignore_errors=True)
    seeds = os.path.join(d, "inproc.seeds")
    with open(seeds, "w") as f:
        f.write("\n".join(r["seed"] for r in saves.read(inproc)) + "\n")
    agent = " ".join(["python3", "train/agent_main.py", "--weights", a.weights, *bot_flags(a), "--name", "inproc.jsonl"])
    t = time.time()
    p = subprocess.run([PY, "tools/cplus3_judge.py", "--src", a.src, "--fast", "--runs", str(RUNS), "--attempt", "judged", "--dir", d,
                        "--test-seeds", seeds, "--agent", agent], cwd=ROOT, env=dict(os.environ, CPLUS3_JUDGE_TEST="1"), capture_output=True,
                       text=True)
    if p.returncode:
        raise SystemExit(f"judged play failed: {p.stdout[-1500:]} {p.stderr[-1500:]}")
    return runs, time.time() - t


def j3(a, check, times):
    import saves
    inproc, t_in = play_inproc(a)
    judged, t_j = play_judged(a, inproc)
    times.update(inproc_wall=t_in, judged_wall=t_j)
    A, B = saves.read(inproc), saves.read(judged)
    first = None
    for x, y in zip(A, B):
        if (x["back"], x["stake"], x.get("challenge")) != (y["back"], y["stake"], y.get("challenge")):
            first = f"run {x['run']}: in-process {x['back']} {x['stake']} {x.get('challenge')}, judged {y['back']} {y['stake']} {y.get('challenge')}"
            break
        if x["desc"] != y["desc"]:
            k = next((i for i, (p, q) in enumerate(zip(x["desc"], y["desc"])) if p != q), min(len(x["desc"]), len(y["desc"])))
            first = (f"run {x['run']} move {k + 1}: in-process {x['desc'][k] if k < len(x['desc']) else 'end'}, "
                     f"judged {y['desc'][k] if k < len(y['desc']) else 'end'}")
            break
    moves = sum(len(r["desc"]) for r in A)
    check("J3 the same deck, stake and moves in every run", len(A) == len(B) == RUNS and first is None,
          f"{len(A)} and {len(B)} runs, {moves} moves" + (f"; first difference {first}" if first else ""))
    times.update(inproc=sum(r["seconds"] for r in A) / max(1, len(A)), judged=sum(r["seconds"] for r in B) / max(1, len(B)))


def j4(a, check):
    import cplus3_verify
    log = os.path.join(a.work, "j3", "judged", "log.cplus3.jsonl")
    t = time.time()
    v = cplus3_verify.verify(a.src, log, fast=False)
    check("J4 the judge's log verifies on the untouched game, every run's boxes matching", v["valid"] and v["runs"] == RUNS,
          f"{v['runs']} runs, {v['boxes']} boxes, bar {v['bar'] and v['bar']['percent']}%, {time.time() - t:.0f} s; mismatch {v['first_mismatch']}")


def j6(a, check, times):
    if "judged" not in times:
        j3(a, lambda *x: None, times)
    r = times["judged"] / times["inproc"]
    check("J6 time per run through the judge against in-process (reported)", True,
          f"{times['judged']:.2f} s against {times['inproc']:.2f} s a run: x{r:.3f}" +
          (f"; wall {times['judged_wall']:.0f} s against {times['inproc_wall']:.0f} s" if times.get("judged_wall") and times.get("inproc_wall") else ""))


# ---------------- J7, J8 ----------------

ART_CASE = os.path.join(ROOT, "tests", "fixtures", "judge_art_case.jsonl")


def art_case_cmd(a, d, name, fast=False):
    seeds = os.path.join(d, "art_case.seeds")
    with open(seeds, "w") as f:
        f.write("".join(json.loads(ln)["seed"] + "\n" for ln in open(ART_CASE)))
    return [PY, "tools/cplus3_judge.py", "--src", a.src, "--runs", "10", "--attempt", name, "--dir", d, "--test-seeds", seeds,
            "--agent", f"python3 tests/script_agent.py {os.path.relpath(ART_CASE, ROOT)}"] + (["--fast"] if fast else [])


def fresh_dir(d, name):
    import shutil
    os.makedirs(d, exist_ok=True)
    shutil.rmtree(os.path.join(d, name), ignore_errors=True)
    return os.path.join(d, name)


def run_ticked(log, n):
    import cplus3log
    _, lines = cplus3log.read(log)
    return lines[n - 1].get("ticked") if len(lines) >= n else None


def j8(a, check):
    import cplus3_verify
    d, env = os.path.join(a.work, "j8"), dict(os.environ, CPLUS3_JUDGE_TEST="1")
    out = {}
    for fast in (False, True):
        name = "j8-fast" if fast else "j8-untouched"
        att = fresh_dir(d, name)
        t = time.time()
        p = subprocess.run(art_case_cmd(a, d, name, fast), cwd=ROOT, env=env, capture_output=True, text=True, timeout=600)
        log = os.path.join(att, "log.cplus3.jsonl")
        v = cplus3_verify.verify(a.src, log, fast=False) if os.path.exists(log) else {"valid": False, "runs": 0, "first_mismatch": p.stdout[-500:]}
        out[fast] = (v, run_ticked(log, 10) if os.path.exists(log) else None)
        say(f"  J8 {name}: {time.time() - t:.0f} s; verify valid {v['valid']}, runs {v['runs']}, mismatch {v['first_mismatch']}")
    (v, t10), (vf, _) = out[False], out[True]
    check("J8 the art case through the judge verifies on the untouched game", v["valid"] and v["runs"] == 10, f"mismatch {v['first_mismatch']}")
    check("J8 run 10 ticks the untouched game's art, p_arcana_mega_2", bool(t10) and "collect:p_arcana_mega_2" in t10 and "collect:p_arcana_mega_1" not in t10,
          str(t10))
    fm = vf.get("first_mismatch") or {}
    check("J8 sensitivity: with --fast the log doesn't verify, at run 10's boxes", not vf["valid"] and isinstance(fm, dict) and fm.get("run") == 10
          and "p_arcana_mega" in str(fm.get("reason")), str(fm)[:300])


def j7(a, check):
    import signal
    import cplus3_verify
    d, env, name = os.path.join(a.work, "j7"), dict(os.environ, CPLUS3_JUDGE_TEST="1"), "j7-kill"
    att = fresh_dir(d, name)
    cmd = art_case_cmd(a, d, name)
    journal = os.path.join(att, "journal.jsonl")
    t = time.time()
    with open(os.path.join(d, "first.out"), "w") as out:
        p = subprocess.Popen(cmd, cwd=ROOT, env=env, stdout=out, stderr=subprocess.STDOUT)
        killed_at = None
        while p.poll() is None and time.time() - t < 300:
            if os.path.exists(journal):
                lines = [json.loads(ln) for ln in open(journal) if ln.strip()]
                starts = [i for i, x in enumerate(lines) if "start" in x and x["start"]["run"] == 5]
                if starts and sum("move" in x for x in lines[starts[-1]:]) >= 3 and "end" not in lines[-1]:
                    os.kill(p.pid, signal.SIGKILL)          # by its PID: never by name (a real attempt may be the same script)
                    killed_at = sum("move" in x for x in lines[starts[-1]:])
                    break
            time.sleep(0.05)
        p.wait()
    second = subprocess.run(cmd, cwd=ROOT, env=env, capture_output=True, text=True, timeout=600)
    state = json.load(open(os.path.join(att, "judge.json")))
    jlog = open(os.path.join(att, "judge.log")).read()
    log = os.path.join(att, "log.cplus3.jsonl")
    v = cplus3_verify.verify(a.src, log, fast=False)
    say(f"  J7: killed in run 5 after {killed_at} moves; {time.time() - t:.0f} s; restart exit {second.returncode}; {second.stdout[-300:]} {second.stderr[-600:]}")
    check("J7 killed mid-run (run 5), started again: it goes on", killed_at is not None and second.returncode == 0 and state["restarts"] == 1
          and "run 5 was being played" in jlog and v["runs"] == 10, f"restarts {state['restarts']}, {v['runs']} runs in the log")
    check("J7 the restarted judge rebuilds the profile from run 1 while an art box is open", "rebuilt from run 1" in jlog)
    check("J7 the log verifies on the untouched game", v["valid"] and v["runs"] == 10, f"mismatch {v['first_mismatch']}")


# ---------------- J5 ----------------

def j5(a, check, settings):
    import random
    import cplus3_judge as cj
    rng = random.SystemRandom()
    seeds = [cj.judge_seed(rng) for _ in range(10000)]
    ok = all(re.fullmatch(r"[1-9A-NP-Z]{8}", s) for s in seeds)
    chars = "".join(seeds)
    share = [sum(c.isdigit() for c in chars) / len(chars), sum("A" <= c <= "N" for c in chars) / len(chars)]
    check("J5 10,000 judge seeds: the game's alphabet (1-9, A-N, P-Z) and length 8", ok and len(set(seeds)) > 9990,
          f"{len(set(seeds))} distinct; digits {share[0]:.3f} (game 0.300), A-N {share[1]:.3f} (game 0.385)")
    sim = judge_sim(a.src, settings)
    sim.reset("P15GGBHW", "b_red", 1)
    legs = sorted(str(sim.H.legendary_pool()).split())
    sim.H.j5_gild(sim.env.lua.table_from(legs[:2]))
    plain_kept = sum(bool(sim.H.j5_game_keeps(s)) for s in seeds[:500])
    dealer = cj.Seeds()
    dealt = [dealer.draw(sim, 8, n)[0] for n in range(1, 301)]
    kept = sum(bool(sim.H.j5_game_keeps(s)) for s in dealt)
    check("J5 every Gold seed the judge deals is kept by the game's own generate_starting_seed", kept == len(dealt) and plain_kept < 500,
          f"{kept}/{len(dealt)} dealt kept; of 500 plain draws the game keeps {plain_kept} (gilded: {legs[:2]})")
    refusals = []
    for extra in (["--test-seeds", os.devnull], ["--no-sandbox"], ["--fast"]):
        env = {k: v for k, v in os.environ.items() if k != "CPLUS3_JUDGE_TEST"}
        p = subprocess.run([PY, "tools/cplus3_judge.py", "--src", a.src, "--attempt", "j5-refused", "--dir", os.path.join(a.work, "j5"),
                            "--agent", "true", *extra], cwd=ROOT, env=env, capture_output=True, text=True, timeout=120)
        refusals.append(p.returncode != 0 and f"{extra[0]}: refused" in (p.stdout + p.stderr))
    check("J5 --test-seeds, --no-sandbox and --fast are refused outside tests", all(refusals), str(refusals))


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("src")
    ap.add_argument("weights")
    ap.add_argument("jokerless")
    ap.add_argument("--only", default="J1,J2,J3,J4,J5,J6,J7,J8")
    ap.add_argument("--work", default=os.path.join(os.environ.get("BALATRO_WORK", os.path.expanduser("~/balatro-work")), "cplus3-judge", "check"))
    ap.add_argument("--fresh", action="store_true")
    a = ap.parse_args()
    a.src, a.work = os.path.realpath(a.src), os.path.abspath(a.work)
    os.makedirs(a.work, exist_ok=True)
    only = set(a.only.split(","))
    fails = []

    def check(name, ok, note=""):
        say(f"{'PASS' if ok else 'FAIL'}  {name}" + (f": {note}" if note else ""))
        if not ok:
            fails.append(name)
    settings = checkpoint_settings(a.weights)
    times = {}
    t0 = time.time()
    for name, f in (("J5", lambda: j5(a, check, settings)), ("J2", lambda: j2(a, check, settings)), ("J1", lambda: j1(a, check)),
                    ("J3", lambda: j3(a, check, times)), ("J4", lambda: j4(a, check)), ("J6", lambda: j6(a, check, times)),
                    ("J8", lambda: j8(a, check)), ("J7", lambda: j7(a, check))):
        if name in only:
            t = time.time()
            f()
            say(f"  ({name}: {time.time() - t:.0f} s)")
    say(f"{time.time() - t0:.0f} s")
    say("ALL PASS" if not fails else f"FAILED: {', '.join(fails)}")
    raise SystemExit(1 if fails else 0)


if __name__ == "__main__":
    main()
