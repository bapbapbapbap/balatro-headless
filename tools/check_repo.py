"""Keeps the repo's maps and indexes true. Prints ALL PASS or every problem; --fix adds missing index rows.

    python3 tools/check_repo.py [--fix]

Checks:
1. docs/hypotheses.md: its file table lists every docs/hypotheses-*.md, and its section table has one row per
   "## " section in those files, each linking to the right file and anchor (GitHub's anchor rules).
2. docs/runs/README.md lists every run page in docs/runs/.
3. Every configs/<run>.toml loads, sets only train.py's own settings, names known pre-flight checks, and has a run
   page docs/runs/<run>.md.
4. Every experiments/<name>.toml is a complete form, registered in the docs file it names (docs/experiments.md).
6. No username or full local path (`C:\\Users\\<name>`, `/mnt/c/Users/<name>`) in any file but the committed record
   (`docs/hypotheses-*.md`, `docs/closed_hypotheses.md`), data (`wins/`, `tests/fixtures/`, `analysis/results/`) and the
   configs that already ran (`RAN_CONFIGS`); placeholders such as `<you>` are fine (decision record 0003).
5. Every relative link in AGENTS.md, ARCHIVE.md, README.md, llms.txt and docs/ (the hypothesis record aside) points
   at a file that exists, and so does every backticked repo path in AGENTS.md, README.md and llms.txt (skipped:
   <placeholders>, globs, and lines that say the file is at a tag or in ARCHIVE.md).
7. Play reads only the player view: no play code (every repo module tools/play_save.py, tools/play_saves.py and train/agent_main.py import,
   and harness/*.lua) reads the game (Lua G), a random stream, the seed or the deck cards, outside VIEW_ALLOWED, one reason a file
   (docs/hypotheses-cplusplus.md, 2026-12-24, the player-view task). train/agent_main.py, the bot as the judge's agent, is held to it too
   (2026-12-25, the cplus3-judge task); its own process has no game to read (tools/cplus3_judge.py serves it), so a read there fails twice.
Runs in every launch's pre-flight (check "repo"), so a map can't drift from the tree unnoticed.
"""
import argparse
import glob
import os
import re
import sys
import tomllib

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "train"))
sys.path.insert(0, os.path.join(REPO, "tools"))


def slug(heading):
    """GitHub's anchor for a markdown heading."""
    s = heading.strip().lower()
    s = re.sub(r"[^\w\- ]", "", s)
    return s.replace(" ", "-")


def rel(p):
    return os.path.relpath(p, REPO)


def check_hypotheses(fix, problems):
    idx_path = os.path.join(REPO, "docs", "hypotheses.md")
    idx = open(idx_path).read()
    files = sorted(glob.glob(os.path.join(REPO, "docs", "hypotheses-*.md")))
    for f in files:
        name = os.path.basename(f)
        if f"(`{name}`)" not in idx.replace(f"[`{name}`]({name})", f"(`{name}`)"):
            problems.append(f"docs/hypotheses.md: file table has no row for {name}")
    rows = re.findall(r"^\| \[(.+?)\]\((hypotheses-[\w-]+\.md)#([^)]+)\) \| ([\w-]+) \|$", idx, re.M)
    have = {(f, a) for _, f, a, _ in rows}
    missing = []
    for f in files:
        name = os.path.basename(f)
        heads = [h for h in re.findall(r"^## (.+)$", open(f).read(), re.M)]
        anchors = {slug(h) for h in heads}
        for title, rf, a, _ in rows:
            if rf == name and a not in anchors:
                problems.append(f"docs/hypotheses.md: row '{title[:60]}' links to a missing anchor {name}#{a}")
        for h in heads:
            if (name, slug(h)) not in have:
                missing.append((h, name))
    for h, name in missing:
        run = name[len("hypotheses-"):-3]
        row = f"| [{h}]({name}#{slug(h)}) | {run} |"
        if fix:
            idx = idx.rstrip("\n") + "\n" + row + "\n"
        else:
            problems.append(f"docs/hypotheses.md: no row for '{h[:70]}' ({name}); --fix adds it")
    if fix and missing:
        open(idx_path, "w").write(idx)
        print(f"added {len(missing)} rows to docs/hypotheses.md")


def check_runs(problems):
    readme = open(os.path.join(REPO, "docs", "runs", "README.md")).read()
    for f in sorted(glob.glob(os.path.join(REPO, "docs", "runs", "*.md"))):
        name = os.path.basename(f)
        if name != "README.md" and f"]({name})" not in readme:
            problems.append(f"docs/runs/README.md: no row for {name}")


