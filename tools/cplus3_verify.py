"""Verify a C+++ attempt log (docs/cplus3-log.md) on the game's own code: every run replayed in order on one fresh profile, each move found
among the moves the game offers there, then the game's own profile bar read. Prints one JSON object.

    python3 tools/cplus3_verify.py --src <untouched game source> --log <attempt log> [--fast] [--runs N] [--boxes]

--src     the game's files as unzipped from your own Balatro.exe (everything but resources/); its build hash must be the log's
--fast    the sim with visuals stripped (checks); the default is the untouched game, which is what an entry is verified on
--runs N  the first N runs only (a slice; "valid" then speaks for the slice)
--boxes   print the 525 boxes of C+++, as the game's source defines them, and stop (Cplus3's boxes.txt is this output)

valid: every run could be started on the profile as it stood, every move was offered when it was made, no run ended before its moves did,
and where a run's line says what it ticked, the game ticked that. first_mismatch: {run, move, reason}; move counts from 1, 0 = before the
first move, and run 0 = the header. Replay proves legal moves and the bar; it can't prove the log holds every run played (SPEC.md).
"""
import argparse
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, "train"), os.path.join(ROOT, "harness")]

import cplus3log  # noqa: E402

FIND_LUA = r"""
local H = ...
-- The index of the first offered move (the list H.encode last wrote) whose text is one of these, tried in order; 0: none
function H.find_move(texts)
  local acts = H._encoded_actions or {}
  local at = {}
  for i = 1, #acts do local d = H.action_desc(i); if at[d] == nil then at[d] = i end end
  for _, t in ipairs(texts) do if at[t] then return at[t] end end
  return 0
end
"""


