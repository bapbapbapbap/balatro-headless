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
# The next run belongs to the first step that has something to play. Inside a step, what an open box still needs (needs) goes first and has no
# turn; the boxes nothing needs share the step's turn, so an impossible one can't hide the rest (2026-12-24, the lock-turns task). When every
# open step has had its turn, a new round starts from the top. A turn is a number of games, the score's unit (2026-12-29, the turns-in-games task):
# the runs a step has played in the round, read from the save's own run list ("round", "phase" of each run), so a stopped save goes on and the
# order is the same on any machine. A run's "seconds" are recorded and decide nothing.

JOKERLESS = "c_jokerless_1"
STICKER_DECK = "b_blue"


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


def lock_programs(sim):
    """{key: goals.Program} for every locked joker and voucher that a program opens. Not the ones that come with play: career counts, and
    the Legendaries, which The Soul has to make."""
    import goals
    shut = sim.env.locked_keys()
    ps = {**goals.compile_goals(sim, shut.get("Joker", [])), **goals.compile_vouchers(sim, shut.get("Voucher", []))}
    return {k: p for k, p in ps.items() if p.play_on in ("", "many runs")}


def needs(sim, programs):
    """{open box: what has to be done before it can be played for}, from the game's own state; nothing for a box that can be played for now.
      lock:<key>    a locked card can't be collected or held at a win. Only the locks a program opens (programs, lock_programs): the others
                    open in ordinary play, a Legendary as it is picked up, so the run that plays for the box is the one that opens them
      deck:b_blue   the stickers are played on Blue, once it has its Gold win (train/counts.py acts only on a deck that has it)
      climb         the deck can't be picked at Gold yet
      challenge:<>  the menu doesn't offer the challenge yet: a win in any that it offers opens the next; climb, while it offers none"""
    opts = sim.env.save_options()
    still = {kind: left(sim, kind) for kind in KINDS}
    lock = {k: {f"lock:{k}"} for k in programs}
    blue = {f"deck:{STICKER_DECK}"} if STICKER_DECK in still["deck"] else set()
    offered = {f"challenge:{c}" for c in still["challenge"] & set(opts["challenges"])}
    return {**{f"collect:{k}": lock.get(k, set()) for k in still["collect"]},
            **{f"joker:{k}": lock.get(k, set()) | blue for k in still["joker"]},
            **{f"deck:{k}": set() if opts["decks"].get(k) == GOLD else {"climb"} for k in still["deck"]},
            **{f"challenge:{k}": set() if f"challenge:{k}" in offered else offered or {"climb"} for k in still["challenge"]}}


# A step's function gives its run for one of the names it may play for now (`names`: boxes, and "lock:<key>"), or None: none of them is its.

def of(names, kind):
    return {n.split(":", 1)[1] for n in names if n.startswith(kind + ":")}


def climb(sim, played, names, programs):
    """The unlocked deck with the lowest record, at the highest stake the game offers on it, until all can be picked at Gold."""
    opts = sim.env.save_options()["decks"]
    behind = [d for d in sorted(opts) if opts[d] < GOLD]
    if behind:
        deck = min(behind, key=opts.get)
        return Run("climb", deck, opts[deck])


def locks(sim, played, names, programs):
    """A lock's own program (train/goals.py) on its own deck, until it opens; Stuntman, the slow one, last."""
    opts = sim.env.save_options()["decks"]
    ours = [programs[k] for k in of(names, "lock") if programs[k].deck in opts]
    if ours:
        p = min(ours, key=lambda p: (p.goal == "j_stuntman", p.goal.startswith("v_"), p.goal))
        return Run("locks", p.deck, p.stake, program=p)


def gold(sim, played, names, programs):
    """A deck without its Gold win."""
    still = of(names, "deck")
    if still:
        return Run("gold", fewest(still, Counter(r["back"] for r in played if r["stake"] == GOLD)))


def challenges(sim, played, names, programs):
    """A challenge the game offers and hasn't recorded as won. Its menu opens at 5 decks won and offers the first (won + 5)."""
    still = of(names, "challenge") - {JOKERLESS}
    if still:
        return Run("challenges", "b_challenge", 1, fewest(still, Counter(r.get("challenge") for r in played)))


def jokerless(sim, played, names, programs):
    if JOKERLESS in of(names, "challenge"):
        return Run("jokerless", "b_challenge", 1, JOKERLESS)


def collection(sim, played, names, programs):
    """What the other runs haven't picked up: Ghost while a Spectral is open (its shops sell them), else Blue, at White."""
    still = of(names, "collect")
    if still:       # the card definitions through the view (harness/view.lua H.view_set_keys), so an agent of the judge reads them too
        spectral = bool(still & set(str(sim.H.view_set_keys("Spectral")).split()))
        opts = sim.env.save_options()["decks"]
        return Run("collection", next(d for d in (["b_ghost"] if spectral else []) + ["b_blue", "b_red"] if d in opts), 1)


def stickers(sim, played, names, programs):
    if of(names, "joker"):
        return Run("stickers", STICKER_DECK)


# Turns in games, from the record by the statistic of the 12-23 hour turns (tools/turns_in_games.py prints the working; the registration of
# 2026-12-29 has the table): each step's own mean, so an impossible box can't hide the rest. Gold and the challenges have the most games any
# of the 12 cplus3 saves took, so that an ordinary save isn't cut short.
ORDER = (                           # step, its turn in games for the boxes nothing needs (None: until it is done)
    (climb, None),                  # done when all 15 decks can be picked at Gold
    (locks, None),                  # done when nothing with a program is locked
    (gold, 552),                    # 15 boxes; mean 379 (0.53 h, mean 0.31 h, until 2026-12-29)
    (challenges, 776),              # 19 boxes; mean 372 (0.45 h)
    (jokerless, 2197),              # 1 box: 10,986 games for 5 wins (1.30 h)
    (collection, 67),               # 340 boxes, most of them ticked by the other runs (6.75 min)
    (stickers, 15088),              # 150 boxes; simulated from the 12 copies (16.8 h)
)
FINISH = ("jokerless", "stickers")  # the steps the finishing network plays (tools/play_save.py --finish-weights)


def next_run(sim, played):
    """(Run, its round), or (None, why there is none)."""
    if finished(sim):
        return None, f"C+++: all {len(boxes(sim))} boxes of the list are ticked"
    programs = lock_programs(sim)
    waits = needs(sim, programs)
    needed = {n for n in set().union(*waits.values()) if not waits.get(n)}      # what an open box waits for, itself playable now
    free = {b for b, n in waits.items() if not n} - needed
    now = (played[-1].get("round") or 1) if played else 1
    for turn in (now, now + 1):
        spent = Counter(r["phase"] for r in played if r.get("round") == turn)        # games, never seconds
        for step, games in ORDER:
            run = step(sim, played, needed, programs)
            if not run and (games is None or spent[step.__name__] < games):
                run = step(sim, played, free, programs)
            if run:
                return run, turn
    return None, "nothing on the list can be played: open " + ", ".join(f"{len(left(sim, k))} {k}" for k in KINDS)
