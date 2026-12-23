"""Plays one copy of cpp3-006 until the game's profile bar is full: open locks, then the collection, then Gold stickers, round after round.
Exploratory (2026-12-22, chud: finish one save and work from the gaps). Never writes to the save itself.
  finish_copy.py <copy name> <hours>    state: finish/<name>.json (the profile), finish/<name>.jsonl (its runs, after the save's own 2,166)
  finish_copy.py <copy name> check      replays the copy's runs from cpp3-006's profile and compares the bar"""
import json, math, os, random, sys, time
R = os.path.expanduser("~/balatro/cplus3-machine"); W = os.path.expanduser("~/balatro-work")
sys.path[:0] = [R + "/" + d for d in ("tools", "train", "harness")]
from argparse import Namespace
import torch; torch.set_num_threads(1)
import goals, saves
D = W + "/cplus3-machine/finish"; os.makedirs(D, exist_ok=True)
name, start = sys.argv[1], W + "/cplus3-machine/cpp3-006.json"
prof, log = f"{D}/{name}.json", f"{D}/{name}.jsonl"
src = os.path.expanduser("~/balatro/local/source")
REWARD, PACK = 4.0, 0.25
VOUCHERS = ("v_antimatter", "v_illusion", "v_liquidation")


def full(b): return all(b[k][0] == b[k][1] for k in ("collection", "deck_stakes", "joker_stickers", "challenges"))


if sys.argv[2] == "check":
    runs = saves.read(log); runs = runs[:json.load(open(prof))["copy_runs"]]
    sim = saves.new_sim(src, runs[0]); sim.env.set_profile(json.load(open(start)), accrue=True); bad = 0
    for i, r in enumerate(runs, 1):
        d = saves.replay_run(sim, r); bad += bool(d)
        if d: print("run", i, d[:1])
    print(name, len(runs), "runs replayed,", bad, "mismatches; bar as saved:", saves.bar(sim) == json.load(open(prof))["bar"], saves.bar(sim)); sys.exit()

from play_save import load
from common import rand_seed
from rewards import REWARDS
from rollout import play_games
args, sim, model, it = load(Namespace(weights=W + "/runs/v7xs-add7/best.pt", src=src, temp=0.0))
state = json.load(open(prof if os.path.exists(prof) else start)); n = state.get("copy_runs", 0)
if os.path.exists(log):                                     # runs after the last snapshot are played again, the same way
    kept = saves.read(log)[:n]
    with open(log + ".tmp", "w") as f: f.writelines(json.dumps(r) + "\n" for r in kept)
    os.replace(log + ".tmp", log)
sim.env.set_profile(state, accrue=True); sim.reset("AAAAAAAA", "b_blue", 1)      # puts the profile on
C, weights, end = sim.env.lua.globals().G.P_CENTERS, model.state_dict(), time.time() + 3600 * float(sys.argv[2])
slices, buf, last = state.get("slices", {}), [], time.time()


class Stop(Exception): pass


def snap():
    global buf, last
    with open(log, "a") as f: f.writelines(json.dumps(r) + "\n" for r in buf)
    out = saves.profile(sim, start, [{"progress": {"won": True}}] * n)
    out.update(copy_runs=n, slices=slices, bar=saves.bar(sim))
    with open(prof + ".tmp", "w") as f: json.dump(out, f)
    os.replace(prof + ".tmp", prof); buf, last = [], time.time()


def run(ch, deck, stake, what, stop=lambda: False):
    global n
    n += 1; t = time.time(); args.back, args.stake, args.chooser, why = deck, stake, ch, None
    saves.set_moves(sim); choose = type(ch).choose
    def watched(s, p, o, a):
        if stop(): raise Stop
        return choose(ch, s, p, o, a)
    ch.choose = watched
    try: play_games(sim, model, REWARDS[args.reward], random.Random(0), args, 0, (weights, [rand_seed(random.Random(f"finish-{name}-{n}"))], "eval", it, 0), set())
    except goals.GiveUp: why = "given up at the deal"
    except Stop: why = "goal reached"
    held = sim.env.jokers_held() if sim.progress["won"] else None
    r = dict(seed=rand_seed(random.Random(f"finish-{name}-{n}")), back=deck, stake=stake, challenge=None, actions=args.actions, enc=args.enc, acts=list(sim.route),
             desc=list(sim.desc), final=sim.final_hash(), n=sim.steps, progress=sim.progress, run=n, abandoned=why, jokers_held=held, phase=what,
             endless=bool(sim.H.endless_entered), menu_after=True)
    r["continue"] = False
    sim.env.main_menu(); r["seconds"] = round(time.time() - t, 2); buf.append(r)
    if time.time() - last > 60 or time.time() > end: snap()


def spend(what, minutes, open_, play):
    """Up to `minutes` on this, while it is open."""
    t, m = time.time(), n
    while open_() and time.time() - t < 60 * minutes and time.time() < end: play()
    slices[what] = slices.get(what, 0) + time.time() - t
    if n > m:
        b = saves.bar(sim); held = len(saves.needs_sticker(sim))
        print(f"{time.strftime('%H:%M')} {name} {what}: {'open' if open_() else 'DONE'}, {n - m} runs, {(time.time() - t) / 60:.1f} min; collection {b['collection'][0]}/340, "
              f"stickers {150 - held}/150, bar {b['percent']}%", flush=True)


def stickers():
    need, lk = saves.needs_sticker(sim), saves.locked_jokers(sim)
    ps = {p.joker: p for p in goals.compile_stakes(sim, set(sim.env.joker_keys()) - need, lk).values() if p.joker not in lk}
    run(goals.Stake(lambda: ps, REWARD, PACK), "b_blue", 8, "stickers")


while time.time() < end and not full(saves.bar(sim)):
    for k in sorted(saves.locked_jokers(sim), key=lambda k: k == "j_stuntman") + [v for v in VOUCHERS if not C[v].unlocked]:
        p = (goals.compile_vouchers if k[0] == "v" else goals.compile_goals)(sim, [k])[k]
        spend(k, 10, lambda: not C[k].unlocked, lambda: run(goals.Runner(p), p.deck, p.stake, k, lambda: C[k].unlocked))
    spend("collection", 5, lambda: saves.bar(sim)["collection"][0] < 340, lambda: run(goals.Collect(), "b_blue", 1, "collection"))
    spend("stickers", 40, lambda: bool(saves.needs_sticker(sim) - saves.locked_jokers(sim)), stickers)
snap(); need = saves.needs_sticker(sim); sim.reset("AAAAAAAA", "b_blue", 1); b = saves.bar(sim)
print(f"{name} {'*** C+++ ***' if full(b) else 'stopped'}: bar {b}; {n} runs, {sum(slices.values()) / 3600:.2f} h\n   no sticker: {' '.join(sorted(need))}\n   not collected: "
      f"{' '.join(goals.compile_collection(sim))}\n   locked: {sim.env.locked_keys()}", flush=True)
