"""tools/save_budget.py on made-up saves whose true rates are known. Usage: python3 tests/save_budget_check.py  (no game needed)"""
import json
import os
import random
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import save_budget as b  # noqa: E402

fails = []


def check(name, ok, why=""):
    print(("ok   " if ok else "FAIL ") + name + ("" if ok else f": {why}"))
    if not ok:
        fails.append(name)


def run(back="b_blue", stake=8, w=False, held=(), ch=None, phase=None, sec=36.0, un=()):
    return {"back": back, "stake": stake, "challenge": ch, "progress": {"won": w}, "jokers_held": list(held), "phase": phase,
            "seconds": sec, "unlocked_jokers": list(un)}


def main():
    rng = random.Random(7)
    # until_last against its closed forms and a simulation
    check("one requirement takes 1/p runs", abs(b.until_last([0.01]) - 100) < 1, b.until_last([0.01]))
    ps = [0.02, 0.01, 0.005]
    sim = sum(max(next(n for n in range(1, 10**6) if rng.random() < p) for p in ps) for _ in range(6000)) / 6000
    check("several in the same runs take the time of the last, as simulated", abs(b.until_last(ps) / sim - 1) < 0.05, (b.until_last(ps), sim))
    check("and less than their sum", b.until_last(ps) < sum(1 / p for p in ps))
    true = {"j_a": 0.05, "j_b": 0.01, "j_lock": 0.03}
    with tempfile.TemporaryDirectory() as d:
        for s in range(1, 41):
            runs = [run(back=f"b_{k}", w=True, held=["j_common"]) for k in range(15)]
            opened = False
            for _ in range(60):                 # unlock runs, 300 s each, 2% to open j_lock
                hit = not opened and rng.random() < 0.02
                opened |= hit
                runs.append(run(stake=1, phase="unlocks", sec=300.0, un=["j_lock"] if hit else []))
            for _ in range(100):
                runs.append(run(stake=1, ch="c_x", phase="challenges", sec=2.0, w=rng.random() < 0.02))
            for _ in range(300):
                held = [j for j, p in true.items() if rng.random() < p and (j != "j_lock" or opened)]
                runs.append(run(w=bool(held), held=held))
            with open(f"{d}/t-{s:03d}.jsonl", "w") as f:
                f.writelines(json.dumps(r) + "\n" for r in runs)
                if s == 1:
                    f.write('{"half a li')      # a run being written
        sets, rates = b.load(d, "t"), b.Rates()
        b.count(sets, {"j_never"}, rates)
        for j, p in true.items():
            got = rates.rate("sticker " + j)[0]
            check(f"sticker rate of {j} ({p})", abs(got / p - 1) < 0.35, got)
        got = rates.rate("unlock j_lock")[0]
        check("unlock rate (0.02)", abs(got / 0.02 - 1) < 0.35, got)
        check("a locked joker's sticker isn't counted as tried", rates.tries["sticker j_lock"] < 300 * 40 * 0.9)
        check("never unlocked: a guess, marked as one", rates.rate("unlock j_never") == (0.5 / 2400, False), rates.rate("unlock j_never"))
        got = rates.rate("c_x")[0]
        check("challenge rate (0.02), tries only until its win", abs(got / 0.02 - 1) < 0.35 and rates.tries["c_x"] < 4000, got)
        x = b.budget(rates, {"j_a", "j_b"}, {"j_lock"}, {"c_x"}, 0)
        check("the slow sticker cuts more than the quick one", next(r for r in x["rows"] if r["what"] == "sticker j_b")["cuts"] >
              next(r for r in x["rows"] if r["what"] == "sticker j_a")["cuts"])
        check("the groups add up to the total", abs(sum(v for k, v in x["hours"].items() if k != "total") - x["hours"]["total"]) < 1e-9)
        check("a requirement never tried is unknown, not free", b.budget(rates, {"j_new"}, set(), set(), 0)["unknown"] == ["sticker j_new"])
        p = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "save_budget.py"), d, "--name", "t", "--locked", "j_never",
                            "--rate", "c_jokerless_1=7/30000@1.7", "--json", f"{d}/out.json"], capture_output=True, text=True)
        check("the command runs, with a rate from outside", p.returncode == 0 and "c_jokerless_1" in p.stdout, p.stderr[-500:])
        print("\n" + "\n".join(p.stdout.split("\n")[:3] + p.stdout.split("\n")[-16:]))
    print("FAILED: " + ", ".join(fails) if fails else "ALL PASS")
    raise SystemExit(bool(fails))


if __name__ == "__main__":
    main()
