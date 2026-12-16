"""Check for the harness's what-ifs (harness/what_if.lua) and everything valued in one (build_phi.lua, score.lua,
action_values.lua). docs/hypotheses-v7.md, 2026-12-16. No torch needed. On the real game:

  1. The policy sees what it saw: over published wins, every decision's observation, offer values, play values,
     phi_build, survive and sticker flags, hashed, equal the digests on file (tests/fixtures/what_if_digests.json,
     recorded on main before the template). A change that is meant to alter them re-records with --write.
  2. An error inside a what-if comes out as itself, with its stack trace, and the game is as it was.
  3. The global G set to nil inside one (what v7xs-noent's round 28 reported): the report says so and carries the first
     error; G is back, the game is as it was, and the next valuing gives the number it gave before.

  python3 tests/what_if_check.py <game source dir> [--routes 6] [--write]
"""
import argparse
import hashlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
sys.path.insert(0, os.path.join(ROOT, "train"))
sys.path.insert(0, os.path.join(ROOT, "harness"))
import diff_check  # noqa: E402
from sim import Sim  # noqa: E402

DIGESTS = os.path.join(HERE, "fixtures", "what_if_digests.json")
FAILS = []

# what each case breaks: a game function the valuing calls, and what it does on its second call
PLANT = """local H, where, what = ...
local f, n = nil, 0
local function planted(...)
  n = n + 1
  if n == 2 then if what == "error" then error("planted error") else G = nil end end
  return f(...)
end
if where == "build_power" then f = evaluate_poker_hand; evaluate_poker_hand = planted
else f = G.FUNCS.get_poker_hand_info; G.FUNCS.get_poker_hand_info = planted end
local g = G
return function() if where == "build_power" then evaluate_poker_hand = f else g.FUNCS.get_poker_hand_info = f end end"""


def check(ok, msg):
    print(("ok    " if ok else "FAIL  ") + msg, flush=True)
    if not ok:
        FAILS.append(msg)


def routes(n):
    """n published wins, half of them at Gold, spread over the file."""
    with open(os.path.join(ROOT, "wins", "routes.jsonl")) as f:
        rs = [json.loads(line) for line in f if '"ordered-capped"' in line]
    out = []
    for group, k in (([r for r in rs if r["stake"] == 8], (n + 1) // 2), ([r for r in rs if r["stake"] != 8], n // 2)):
        out += [group[i * (len(group) - 1) // max(k - 1, 1)] for i in range(k)]
    return out


def seen(H):
    """Everything valued for this decision, as text."""
    return "|".join(str(x) for x in (H.encode(), H.offer_values(), H.play_values(), *map(repr, H.build_power()),
                                     H.survive_flags(), H.sticker_flags()))


def digest(sim, r):
    h = hashlib.sha256()
    sim.reset(r["seed"], r["back"], r["stake"])
    for a in r["acts"]:
        h.update(seen(sim.H).encode())
        if sim.step(a)[2]:
            break
    check(sim.progress["won"], f"{r['seed']}: the published win still wins ({sim.steps} moves)")
    return h.hexdigest()


def failed(call):
    try:
        call()
    except Exception as e:
        return str(e)
    return ""


def faults(sim, r):
    """Plays to a move with both an offer to value and a hand to play, and breaks each what-if there."""
    H, lua = sim.H, sim.env.lua
    lua.execute(diff_check.DUMP, H)
    sim.reset(r["seed"], r["back"], r["stake"])
    for a in r["acts"][:len(r["acts"]) // 2]:
        sim.step(a)
        sim.observe()
    k = len(r["acts"]) // 2
    while H.state_name() != "SELECTING_HAND":
        sim.step(r["acts"][k])
        sim.observe()
        k += 1
    value = {"build_power": lambda: repr(H.build_power_fresh()), "play_scores": H.play_values}
    for where, call in value.items():
        want, state = call(), H.state_dump()
        for what in ("error", "G = nil"):
            undo = lua.execute(PLANT, H, where, what)
            got = failed(call)
            undo()
            name = f"{where}, {what}"
            if what == "error":
                check(got.startswith(where) and "planted error" in got and "stack traceback" in got
                      and "lost during" not in got, f"{name}: reported as itself, with its stack")
            else:
                first = got.partition("first error: ")[2]
                check("the global G was lost" in got and "no longer in the table" in got
                      and "other globals missing: none" in got and "already nil here" in first
                      and "stack traceback" in first, f"{name}: reported as that, with the first error and its stack")
            check(H.state_dump() == state, f"{name}: the game is as it was")
            check(call() == want, f"{name}: the next valuing gives the same number")
    report = failed(lambda: lua.execute("""local H = ...
      H.W.what_if("probe", {cards = {}, tables = {}, fields = {}}, function() G = nil; return 1 end)""", H))
    check("none, the what-if itself finished" in report and lua.eval("G ~= nil"),
          "G lost with no other error: still reported, G put back")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src")
    ap.add_argument("--routes", type=int, default=6, help="published wins to check, at most the number on file")
    ap.add_argument("--write", action="store_true", help="record the digests (only when what the policy sees is meant to change)")
    a = ap.parse_args()
    sim = Sim(a.src, mode="ordered-capped", enc=4, offer_values=True, play_values=True, growth="az-gold-a")
    rs = routes(12)
    if a.write:
        with open(DIGESTS, "w") as f:
            json.dump({r["seed"]: digest(sim, r) for r in rs}, f, indent=1)
            f.write("\n")
        print(f"wrote {DIGESTS}")
        return
    with open(DIGESTS) as f:
        want = json.load(f)
    for r in (rs[::2] + rs[1::2])[:a.routes]:
        check(digest(sim, r) == want.get(r["seed"]), f"{r['seed']} (stake {r['stake']}): the policy sees what it saw")
    faults(sim, rs[0])
    print("ALL PASS" if not FAILS else f"{len(FAILS)} FAILED")
    raise SystemExit(bool(FAILS))


if __name__ == "__main__":
    main()
