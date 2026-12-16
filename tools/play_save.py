"""Plays one Balatro save from a new profile, run after run, and writes every run (wins, losses and runs cut
short, in order) to one file in the route format of wins/routes.jsonl. That file is the proof:
`train/verify_games.py --save FILE` replays it in order on a new profile and checks the game's own record at the
end (docs/proof.md).

Registered: docs/hypotheses-v7.md, 2026-12-13 (Completionist++ on one new save). This is phase 1: the policy is
frozen and plays at the eval temperature (0 = its most likely move), each run as eval_ladder.py plays a game
(train.play_games, mode "eval"). Next run: the unlocked deck with the lowest highest-stake-won, at the next stake
the game would let a player pick on it (ties by deck key). No challenges.

Seeds are random as the game deals them: a fixed stream from the save's file name and the run's number. No seed
is chosen, skipped or replayed by its outcome. A run that hits the step cap, the game's own dead end (Immolate
with a pack open, env.lua H.dead_end) or the harness's zero-legal-actions state is kept as an abandoned run, with its moves so far (a player can always start a new run).

After each run the player goes to the main menu (unless --no-menu), where the game checks its career unlocks
(Game:main_menu); the run's record says so (menu_after), and every replay makes the same visit.

Stops when every deck has a Gold win (Completionist+), when every unlocked deck has one and a deck is still
locked, after --runs runs this launch, or when a run doesn't replay. A relaunch replays the file first, so the
profile is rebuilt exactly, then continues.

usage: python3 tools/play_save.py --src ~/balatro/local/source --weights runs/v7xs-add7/best.pt \\
                                  --save saves/save1.jsonl [--runs 5000] [--temp 0]
"""
import argparse
import json
import os
import random
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "train"))
sys.path.insert(0, os.path.join(ROOT, "harness"))
GOLD = 8


def load(a):
    import torch
    from argparse import Namespace
    from model import make_model
    from sim import Sim, sim_kwargs
    ck = torch.load(a.weights, map_location="cpu", weights_only=False)
    if str(ck.get("format", "")).startswith("balatro-headless-weights"):   # a released file (export_weights.py)
        ck = {"provenance": ck["trained"]["provenance"], "model": ck["state_dict"], "vocab": ck["vocab"],
              "iteration": ck["trained"].get("iteration") or 0}
    cfg = dict(ck["provenance"]["config"])
    cfg.update(src=a.src, verify_wins=False, save_games="none", eval_temp=a.temp, survive=0, shun_stickers=0,
               no_skip=0, backs=[], stakes=[], challenges=[], stuck_ends=True, unlock_profile=None,
               sticker_profile=None)          # a save reads its stickers from the game's own record
    args = Namespace(**cfg)
    sim = Sim(args.src, args.mods, mode=args.actions, enc=args.enc, save_mode=True, **sim_kwargs(args))
    if list(sim.vocab) != list(ck["vocab"]):
        raise SystemExit(f"{a.weights}: checkpoint vocabulary differs from this game's")
    model = make_model(args, len(sim.vocab))
    model.load_state_dict(ck["model"])
    model.eval()
    return args, sim, model, ck.get("iteration", 0)


def next_run(sim):
    """(deck, stake) for the next run, or None with the reason to stop."""
    opts, rec = sim.env.save_options(), sim.env.progress_record()
    all_decks = sim.env.deck_keys()
    gold = {d for d in all_decks if rec["decks"].get(d, 0) >= GOLD}
    if len(gold) == len(all_decks):
        return None, f"Completionist+: Gold wins on all {len(all_decks)} decks"
    open_decks = [d for d in sorted(opts["decks"]) if d not in gold]
    if not open_decks:
        locked = sorted(d for d in all_decks if d not in opts["decks"])
        return None, f"every unlocked deck has a Gold win; still locked: {', '.join(locked)}"
    deck = min(open_decks, key=lambda d: rec["decks"].get(d, 0))
    return (deck, opts["decks"][deck]), None