def check_configs(problems):
    from options import build_parser
    import launch
    known = {a.dest for a in build_parser()._actions}
    for f in sorted(glob.glob(os.path.join(REPO, "configs", "*.toml"))):
        run = os.path.basename(f)[:-5]
        try:
            cfg = tomllib.load(open(f, "rb"))
        except tomllib.TOMLDecodeError as e:
            problems.append(f"{rel(f)}: not valid TOML ({e})")
            continue
        for k in set(cfg) - {"run", "train", "smoke"}:
            problems.append(f"{rel(f)}: unknown table [{k}]")
        for table in ("train", "smoke"):
            for k in cfg.get(table, {}):
                if k == "hours" and table == "smoke":
                    continue
                if k not in known:
                    problems.append(f"{rel(f)}: [{table}] {k} is not a train.py setting")
                elif k in launch.OWNED:
                    problems.append(f"{rel(f)}: [{table}] {k} is set by the launcher")
        for c in cfg.get("run", {}).get("checks", []):
            if isinstance(c, str) and c not in launch.CHECKS:
                problems.append(f"{rel(f)}: check '{c}' is not in launch.py's CHECKS")
        if not os.path.exists(os.path.join(REPO, "docs", "runs", f"{run}.md")):
            problems.append(f"{rel(f)}: no run page docs/runs/{run}.md")


def check_experiments(problems):
    """Every form in experiments/ is complete (tools/experiment.py); one with a registration is in the file it names."""
    import experiment
    for f in sorted(glob.glob(os.path.join(REPO, "experiments", "*.toml"))):
        try:
            form = tomllib.load(open(f, "rb"))
        except tomllib.TOMLDecodeError as e:
            problems.append(f"{rel(f)}: not valid TOML ({e})")
            continue
        if os.path.basename(f) == "TEMPLATE.toml":
            continue
        problems.extend(f"{rel(f)}: {p}" for p in experiment.problems_in(form))
        doc = os.path.join(REPO, form.get("registered", ""))
        if not os.path.isfile(doc) or f"`{rel(f)}`" not in open(doc).read():
            problems.append(f"{rel(f)}: not registered in {form.get('registered')} (tools/experiment.py register)")


PATHISH = re.compile(r"`((?:train|harness|tests|tools|analysis|docs|configs|experiments|naneinf|wins|weights)/[\w./-]+)`")
LINK = re.compile(r"\]\(([^)#\s]+)(?:#[^)]*)?\)")


def check_paths(problems):
    docs = ["AGENTS.md", "ARCHIVE.md", "README.md", "llms.txt"] + [rel(p) for p in glob.glob(os.path.join(REPO, "docs", "**", "*.md"), recursive=True)]
    for d in docs:
        path = os.path.join(REPO, d)
        if not os.path.exists(path):
            problems.append(f"{d}: missing")
            continue
        text = open(path).read()
        if os.path.basename(d).startswith("hypotheses-") or d == "docs/closed_hypotheses.md":
            continue               # the record: paths there are as they were when written (ARCHIVE.md has old ones)
        base = os.path.dirname(path)
        for m in LINK.finditer(text):
            t = m.group(1)
            if "://" in t or t.startswith("mailto:") or "<" in t:
                continue
            if not os.path.exists(os.path.normpath(os.path.join(base, t))):
                problems.append(f"{d}: link to missing {t}")
        if d in ("AGENTS.md", "llms.txt", "README.md"):
            for line in text.splitlines():
                if "ARCHIVE.md" in line or "at tag" in line:
                    continue          # names a file kept only in a tagged commit
                for m in PATHISH.finditer(line):
                    t = m.group(1).rstrip(".")
                    if any(c in t for c in "<*{") or t.endswith("/"):
                        continue
                    if not os.path.exists(os.path.join(REPO, t)):
                        problems.append(f"{d}: `{t}` does not exist")


LOCAL_PATH = re.compile(r"(?:[Cc]:\\{1,2}Users\\{1,2}|/mnt/c/Users/)(?!<)[^\\/\s\"'`<>]+")
RAN_CONFIGS = {"configs/v6g.toml", "configs/v6gd.toml", "configs/v7xs-fresh.toml", "configs/v7xs-noent.toml",
               "configs/v7xs-unlock.toml", "configs/v7xs-winonly.toml"}   # as they ran; --check-provenance compares them


def check_private_paths(problems):
    for root, dirs, files in os.walk(REPO):
        dirs[:] = [d for d in dirs if d != ".git"]
        for fn in files:
            r = rel(os.path.join(root, fn))
            if (r.startswith(("wins/", "tests/fixtures/", "analysis/results/")) or r in RAN_CONFIGS or r == "tools/check_repo.py"
                    or r == "docs/closed_hypotheses.md" or (r.startswith("docs/hypotheses-") and r.endswith(".md"))):
                continue
            try:
                text = open(os.path.join(root, fn), encoding="utf-8").read()
            except (UnicodeDecodeError, OSError):
                continue
            for i, line in enumerate(text.splitlines(), 1):
                m = LOCAL_PATH.search(line)
                if m:
                    problems.append(f"{r}:{i}: username or local path ({m.group(0)[:40]}); use ~/balatro-work or <you>")
                    break


