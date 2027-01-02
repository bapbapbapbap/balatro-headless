"""tools/eval_ladder.py writes the code it ran: the header's "code" is {"commit": HEAD, "dirty": tracked files changed},
a resume under another code state appends a {"code", "resumed_after"} line, and every reader of eval files skips both.

  python3 tests/eval_ladder_code_check.py
"""
import json
import os
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, os.path.join(ROOT, "train"))
import eval_ladder  # noqa: E402

fails = 0


def check(name, ok, why=""):
    global fails
    fails += not ok
    print(("PASS " if ok else "FAIL ") + name + ("" if ok else f": {why}"))


def git(d, *a):
    return subprocess.run(["git", "-C", d, *a], capture_output=True, text=True, check=True).stdout.strip()


head = git(ROOT, "rev-parse", "HEAD")
c = eval_ladder.code_state()
check("1: the commit is the repo's HEAD", c["commit"] == head, c)
check("2: dirty is a bool", isinstance(c["dirty"], bool), c)

with tempfile.TemporaryDirectory() as d:
    git(d, "init", "-q")
    open(os.path.join(d, "f.txt"), "w").write("a\n")
    git(d, "add", "f.txt")
    git(d, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "t")
    clean = eval_ladder.code_state(d)
    open(os.path.join(d, "u.txt"), "w").write("untracked\n")
    untracked = eval_ladder.code_state(d)
    open(os.path.join(d, "f.txt"), "w").write("b\n")
    dirty = eval_ladder.code_state(d)
    check("3: a clean tree is not dirty", clean == {"commit": git(d, "rev-parse", "HEAD"), "dirty": False}, clean)
    check("4: an untracked file doesn't make it dirty", untracked["dirty"] is False, untracked)
    check("5: a changed tracked file does", dirty["dirty"] is True, dirty)
with tempfile.TemporaryDirectory() as d:
    os.environ["GIT_CEILING_DIRECTORIES"] = os.path.dirname(d)
    none = eval_ladder.code_state(d)
    del os.environ["GIT_CEILING_DIRECTORIES"]
    check("6: outside a repo both are None (nothing guessed)", none == {"commit": None, "dirty": None}, none)

# readers: a file with the new header and a resume line reads as the same games
with tempfile.TemporaryDirectory() as d:
    p = os.path.join(d, "e.jsonl")
    games = [{"seed": "AAAA", "ante": 3, "blinds": 7, "won": False, "near_win": False, "capped": False, "seconds": 1, "acts": []},
             {"seed": "BBBB", "ante": 9, "blinds": 24, "won": True, "near_win": False, "capped": False, "seconds": 1, "acts": []}]
    with open(p, "w") as f:
        f.write(json.dumps({"run": {"weights": "w.pt", "policy": "model", "temp": 0.0, "back": "b_red", "stake": 1, "games": 2},
                            "code": c}) + "\n")
        f.write(json.dumps(games[0]) + "\n")
        f.write(json.dumps({"code": {"commit": "0" * 40, "dirty": True}, "resumed_after": 1}) + "\n")
        f.write(json.dumps(games[1]) + "\n")
    recs = [json.loads(l) for l in open(p)]
    read = [r for r in recs if "seed" in r and not r.get("error")]
    check("7: readers take exactly the games", [r["seed"] for r in read] == ["AAAA", "BBBB"], read)
    try:
        eval_ladder.summarize(p)
        check("8: --summary reads the file", True)
    except Exception as e:
        check("8: --summary reads the file", False, repr(e))

print("ALL PASS" if not fails else f"{fails} FAILED")
sys.exit(1 if fails else 0)