def summary(sim, played):
    rec = sim.env.progress_record()
    decks, jokers = sim.env.deck_keys(), sim.env.joker_keys()
    gd = sum(rec["decks"].get(d, 0) >= GOLD for d in decks)
    gj = sum(rec["jokers"].get(j, 0) >= GOLD for j in jokers)
    at_gold = sum(r["stake"] == GOLD for r in played)
    return (f"{len(played)} runs ({sum(r['progress']['won'] for r in played)} won, {at_gold} at Gold, "
            f"{sum(bool(r.get('abandoned')) for r in played)} abandoned); game's record: Gold on {gd}/{len(decks)} "
            f"decks, {gj}/{len(jokers)} jokers")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", required=True)
    ap.add_argument("--weights", required=True, help="a trainer checkpoint (runs/<run>/best.pt) or released weights")
    ap.add_argument("--save", required=True, help="the save's run list (created, or continued if it exists)")
    ap.add_argument("--runs", type=int, default=5000, help="most runs to play this launch")
    ap.add_argument("--temp", type=float, default=0.0, help="eval temperature; 0 = the most likely move")
    ap.add_argument("--endless", action="store_true", help="after a win keep playing (the win screen's Endless "
                    "Mode) until the run is lost; the win and its stickers are credited first")
    ap.add_argument("--continue-run", type=int, default=0, help="run number (1-based, in the whole save) that makes "
                    "one save-and-continue at its first autosave (unlocks Throwback); 0 = never")
    ap.add_argument("--no-menu", action="store_true", help="never go to the main menu between runs (attempt 1's "
                    "way); by default the player goes there after every run, where the game checks career unlocks")
    a = ap.parse_args()

    import torch
    torch.set_num_threads(1)
    from common import rand_seed
    from rewards import REWARDS
    from train import play_games
    args, sim, model, it = load(a)
    state = model.state_dict()

    played = []
    if os.path.exists(a.save):
        played = [json.loads(l) for l in open(a.save) if l.strip()]
        for i, r in enumerate(played):                       # rebuild the profile exactly
            sim.env.endless, sim.env.continue_next = bool(r.get("endless")), bool(r.get("continue"))
            prog, n, final, problems = sim.replay(r["seed"], r["back"], r["stake"], r["acts"], r["desc"], r.get("challenge"))
            if problems or n != r["n"] or final != r["final"]:
                raise SystemExit(f"run {i + 1} of {a.save} doesn't replay ({problems[:1]}); not continuing")
            if r.get("menu_after"):
                sim.env.main_menu()
        print(f"rebuilt the profile from {len(played)} runs: {summary(sim, played)}", flush=True)
    os.makedirs(os.path.dirname(os.path.abspath(a.save)), exist_ok=True)
    name = os.path.basename(a.save)
    for _ in range(a.runs):
        nxt, why = next_run(sim)
        if nxt is None:
            print(f"STOP: {why}", flush=True)
            break
        args.back, args.stake = nxt
        seed = rand_seed(random.Random(f"save-{name}-{len(played) + 1}"))
        sim.env.endless = a.endless
        sim.env.continue_next = a.continue_run == len(played) + 1
        t0 = time.time()
        ep = play_games(sim, model, REWARDS[args.reward], random.Random(0), args, 0, (state, [seed], "eval", it, 0), set())[0]
        assert (ep["back"], ep["stake"]) == nxt, f"played {ep['back']} stake {ep['stake']}, scheduled {nxt}"
        r = {"seed": ep["seed"], "back": ep["back"], "stake": ep["stake"], "challenge": None,
             "actions": args.actions, "enc": args.enc, "acts": ep["acts"], "desc": ep["desc"], "final": ep["final"],
             "n": ep["n"], "progress": ep["progress"], "mode": "save", "run": len(played) + 1,
             "abandoned": "dead end" if ep["progress"].get("dead_end") else
                          ("stuck" if ep.get("stuck") else "step cap") if ep["capped"] else None,
             "jokers_held": ep.get("jokers_held"), "found_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
             "weights": os.path.abspath(a.weights), "temp": a.temp, "seconds": round(time.time() - t0, 1),
             "menu_after": not a.no_menu, "endless": a.endless, "continue": sim.env.continue_next,
             "continued": sim.env.continued}
        with open(a.save, "a") as f:
            f.write(json.dumps(r) + "\n")
        played.append(r)
        if r["menu_after"]:
            sim.env.main_menu()
        out = "WON" if r["progress"]["won"] else (f"abandoned ({r['abandoned']})" if r["abandoned"] else "lost")
        print(f"run {r['run']}: {r['back']} stake {r['stake']} seed {seed}: {out} at ante {r['progress']['ante']} "
              f"({r['seconds']} s)", flush=True)
        if r["run"] % 25 == 0:
            print(f"  {summary(sim, played)}", flush=True)
    print(summary(sim, played), flush=True)


if __name__ == "__main__":
    main()
