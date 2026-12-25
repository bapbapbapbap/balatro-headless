"""The C+++ verifier (tools/cplus3_verify.py) and log format (docs/cplus3-log.md) on fresh-003's real runs (the cplus3-bench task, 2026-12-24):

V1. every move of fresh-003's run list converts to a plain move and back to the same harness move;
V2. the first 20 runs of its converted log verify from a fresh profile, each run ticking the boxes its run list says;
T1-T4, tampers, each failing with the right first mismatch: one action changed (a move not offered there); two runs' seeds swapped; a log
    that starts from a non-fresh profile (its first runs left out); a header with another game build hash;
L1. the SPEC's stated limit, documented: a run taken out of the middle (a lost run that ticked nothing) still verifies. Replay can't tell a log
    is complete; only the rerun tier counts runs;
R1. round trip, run list -> log -> replay, the same boxes per run, over the earliest run of every kind of move fresh-003 makes (and of every
    move outside play, and each way a run was cut short), each replayed from the profile as it stood before it (fixtures below);
C1. the sim step count holds the moves of search copies (rehearse.in_a_copy adds them back).

  python3 tests/cplus3_verify_check.py <game source> <fresh-003 run list> <fixtures dir>
  python3 tests/cplus3_verify_check.py --make-fixtures <game source> <fresh-003 run list> <fixtures dir>    (chud's: ~2 h, resumes)

The fixtures are the profile (env.kept(), as saves.write_snapshot keeps it) before each run R1 picks, written by replaying the run list in order.
The checks use the fast sim; the untouched game gave the same 20 runs and boxes (159 s against 40 s, 2026-12-24).
"""
import copy
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, d) for d in ("train", "harness", "tools")]

import cplus3log  # noqa: E402

SLICE, REMOVED = 20, 16          # run 16: Black Deck at stake 2, lost after 26 moves, ticked nothing


def kinds(r):
    """The kinds of move one run makes: each harness move type (a lead, Death's copy and consumable targets apart), and the moves outside play."""
    out = set()
    for d in r["desc"]:
        p = d.split()
        k = p[0] + (" lead" if " lead " in d else "") + (" copy" if " src " in d else "")
        if p[0] in ("pick", "use_consumable") and len(p) > 2 and " src " not in d:
            k += " on"
        out.add(k)
    out |= {f"run: {f}" for f in ("reopen_before", "endless", "continue") if r.get(f)}
    out |= {f"cut short: {r['abandoned']}"} if r.get("abandoned") else set()
    out |= {"run: challenge"} if r.get("challenge") else set()
    return out


def pick_runs(runs):
    """{run number: the kinds it is the earliest run of}, over the whole run list."""
    first = {}
    for n, r in enumerate(runs, 1):
        for k in kinds(r):
            first.setdefault(k, n)
    out = {}
    for k, n in first.items():
        out.setdefault(n, []).append(k)
    return dict(sorted(out.items()))


def fixture(d, n):
    return os.path.join(d, f"fresh-003.before-{n}.json")


def make_fixtures(src, runs, d):
    """Replays the run list in order and writes the profile before each picked run. Resumes from the last fixture written."""
    import saves
    os.makedirs(d, exist_ok=True)
    want = [n for n in pick_runs(runs) if n > SLICE]
    have = [n for n in want if os.path.exists(fixture(d, n))]
    sim = saves.new_sim(src, runs[0])
    start = 1
    if have:
        with open(fixture(d, have[-1])) as f:
            sim.env.put_kept(json.load(f))
        start = have[-1]
    todo = [n for n in want if n not in have]
    print(f"fixtures before runs {want}; written {have}; replaying from run {start}", flush=True)
    for n in range(start, (todo or [0])[-1] + 1):
        if n in todo:
            with open(fixture(d, n) + ".tmp", "w") as f:
                json.dump(sim.env.kept(), f)
            os.replace(fixture(d, n) + ".tmp", fixture(d, n))
            print(f"wrote {fixture(d, n)}", flush=True)
            if n == todo[-1]:
                break
        saves.before_run(sim, runs[n - 1])
        problems = saves.replay_run(sim, runs[n - 1], before=False)
        if problems:
            raise SystemExit(f"run {n} doesn't replay: {problems[:1]}")
        if n % 100 == 0:
            print(f"{n} replayed", flush=True)
    print("FIXTURES DONE", flush=True)


