"""One form for every experiment (docs/experiments.md): write it, register it, run it, score it.

  python3 tools/experiment.py new <name>
  python3 tools/experiment.py register <name> --date 2026-12-16 --after "chud's 12:03 CST message"
  python3 tools/experiment.py run <name> --work <work folder> [--src <game source>]
  python3 tools/experiment.py score <name> --work <work folder>

The form is experiments/<name>.toml. A run keeps its state in <work>/experiments/<name>/: state.json (the predictions as
fixed at the start, the steps done, their times), log.txt, measure.json, result.json and report.md. `run` goes on where it
stopped. In a form's commands, {work}, {src}, {repo}, {out} (that folder) and {python} are filled in.
"""
import argparse
import hashlib
import json
import operator
import os
import re
import shutil
import subprocess
import sys
import time
import tomllib

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "train"))
OPS = {"<=": operator.le, "<": operator.lt, ">=": operator.ge, ">": operator.gt, "==": operator.eq}
WORDS = {"never": lambda v: v is None, "happened": lambda v: v is not None}       # for metrics that can be null
FIELDS = {"question": str, "why": str, "by": str, "registered": str, "seen": list, "checks": list, "limits": list,
          "step": list, "measure": dict, "baseline": dict, "prediction": list}
NEEDED = ("question", "why", "by", "registered", "step", "measure", "prediction")


def form_path(name):
    return os.path.join(REPO, "experiments", f"{name}.toml")


def problems_in(form):
    """What is wrong with a form, as a list ([] = fine). tools/check_repo.py runs this on every form."""
    out = [f"no {k}" for k in NEEDED if not form.get(k)]
    out += [f"unknown part '{k}'" for k in form if k not in FIELDS]
    out += [f"{k} must be a {t.__name__}" for k, t in FIELDS.items() if k in form and not isinstance(form[k], t)]
    if out:
        return out
    from launch import CHECKS, RETIRED
    out += [f"no check named '{c}' (train/launch.py CHECKS)" for c in form.get("checks", []) if c not in CHECKS and c not in RETIRED]
    for part in ("step", "prediction"):
        names = [x.get("name" if part == "step" else "id") for x in form[part]]
        if None in names or len(set(names)) != len(names):
            out.append(f"every {part} needs a {'name' if part == 'step' else 'id'} of its own")
    out += [f"step {s.get('name')}: needs what and cmd (a list)" for s in form["step"]
            if not s.get("what") or not isinstance(s.get("cmd"), list)]
    if not isinstance(form["measure"].get("cmd"), list):
        out.append("measure needs cmd (a list)")
    for p in form["prediction"]:
        c = p.get("confidence")
        if p.get("no_confidence") and c is None:     # its owner gave none (docs/experiments.md): scored, left out of the Brier score
            c = 0.5
        if not p.get("says") or not isinstance(c, (int, float)) or not 0.5 <= c < 1:
            out.append(f"prediction {p.get('id')}: needs says, and a confidence from 0.5 to under 1 (below 0.5, predict the opposite)")
        if not p.get("when"):
            out.append(f"prediction {p.get('id')}: needs when = [[metric, test, value], ...]")
        for w in p.get("when", []):
            if not (len(w) == 3 and w[1] in OPS or len(w) == 2 and w[1] in WORDS):
                out.append(f"prediction {p.get('id')}: {w} isn't [metric, one of {' '.join(OPS)}, value] or [metric, never|happened]")
    return out


def load(name):
    if not os.path.exists(form_path(name)):
        raise SystemExit(f"no form experiments/{name}.toml (make one: tools/experiment.py new {name})")
    with open(form_path(name), "rb") as f:
        form = tomllib.load(f)
    bad = problems_in(form)
    if bad:
        raise SystemExit(f"experiments/{name}.toml: " + "; ".join(bad))
    return form