# ---------------- 7. play reads only the player view (docs/hypotheses-cplusplus.md, 2026-12-24, the player-view task) ----------------
# Play code: every repo module tools/play_save.py and tools/play_saves.py import (found by modulefinder, without running them) and every Lua
# file in harness/. In it, nothing reads the game's state (Lua's G, from Lua or through lupa), a random stream or the seed, or the deck's
# cards, except in these files. Each has one reason; a reader that needs more is fixed, not added here.
VIEW_ALLOWED = {
    "harness/view.lua": "the player view and the dealer from it: the one module play reads",
    "harness/boot.lua": "the harness: starts the game headless, runs and saves runs, the profile",
    "harness/love_stub.lua": "the harness: LOVE stubbed out",
    "harness/modded_boot.lua": "the harness: the modded game's start",
    "harness/env.lua": "the harness: legal moves from the game's own button checks, and applying them",
    "harness/env.py": "the harness's Python side (BalatroEnv)",
    "harness/run.py": "the harness: starts LuaJIT and the game's code",
    "harness/encode.lua": "add7's encoder: reads only a world dealt from the view (train/sim.py observe refuses anything else in fair play)",
    "harness/action_values.lua": "add7's offer and play values: as encode.lua, only in a dealt world",
    "harness/build_phi.lua": "add7's build value: as encode.lua, only in a dealt world",
    "harness/score.lua": "the game's scoring, called by the values above in a dealt world",
    "harness/what_if.lua": "snapshots for the values above (puts back what they touch), in a dealt world",
    "train/sim.py": "the runtime's wrapper: the game's own outcome marks and training's reward terms; play's observations go through "
                    "observe(), which refuses the real game in fair play",
    "train/saves.py": "replay and verify: plays logged moves, and the save's record between runs",
    "train/savelist.py": "the C+++ list: the profile's boxes as the collection and stake screens show them, between runs",
    "tools/play_save.py": "the dealer of saves started before the judge (each run's seed from the save's name, the game's own generate_starting_seed "
                           "test for --gold-steer) and the save's records; new attempts are dealt by tools/cplus3_judge.py, which play code never imports",
}
VIEW_READS = re.compile(r"(?<![\w.])G\s*[.\[]|globals\(\)\.G\b|pseudorandom|pseudoseed|hashed_seed|deck\.cards|\.jokers_held\(")
# In Python a name G may be anything (a dict, an array): there the game is reached through lupa (globals().G) or Lua held in a string, so code
# lines are read for those and every other read, and string literals for all of them
PY_CODE_READS = re.compile(r"globals\(\)\.G\b|pseudorandom|pseudoseed|hashed_seed|\.jokers_held\(")


def play_code():
    """Repo-relative paths of the play code (see above): every import in the entry files, those inside functions too, followed to the repo's
    own modules (train/, harness/, tools/, the directories play puts on its path), and harness/*.lua."""
    import ast
    dirs = ("train", "harness", "tools")
    todo, found = ["tools/play_save.py", "tools/play_saves.py", "train/agent_main.py"], set()
    while todo:
        r = todo.pop()
        if r in found:
            continue
        found.add(r)
        for node in ast.walk(ast.parse(open(os.path.join(REPO, r), encoding="utf-8").read())):
            names = [a.name for a in node.names] if isinstance(node, ast.Import) else \
                [node.module] if isinstance(node, ast.ImportFrom) and node.module and not node.level else []
            for name in names:
                for d in dirs:
                    p = os.path.join(d, name.split(".")[0] + ".py")
                    if os.path.exists(os.path.join(REPO, p)):
                        todo.append(p)
                        break
    return sorted(found | {rel(p) for p in glob.glob(os.path.join(REPO, "harness", "*.lua"))})


def check_view(problems):
    for r in sorted(VIEW_ALLOWED):
        if not os.path.exists(os.path.join(REPO, r)):
            problems.append(f"check_repo.py VIEW_ALLOWED: {r} doesn't exist")
    import ast
    for r in play_code():
        if r in VIEW_ALLOWED:
            continue
        text = open(os.path.join(REPO, r), encoding="utf-8").read()
        hits = []
        if r.endswith(".lua"):
            hits = [(i, VIEW_READS.search(line.split("--", 1)[0])) for i, line in enumerate(text.splitlines(), 1)]
        else:
            hits = [(i, PY_CODE_READS.search(line.split("#", 1)[0])) for i, line in enumerate(text.splitlines(), 1)]
            for node in ast.walk(ast.parse(text)):
                if isinstance(node, ast.Constant) and isinstance(node.value, str):
                    for k, line in enumerate(node.value.splitlines()):
                        hits.append((node.lineno + k, VIEW_READS.search(line.split("--", 1)[0])))
        for i, m in sorted(((i, m) for i, m in hits if m), key=lambda x: x[0]):
            problems.append(f"{r}:{i}: play code reads the game ({m.group(0).strip()}); read the player view (harness/view.lua) instead")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--fix", action="store_true", help="add missing rows to docs/hypotheses.md")
    a = ap.parse_args()
    problems = []
    check_hypotheses(a.fix, problems)
    check_runs(problems)
    check_configs(problems)
    check_experiments(problems)
    check_paths(problems)
    check_private_paths(problems)
    check_view(problems)
    print("\n".join(problems) if problems else "ALL PASS")
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
