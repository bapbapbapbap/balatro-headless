"""tools/experiment.py (docs/experiments.md), on a throwaway repo with a made-up experiment. No game.
1. a blank form is refused, and so is each kind of mistake in a filled one;
2. a run starts only with its form committed and registered;
3. a failed step stops it; the next run goes on from there, without repeating what was done;
4. predictions are scored by their own bounds, null counts as never, and nothing is scored before the end;
5. predictions changed after the start are refused, for running and for scoring;
6. a metric the results don't have is an error, not a MISS.

  python3 tests/experiment_check.py
"""
import contextlib
import copy
import io
import json
import os
import subprocess
import sys
import tempfile
import tomllib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import experiment as X  # noqa: E402

FORM = '''
question = "Does it?"
why = "It decides the next one."
by = "Claude's, reviewed by chud."
registered = "docs/record.md"
[[step]]
name = "one"
what = "The first."
cmd = ["{python}", "-c", "open('{out}/one','a').write('x')"]
[[step]]
name = "two"
what = "The second, which fails until a file is there."
cmd = ["{python}", "-c", "import os,sys; sys.exit(not os.path.exists('{out}/go'))"]
[measure]
cmd = ["{python}", "-c", "print('replaying'); print(open('{out}/results').read())"]
[baseline]
name = "before"
runs = 626
[[prediction]]
id = "P1"
says = "Fewer than 626 runs"
when = [["runs", "<", 626]]
confidence = 0.8
[[prediction]]
id = "P2"
says = "b never happens, and a by run 5"
when = [["in.b", "never"], ["in.a", "<=", 5]]
confidence = 0.6
[[prediction]]
id = "P3"
says = "b by run 9"
when = [["in.b", "<=", 9]]
confidence = 0.9
'''
RESULTS = {"finished": True, "runs": 500, "hours": 0.5, "in": {"a": 3, "b": None}}


def main():
    fails = []

    def check(name, ok, note=""):
        print(f"{'ok  ' if ok else 'FAIL'} {name}" + (f"  ({note})" if note and not ok else ""), flush=True)
        fails.extend([] if ok else [name])

    def stops(do):
        """The message `do` stopped with, or None if it ran through."""
        with contextlib.redirect_stdout(io.StringIO()):
            try:
                do()
            except SystemExit as e:
                return str(e)

    good = tomllib.loads(FORM)
    blank = tomllib.load(open(os.path.join(ROOT, "experiments", "TEMPLATE.toml"), "rb"))
    check("a filled form is fine, a blank one is refused", not X.problems_in(good) and X.problems_in(blank))
    blank.update(question="q?", why="w")
    blank["step"][0]["what"], blank["prediction"][0]["says"] = "plays", "fewer runs"
    check("the template is complete once its blanks are filled", not X.problems_in(blank), str(X.problems_in(blank)))

    def broken(edit):
        f = copy.deepcopy(good)
        edit(f)
        return X.problems_in(f)
    edits = {"an unknown part": lambda f: f.update(notes="x"), "an unknown check": lambda f: f.update(checks=["nope"]),
             "a confidence under 0.5": lambda f: f["prediction"][0].update(confidence=0.3),
             "a certain prediction": lambda f: f["prediction"][0].update(confidence=1.0),
             "an unknown test": lambda f: f["prediction"][0].update(when=[["runs", "~", 3]]),
             "two steps of one name": lambda f: f["step"][1].update(name="one"), "no bound": lambda f: f["prediction"][0].pop("when")}
    for what, edit in edits.items():
        check(f"refused: {what}", bool(broken(edit)))

    with tempfile.TemporaryDirectory() as d:
        X.REPO, work = os.path.join(d, "repo"), os.path.join(d, "work")
        for sub in ("experiments", "docs"):
            os.makedirs(os.path.join(X.REPO, sub))
        git = lambda *a: subprocess.run(["git", "-C", X.REPO, "-c", "user.name=t", "-c", "user.email=t@t", *a], check=True, capture_output=True)
        form, record = os.path.join(X.REPO, "experiments", "t.toml"), os.path.join(X.REPO, "docs", "record.md")
        open(form, "w").write(FORM)
        open(record, "w").write("# Record\n")
        git("init", "-q")
        run = lambda: X.Run("t", X.load("t"), work, "game").run()
        check("refused: a form that isn't committed", "isn't committed" in (stops(run) or ""))
        git("add", "-A"); git("commit", "-qm", "form")
        check("refused: a form that isn't registered", "isn't registered" in (stops(run) or ""))
        text = X.registration("t", X.load("t"), "2026-12-16", "chud's 12:03 CST message")
        check("the registration has the question, steps, predictions, bounds and confidences",
              all(x in text for x in ("Does it?", "1. The first.", "P3: b by run 9: 90%", "`in.b <= 9`", "`experiments/t.toml`")), text)
        open(record, "a").write(text)
        git("add", "-A"); git("commit", "-qm", "registered")
        out = os.path.join(work, "experiments", "t")
        check("a failed step stops the run", "two FAILED" in (stops(run) or ""))
        open(os.path.join(out, "go"), "w").close()
        json.dump(RESULTS | {"finished": False}, open(os.path.join(out, "results"), "w"))
        check("the next run goes through", stops(run) is None)
        check("a finished step isn't run again", open(os.path.join(out, "one")).read() == "x")
        got = lambda: json.load(open(os.path.join(out, "result.json")))
        check("nothing is scored before the end", {p["outcome"] for p in got()["predictions"]} == {"OPEN"} and got()["brier"] is None)
        json.dump(RESULTS, open(os.path.join(out, "results"), "w"))
        check("measured again when run again", stops(run) is None)
        check("scored by their own bounds; null is never, not a number", [p["outcome"] for p in got()["predictions"]] == ["HIT", "HIT", "MISS"])
        check("the confidences are scored", abs(got()["brier"] - (0.2 ** 2 + 0.4 ** 2 + 0.9 ** 2) / 3) < 1e-3)
        text = open(os.path.join(out, "report.md")).read()
        check("the report gives runs, hours and the baseline", "Runs: 500. Hours of play: 0.5." in text and "| runs | 626 | 500 |" in text, text)
        open(form, "w").write(FORM.replace("confidence = 0.9", "confidence = 0.6"))
        git("commit", "-qam", "changed my mind")
        score = lambda: X.Run("t", X.load("t"), work, "game").score()
        check("refused: predictions changed after the start, even if committed",
              "changed after the run" in (stops(run) or "") and "isn't the one" in (stops(score) or ""))
        check("a metric the results don't have is an error", "no metric 'in.c'" in (stops(lambda: X.holds(RESULTS, [["in.c", "never"]])) or ""))
    mixed = {"prediction": [{"id": "A", "says": "a", "when": [["runs", ">", 1]], "confidence": 0.8},
                            {"id": "B", "says": "b", "when": [["runs", "<", 1]], "no_confidence": "its owner gave none"}]}
    rows, brier = X.score(mixed, {"finished": True, "runs": 5})
    check("a prediction with no confidence given is scored and left out of the Brier score",
          [r["outcome"] for r in rows] == ["HIT", "MISS"] and abs(brier - 0.04) < 1e-9 and rows[1]["confidence"] is None)
    print("ALL PASS" if not fails else f"{len(fails)} FAILED")
    sys.exit(bool(fails))


if __name__ == "__main__":
    main()
