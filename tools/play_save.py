"""Plays one Balatro save from a new profile, run after run, and writes every run (wins, losses and runs cut
short, in order) to one file in the route format of wins/routes.jsonl. That file is the proof:
`train/verify_games.py --save FILE` replays it in order on a new profile and checks the game's own record at the
end (docs/proof.md).

Registered: docs/hypotheses-v7.md, 2026-12-13 (Completionist++ on one new save). This is phase 1: the policy is
frozen and plays at the eval temperature (0 = its most likely move), each run as eval_ladder.py plays a game
(train.play_games, mode "eval"). Next run: the unlocked deck with the lowest highest-stake-won, at the next stake
the game would let a player pick on it (ties by deck key). No challenges before Completionist+.

With --challenge-runs N (docs/hypotheses-v7.md, 2026-12-20 challenge-loop section), once the save is at Completionist+ and
after the --unlock-runs runs, each run is a challenge: of those the game offers and its record doesn't show as won, the
one with the fewest runs so far on this save, ties by id (saves.next_challenge; the first by id until 2026-12-22). Losses count, and the menu visit after each run is as for any run. The phase ends when all 20
are won, when N challenge runs are played, or when the game offers none still to win (the reason, by the game's own
condition, is logged). Then the sticker runs go on as before; --past-cplus counts every run past Completionist+, these too.

Seeds are random as the game deals them: a fixed stream from the save's file name and the run's number. No seed
is chosen, skipped or replayed by its outcome. A run that hits the step cap, the game's own dead end (Immolate
with a pack open, env.lua H.dead_end) or the harness's zero-legal-actions state is kept as an abandoned run, with its moves so far (a player can always start a new run).

With --challenge-weights c_jokerless_1=<weights> (docs/hypotheses-v7.md, 2026-12-21, the jokerless-search task) that challenge is
played with those weights and every other run with --weights; --challenge-search c_jokerless_1 adds the shop search
(train/shop_search.py) in that challenge. Each run records the weights it was played with and the search it used ("search_used"); its
replay needs neither. The weights must be for the same game settings (vocabulary, encoding, actions, Sim options).
--challenge-temp c_jokerless_1=1 plays that challenge at its own temperature, every other run at --temp; each run records its own.

With --continue-locked (docs/hypotheses-v7.md, 2026-12-22) a run makes one save-and-continue while a joker is locked whose unlock is the
game's continue_game. With --unlock-shop the unlock runs also search the shop, scored by unlocks (train/shop_search.py).

After each run the player goes to the main menu (unless --no-menu), where the game checks its career unlocks
(Game:main_menu); the run's record says so (menu_after), and every replay makes the same visit.

Stops when every deck has a Gold win (Completionist+), when every unlocked deck has one and a deck is still
locked that no win can open, after --runs runs this launch, or when a run doesn't replay.

The game can drop a deck from the list its unlock check walks while the deck is still locked (boot.lua H.reopen), and then
it stays locked until the game is closed and opened again. So when every unlocked deck has a Gold win and a locked deck's
unlock is already earned by the record, the player closes the game and opens it again before the next run (the run's
record says so: reopen_before), and plays the game's first deck at its first stake until a win runs the check again
(docs/hypotheses-v7.md, 2026-12-17 16:29 section). A relaunch replays the file first, so the
profile is rebuilt exactly, then continues.

With --unlock-plan (docs/hypotheses-v7.md, 2026-12-16 12:03 section) the next run is at White instead, on the deck of
the plan's first step that still has a locked joker, and play stops when no step has one.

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
import saves  # noqa: E402
from saves import GOLD  # noqa: E402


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


def challenge_state(a, path, args, sim, model):
    """The state dict of other weights for some challenge's runs, checked to fit this save's model and game settings."""
    import torch
    from argparse import Namespace
    from sim import sim_kwargs
    ck = torch.load(path, map_location="cpu", weights_only=False)
    if str(ck.get("format", "")).startswith("balatro-headless-weights"):
        ck = {"provenance": ck["trained"]["provenance"], "model": ck["state_dict"], "vocab": ck["vocab"]}
    cfg = ck["provenance"]["config"]
    if list(sim.vocab) != list(ck["vocab"]):
        raise SystemExit(f"{path}: checkpoint vocabulary differs from this game's")
    for k in ("actions", "enc", "phase_split", "moe"):
        if cfg.get(k) != getattr(args, k, None):
            raise SystemExit(f"{path}: {k} is {cfg.get(k)}, {a.weights} has {getattr(args, k, None)}")
    if sim_kwargs(Namespace(**cfg)) != sim_kwargs(args):
        raise SystemExit(f"{path}: its Sim options differ from {a.weights}'s")
    mine = model.state_dict()
    if set(mine) != set(ck["model"]) or any(mine[k].shape != ck["model"][k].shape for k in mine):
        raise SystemExit(f"{path}: not the same network as {a.weights}")
    return ck["model"]


def challenge_temps(specs):
    """["c_jokerless_1=1"] -> {challenge id: temperature}, --challenge-temp."""
    return {ch: float(t) for ch, t in (spec.split("=", 1) for spec in specs)}


def run_temp(challenge, temps, temp):
    """The temperature of a run: its challenge's own, or --temp."""
    return temps.get(challenge, float(temp))


