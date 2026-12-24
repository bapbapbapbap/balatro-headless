"""C+++ as one list (chud's idea; docs/hypotheses-cplusplus.md, 2026-12-23, the cplus3-list task): 525 boxes on one save, each named
"<kind>:<key>":

  collect     340  picked up, met or opened once: what the game's collection counts (misc_functions.lua set_discover_tallies)
  deck         15  a win at Gold with each deck
  joker       150  held as a run at Gold was won
  challenge    20  won

Which are ticked is read from the game's own record (env.discovered_keys, env.progress_record); nothing here counts for itself.
The reward (rewards.save) and the input (sim.Sim, sticker_input) read it too. next_run says what a save plays next (tools/play_save.py), by the fixed ORDER at the end.
"""
import json
import os
import random
from collections import Counter
from dataclasses import dataclass

KINDS = ("collect", "deck", "joker", "challenge")
GOLD = 8



def keys(sim, kind):
    """Every key of one kind. Fixed by the game, so read once."""
    known = sim.__dict__.setdefault("_list_keys", {})
    if kind not in known:
        known[kind] = frozenset(getattr(sim.env, {"collect": "collection_keys", "challenge": "challenge_ids"}.get(kind, kind + "_keys"))())
    return known[kind]


def ticked(sim, kind):
    """The keys of one kind that the game's record has ticked."""
    if kind == "collect":
        return keys(sim, kind) & set().union(*sim.env.discovered_keys().values())
    rec = sim.env.progress_record()
    if kind == "challenge":
        return keys(sim, kind) & set(rec["challenges"])
    return {k for k in keys(sim, kind) if rec[kind + "s"].get(k, 0) >= GOLD}


def left(sim, kind):
    """The keys of one kind still open."""
    return keys(sim, kind) - ticked(sim, kind)


def playable(sim, kind):
    """The keys of one kind still open that the profile doesn't mark locked: a locked joker can't be held at a win or met for the collection
    (docs/hypotheses-cplusplus.md, 2026-12-24, locked-yields)."""
    shut = set().union(*map(set, sim.env.locked_keys().values()))
    return left(sim, kind) - shut


def boxes(sim):
    """The names of all 525."""
    return {f"{kind}:{k}" for kind in KINDS for k in keys(sim, kind)}


def done(sim):
    """The names of the ones ticked."""
    return {f"{kind}:{k}" for kind in KINDS for k in ticked(sim, kind)}


def finished(sim):
    return not any(left(sim, kind) for kind in KINDS)


def moments():
    """copy_lists.json (tools/copy_lists.py): (cpp3-006's Gold stickers, [(hours, jokers ticked since the start, collection open)]), one entry for
    each stretch of the 12 copies' sticker play between two changes of the list."""
    if not hasattr(moments, "read"):
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "copy_lists.json")) as f:
            d = json.load(f)
        out = []
        for copy in d["copies"].values():
            got = []
            for hours, new, collect in copy:
                out.append((hours, tuple(got), tuple(collect)))
                got += new
        moments.read = d["start"], out
    return moments.read


def sticker_draw(seed, start, jokers):
    """A practice game's jokers that already have a Gold sticker, from the game's seed alone: `start` plus jokers picked at random, to a
    total drawn evenly from len(start) to one short of all (docs/hypotheses-v7.md 2026-12-15, #169)."""
    rng = random.Random(f"stickers-{seed}")
    start = set(start) & set(jokers)
    rest = sorted(set(jokers) - start)
    total = rng.randint(min(len(start), len(jokers) - 1), len(jokers) - 1)
    return start | set(rng.sample(rest, total - len(start)))


def draw(kind, seed, jokers, challenge=None):
    """The boxes open in one game, from its seed. The decks are ticked, and every challenge but the game's own.
    "practice": jokers by sticker_draw from cpp3-006's stickers; the collection of a random moment of the copies' sticker play.
    "real": the jokers too are that moment's. Moments are drawn evenly by hours."""
    start, all_moments = moments()
    _, got, collect = random.Random(f"moment-{seed}").choices(all_moments, [m[0] for m in all_moments])[0]
    held = sticker_draw(seed, start, jokers) if kind == "practice" else set(start) | set(got)
    return {f"joker:{j}" for j in set(jokers) - held} | {f"collect:{k}" for k in collect} | ({f"challenge:{challenge}"} if challenge else set())


def put(sim, open_boxes):
    """Puts a list on the game's profile (practice and test games, checks): these boxes open, every other one ticked."""
    lua, tick = sim.env.lua, {}
    for kind in KINDS:
        tick[kind] = sorted(k for k in keys(sim, kind) if f"{kind}:{k}" not in open_boxes)
    sim.H.put_list(*(lua.table_from(tick[k]) for k in KINDS))


# ---------------- the order (chud's; docs/hypotheses-cplusplus.md, 2026-12-23, "the turns of the order from the record") ----------------
# The next run belongs to the first step that isn't done, can be played, and hasn't used up its turn; when every open step has had its
# turn, a new round starts from the top. A step's function gives its run, or None: it is done, or nothing of it can be played yet.
# Turns are play time, read from the save's own run list ("round", "phase", "goal", "seconds" of each run), so a stopped save goes on.

JOKERLESS = "c_jokerless_1"


@dataclass
class Run:
    step: str
    back: str
    stake: int = GOLD
    challenge: str = None
    program: object = None          # goals.Program, for a lock