def main():
    if sys.argv[1] == "--make-fixtures":
        import saves
        return make_fixtures(sys.argv[2], saves.read(sys.argv[3]), sys.argv[4])
    import saves
    from cplus3_log import convert
    from cplus3_verify import Mismatch, new_sim, replay_run, verify
    src, path, fixtures = sys.argv[1:4]
    fails = []

    def check(name, ok, note=""):
        print(f"{'ok  ' if ok else 'FAIL'} {name}" + (f"  ({note})" if note and not ok else ""), flush=True)
        fails.extend([] if ok else [name])

    runs = saves.read(path)
    build = cplus3log.build_hash(src)
    head, lines = convert(runs, dict(game_build=build, harness="balatro-headless (check)", agent="fresh-003", link="-"))
    bad = [(n, d) for n, r in enumerate(runs, 1) for d in r["desc"] if d not in cplus3log.to_harness(cplus3log.to_plain(d))]
    check(f"V1: all {sum(len(r['desc']) for r in runs)} moves of {len(runs)} runs convert and map back", not bad, str(bad[:3]))

    def run(log_lines, header=head):
        return verify(src, (header, log_lines), fast=True, build=build)

    got = run(lines[:SLICE])
    said = [{"run": n, "ticked": sorted(r["ticked"])} for n, r in enumerate(runs[:SLICE], 1) if r["ticked"]]
    check(f"V2: the first {SLICE} runs verify, each with the boxes its run list says ({got['boxes']} boxes, bar {got['bar']['percent']}%)",
          got["valid"] and got["runs"] == SLICE and got["boxes_by_run"] == said, json.dumps(got["first_mismatch"]))

    def renumber(ls):
        return [{**x, "run": n} for n, x in enumerate(ls, 1)]

    t = copy.deepcopy(lines[:5])
    k = next(i for i, m in enumerate(t[2]["moves"], 1) if m.startswith("play"))
    t[2]["moves"][k - 1] = "redeem 1"
    got = run(t)
    check(f"T1: one action changed (run 3, move {k}, a play made 'redeem 1'): fails there", not got["valid"]
          and got["first_mismatch"]["run"] == 3 and got["first_mismatch"]["move"] == k, json.dumps(got["first_mismatch"]))
    t = copy.deepcopy(lines[:6])
    t[3]["seed"], t[4]["seed"] = t[4]["seed"], t[3]["seed"]
    got = run(t)
    check(f"T2: runs 4 and 5 with their seeds swapped: fails in run 4 ({json.dumps(got['first_mismatch'])})", not got["valid"]
          and got["first_mismatch"]["run"] == 4, json.dumps(got["first_mismatch"]))
    got = run(renumber(lines[10:14]))
    check(f"T3: a log from a non-fresh profile (runs 11 on, Abandoned Deck at stake 2 first): fails at run 1 before its first move", not got["valid"]
          and got["first_mismatch"]["run"] == 1 and got["first_mismatch"]["move"] == 0, json.dumps(got["first_mismatch"]))
    got = run(lines[:2], {**head, "game_build": "0" * 64})
    check("T4: a header with another game build hash: fails at the header", not got["valid"] and got["first_mismatch"]["run"] == 0
          and "game build" in got["first_mismatch"]["reason"], json.dumps(got["first_mismatch"]))
    got = run(renumber(lines[:REMOVED - 1] + lines[REMOVED:SLICE]))
    check(f"L1: the SPEC's limit: run {REMOVED} taken out, the other {SLICE - 1} still verify (replay can't prove a log complete)",
          got["valid"] and got["runs"] == SLICE - 1, json.dumps(got["first_mismatch"]))

    picked = pick_runs(runs)
    missing = [n for n in picked if n > SLICE and not os.path.exists(fixture(fixtures, n))]
    if missing:
        check(f"R1: fixtures for runs {missing} (python3 tests/cplus3_verify_check.py --make-fixtures ...)", False, fixtures)
    else:
        same, sim = [], None
        for n, why in picked.items():
            if n <= SLICE:
                same.append(n)          # replayed from run 1 in V2, boxes compared there
                continue
            sim = new_sim(src, True)
            with open(fixture(fixtures, n)) as f:
                sim.env.put_kept(json.load(f))
            try:
                ticked = replay_run(sim, n, lines[n - 1])
                same += [n] if ticked == sorted(runs[n - 1]["ticked"]) else []
            except Mismatch as m:
                print(f"     run {n} ({', '.join(why)}): {m.where}", flush=True)
        check(f"R1: run list -> log -> replay, the same boxes in each of runs {list(picked)}, the earliest of every kind of move: "
              f"{sorted({k for v in picked.values() for k in v})}", same == list(picked), str(sorted(set(picked) - set(same))))

    import sim as sim_module
    from rehearse import in_a_copy
    s = new_sim(src, True)
    s.reset("C1C1C1C1", "b_red", 1)
    before = sim_module.SIM_STEPS[0]

    def three():
        for _ in range(3):
            s.observe()
            s.step(0)
        return "ok"
    in_a_copy(three)
    check("C1: three sim moves in a search copy are counted in the process that made it", sim_module.SIM_STEPS[0] - before == 3,
          str(sim_module.SIM_STEPS[0] - before))
    print("ALL PASS" if not fails else f"FAILED: {', '.join(fails)}")
    raise SystemExit(1 if fails else 0)


if __name__ == "__main__":
    main()