def parse_plan(text):
    """"b_checkered:j_arrowhead+j_bloodstone,b_yellow:j_satellite" -> [(deck, [joker keys])], in order."""
    return [(d, js.split("+")) for d, js in (step.split(":") for step in text.split(","))] if text else []


def next_run(sim, plan=(), stickers=""):
    """(deck, stake) for the next run, or None with the reason to stop."""
    if plan:
        unknown = {j for _, js in plan for j in js} - set(sim.env.joker_keys())
        if unknown:
            raise SystemExit(f"--unlock-plan: no such joker: {', '.join(sorted(unknown))}")
        locked = saves.locked_jokers(sim)
        for deck, jokers in plan:
            if locked & set(jokers):
                if deck not in sim.env.save_options()["decks"]:
                    raise SystemExit(f"--unlock-plan: {deck} isn't unlocked on this save")
                return (deck, 1), None
        return None, "every joker of the unlock plan is unlocked"
    opts, rec = sim.env.save_options(), sim.env.progress_record()
    all_decks = sim.env.deck_keys()
    gold = {d for d in all_decks if rec["decks"].get(d, 0) >= GOLD}
    if len(gold) == len(all_decks) and stickers:
        if not saves.needs_sticker(sim) - saves.locked_jokers(sim):
            return None, "every unlocked joker has a Gold sticker"
        return (stickers, GOLD), None
    if len(gold) == len(all_decks):
        return None, f"Completionist+: Gold wins on all {len(all_decks)} decks"
    open_decks = [d for d in sorted(opts["decks"]) if d not in gold]
    if not open_decks:
        locked = sorted(d for d in all_decks if d not in opts["decks"])
        return None, f"every unlocked deck has a Gold win; still locked: {', '.join(locked)}"
    deck = min(open_decks, key=lambda d: rec["decks"].get(d, 0))
    return (deck, opts["decks"][deck]), None


FIRST = ("b_red", 1)     # the game's first deck at its first stake: any win runs the unlock check that opens a due deck


def unstick(sim, played):
    """Every unlocked deck has a Gold win and a deck is still locked. If the game's record already earns that deck, its
    unlock was dropped (boot.lua H.reopen): returns ((deck, stake), reopen), reopen being the decks the game is closed and
    opened again for, or None if it was already done for them. Returns (None, reason) when nothing will open it: no locked
    deck is earned, or the game was opened again for it and a run has been won since."""
    due = sim.env.decks_due()
    if not due:
        return None, None
    last = max((i for i, r in enumerate(played) if r.get("reopen_before")), default=None)
    if last is not None and set(due) <= set(played[last]["reopen_before"]):
        if any(r["progress"]["won"] for r in played[last:]):
            return None, f"the game was opened again for {', '.join(due)} at run {last + 1} and a run was won since; still locked"
        return (FIRST, None), None
    return (FIRST, due), None