def fixed(form):
    """The fingerprint of what may not change once data exists: the question, the predictions and how they are decided."""
    part = {k: form.get(k) for k in ("question", "prediction", "measure", "baseline")}
    return hashlib.sha256(json.dumps(part, sort_keys=True).encode()).hexdigest()[:16]


# ---------------- scoring ----------------

def metric(results, path):
    """results["a"]["b"] for "a.b". Missing is an error: a typo must not score as a MISS. Null is a value (never happened)."""
    v = results
    for k in path.split("."):
        if not isinstance(v, dict) or k not in v:
            raise SystemExit(f"the results have no metric '{path}' (stopped at '{k}')")
        v = v[k]
    return v


def holds(results, when):
    def one(w):
        v = metric(results, w[0])
        return WORDS[w[1]](v) if len(w) == 2 else v is not None and OPS[w[1]](v, w[2])
    return all([one(w) for w in when])


def score(form, results):
    """One row per prediction, and the Brier score of the confidences once the experiment is finished."""
    if not isinstance(results.get("finished"), bool):
        raise SystemExit("the results must say finished: true or false")
    rows = []
    for p in form["prediction"]:
        hit = holds(results, p["when"])
        rows.append({"id": p["id"], "says": p["says"], "confidence": p.get("confidence"),
                     "outcome": ("HIT" if hit else "MISS") if results["finished"] else "OPEN",
                     "got": {w[0]: metric(results, w[0]) for w in p["when"]}})
    brier = None
    if results["finished"]:
        rated = [r for r in rows if r["confidence"] is not None]
        brier = round(sum((r["confidence"] - (r["outcome"] == "HIT")) ** 2 for r in rated) / len(rated), 3) if rated else None
    return rows, brier


def conf(c):
    return "none given" if c is None else f"{c:.0%}"


def show(v):
    return "never" if v is None else f"{v:,}" if isinstance(v, int) and not isinstance(v, bool) else str(v)


def report(name, form, results, state):
    rows, brier = score(form, results)
    wall = sum(s["hours"] for s in state.get("times", []))
    out = [f"# {name}", "", form["question"], "",
           f"**Runs: {show(results.get('runs'))}. Hours of play: {show(results.get('hours'))}. "
           f"Hours in all, checks and replays included: {wall:.2f}.**"
           + ("" if results["finished"] else " Not finished: every prediction is open."), "",
           "| | Prediction | Confidence | Outcome | Measured |", "|---|---|---|---|---|"]
    out += [f"| {r['id']} | {r['says']} | {conf(r['confidence'])} | {r['outcome']} | "
            + ", ".join(f"{k} {show(v)}" for k, v in r["got"].items()) + " |" for r in rows]
    if brier is not None:
        out += ["", f"Brier score of the confidences given: {brier} (0 is perfect, always saying 50% gives 0.25)."]
    if form.get("baseline"):
        b = {k: v for k, v in form["baseline"].items() if k != "name"}
        out += ["", f"Against {form['baseline'].get('name', 'the baseline')}:", "", "| Metric | Baseline | Now |", "|---|---|---|"]
        out += [f"| {k} | {show(v)} | {show(metric(results, k))} |" for k, v in b.items()]
    out += ["", f"Form fixed at {state.get('commit', '?')} ({state.get('fixed', '?')}). Steps: "
            + (", ".join(f"{s['name']} {s['hours']:.2f} h" + ("" if s["ok"] else " (stopped)") for s in state.get("times", [])) or "none") + "."]
    return "\n".join(out) + "\n", rows, brier


# ---------------- the registration ----------------

