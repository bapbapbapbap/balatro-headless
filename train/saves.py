"""A save: one profile and the runs played on it, in order (docs/experiments.md, docs/proof.md). The file is a list of
runs, one JSON line each, as tools/play_save.py writes them. This is the one place that replays such a list; the tools that
play, prove, profile or measure a save all go through it.

A run is reproduced when it was selectable on the profile as it stood, makes the player's moves outside the run
(closing and opening the game before it, Endless Mode, save-and-continue, the main menu after it), plays the same moves, and
ends in the same state and outcome.
"""
import json
import os
from collections import Counter

GOLD = 8
NOT_REPLAYED = {"phi_build"}     # shaping values a replay does not compute (sim.py replay)


def read(path):
    with open(path) as f:
        return [json.loads(line) for line in f if line.strip()]


def kind(run):
    return run.get("actions", "subsets"), run.get("enc", 1)


def new_sim(src, run, fast=True):
    """A game in save mode with a new profile, with the action list and encoding the save is played with."""
    from sim import Sim
    return Sim(src, fast=fast, mode=kind(run)[0], enc=kind(run)[1], save_mode=True)


def set_moves(sim, endless=False, continue_run=False):
    """The player's moves outside play for the next run: Endless Mode after a win, one save-and-continue."""
    sim.env.endless, sim.env.continue_next = bool(endless), bool(continue_run)


def before_run(sim, run):
    """The player's move before a run: the game closed and opened again (reopen_before; boot.lua H.reopen)."""
    if run.get("reopen_before"):
        sim.env.reopen()


def selectable(sim, run):
    """The game would let a player pick this deck and stake (or challenge) on the profile as it stands."""
    opts = sim.env.save_options()
    if run.get("challenge"):
        return run["challenge"] in opts["challenges"]
    return opts["decks"].get(run["back"], 0) >= run["stake"]


def outcome(progress, like):
    """The fields of `progress` a saved run recorded and a replay can reproduce."""
    return {k: progress.get(k) for k in like if k not in NOT_REPLAYED}


def replay_run(sim, run, watch=None, before=True):
    """Plays one saved run again on the sim's profile, with the player's move before it (before=False: already made) and the
    main-menu visit after it. Returns what differs ([] = same)."""
    if before:
        before_run(sim, run)
    set_moves(sim, run.get("endless"), run.get("continue"))
    # the policy's own inputs (offer and play values, phi_build) aren't part of a replay: without them it takes half the time
    kept = sim.build_phi, sim.offer_values, sim.play_values
    sim.build_phi = sim.offer_values = sim.play_values = False
    try:
        prog, steps, final, problems = sim.replay(run["seed"], run["back"], run["stake"], run["acts"], run["desc"],
                                                  run.get("challenge"), watch)
    finally:
        sim.build_phi, sim.offer_values, sim.play_values = kept
    if not problems:
        saved = run["progress"]
        if steps != run["n"]:
            problems.append(f"{steps} steps, saved {run['n']}")
        if final != run["final"]:
            problems.append("final state differs")
        if outcome(prog, saved) != outcome(saved, saved):
            problems.append(f"outcome {outcome(prog, saved)} vs saved {outcome(saved, saved)}")
    if run.get("menu_after"):
        sim.env.main_menu()
    return problems


def replay(src, runs, fast=True, sim=None, strict=False, each=None, say=None):
    """Replays a whole save in order on one new profile. each(i, run, sim) is called after run i (from 1).
    strict: stop at the first run that isn't reproduced, for tools that need the exact profile.
    Returns (sim, {"mismatches": [(i, problems)], "unselectable": [i]})."""
    if not runs:
        raise SystemExit("empty save")
    sim = sim or new_sim(src, runs[0], fast)
    bad, locked = [], []
    for i, r in enumerate(runs, 1):
        if kind(r) != kind(runs[0]):
            raise SystemExit(f"run {i}: another action list or encoding than run 1's; one save is played with one")
        before_run(sim, r)
        if not selectable(sim, r):
            locked.append(i)
        problems = replay_run(sim, r, before=False)
        if problems:
            bad.append((i, problems))
            if strict:
                raise SystemExit(f"run {i} (seed {r['seed']}) doesn't replay: {problems[:1]}")
        if each:
            each(i, r, sim)
        if say and i % 100 == 0:
            say(f"{i} of {len(runs)} replayed")
    return sim, {"mismatches": bad, "unselectable": locked}


def cplus_run(runs, decks=15):
    """The run (from 1) that brought Completionist+, the last deck's first Gold win, by the list itself. None: not yet."""
    gold = set()
    for i, r in enumerate(runs, 1):
        if r["stake"] == GOLD and r["progress"]["won"]:
            gold.add(r["back"])
            if len(gold) == decks:
                return i
    return None


def needs_sticker(sim):
    """Jokers without a Gold sticker in the game's own record on this profile."""
    rec = sim.env.progress_record()["jokers"]
    return {j for j in sim.env.joker_keys() if rec.get(j, 0) < GOLD}


def locked_jokers(sim):
    return set(sim.env.locked_keys().get("Joker", []))


def continue_locked(sim):
    """A joker is locked whose unlock is the game's continue_game: one save-and-continue opens it (boot.lua H.save_continue)."""
    centers = sim.env.lua.globals().G.P_CENTERS
    conditions = [centers[k].unlock_condition for k in locked_jokers(sim)]
    return any(u is not None and u.type == "continue_game" for u in conditions)


