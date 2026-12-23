"""Save after save (tools/play_saves.py) and its measure (tools/measure_saves.py), on short saves:
1. a save counts as finished only with every box ticked, or with --to-cplus a Gold win on every deck;
2. a loop stopped in the middle and started again ends with the same saves, move for move, as one never stopped, and doesn't
   touch a finished save;
3. no two saves share a seed;
4. a save whose process keeps failing is reported, the loop ends with an error, and the others are still played;
5. the measure counts the runs and the challenges right, and isn't finished while a save is missing or short of Completionist+.

  python3 tests/save_loop_check.py <game source> <weights>
"""
import json
import os
import signal
import subprocess
import sys
import tempfile
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from measure_saves import combine, combine_challenges, combine_past, past_cplus  # noqa: E402
from play_saves import DECKS, copy_start, finished, paths  # noqa: E402


def main():
    src, weights = sys.argv[1:3]
    fails = []

    def check(name, ok, note=""):
        print(f"{'ok  ' if ok else 'FAIL'} {name}" + (f"  ({note})" if note and not ok else ""), flush=True)
        fails.extend([] if ok else [name])

    def loop(folder, *more, n=3):
        return [sys.executable, os.path.join(ROOT, "tools", "play_saves.py"), "--src", src, "--weights", weights, "--dir", folder,
                "--name", "loopcheck", "--saves", str(n), "--workers", "2", "--last-run", "3", *more]

    def read(path):
        return [json.loads(l) for l in open(path)] if os.path.exists(path) else []

    def games(folder):
        return [[(r["seed"], r["back"], r["stake"], r["acts"], r["final"]) for r in read(p)] for p in paths(folder, "loopcheck", 3)]

    with tempfile.TemporaryDirectory() as d:
        def rule(wins):
            p = os.path.join(d, "rule.jsonl")
            with open(p, "w") as f:
                f.writelines(json.dumps({"back": b, "stake": s, "progress": {"won": w}}) + "\n" for b, s, w in wins)
            return finished(p, to_cplus=True)
        gold = [(f"b_{i}", 8, True) for i in range(DECKS)]
        check("finished = a Gold win on every deck, and nothing less",
              rule(gold) and not rule(gold[1:]) and not rule(gold[1:] + [("b_0", 8, False)]) and not rule(gold[1:] + [("b_0", 7, True)])
              and not finished(os.path.join(d, "none.jsonl"), to_cplus=True))

        def ends(n):
            with open(os.path.join(d, "open.jsonl"), "w") as f:
                f.write(json.dumps({"back": "b_blue", "stake": 8, "progress": {"won": True}, "open": n}) + "\n")
            return finished(os.path.join(d, "open.jsonl"))
        check("finished without --to-cplus = no box left open", ends(0) and not ends(1))

        def line(b, won, held=()):
            return json.dumps({"back": b, "stake": 8, "progress": {"won": won}, "jokers_held": list(held), "seconds": 36}) + "\n"
        src_save, on = os.path.join(d, "from.jsonl"), os.path.join(d, "on.jsonl")
        start = [line(f"b_{i}", True, ["j_a", "j_b"]) for i in range(DECKS)]
        with open(src_save, "w") as f:
            f.writelines(start + [line("b_0", True, ["j_z"])])
        copy_start(src_save, on)
        first = open(on).read() == "".join(start) and finished(on, to_cplus=True) and not finished(on, past=3)
        with open(on, "a") as f:
            f.writelines([line("b_0", False, ["j_q"]), line("b_0", True, ["j_b", "j_c"]), line("b_0", True, ["j_c", "j_d"])])
        copy_start(src_save, on)
        with open(on) as f:
            runs = [json.loads(x) for x in f]
        check("played on from a finished save: a copy up to Completionist+, never made twice, done after the runs asked for",
              first and len(runs) == DECKS + 3 and finished(on, past=3) and not finished(on, past=4))
        p1 = past_cplus(runs, 1)
        check("what it earned there: stickers by run, from Gold wins only", p1["curve"] == [2, 2, 3, 4] and p1["won"] == 2 and p1["at_end"] == 4
              and combine_past([p1], 1)["new_per_100_runs"] == round(200 / 3, 2), str(p1))

        whole, cut = os.path.join(d, "whole"), os.path.join(d, "cut")
        a = subprocess.run(loop(whole), capture_output=True, text=True)
        check("three short saves play to the end", a.returncode == 0 and [len(g) for g in games(whole)] == [3, 3, 3], (a.stdout + a.stderr)[-400:])
        seeds = [r[0] for g in games(whole) for r in g]
        check("no two saves share a seed", len(set(seeds)) == len(seeds) == 9)

        p = subprocess.Popen(loop(cut), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
        first, t = paths(cut, "loopcheck", 3)[0], time.time()
        while not read(first) and time.time() - t < 180:
            time.sleep(0.2)
        os.killpg(p.pid, signal.SIGKILL)
        p.wait()
        before = sum(len(read(x)) for x in paths(cut, "loopcheck", 3))
        b = subprocess.run(loop(cut), capture_output=True, text=True)
        check("stopped in the middle and started again: the same saves, move for move",
              0 < before < 9 and b.returncode == 0 and games(cut) == games(whole), f"{before} runs at the stop; {(b.stdout + b.stderr)[-300:]}")
        stamp = [os.path.getmtime(x) for x in paths(cut, "loopcheck", 3)]
        c = subprocess.run(loop(cut), capture_output=True, text=True)
        check("a finished save is left alone", "3 finished before" in c.stdout and c.returncode == 0
              and stamp == [os.path.getmtime(x) for x in paths(cut, "loopcheck", 3)], c.stdout[-300:])

        bad = paths(cut, "loopcheck", 3)[1]
        runs = read(bad)[:1]
        runs[0]["final"] = "0"                      # a save that doesn't replay can't be rebuilt, so its process fails
        with open(bad, "w") as f:
            f.write(json.dumps(runs[0]) + "\n")
        os.remove(paths(cut, "loopcheck", 3)[2])
        e = subprocess.run(loop(cut), capture_output=True, text=True)
        check("a save that keeps failing is reported, and the others are still played",
              e.returncode != 0 and "loopcheck-002.jsonl" in e.stderr and len(games(cut)[2]) == 3, (e.stdout + e.stderr)[-400:])

        m = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "measure_saves.py"), "--src", src, "--dir", whole, "--name",
                            "loopcheck", "--saves", "3", "--workers", "2"], capture_output=True, text=True)
        got = json.loads(m.stdout.strip().split("\n")[-1]) if m.returncode == 0 else {}
        check("the measure replays every save and counts its runs", got.get("runs") == 9 and got["runs_per_save"]["mean"] == 3
              and got["mismatches"] == 0 and got["unselectable"] == 0, (m.stdout + m.stderr)[-400:])
        check("short of Completionist+ isn't finished", got.get("finished") is False)

    def save(runs, plus=True):
        return {"runs": runs, "hours": runs / 1000, "completionist_plus": plus, "jokers_gold": 30, "mismatches": 0, "unselectable": 0,
                "by_stake": {"1": {"runs": 20, "won": 15}, "8": {"runs": runs - 20, "won": 15}}}
    s = combine([save(600), save(800), save(1000)], 3)
    check("the summary: mean, median, spread, interval, share from Purple up",
          s["finished"] and s["runs_per_save"] == {"mean": 800, "median": 800, "least": 600, "most": 1000, "sd": 200.0, "low95": 573.7, "high95": 1026.3}
          and s["share_purple_up"] == 0.975 and s["by_stake"]["8"] == {"runs_per_save": 780.0, "won": round(45 / 2340, 4)}, str(s))
    check("a missing save, or one without Completionist+, isn't finished",
          not combine([save(600), save(800)], 3)["finished"] and not combine([save(600), save(800, False)], 2)["finished"])

    def chline(ch, won):
        return {"challenge": ch, "back": "b_challenge", "stake": 1, "progress": {"won": won}, "seconds": 36}
    m = lambda done: {"challenges_done": done, "challenge_ids": ["c_a", "c_b", "c_c"]}
    c = combine_challenges([[chline(None, True), chline("c_a", False), chline("c_a", True), chline("c_b", False)],
                            [chline("c_a", True), chline("c_b", True), chline("c_c", True)]], [m(["c_a"]), m(["c_a", "c_b", "c_c"])])
    check("the measure: wins per save by the record, runs per win, the challenges no save won",
          c["runs"] == 6 and c["won"] == 4 and c["runs_per_win"] == 1.5 and c["won_per_save"]["mean"] == 2 and c["saves_all_won"] == 1
          and c["by_challenge"]["c_b"] == {"runs": 2, "won": 1, "saves_won": 1} and c["won_by_no_save"] == [] and c["record_agrees"], str(c))
    c = combine_challenges([[chline("c_a", False)]], [m(["c_b"])])
    check("a record that doesn't match the run list is caught; no win is no runs-per-win",
          not c["record_agrees"] and c["runs_per_win"] is None and c["won_by_no_save"] == ["c_a", "c_c"], str(c))

    print("ALL PASS" if not fails else f"FAILED: {', '.join(fails)}")
    raise SystemExit(1 if fails else 0)


if __name__ == "__main__":
    main()