def summary(sim, played):
    rec, t = saves.record(sim), saves.totals(played)
    return (f"{t['runs']} runs in {t['hours']:.2f} h of play ({t['won']} won, "
            f"{t['by_stake'].get(str(GOLD), {}).get('runs', 0)} at Gold, {sum(t['cut_short'].values())} abandoned); game's record: "
            f"Gold on {len(rec['decks_gold'])}/{rec['decks']} decks, {len(rec['jokers_gold'])}/{rec['jokers']} jokers, "
            f"{len(rec['challenges_done'])}/{rec['challenges']} challenges won")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", required=True)
    ap.add_argument("--weights", required=True, help="a trainer checkpoint (runs/<run>/best.pt) or released weights")
    ap.add_argument("--save", required=True, help="the save's run list (created, or continued if it exists)")
    ap.add_argument("--runs", type=int, default=5000, help="most runs to play this launch")
    ap.add_argument("--last-run", type=int, default=0, help="stop after this run of the whole save, however many "
                    "launches it takes (0 = no such limit)")
    ap.add_argument("--temp", type=float, default=0.0, help="eval temperature; 0 = the most likely move")
    ap.add_argument("--endless", action="store_true", help="after a win keep playing (the win screen's Endless "
                    "Mode) until the run is lost; the win and its stickers are credited first")
    ap.add_argument("--continue-run", type=int, default=0, help="run number (1-based, in the whole save) that makes "
                    "one save-and-continue at its first autosave (unlocks Throwback); 0 = never")
    ap.add_argument("--continue-locked", action="store_true", help="a run makes one save-and-continue while a joker is locked "
                    "that the game's continue_game unlocks")
    ap.add_argument("--unlock-plan", default="", help="deck:joker+joker,deck:joker ...: play at White on the first "
                    "deck with a joker of its own still locked; stop when all are unlocked")
    ap.add_argument("--stickers", default="", help="after Completionist+ play on at Gold with this deck (b_blue) until "
                    "every unlocked joker has a Gold sticker (docs/hypotheses-cplusplus.md, algorithm 1)")
    ap.add_argument("--past-cplus", type=int, default=0, help="with --stickers: stop after this many runs past Completionist+")
    ap.add_argument("--rehearse", action="store_true", help="with --stickers: choose the final jokers of those runs by "
                    "rehearsing the last boss (algorithm 2, train/rehearse.py)")
    ap.add_argument("--feats", action="store_true", help="at every hand of every run, take a play or discard that the game's own "
                    "check says unlocks a joker (train/unlock_search.py FeatCheck; docs/hypotheses-v7.md 2026-12-18, part 2)")
    ap.add_argument("--unlock-runs", type=int, default=0, help="with --stickers: first play up to this many runs past Completionist+ "
                    "for the jokers still locked, at White on the 15 decks in turn, with choices rehearsed for unlocks "
                    "(train/unlock_search.py UnlockRehearser; docs/hypotheses-v7.md 2026-12-18, part 3), then the sticker runs")
    ap.add_argument("--unlock-shop", action="store_true", help="with --unlock-runs: the shop search in those runs, scored by unlocks "
                    "(train/shop_search.py)")
    ap.add_argument("--unlocks-only", action="store_true", help="with --unlock-runs: stop when they are played")
    ap.add_argument("--challenge-runs", type=int, default=0, help="past Completionist+ and after any --unlock-runs: up to this "
                    "many challenge runs, each the unwon challenge the game offers with the fewest runs so far, ties by id")
    ap.add_argument("--boss-sells", action="store_true", help="with --rehearse: in the last boss of a Gold run, rehearse selling a "
                    "joker that still needs a sticker against keeping it (train/unlock_search.py BossSells; part 4)")
    ap.add_argument("--challenge-weights", action="append", default=[], metavar="CHALLENGE=WEIGHTS",
                    help="play that challenge with these weights, every other run with --weights (may be given more than once)")
    ap.add_argument("--challenge-temp", action="append", default=[], metavar="CHALLENGE=T",
                    help="play that challenge at this temperature, every other run at --temp (may be given more than once)")
    ap.add_argument("--challenge-search", action="append", default=[], metavar="CHALLENGE",
                    help="the shop search (train/shop_search.py) in this challenge's runs (may be given more than once)")
    ap.add_argument("--seed-name", default="", help="deal seeds from this name instead of the file's, so two ways of playing "
                    "can be given the same ones")
    ap.add_argument("--no-menu", action="store_true", help="never go to the main menu between runs (attempt 1's "
                    "way); by default the player goes there after every run, where the game checks career unlocks")
    a = ap.parse_args()

    import torch
    torch.set_num_threads(1)
    from common import rand_seed
    from rewards import REWARDS
    from rehearse import Rehearser
    from unlock_search import BossSells, Chain, FeatCheck, UnlockRehearser
    from shop_search import ShopSearch
    from train import play_games
    plan = parse_plan(a.unlock_plan)
    if (a.past_cplus or a.rehearse or a.unlock_runs) and not a.stickers:
        raise SystemExit("--past-cplus, --rehearse and --unlock-runs go with --stickers")
    if a.boss_sells and not a.rehearse:
        raise SystemExit("--boss-sells goes with --rehearse")
    if a.rehearse and a.temp:
        raise SystemExit("--rehearse plays its copies at temperature 0, so the run must be too")
    temps = challenge_temps(a.challenge_temp)
    if any(run_temp(c, temps, a.temp) for c in a.challenge_search):
        raise SystemExit("--challenge-search plays its copies at temperature 0, so that challenge must be played at 0 too")
    if (a.unlock_shop or a.unlocks_only) and not a.unlock_runs:
        raise SystemExit("--unlock-shop and --unlocks-only go with --unlock-runs")
    args, sim, model, it = load(a)
    state = model.state_dict()
    by_challenge = {}       # challenge id -> (weights path, its state dict), --challenge-weights
    for spec in a.challenge_weights:
        ch, path = spec.split("=", 1)
        by_challenge[ch] = (os.path.abspath(path), challenge_state(a, path, args, sim, model))
    unknown = (set(by_challenge) | set(a.challenge_search) | set(temps)) - set(sim.env.challenge_ids())
    if unknown:
        raise SystemExit(f"--challenge-weights/-search/-temp: no such challenge: {', '.join(sorted(unknown))}")

    played = []
    if os.path.exists(a.save):
        played = saves.read(a.save)
        print(f"rebuilding the profile from {len(played)} runs ({time.strftime('%T')})", flush=True)
        saves.replay(a.src, played, sim=sim, strict=True, say=lambda m: print(m, flush=True))
        print(f"rebuilt the profile from {len(played)} runs: {summary(sim, played)}", flush=True)
    os.makedirs(os.path.dirname(os.path.abspath(a.save)), exist_ok=True)
    name = a.seed_name or os.path.basename(a.save)
    challenges_over = not a.challenge_runs
    for _ in range(a.runs):
        if a.last_run and len(played) >= a.last_run:
            print(f"STOP: {len(played)} runs (--last-run)", flush=True)
            break
        cplus = saves.cplus_run(played) if a.stickers or a.challenge_runs else None
        if a.past_cplus and cplus and len(played) - cplus >= a.past_cplus:
            print(f"STOP: {a.past_cplus} runs past Completionist+ (run {cplus})", flush=True)
            break
        unlocking = bool(a.unlock_runs and saves.unlock_runs_due(played, a.unlock_runs) and saves.locked_jokers(sim))
        if a.unlocks_only and cplus and not unlocking:
            print(f"STOP: the unlock runs are over: {saves.unlock_runs(played)} played, {len(saves.locked_jokers(sim))} jokers locked", flush=True)
            break
        challenge = None
        if cplus and not unlocking and not challenges_over:
            used = sum(1 for r in played[cplus:] if r.get("challenge"))
            challenge, why = (None, f"{used} challenge runs played (--challenge-runs)") if used >= a.challenge_runs \
                else saves.next_challenge(sim, played)
            if challenge is None:       # the phase is over for good: nothing in it can change while the sticker runs go on
                won = sum(1 for r in played[cplus:] if r.get("challenge") and r["progress"]["won"])
                print(f"challenge runs over: {why}; {won} of {used} won", flush=True)
                challenges_over = True
        if unlocking:       # part 3: White, the 15 decks in turn by run number, losses allowed
            decks = sorted(sim.env.deck_keys())
            nxt, why = (decks[len(played) % len(decks)], 1), None
        elif challenge:     # the game's challenge menu: stake 1, the challenge's own deck (boot.lua H.start_run)
            nxt, why = ("b_challenge", 1), None
        else:
            nxt, why = next_run(sim, plan, a.stickers)
        reopen = None
        if nxt is None and not plan and why.startswith("every unlocked deck has a Gold win"):
            got, stop = unstick(sim, played)
            if got:
                nxt, reopen = got
            elif stop:
                why = stop
        if nxt is None:
            print(f"STOP: {why}", flush=True)
            break
        if reopen:
            sim.env.reopen()
        args.back, args.stake = nxt
        args.challenges, args.challenge_share = [challenge] if challenge else [], 1.0     # common.game_config: always this one
        seed = rand_seed(random.Random(f"save-{name}-{len(played) + 1}"))
        saves.set_moves(sim, a.endless, a.continue_run == len(played) + 1 or (a.continue_locked and saves.continue_locked(sim)))
        # a challenge run credits no sticker (state_events.lua win_game), so its last boss isn't rehearsed for one
        boss = Rehearser(lambda: saves.needs_sticker(sim)) if a.rehearse and cplus and not unlocking and not challenge else None
        search = ShopSearch() if challenge and challenge in a.challenge_search else \
            ShopSearch(horizon="boss", value="unlocks", states=("SHOP",)) if unlocking and a.unlock_shop else None
        # the shop search before the unlock search: in the shop the latter only adds the use of a held Tarot; in a pack it decides alone
        parts = [FeatCheck() if a.feats else None, search, UnlockRehearser() if unlocking else None, boss,
                 BossSells(lambda: saves.needs_sticker(sim)) if boss and a.boss_sells else None]
        args.chooser = Chain(parts) if any(parts) else None
        weights, run_state = by_challenge.get(challenge, (os.path.abspath(a.weights), state))
        args.eval_temp = run_temp(challenge, temps, a.temp)
        locked, needed, t0 = saves.locked_jokers(sim), saves.needs_sticker(sim), time.time()
        ep = play_games(sim, model, REWARDS[args.reward], random.Random(0), args, 0, (run_state, [seed], "eval", it, 0), set())[0]
        assert (ep["back"], ep["stake"], ep["challenge"]) == (*nxt, challenge), \
            f"played {ep['back']} stake {ep['stake']} challenge {ep['challenge']}, scheduled {nxt} {challenge}"
        r = {"seed": ep["seed"], "back": ep["back"], "stake": ep["stake"], "challenge": ep["challenge"],
             "actions": args.actions, "enc": args.enc, "acts": ep["acts"], "desc": ep["desc"], "final": ep["final"],
             "n": ep["n"], "progress": ep["progress"], "mode": "save", "run": len(played) + 1,
             "abandoned": "dead end" if ep["progress"].get("dead_end") else
                          ("stuck" if ep.get("stuck") else "step cap") if ep["capped"] else None,
             "jokers_held": ep.get("jokers_held"), "found_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
             "weights": weights, "search_used": search.name if search else None, "temp": args.eval_temp, "seconds": round(time.time() - t0, 1),
             "reopen_before": reopen, "menu_after": not a.no_menu, "endless": bool(a.endless or sim.H.endless_entered),
             "continue": sim.env.continue_next,
             "continued": sim.env.continued, "phase": "unlocks" if unlocking else "challenges" if challenge else None}
        if r["menu_after"]:
            sim.env.main_menu()
        r["unlocked_jokers"] = sorted(locked - saves.locked_jokers(sim))      # in the run or at the menu after it
        r["new_stickers"] = sorted(needed - saves.needs_sticker(sim))
        if boss:
            r["rehearsed"] = boss.log
        if args.chooser:
            r["search"] = {k: v for k, v in args.chooser.log.items() if v and not (boss and k == boss.name)}
        with open(a.save, "a") as f:
            f.write(json.dumps(r) + "\n")
        played.append(r)
        out = "WON" if r["progress"]["won"] else (f"abandoned ({r['abandoned']})" if r["abandoned"] else "lost")
        print((f"closed and opened the game again ({', '.join(reopen)} still locked though earned)\n" if reopen else "")
              + f"run {r['run']}: {r['challenge'] or r['back']} stake {r['stake']} seed {seed}: {out} at ante {r['progress']['ante']} "
              f"({r['seconds']} s)" + (f"; unlocked {', '.join(r['unlocked_jokers'])}" if r["unlocked_jokers"] else "")
              + (f"; new stickers {', '.join(r['new_stickers'])}" if r["new_stickers"] else ""),
              flush=True)
        if r["run"] % 25 == 0:
            print(f"  {summary(sim, played)}", flush=True)
    print(summary(sim, played), flush=True)


if __name__ == "__main__":
    main()