def registration(name, form, date, after):
    s = [f"## Added {date}, after {after}: {name}, registered before its data", "", f"{form['by']} Form: `experiments/{name}.toml`.", "",
         f"**Question.** {form['question']}", "", f"**Why.** {form['why']}", "", "**Steps**"]
    s += [f"{i}. {x['what']}" for i, x in enumerate(form["step"], 1)]
    s += [f"\n**Measured by** `{' '.join(form['measure']['cmd'])}`"]
    if form.get("seen"):
        s += ["", "**Already seen, so not predictions**"] + [f"- {x}" for x in form["seen"]]
    s += ["", "**Predictions**"]
    s += [f"- {p['id']}: {p['says']}: {conf(p.get('confidence'))}. Decided by "
          + " and ".join(f"`{' '.join(str(x) for x in w)}`" for w in p["when"]) + "." for p in form["prediction"]]
    if form.get("limits"):
        s += ["", "**Limits**"] + [f"- {x}" for x in form["limits"]]
    return "\n".join(s) + "\n"


def register(name, form, date, after):
    path = os.path.join(REPO, form["registered"])
    text = open(path).read()
    if f"`experiments/{name}.toml`" in text:
        raise SystemExit(f"{form['registered']} already has {name}; a committed registration isn't edited, a change is a new section")
    with open(path, "a") as f:
        f.write("\n" + registration(name, form, date, after))
    subprocess.run([sys.executable, os.path.join(REPO, "tools", "check_repo.py"), "--fix"], check=True)
    print(f"registered in {form['registered']}; commit it with the form before running")


# ---------------- running ----------------

