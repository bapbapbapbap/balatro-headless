"""Challenge runs on a save (tools/play_save.py --challenge-runs; docs/hypotheses-v7.md, 2026-12-20 challenge-loop section):
1. a new profile, with no deck won, is offered no challenge, and the reason given is the game's own condition;
2. the measure counts challenges right (tools/measure_saves.py combine_challenges);
3. base-012, copied up to its Completionist+ run, plays N challenge runs and stops: every one has its challenge field set,
   on the challenge deck at stake 1, and is, of the challenges offered and not won, the one with the fewest runs so far, ties by id;
4. started again, it plays no more runs (the phase is over and doesn't spin);
5. the whole save replays on a new profile: 0 mismatches, every run selectable, and the game's record holds exactly the
   challenges the run list shows won.

  python3 tests/challenge_loop_check.py <game source> <weights> <base-012.jsonl> [--dir DIR] [--runs 10]

With --dir the save is kept there as chloop-001.jsonl (with its .log), for tools/measure_saves.py --name chloop
(experiments/challenge-loop.toml); a save already there is played on, not copied again.
"""
import argparse
import os
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, os.path.join(ROOT, "train"))
sys.path.insert(0, os.path.join(ROOT, "harness"))
import saves  # noqa: E402
from measure_saves import combine_challenges  # noqa: E402
from play_saves import copy_start  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src")
    ap.add_argument("weights")
    ap.add_argument("base", help="a save at Completionist+ (base-012)")
    ap.add_argument("--dir", default=None, help="keep the save here (default: a temporary folder)")
    ap.add_argument("--runs", type=int, default=10)
    a = ap.parse_args()
    fails = []

    def check(name, ok, note=""):
        print(f"{'ok  ' if ok else 'FAIL'} {name}" + (f"  ({note})" if note and not ok else ""), flush=True)
        fails.extend([] if ok else [name])

    def line(ch, won):
        return {"challenge": ch, "back": "b_challenge", "stake": 1, "progress": {"won": won}, "seconds": 36}
    m = lambda done: {"challenges_done": done, "challenge_ids": ["c_a", "c_b", "c_c"]}
    c = combine_challenges([[line(None, True), line("c_a", False), line("c_a", True), line("c_b", False)],
                            [line("c_a", True), line("c_b", True), line("c_c", True)]], [m(["c_a"]), m(["c_a", "c_b", "c_c"])])
    check("the measure: wins per save by the record, runs per win, the challenges no save won",
          c["runs"] == 6 and c["won"] == 4 and c["runs_per_win"] == 1.5 and c["won_per_save"]["mean"] == 2 and c["saves_all_won"] == 1
          and c["by_challenge"]["c_b"] == {"runs": 2, "won": 1, "saves_won": 1} and c["won_by_no_save"] == [] and c["record_agrees"], str(c))
    c = combine_challenges([[line("c_a", False)]], [m(["c_b"])])
    check("a record that doesn't match the run list is caught; no win is no runs-per-win",
          not c["record_agrees"] and c["runs_per_win"] is None and c["won_by_no_save"] == ["c_a", "c_c"], str(c))

    runs = saves.read(a.base)
    cplus = saves.cplus_run(runs)
    if cplus is None:
        raise SystemExit(f"{a.base} hasn't reached Completionist+")
    fresh = saves.new_sim(a.src, runs[0])
    pick, why = saves.next_challenge(fresh, [])
    check("a new profile is offered no challenge, and the reason is the game's (5 decks won, set_challenge_unlock)",
          fresh.env.save_options()["challenges"] == [] and pick is None and "5 decks" in why and "set_challenge_unlock" in why, why)
    del fresh

    tmp = None if a.dir else tempfile.TemporaryDirectory()
    folder = a.dir or tmp.name
    os.makedirs(folder, exist_ok=True)
    save, log = os.path.join(folder, "chloop-001.jsonl"), os.path.join(folder, "chloop-001.log")
    copy_start(a.base, save)
    cmd = [sys.executable, os.path.join(ROOT, "tools", "play_save.py"), "--src", a.src, "--weights", a.weights, "--save", save,
           "--challenge-runs", str(a.runs)]

    def play():
        with open(log, "a") as f:
            code = subprocess.run(cmd, stdout=f, stderr=subprocess.STDOUT).returncode
        return code, open(log).read()

    code, out = play()
    played = saves.read(save)
    new = played[cplus:]
    tail = out[-600:]
    check(f"played {a.runs} challenge runs past Completionist+ and stopped", code == 0 and len(new) == a.runs
          and f"challenge runs over: {a.runs} challenge runs played" in out and "STOP: Completionist+" in out, tail)
    check("every one has its challenge set, on the challenge deck at stake 1, in the challenge phase",
          all(r.get("challenge") and r["back"] == "b_challenge" and r["stake"] == 1 and r["phase"] == "challenges" for r in new),
          str([(r.get("challenge"), r["back"], r["stake"]) for r in new]))
    size = os.path.getsize(save)
    code, out = play()
    check("started again it plays no more: the phase is over", code == 0 and os.path.getsize(save) == size
          and out.count("challenge runs over") >= 2, out[-400:])

    expected = {}

    def each(i, run, sim):          # the pick the rule makes for the next run, on the profile as the replay has it
        if i >= cplus:
            expected[i + 1] = saves.next_challenge(sim, played[:i])[0]
    sim, got = saves.replay(a.src, played, each=each)
    picks = [(i, r["challenge"], expected.get(i)) for i, r in enumerate(played, 1) if i > cplus]
    check("each run's challenge is the offered, unwon one with the fewest runs so far, ties by id",
          all(have == want for _, have, want in picks), str([p for p in picks if p[1] != p[2]][:3]))
    check("the whole save replays on a new profile: 0 mismatches, every run selectable",
          not got["mismatches"] and not got["unselectable"], f"mismatches {got['mismatches'][:2]}, unselectable {got['unselectable'][:5]}")
    rec = saves.record(sim)
    won = sorted({r["challenge"] for r in new if r["progress"]["won"]})
    check("the game's record holds exactly the challenges the list shows won", rec["challenges_done"] == won,
          f"record {rec['challenges_done']}, list {won}")
    print(f"{a.runs} challenge runs: {', '.join(f'{r['challenge']} {'WON' if r['progress']['won'] else 'ante ' + str(r['progress']['ante'])}' for r in new)}")
    if tmp:
        tmp.cleanup()
    print("ALL PASS" if not fails else f"FAILED: {', '.join(fails)}")
    raise SystemExit(1 if fails else 0)


if __name__ == "__main__":
    main()