def commit():
    try:
        import subprocess
        return subprocess.run(["git", "-C", ROOT, "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip() or None
    except OSError:
        return None


def new_sim(src, fast):
    from sim import Sim
    sim = Sim(src, fast=fast, mode=cplus3log.REPLAY_SET, enc=4, save_mode=True)
    sim.env.lua.execute(FIND_LUA, sim.H)
    return sim


def boxes(sim):
    import savelist
    return sorted(savelist.boxes(sim))


class Mismatch(Exception):
    def __init__(self, run, move, reason):
        super().__init__(reason)
        self.where = {"run": run, "move": move, "reason": reason}


def replay_run(sim, n, line):
    """Plays one log line on the profile as it stands. Returns the boxes it ticked (the run and the menu after it)."""
    import saves
    import savelist
    for k in ("seed", "deck", "stake", "moves"):
        if k not in line:
            raise Mismatch(n, 0, f"the line has no {k}")
    run = {"back": line["deck"], "stake": line["stake"], "challenge": line.get("challenge"), "reopen_before": line.get("reopen_before")}
    saves.before_run(sim, run)
    if not saves.selectable(sim, run):
        what = f"challenge {run['challenge']}" if run["challenge"] else f"{run['back']} at stake {run['stake']}"
        raise Mismatch(n, 0, f"{what} can't be started on the profile as it stands")
    before = savelist.done(sim)
    saves.set_moves(sim, line.get("endless"), line.get("continue"))
    sim.reset(line["seed"], run["back"], run["stake"], run["challenge"])
    done = False
    for k, move in enumerate(line["moves"], 1):
        if done:
            raise Mismatch(n, k, f"the run ended before move {k}; the line has {len(line['moves']) - k + 1} more")
        try:
            texts = cplus3log.to_harness(move)
        except cplus3log.Unknown as e:
            raise Mismatch(n, k, str(e))
        i = int(sim.H.find_move(sim.env.lua.table_from(texts)))
        if not i:
            raise Mismatch(n, k, f"'{move}' isn't offered here ({sim.H.state_name()})")
        try:
            _, _, done = sim.step(i - 1)
        except RuntimeError as e:
            raise Mismatch(n, k, f"the game didn't settle after '{move}': {e}")
        if not done:
            sim.observe()
    if line.get("menu_after", True):
        sim.env.main_menu()
    ticked = sorted(savelist.done(sim) - before)
    if "ticked" in line and sorted(line["ticked"]) != ticked:
        raise Mismatch(n, len(line["moves"]), f"the line says it ticked {sorted(line['ticked'])}, the game ticked {ticked}")
    return ticked


def verify(src, log, fast=False, runs=None, sim=None, build=None):
    """The verdict as a dict (the CLI prints it)."""
    import saves
    import savelist
    build = build or cplus3log.build_hash(src)
    out = {"valid": False, "first_mismatch": None, "game_build": build, "verifier": {"harness_commit": commit(), "replay_set": cplus3log.REPLAY_SET,
           "game": "fast sim" if fast else "untouched"}, "runs": 0, "boxes_by_run": [], "bar": None, "boxes": None, "runs_to_525": None}
    try:
        head, lines = cplus3log.read(log) if isinstance(log, str) else log
    except (OSError, ValueError) as e:
        out["first_mismatch"] = {"run": 0, "move": None, "reason": f"the log can't be read: {e}"}
        return out
    out["header"] = head
    problems = [f"format {head.get('cplus3_log')!r}, this verifier reads {cplus3log.FORMAT!r}"] * (head.get("cplus3_log") != cplus3log.FORMAT)
    problems += [f"starts from {head.get('start')!r}; C+++ starts from a {cplus3log.START}"] * (head.get("start") != cplus3log.START)
    problems += [f"game build {head.get('game_build')}, this copy of the game is {build}"] * (head.get("game_build") != build)
    if problems:
        out["first_mismatch"] = {"run": 0, "move": None, "reason": "; ".join(problems)}
        return out
    lines = lines[:runs] if runs else lines
    sim = sim or new_sim(src, fast)
    total = len(savelist.boxes(sim))
    try:
        for n, line in enumerate(lines, 1):
            if line.get("run", n) != n:
                raise Mismatch(n, 0, f"line {n} says it is run {line.get('run')}")
            ticked = replay_run(sim, n, line)
            out["runs"] = n
            if ticked:
                out["boxes_by_run"].append({"run": n, "ticked": ticked})
            if out["runs_to_525"] is None and len(savelist.done(sim)) == total:
                out["runs_to_525"] = n
    except Mismatch as m:
        out["first_mismatch"] = m.where
    out["boxes"] = len(savelist.done(sim))
    out["bar"] = saves.bar(sim)
    if out["runs_to_525"] is not None and out["bar"]["percent"] != 100 and out["first_mismatch"] is None:
        # all 525 boxes ticked must be the game's own bar at 100%: if they ever part, the verdict can't stand (Cplus3 SPEC section 1)
        out["first_mismatch"] = {"run": out["runs_to_525"], "move": None,
                                "reason": f"the 525 boxes are ticked but the game's bar reads {out['bar']['percent']}%"}
    out["valid"] = out["first_mismatch"] is None
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--src", required=True)
    ap.add_argument("--log")
    ap.add_argument("--fast", action="store_true")
    ap.add_argument("--runs", type=int, default=0)
    ap.add_argument("--boxes", action="store_true")
    a = ap.parse_args()
    if a.boxes:
        b = boxes(new_sim(a.src, True))
        print(f"# The {len(b)} boxes of C+++ (Completionist+++), generated from the game's own source by balatro-headless "
              f"tools/cplus3_verify.py --boxes; game build {cplus3log.build_hash(a.src)}. Don't edit: generate it again.")
        print("\n".join(b))
        return
    if not a.log:
        ap.error("--log is required (or --boxes)")
    out = verify(a.src, a.log, fast=a.fast, runs=a.runs or None)
    print(json.dumps(out, indent=1))
    raise SystemExit(0 if out["valid"] else 1)


if __name__ == "__main__":
    main()