class Run:
    def __init__(self, name, form, work, src):
        self.name, self.form = name, form
        self.out = os.path.join(os.path.abspath(work), "experiments", name)
        self.fill = {"work": os.path.abspath(work), "src": src, "repo": REPO, "out": self.out, "python": sys.executable}
        os.makedirs(self.out, exist_ok=True)
        self.path = os.path.join(self.out, "state.json")
        self.state = json.load(open(self.path)) if os.path.exists(self.path) else {}

    def keep(self):
        tmp = self.path + ".tmp"
        json.dump(self.state, open(tmp, "w"), indent=1)
        os.replace(tmp, self.path)

    def say(self, line):
        print(line, flush=True)
        with open(os.path.join(self.out, "log.txt"), "a") as f:
            f.write(line + "\n")

    def command(self, cmd):
        """Runs one command with its output on the screen and in log.txt. Returns (exit code, what it printed)."""
        env = dict(os.environ, PYTHONUNBUFFERED="1")
        p = subprocess.Popen([c.format(**self.fill) for c in cmd], cwd=REPO, env=env, text=True, stdout=subprocess.PIPE,
                             stderr=subprocess.STDOUT)
        lines = []
        for line in p.stdout:
            lines.append(line)
            self.say(line.rstrip("\n"))
        return p.wait(), "".join(lines)

    def timed(self, name, do):
        t, ok = time.time(), False
        try:
            ok = do()
        finally:                           # a stop (Ctrl+C) counts its hours too
            self.state.setdefault("times", []).append({"name": name, "hours": round((time.time() - t) / 3600, 4), "ok": bool(ok)})
            self.keep()
        if not ok:
            raise SystemExit(f"== {name} FAILED (log: {self.out}/log.txt). Run the same command again to go on from here.")

    def start(self):
        """Fixes the predictions: the form must be committed, and the same as when this run first started."""
        if "fixed" in self.state:
            if self.state["fixed"] != fixed(self.form):
                raise SystemExit(f"experiments/{self.name}.toml: the question, predictions, measure or baseline changed after the run "
                                 f"started (fixed at {self.state['commit']}). Put them back, or register a new experiment.")
            return
        rel = os.path.relpath(form_path(self.name), REPO)
        git = lambda *a: subprocess.run(["git", "-C", REPO, *a], capture_output=True, text=True)
        if git("ls-files", "--error-unmatch", rel).returncode or git("diff", "--quiet", "HEAD", "--", rel).returncode:
            raise SystemExit(f"{rel} isn't committed as it stands: commit the form before its data exists")
        if f"`{rel}`" not in open(os.path.join(REPO, self.form["registered"])).read():
            raise SystemExit(f"{rel} isn't registered in {self.form['registered']} (tools/experiment.py register {self.name} ...)")
        self.state.update(fixed=fixed(self.form), commit=git("log", "-1", "--format=%h").stdout.strip(), done=[],
                          started=time.strftime("%Y-%m-%d %H:%M:%S"))
        self.keep()

    def checks(self):
        from launch import preflight
        preflight(self.form["checks"], self.fill["src"], os.path.join(self.out, "preflight.log"), self.say, work=self.fill["work"])
        return True

    def step(self, s):
        code, _ = self.command(s["cmd"])
        if code == 0:
            self.state["done"].append(s["name"])
        return code == 0

    def measure(self):
        code, printed = self.command(self.form["measure"]["cmd"])
        if code:
            return False
        results = json.loads(printed.strip().split("\n")[-1])          # the last line is the JSON
        json.dump(results, open(os.path.join(self.out, "measure.json"), "w"), indent=1)
        return True

    def run(self):
        self.start()
        self.say(f"== {self.name} {time.strftime('%Y-%m-%d %H:%M:%S')}, form fixed at {self.state['commit']}")
        if self.form.get("checks") and "checks" not in self.state["done"]:
            self.timed("checks", self.checks)
            self.state["done"].append("checks")
            self.keep()
        for s in self.form["step"]:
            if s["name"] in self.state["done"]:
                self.say(f"== {s['name']}: done before")
                continue
            self.say(f"== {s['name']} {time.strftime('%H:%M:%S')}: {s['what']}")
            self.timed(s["name"], lambda: self.step(s))
        self.say(f"== measure {time.strftime('%H:%M:%S')}")
        self.timed("measure", self.measure)
        self.score()
        self.say(f"== {self.name} done {time.strftime('%Y-%m-%d %H:%M:%S')}")

    def score(self):
        path = os.path.join(self.out, "measure.json")
        if not os.path.exists(path):
            raise SystemExit(f"nothing measured yet in {self.out}")
        if self.state.get("fixed") != fixed(self.form):
            raise SystemExit("the form isn't the one this run started with; not scoring")
        results = json.load(open(path))
        text, rows, brier = report(self.name, self.form, results, self.state)
        open(os.path.join(self.out, "report.md"), "w").write(text)
        json.dump({"experiment": self.name, "fixed": self.state["fixed"], "commit": self.state["commit"], "predictions": rows,
                   "brier": brier, "results": results, "times": self.state.get("times", [])},
                  open(os.path.join(self.out, "result.json"), "w"), indent=1)
        self.say(text)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("do", choices=["new", "register", "run", "score"])
    ap.add_argument("name")
    ap.add_argument("--work", default=os.environ.get("BALATRO_WORK"))
    ap.add_argument("--src", default=os.path.expanduser(os.environ.get("BALATRO_SRC", "~/balatro/local/source")))
    ap.add_argument("--date")
    ap.add_argument("--after")
    a = ap.parse_args()
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", a.name):
        raise SystemExit("a name is lowercase letters, digits and dashes")
    if a.do == "new":
        if os.path.exists(form_path(a.name)):
            raise SystemExit(f"experiments/{a.name}.toml exists")
        shutil.copyfile(os.path.join(REPO, "experiments", "TEMPLATE.toml"), form_path(a.name))
        print(f"experiments/{a.name}.toml: fill it in, then register it")
        return
    form = load(a.name)
    if a.do == "register":
        if not (a.date and a.after):
            raise SystemExit('register needs --date YYYY-MM-DD and --after "chud\'s HH:MM CST message"')
        return register(a.name, form, a.date, a.after)
    if not a.work:
        raise SystemExit("--work <folder> (or set BALATRO_WORK)")
    r = Run(a.name, form, a.work, a.src)
    return r.run() if a.do == "run" else r.score()


if __name__ == "__main__":
    main()
