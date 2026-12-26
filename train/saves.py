"""A save: one profile and the runs played on it, in order (docs/experiments.md, docs/proof.md). The file is a list of
runs, one JSON line each, as tools/play_save.py writes them. This is the one place that replays such a list; the tools that
play, prove, profile or measure a save all go through it.

A run is reproduced when it was selectable on the profile as it stood, makes the player's moves outside the run
(closing and opening the game before it, Endless Mode, save-and-continue, the main menu after it), plays the same moves, and
ends in the same state and outcome.
"""
import hashlib
import json
import os
from collections import Counter

import savelist

GOLD = 8
# values a replay does not compute (sim.py replay): shaping's, and the list's (each run's line has its boxes as "ticked")
NOT_REPLAYED = {"phi_build", "boxes", "pay"}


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
    if not problems and "final" not in run:
        # a run cut short when its player stopped mid-run (the judge's journal: tools/cplus3_judge.py unfinished) has no final state of its own:
        # it ends where its moves leave it, and that is recorded
        run["final"] = final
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


def snapshot_path(path):
    return os.path.splitext(path)[0] + ".snapshot.json"


def write_snapshot(sim, path, n, sha):
    """The profile after the save's first n runs, beside its file, so that a stopped save goes on without replaying them. sha: of the file's
    bytes up to there. Written whole or not at all."""
    out = snapshot_path(path)
    with open(out + ".tmp", "w") as f:
        json.dump({"runs": n, "sha256": sha, **sim.env.kept()}, f)
    os.replace(out + ".tmp", out)


def resume(sim, path):
    """Puts the save's snapshot on a game that has just started. Returns how many of the file's runs it stands for: 0, and nothing is put
    on, if there is none or the file's first runs aren't the ones it was made from."""
    try:
        with open(snapshot_path(path)) as f:
            snap = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return 0
    sha, n = hashlib.sha256(), 0
    with open(path, "rb") as f:
        for line in f:
            if n == snap["runs"]:
                break
            sha.update(line)
            n += 1
    if n != snap["runs"] or sha.hexdigest() != snap["sha256"]:
        return 0
    sim.env.put_kept(snap)
    return n


def replay(src, runs, fast=True, sim=None, strict=False, each=None, say=None, first=1):
    """Replays a whole save in order on one new profile. each(i, run, sim) is called after run i (from 1).
    first: the number of runs[0], when the sim already holds the profile after the runs before it (resume).
    strict: stop at the first run that isn't reproduced, for tools that need the exact profile.
    Returns (sim, {"mismatches": [(i, problems)], "unselectable": [i]})."""
    if not runs:
        raise SystemExit("empty save")
    sim = sim or new_sim(src, runs[0], fast)
    bad, locked = [], []
    for i, r in enumerate(runs, first):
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
            say(f"{i} of {first - 1 + len(runs)} replayed")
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


def locked_jokers(sim):
    return set(sim.env.locked_keys().get("Joker", []))


def record(sim):
    """The game's own record on this profile, against what each milestone asks for."""
    r = {"decks_gold": sorted(savelist.ticked(sim, "deck")), "decks": len(savelist.keys(sim, "deck")),
         "jokers_gold": sorted(savelist.ticked(sim, "joker")), "jokers": len(savelist.keys(sim, "joker")),
         "challenges_done": sorted(savelist.ticked(sim, "challenge")), "challenges": len(savelist.keys(sim, "challenge"))}
    r["completionist_plus"] = len(r["decks_gold"]) == r["decks"]
    r["completionist_plus_plus"] = len(r["jokers_gold"]) == r["jokers"]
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


def totals(runs):
    """Runs and hours, whole and by stake and deck. Hours are play: the time each run took, not checks or replays."""
    def one(rs):
        return {"runs": len(rs), "won": sum(bool(r["progress"]["won"]) for r in rs),
                "hours": round(sum(r.get("seconds") or 0 for r in rs) / 3600, 3)}
    return {**one(runs), "by_stake": {str(s): one([r for r in runs if r["stake"] == s]) for s in sorted({r["stake"] for r in runs})},
            "by_deck": {d: one([r for r in runs if r["back"] == d]) for d in sorted({r["back"] for r in runs})},
            "cut_short": dict(Counter(r["abandoned"] for r in runs if r.get("abandoned")))}