def unlock_runs(runs):
    """The unlock runs in a save's list, by their phase (tools/play_save.py --unlock-runs)."""
    return sum(1 for r in runs if r.get("phase") == "unlocks")


def unlock_runs_due(runs, n):
    """How many of n unlock runs are still to play: none before Completionist+; challenge and sticker runs don't count."""
    return max(0, n - unlock_runs(runs)) if cplus_run(runs) else 0


def record(sim):
    """The game's own record on this profile, against what each milestone asks for."""
    env, rec = sim.env, sim.env.progress_record()
    decks, jokers, chs = env.deck_keys(), env.joker_keys(), env.challenge_ids()
    r = {"decks_gold": sorted(d for d in decks if rec["decks"].get(d, 0) >= GOLD), "decks": len(decks),
         "jokers_gold": sorted(j for j in jokers if rec["jokers"].get(j, 0) >= GOLD), "jokers": len(jokers),
         "challenges_done": sorted(c for c in chs if c in rec["challenges"]), "challenges": len(chs)}
    r["completionist_plus"] = len(r["decks_gold"]) == len(decks)
    r["completionist_plus_plus"] = len(r["jokers_gold"]) == len(jokers)
    return r


def bar(sim):
    """C+++ as the game's profile bar shows it: {part: [done, of]} for its four parts, and the percentage (each part counts a quarter)."""
    parts = {k: [int(float(n)), int(float(of))] for k, n, of in (ln.split() for ln in str(sim.H.profile_bar()).split("\n"))}
    return {**parts, "percent": round(100 * sum(n / of for n, of in parts.values()) / len(parts), 2)}


def profile(sim, path, runs):
    """The profile as the save left it: what is locked, the career record, stickers (saves/<name>_profile.json)."""
    from env import to_py
    G = sim.env.lua.globals().G
    if G.STAGE == G.STAGES.RUN:
        G.delete_run(G)
    locked, rec, jokers = sim.env.locked_keys(), sim.env.progress_record(), sim.env.joker_keys()
    p_locked = list(G.P_LOCKED.values()) if G.P_LOCKED else None
    return {"save": os.path.abspath(path), "runs": len(runs), "locked": locked,
            "career_stats": dict(to_py(G.PROFILES[G.SETTINGS.profile].career_stats) or {}),
            "p_locked_count": None if p_locked is None else len(p_locked),
            "losses_in_save": sum(1 for r in runs if not r["progress"]["won"]),
            "locked_counts": {k: len(v) for k, v in sorted(locked.items())},
            "jokers_gold": sorted(j for j in jokers if rec["jokers"].get(j, 0) >= GOLD),
            "jokers_no_gold_unlocked": sorted(j for j in jokers if rec["jokers"].get(j, 0) < GOLD
                                              and j not in set(locked.get("Joker", []))),
            "decks": rec["decks"], "save_options": sim.env.save_options(),
            # the rest of what the game keeps between sessions, so a practice game starts from exactly this (2026-12-18, part 1)
            "discovered": sim.env.discovered_keys(), "profile_pack": str(sim.H.profile_pack())}


def no_challenges(sim):
    """Why the game offers no challenge on this profile, by its own condition: the challenge menu opens once the profile has a
    win at White or above on G.CHALLENGE_WINS decks (5), counted when a deck run is won (misc_functions.lua set_challenge_unlock);
    from then on it offers the first min(20, challenges won + 5) of G.CHALLENGES."""
    G = sim.env.lua.globals().G
    p, rec = G.PROFILES[G.SETTINGS.profile], sim.env.progress_record()
    decks = sum(1 for s in rec["decks"].values() if s > 0)
    if p.challenges_unlocked is None:
        return (f"the game offers no challenge: its menu opens at a deck win once {G.CHALLENGE_WINS} decks have a win "
                f"(set_challenge_unlock); this profile has wins on {decks} and the menu isn't open")
    return f"the game offers {p.challenges_unlocked} challenges (challenges_unlocked) and every one is won"


def next_challenge(sim, played):
    """(challenge id, None) for the next challenge run: of those the game offers and its record doesn't show as won, the one with the
    fewest runs so far on this save (`played`, its run list), ties by id, so one that is never won doesn't hold back the others.
    (None, reason) when every challenge is won or the game offers none still to win."""
    ids, won = sim.env.challenge_ids(), set(sim.env.progress_record()["challenges"])
    if set(ids) <= won:
        return None, f"every challenge is won ({len(ids)})"
    runs = Counter(r.get("challenge") for r in played)
    todo = sorted((c for c in sim.env.save_options()["challenges"] if c not in won), key=lambda c: (runs[c], c))
    return (todo[0], None) if todo else (None, no_challenges(sim))


def totals(runs):
    """Runs and hours, whole and by stake and deck. Hours are play: the time each run took, not checks or replays."""
    def one(rs):
        return {"runs": len(rs), "won": sum(bool(r["progress"]["won"]) for r in rs),
                "hours": round(sum(r.get("seconds") or 0 for r in rs) / 3600, 3)}
    return {**one(runs), "by_stake": {str(s): one([r for r in runs if r["stake"] == s]) for s in sorted({r["stake"] for r in runs})},
            "by_deck": {d: one([r for r in runs if r["back"] == d]) for d in sorted({r["back"] for r in runs})},
            "cut_short": dict(Counter(r["abandoned"] for r in runs if r.get("abandoned")))}