def fewest(keys, runs):
    """The key with the fewest runs on this save, ties by name, so one that is never won doesn't hold back the others."""
    return min(keys, key=lambda k: (runs[k], k))


def climb(sim, played, spent=None):
    """The unlocked deck with the lowest record, at the highest stake the game offers on it, until all can be picked at Gold."""
    opts = sim.env.save_options()["decks"]
    behind = [d for d in sorted(opts) if opts[d] < GOLD]
    if behind:
        deck = min(behind, key=opts.get)
        return Run("climb", deck, opts[deck])


def lock_programs(sim):
    """{key: goals.Program} for every locked joker and voucher that a program opens. Not the ones that come with play: career counts, and
    the Legendaries, which The Soul has to make."""
    import goals
    shut = sim.env.locked_keys()
    ps = {**goals.compile_goals(sim, shut.get("Joker", [])), **goals.compile_vouchers(sim, shut.get("Voucher", []))}
    return {k: p for k, p in ps.items() if p.play_on in ("", "many runs")}


def locks(sim, played, spent):
    """A lock's own program (train/goals.py) on its own deck, each for its turn; Stuntman, the slow one, last."""
    opts = sim.env.save_options()["decks"]
    ours = [p for k, p in lock_programs(sim).items() if p.deck in opts and spent["locks", k] < 60 * LOCK_TURNS.get(k, 1.0)]
    if ours:
        p = min(ours, key=lambda p: (p.goal == "j_stuntman", p.goal.startswith("v_"), p.goal))
        return Run("locks", p.deck, p.stake, program=p)


def gold(sim, played, spent):
    """A deck without its Gold win."""
    opts = sim.env.save_options()["decks"]
    still = [d for d in left(sim, "deck") if opts.get(d) == GOLD]
    if still and not climb(sim, played):
        return Run("gold", fewest(still, Counter(r["back"] for r in played if r["stake"] == GOLD)))


def challenges(sim, played, spent):
    """A challenge the game offers and hasn't recorded as won. Its menu opens at 5 decks won and offers the first (won + 5)."""
    still = left(sim, "challenge") & set(sim.env.save_options()["challenges"]) - {JOKERLESS}
    if still:
        return Run("challenges", "b_challenge", 1, fewest(still, Counter(r.get("challenge") for r in played)))


def jokerless(sim, played, spent):
    if JOKERLESS in left(sim, "challenge") & set(sim.env.save_options()["challenges"]):
        return Run("jokerless", "b_challenge", 1, JOKERLESS)


def collection(sim, played, spent):
    """What the other runs haven't picked up: Ghost while a Spectral is open (its shops sell them), else Blue, at White."""
    still, centers = playable(sim, "collect"), sim.env.lua.globals().G.P_CENTERS
    if still:
        spectral = any(centers[k] and centers[k].set == "Spectral" for k in still)
        opts = sim.env.save_options()["decks"]
        return Run("collection", next(d for d in (["b_ghost"] if spectral else []) + ["b_blue", "b_red"] if d in opts), 1)


def stickers(sim, played, spent):
    if playable(sim, "joker") and sim.env.save_options()["decks"].get("b_blue") == GOLD and not climb(sim, played):
        return Run("stickers", "b_blue")


# Turns, from the record (the registration has the working): each step's own mean, so an impossible box can't hide the rest. Gold and
# the challenges have the longest time any of the 12 cplus3 saves took, so that an ordinary save isn't cut short.
LOCK_TURNS = {                      # minutes, the mean a lock's program took; any other 1 (goal-programs: a minute or so at most)
    "j_stuntman": 10.67, "v_antimatter": 2.45, "v_illusion": 0.73, "j_onyx_agate": 0.35, "j_rough_gem": 0.33, "j_astronomer": 0.15,
    "v_liquidation": 0.13, "j_bloodstone": 0.09, "j_arrowhead": 0.06, "j_seeing_double": 0.03, "j_ticket": 0.88, "j_satellite": 0.88,
    "j_duo": 0.15, "j_hit_the_road": 0.007, "j_brainstorm": 0.003, "j_throwback": 0.002}
ORDER = (                           # step, its turn in hours (None: until it is done)
    (climb, None),                  # done when all 15 decks can be picked at Gold
    (locks, None),                  # done when nothing with a program is locked; each lock has its own turn
    (gold, 0.53),                   # 15 boxes; mean 0.31
    (challenges, 0.45),             # 19 boxes; mean 0.26
    (jokerless, 1.30),              # 1 box
    (collection, 6.75 / 60),        # 340 boxes, most of them ticked by the other runs
    (stickers, 16.8),               # 150 boxes
)
FINISH = ("jokerless", "stickers")  # the steps the finishing network plays (tools/play_save.py --finish-weights)


def next_run(sim, played):
    """(Run, its round), or (None, why there is none)."""
    if finished(sim):
        return None, f"C+++: all {len(boxes(sim))} boxes of the list are ticked"
    now = (played[-1].get("round") or 1) if played else 1
    for turn in (now, now + 1):
        spent = Counter()
        for r in played:
            if r.get("round") == turn:
                spent[r["phase"]] += r["seconds"]
                spent[r["phase"], r.get("goal")] += r["seconds"]
        for step, longest in ORDER:
            if longest is None or spent[step.__name__] < 3600 * longest:
                run = step(sim, played, spent)
                if run:
                    return run, turn
    return None, "nothing on the list can be played: open " + ", ".join(f"{len(left(sim, k))} {k}" for k in KINDS)
