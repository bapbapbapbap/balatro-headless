"""Plays one Balatro save from a new profile, run after run, toward C+++, and writes every run (wins, losses and runs cut short, in
order) to one file in the route format of wins/routes.jsonl. That file is the proof: `train/verify_games.py --save FILE` replays it in
order on a new profile and checks the game's own record at the end (docs/proof.md).

What to play next is the C+++ list's fixed order (train/savelist.py ORDER; chud's, docs/hypotheses-cplusplus.md, 2026-12-23): climb the
decks' stakes, open the locks with their programs (train/goals.py), Gold on every deck, the challenges, Jokerless, the collection, then
the stickers on Blue at Gold. The next run belongs to the first step that isn't done, can be played on the profile as it stands and
hasn't used up its turn; when every open step has had its turn, a new round starts from the top. Play stops when all 525 boxes are ticked
(or at Completionist+ with --to-cplus, or after --runs or --last-run runs). Until 2026-12-23 the order was counts of runs per
phase; saves played then replay as they are, and their experiment forms run at their own commits.

The policy is frozen and plays at the eval temperature (0 = its most likely move), each run as eval_ladder.py plays a game
(train.play_games, mode "eval"). --finish-weights plays Jokerless and the stickers with another network, --challenge-weights
c_jokerless_1=<weights> one challenge; each run records the weights it was played with, and its replay needs none. Such weights must be for
the same game settings (vocabulary, encoding, actions, Sim options); the list input (--sticker-input) may differ: weights without it
get a column of zeros for it, which changes none of their moves. --challenge-search c_jokerless_1 adds the shop search
(train/shop_search.py) in that challenge, --challenge-temp gives it its own temperature.

Seeds are random as the game deals them: a fixed stream from the save's file name and the run's number. No seed
is chosen, skipped or replayed by its outcome. With --gold-steer a run at stake 8 takes the first seed of its stream that the game's own
generate_starting_seed would keep (deal), as an unseeded run at Gold does; the line records it and how many were drawn ("steered"). A run is cut short, and kept with its moves so far, at the step cap, at the game's own
dead end (Immolate with a pack open, env.lua H.dead_end), when the harness offers no move, when a program's deal doesn't have
what it needs, or when a program has opened its lock (a player can always start a new run).

Each run records the commit of the code it was played with ("commit", with -dirty if that code had changes not committed).

Fair play (docs/hypotheses-cplusplus.md, 2026-12-24, the player-view task): every decision is made in a world dealt from the player view
(harness/view.lua; train/rollout.py Decision), never from the real game; where cards or jokers lie face down, --view-samples worlds are dealt
and add7's probabilities averaged over them. The agent's own randomness (those worlds, the copies' futures, sampling at a temperature) is named
by the save's name, the run's number and the decision count, never the seed. Each run records "view" (this design's version) and what the view
did ("view_stats"), and a save is played by one bot from run 1: a save with any run without "view" (played before this design) is never continued.

After each run the player goes to the main menu (unless --no-menu), where the game checks its career unlocks
(Game:main_menu); the run's record says so (menu_after), and every replay makes the same visit.

The game can drop a deck from the list its unlock check walks while the deck is still locked (boot.lua H.reopen), and then
it stays locked until the game is closed and opened again. So when nothing is left to climb and a locked deck's
unlock is already earned by the record, the player closes the game and opens it again before the next run (the run's
record says so: reopen_before), and plays the game's first deck at its first stake until a win runs the check again
(docs/hypotheses-v7.md, 2026-12-17 16:29 section).

After each run the profile is written beside the file (<save>.snapshot.json, saves.write_snapshot) with a hash of the file up to that run.
A relaunch goes on from it and replays only the runs after it; without one, or if the file's runs aren't the ones it was made from, it
replays the whole file first (docs/hypotheses-cplusplus.md, 2026-12-24, the lock-turns task). The proof always replays everything.

usage: python3 tools/play_save.py --src ~/balatro/local/source --weights runs/v7xs-add7/best.pt \\
                                  --save saves/save1.jsonl [--finish-weights runs/v7xs-finisher/final.pt] [--temp 0]
"""
import argparse
import hashlib
import json
import os
import random
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "train"))
sys.path.insert(0, os.path.join(ROOT, "harness"))
import savelist  # noqa: E402
import saves  # noqa: E402
from saves import GOLD  # noqa: E402

VIEW = 1                # the player view's design version, on every run line (docs/hypotheses-cplusplus.md, 2026-12-24, the player-view task)
VIEW_SAMPLES = 12       # K: worlds dealt at a decision with something face down: the K beyond which the move stops changing on fresh-003 (ibid., Results)


def checkpoint(path):
    import torch
    ck = torch.load(path, map_location="cpu", weights_only=False)
    if str(ck.get("format", "")).startswith("balatro-headless-weights"):   # a released file (export_weights.py)
        ck = {"provenance": ck["trained"]["provenance"], "model": ck["state_dict"], "vocab": ck["vocab"],
              "iteration": ck["trained"].get("iteration") or 0}
    return ck


def load(a, others=()):
    """others: weights some runs are played with instead (challenge_state); if any reads the list input, the game gives it."""
    from argparse import Namespace
    from model import make_model, warm_start_state
    from sim import Sim, sim_kwargs
    ck = checkpoint(a.weights)
    cfg = dict(ck["provenance"]["config"])
    cfg["sticker_input"] = any(checkpoint(p)["provenance"]["config"].get("sticker_input") for p in others) or bool(cfg.get("sticker_input"))
    cfg.update(src=a.src, verify_wins=False, save_games="none", eval_temp=a.temp, survive=0, shun_stickers=0,
               no_skip=0, backs=[], stakes=[], challenges=[], stuck_ends=True, unlock_profile=None,
               lists=None, win_boxes=None)          # a save's list is the game's own record
    args = Namespace(**cfg)
    sim = Sim(args.src, args.mods, mode=args.actions, enc=args.enc, save_mode=True, **sim_kwargs(args))
    if list(sim.vocab) != list(ck["vocab"]):
        raise SystemExit(f"{a.weights}: checkpoint vocabulary differs from this game's")
    model = make_model(args, len(sim.vocab))
    model.load_state_dict(warm_start_state(ck["model"], model.state_dict()))
    model.eval()
    return args, sim, model, ck.get("iteration", 0)


def challenge_state(a, path, args, sim, model):
    """The state dict of other weights for some of the runs, checked to fit this save's model and game settings. Weights that don't read
    the list input get a column of zeros for it (model.warm_start_state)."""
    from argparse import Namespace
    from model import warm_start_state
    from sim import sim_kwargs
    ck = checkpoint(path)
    cfg = dict(ck["provenance"]["config"])
    if cfg.get("sticker_input") and not args.sticker_input:
        raise SystemExit(f"{path} reads the list input, which this game wasn't set up to give (load(a, others))")
    cfg.update(sticker_input=args.sticker_input, lists=None, win_boxes=None)
    if list(sim.vocab) != list(ck["vocab"]):
        raise SystemExit(f"{path}: checkpoint vocabulary differs from this game's")
    for k in ("actions", "enc", "phase_split", "moe"):
        if cfg.get(k) != getattr(args, k, None):
            raise SystemExit(f"{path}: {k} is {cfg.get(k)}, {a.weights} has {getattr(args, k, None)}")
    theirs, ours = sim_kwargs(Namespace(**cfg)), sim_kwargs(args)
    differ = sorted(k for k in ours if k != "build_phi" and theirs[k] != ours[k])      # build_phi is training's shaping: evals switch it off
    if differ:
        raise SystemExit(f"{path}: its Sim options differ from {a.weights}'s ({', '.join(differ)})")
    try:
        return warm_start_state(ck["model"], model.state_dict())
    except AssertionError as e:
        raise SystemExit(f"{path}: not the same network as {a.weights} ({e})")


def frozen(model):
    """The model's weights as they are now. model.state_dict() is a view of the live model: the next run played with other weights would
    overwrite it, and until 2026-12-23 every --weights run after a --challenge-weights one was played with those (same launch)."""
    return {k: v.clone() for k, v in model.state_dict().items()}


def challenge_temps(specs):
    """["c_jokerless_1=1"] -> {challenge id: temperature}, --challenge-temp."""
    return {ch: float(t) for ch, t in (spec.split("=", 1) for spec in specs)}


def run_temp(challenge, temps, temp):
    """The temperature of a run: its challenge's own, or --temp."""
    return temps.get(challenge, float(temp))


STAKE_PAY, STAKE_PACK = 4.0, 0.25      # goals.Stake's, as on the cplus3 copies
FIRST = ("b_red", 1)     # the game's first deck at its first stake: any win runs the unlock check that opens a due deck


def commit():
    """The commit this code is at, "-dirty" after it if a tracked file differs from it. Read once, as the program starts: so is the code."""
    return subprocess.run(["git", "-C", ROOT, "describe", "--always", "--dirty", "--abbrev=40", "--exclude", "*"], capture_output=True, text=True,
                          check=True).stdout.strip()


def drop_cut_line(path):
    """A crash in the middle of a write leaves a last line without its end: it is dropped, and the same run (same seed) is played again."""
    with open(path, "rb+") as f:
        data = f.read()
        whole = data.rfind(b"\n") + 1
        if whole < len(data):
            print(f"dropped a last line cut off by a crash ({len(data) - whole} bytes)", flush=True)
            f.truncate(whole)


def boxes_line(sim, played):
    """Every 100 runs: runs, hours, boxes of the 525 by kind, the step."""
    t = saves.totals(played)
    kinds = ", ".join(f"{k} {len(savelist.ticked(sim, k))}/{len(savelist.keys(sim, k))}" for k in savelist.KINDS)
    return (f"SAVE {t['runs']} runs, {t['hours']:.2f} h, {len(savelist.done(sim))}/{len(savelist.boxes(sim))} boxes ({kinds}), "
            f"round {played[-1]['round']}, {played[-1]['phase']}")


class Opened(Exception):
    """A lock's program opened it: the player leaves the run."""


def unstick(sim, played):
    """Nothing is left to climb and a deck is still locked. If the game's record already earns that deck, its unlock was dropped
    (boot.lua H.reopen): returns (the first deck's run, reopen), reopen being the decks the game is closed and opened again for, or None
    if it was already done for them. (None, None): no locked deck is earned, or that didn't help; the order goes on."""
    due = sim.env.decks_due()
    if not due:
        return None, None
    last = max((i for i, r in enumerate(played) if r.get("reopen_before")), default=None)
    if last is not None and set(due) <= set(played[last]["reopen_before"]):
        if any(r["progress"]["won"] for r in played[last:]):
            return None, None
        return savelist.Run("climb", *FIRST), None
    return savelist.Run("climb", *FIRST), due


def pick(sim, played):
    """(the next run, the decks to reopen the game for, its round or why there is none): the list's order (savelist.ORDER)."""
    run, note = savelist.next_run(sim, played)
    if run is None or run.step == "climb":
        return run, None, note
    first, reopen = unstick(sim, played)
    return first or run, reopen, note


STEER_LUA = r"""
local H = ...
-- generate_starting_seed's own test (functions/misc_functions.lua), on the profile as it stands: the game keeps this seed at stake 8
function H.steer_keeps(seed)
  local r_leg, r_tally, g_tally = {}, 0, 0
  for _, v in pairs(G.P_JOKER_RARITY_POOLS[4]) do
    local win_ante = get_joker_win_sticker(v, true)
    if win_ante and win_ante >= 8 then g_tally = g_tally + 1 else r_leg[v.key] = true; r_tally = r_tally + 1 end
  end
  if not (r_tally > 0 and g_tally > 0) then return true end
  return r_leg[get_first_legendary(seed)] == true
end
"""


def deal(sim, name, run, stake, steer=False):
    """(the run's seed, how many candidates were drawn). Candidates come from one fixed stream for the file's name and the run's number, and the
    first is the seed. With steer (--gold-steer), at stake 8 the first the game's generate_starting_seed would keep: a run's first Legendary is one
    without a Gold sticker, as for a player who starts an unseeded run (docs/hypotheses-cplusplus.md, 2026-12-24, before fresh-003)."""
    from common import rand_seed
    rng = random.Random(f"save-{name}-{run}")
    seed, drawn = rand_seed(rng), 1
    if steer and stake >= GOLD:
        if sim.H["steer_keeps"] is None:
            sim.env.lua.execute(STEER_LUA, sim.H)
        while not sim.H.steer_keeps(seed):
            seed, drawn = rand_seed(rng), drawn + 1
    return seed, drawn


def sticker_pay(a, sim, back):
    """What takes the missing jokers in a deck run at Gold: with --priced one price for each (train/priced.py), else goals.Stake, and with
    --win-counts the rule around it (train/counts.py)."""
    if a.priced:
        from priced import Priced
        missing, open_ = frozenset(savelist.left(sim, "joker")), back in savelist.left(sim, "deck")      # neither changes before the run's win
        return Priced(lambda: missing, back, lambda: open_, steered=getattr(a, "gold_steer", False))
    import goals
    from counts import Counts
    ps = {p.joker: p for p in goals.compile_stakes(sim, savelist.ticked(sim, "joker"), saves.locked_jokers(sim)).values()}
    stake, done = goals.Stake(lambda: ps, STAKE_PAY, STAKE_PACK), back in savelist.ticked(sim, "deck")
    return Counts(stake, lambda: done) if a.win_counts else stake


def last_boss(a, need):
    """What chooses the final jokers of a run at Gold: --rehearse, --last-shop with few jokers open, or nothing."""
    from rehearse import FEW, Rehearser
    few = FEW if a.last_shop else 0
    return Rehearser(need, few=few) if a.rehearse or 0 < len(need()) <= few else None


def watched(chooser, over):
    """The chooser, leaving the run (Opened) at the first decision after over() is true."""
    choose = chooser.choose

    def f(sim, policy, o, a):
        if over():
            raise Opened
        return choose(sim, policy, o, a)
    chooser.choose = f
    return chooser


def summary(sim, played):
    rec, t = saves.record(sim), saves.totals(played)
    return (f"{t['runs']} runs in {t['hours']:.2f} h of play ({t['won']} won, "
            f"{t['by_stake'].get(str(GOLD), {}).get('runs', 0)} at Gold, {sum(t['cut_short'].values())} cut short); game's record: "
            f"{len(savelist.done(sim))}/{len(savelist.boxes(sim))} boxes: Gold on {len(rec['decks_gold'])}/{rec['decks']} decks, "
            f"{len(rec['jokers_gold'])}/{rec['jokers']} jokers, {len(rec['challenges_done'])}/{rec['challenges']} challenges won, "
            f"{len(savelist.ticked(sim, 'collect'))}/{len(savelist.keys(sim, 'collect'))} collected")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", required=True)
    ap.add_argument("--weights", required=True, help="a trainer checkpoint (runs/<run>/best.pt) or released weights")
    ap.add_argument("--save", required=True, help="the save's run list (created, or continued if it exists)")
    ap.add_argument("--runs", type=int, default=100000, help="most runs to play this launch")
    ap.add_argument("--last-run", type=int, default=0, help="stop after this run of the whole save, however many "
                    "launches it takes (0 = no such limit)")
    ap.add_argument("--to-cplus", action="store_true", help="stop at Completionist+ (a Gold win on all 15 decks) instead of C+++")
    ap.add_argument("--temp", type=float, default=0.0, help="eval temperature; 0 = the most likely move")
    ap.add_argument("--endless", action="store_true", help="after a win keep playing (the win screen's Endless "
                    "Mode) until the run is lost; the win and its stickers are credited first")
    ap.add_argument("--finish-weights", default="", help="play the last steps of the order (savelist.FINISH: Jokerless and the "
                    "stickers) with these weights, one network for both; --weights before them")
    ap.add_argument("--rehearse", action="store_true", help="choose the final jokers of the runs at Gold by "
                    "rehearsing the last boss (algorithm 2, train/rehearse.py)")
    ap.add_argument("--last-shop", action="store_true", help="in a run at Gold with FEW (train/rehearse.py) jokers open or fewer, spend "
                    "the last shop on finding one (train/rehearse.py; docs/hypotheses-cplusplus.md 2026-12-23). Off until its test is scored")
    ap.add_argument("--win-counts", action="store_true", help="in a deck run at Gold whose win would tick no box, get hold of a missing joker and "
                    "keep it (train/counts.py, around goals.Stake; docs/hypotheses-cplusplus.md 2026-12-23). Off until its test is scored")
    ap.add_argument("--priced", action="store_true", help="in a deck run at Gold, take, keep or look for a missing joker when what its box is worth "
                    "in runs of the save pays for the wins it costs (train/priced.py; docs/hypotheses-cplusplus.md 2026-12-24), in place of goals.Stake")
    ap.add_argument("--gold-steer", action="store_true", help="at stake 8 deal each run's seed as an unseeded run gets it, by the game's "
                    "generate_starting_seed test: its first Legendary has no Gold sticker (docs/hypotheses-cplusplus.md 2026-12-24). fresh-003 only")
    ap.add_argument("--feats", action="store_true", help="at every hand of every run, take a play or discard that the game's own "
                    "check says unlocks a joker (train/unlock_search.py FeatCheck; docs/hypotheses-v7.md 2026-12-18, part 2)")
    ap.add_argument("--boss-sells", action="store_true", help="with --rehearse: in the last boss of a Gold run, rehearse selling a "
                    "joker that still needs a sticker against keeping it (train/unlock_search.py BossSells; part 4)")
    ap.add_argument("--challenge-weights", action="append", default=[], metavar="CHALLENGE=WEIGHTS",
                    help="play that challenge with these weights, whatever plays its step (may be given more than once)")
    ap.add_argument("--challenge-temp", action="append", default=[], metavar="CHALLENGE=T",
                    help="play that challenge at this temperature, every other run at --temp (may be given more than once)")
    ap.add_argument("--challenge-search", action="append", default=[], metavar="CHALLENGE",
                    help="the shop search (train/shop_search.py) in this challenge's runs (may be given more than once)")
    ap.add_argument("--view-samples", type=int, default=VIEW_SAMPLES, help="worlds dealt from the player view at a decision with something face "
                    "down (train/rollout.py Decision; K, chosen by measurement: docs/hypotheses-cplusplus.md, the player-view task)")
    ap.add_argument("--seed-name", default="", help="deal seeds from this name instead of the file's, so two ways of playing "
                    "can be given the same ones")
    ap.add_argument("--no-menu", action="store_true", help="never go to the main menu between runs (attempt 1's "
                    "way); by default the player goes there after every run, where the game checks career unlocks")
    a = ap.parse_args()

    import torch
    torch.set_num_threads(1)
    import counts  # noqa: F401  (sticker_pay's, and priced: read now, so a pull while the save plays can't mix two commits)
    import goals
    from rewards import REWARDS
    from unlock_search import BossSells, Chain, FeatCheck
    from shop_search import ShopSearch
    from train import play_games
    from sim import SIM_STEPS
    if a.boss_sells and not a.rehearse:
        raise SystemExit("--boss-sells goes with --rehearse")
    if (a.rehearse or a.last_shop) and a.temp:
        raise SystemExit("--rehearse and --last-shop play their copies at temperature 0, so the run must be too")
    if a.win_counts and (a.rehearse or a.last_shop or a.temp):
        raise SystemExit("--win-counts replaces --rehearse and --last-shop, and was tested at temperature 0")
    if a.priced:
        if a.win_counts or a.rehearse or a.last_shop or a.temp:
            raise SystemExit("--priced replaces --win-counts, --rehearse and --last-shop, and its win rates were measured at temperature 0")
        import priced
        priced.prices()
    if a.boss_sells and a.last_shop:
        raise SystemExit("--boss-sells may sell a needed joker in the last boss, --last-shop never does: one or the other")
    code = commit()
    temps = challenge_temps(a.challenge_temp)
    if any(run_temp(c, temps, a.temp) for c in a.challenge_search):
        raise SystemExit("--challenge-search plays its copies at temperature 0, so that challenge must be played at 0 too")
    args, sim, model, it = load(a, [s.split("=", 1)[1] for s in a.challenge_weights] + [p for p in [a.finish_weights] if p])
    sim.fair, args.fair, args.view_samples = True, True, a.view_samples          # fair play: decisions from the player view only
    main_weights = os.path.abspath(a.weights), frozen(model)
    finish = (os.path.abspath(a.finish_weights), challenge_state(a, a.finish_weights, args, sim, model)) if a.finish_weights else main_weights
    by_challenge = {}       # challenge id -> (weights path, its state dict), --challenge-weights
    for spec in a.challenge_weights:
        ch, path = spec.split("=", 1)
        by_challenge[ch] = (os.path.abspath(path), challenge_state(a, path, args, sim, model))
    unknown = (set(by_challenge) | set(a.challenge_search) | set(temps)) - set(sim.env.challenge_ids())
    if unknown:
        raise SystemExit(f"--challenge-weights/-search/-temp: no such challenge: {', '.join(sorted(unknown))}")

    reads = {w: bool(checkpoint(w)["provenance"]["config"].get("sticker_input")) for w in {main_weights[0], finish[0]}}

    played, sha = [], hashlib.sha256()          # sha: of the save's file so far
    if os.path.exists(a.save):
        drop_cut_line(a.save)
        played = saves.read(a.save)
        if any(r.get("view") != VIEW for r in played):
            raise SystemExit(f"{a.save}: runs played by another bot (no \"view\" {VIEW}, before the player view): an attempt is one bot from run 1, "
                             "so this save is never continued; start a new one")
        if a.gold_steer and any("steered" not in r for r in played):
            raise SystemExit("--gold-steer: this save's runs were dealt without it; it goes on only as it was played")
        with open(a.save, "rb") as f:
            sha.update(f.read())
        n = saves.resume(sim, a.save)
        print(f"the profile after {n} runs is loaded, rebuilding it from the other {len(played) - n} ({time.strftime('%T')})", flush=True)
        if played[n:]:
            saves.replay(a.src, played[n:], sim=sim, strict=True, say=lambda m: print(m, flush=True), first=n + 1)
            saves.write_snapshot(sim, a.save, len(played), sha.hexdigest())
        print(f"going on after {len(played)} runs: {summary(sim, played)}", flush=True)
    print(f"playing with commit {code}", flush=True)
    os.makedirs(os.path.dirname(os.path.abspath(a.save)), exist_ok=True)
    name = a.seed_name or os.path.basename(a.save)
    need, step = lambda: savelist.left(sim, "joker"), None
    for _ in range(a.runs):
        if a.last_run and len(played) >= a.last_run:
            print(f"STOP: {len(played)} runs (--last-run)", flush=True)
            break
        if a.to_cplus and not savelist.left(sim, "deck"):
            print("STOP: Completionist+: Gold wins on every deck (--to-cplus)", flush=True)
            break
        nxt, reopen, note = pick(sim, played)
        if nxt is None:
            print(f"STOP: {note}", flush=True)
            break
        if nxt.step != step:
            step = nxt.step
            print(f"== round {note}, {step} from run {len(played) + 1}: {summary(sim, played)}", flush=True)
        if reopen:
            sim.env.reopen()
        challenge, program = nxt.challenge, nxt.program
        args.back, args.stake = nxt.back, nxt.stake
        args.challenges, args.challenge_share = [challenge] if challenge else [], 1.0     # common.game_config: always this one
        seed, drawn = deal(sim, name, len(played) + 1, nxt.stake, a.gold_steer)
        saves.set_moves(sim, a.endless, bool(program and program.save_continue))
        # only a deck run at Gold credits stickers (state_events.lua win_game), so no other last boss is rehearsed for one
        weights, run_state = by_challenge.get(challenge) or (finish if step in savelist.FINISH else main_weights)
        boss = last_boss(a, need) if nxt.stake == GOLD and not program else None
        search = ShopSearch() if challenge in a.challenge_search else None
        own = watched(goals.Runner(program), lambda: sim.H.view_center(program.goal).unlocked) if program else \
            goals.Collect() if step == "collection" else None
        # sticker pay (goals.Stake) for weights that don't read the list; the ones that do learned when to take a joker
        if own is None and nxt.stake == GOLD and not reads[weights]:
            own = sticker_pay(a, sim, nxt.back)
        parts = [FeatCheck() if a.feats else None, search, own, boss, BossSells(need) if boss and a.boss_sells else None]
        args.chooser = Chain(parts) if any(parts) else None
        args.eval_temp = run_temp(challenge, temps, a.temp)
        args.agent_run = f"{os.path.basename(a.save)}-{len(played) + 1}"        # the attempt and the run: names the agent own randomness, never the seed
        locked, before, t0, cut, ep = saves.locked_jokers(sim), savelist.done(sim), time.time(), None, {}
        steps0 = SIM_STEPS[0]
        try:
            ep = play_games(sim, model, REWARDS[args.reward], random.Random(0), args, 0, (run_state, [seed], "eval", it, 0), set())[0]
            assert (ep["back"], ep["stake"], ep["challenge"]) == (nxt.back, nxt.stake, challenge), \
                f"played {ep['back']} stake {ep['stake']} challenge {ep['challenge']}, scheduled {nxt}"
            cut = "dead end" if ep["progress"].get("dead_end") else ("stuck" if ep.get("stuck") else "step cap") if ep["capped"] else None
        except goals.GiveUp:
            cut = "given up at the deal"
        except Opened:
            cut = "its lock opened"
        r = {"seed": seed, "back": nxt.back, "stake": nxt.stake, "challenge": challenge,
             "actions": args.actions, "enc": args.enc, "acts": list(sim.route), "desc": list(sim.desc), "final": sim.final_hash(),
             "n": sim.steps, "progress": sim.progress, "mode": "save", "run": len(played) + 1, "abandoned": cut,
             "jokers_held": ep.get("jokers_held"), "found_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
             "weights": weights, "commit": code, "search_used": search.name if search else None, "temp": args.eval_temp, "seconds": round(time.time() - t0, 1),
             "reopen_before": reopen, "menu_after": not a.no_menu, "endless": bool(a.endless or sim.H.endless_entered),
             "continue": sim.env.continue_next, "continued": sim.env.continued, "phase": step, "round": note, "goal": program.goal if program else None,
             "sim_steps": SIM_STEPS[0] - steps0}      # the run's moves and its search copies' (docs/cplus3-log.md)
        if a.gold_steer:
            r["steered"] = drawn
        r["view"], r["view_samples"], r["view_stats"] = VIEW, a.view_samples, ep.get("view")
        if r["menu_after"]:
            sim.env.main_menu()
        r["unlocked_jokers"] = sorted(locked - saves.locked_jokers(sim))      # in the run or at the menu after it
        r["ticked"] = sorted(savelist.done(sim) - before)      # every box of the list, in the run or at the menu after it
        r["new_stickers"] = [b.split(":")[1] for b in r["ticked"] if b.startswith("joker:")]
        if boss:
            r["rehearsed"] = boss.log
        if args.chooser:
            r["search"] = {k: v for k, v in args.chooser.log.items() if v and not (boss and k == boss.name)}
        r["open"] = len(savelist.boxes(sim)) - len(savelist.done(sim))
        line = json.dumps(r) + "\n"
        with open(a.save, "a") as f:
            f.write(line)
        played.append(r)
        sha.update(line.encode())
        saves.write_snapshot(sim, a.save, len(played), sha.hexdigest())
        out = "WON" if r["progress"]["won"] else (f"cut short ({r['abandoned']})" if r["abandoned"] else "lost")
        print((f"closed and opened the game again ({', '.join(reopen)} still locked though earned)\n" if reopen else "")
              + f"run {r['run']}: {step}{' ' + r['goal'] if r['goal'] else ''}: {r['challenge'] or r['back']} stake {r['stake']} seed {seed}: "
              f"{out} at ante {r['progress']['ante']} ({r['seconds']} s)" + (f"; ticked {', '.join(r['ticked'])}" if r["ticked"] else "")
              + (f"; unlocked {', '.join(r['unlocked_jokers'])}" if r["unlocked_jokers"] else ""), flush=True)
        if r["run"] % 25 == 0:
            print(f"  {summary(sim, played)}", flush=True)
        if r["run"] % 100 == 0:
            print(boxes_line(sim, played), flush=True)
    print(summary(sim, played), flush=True)
    if played and savelist.finished(sim):
        print(f"{boxes_line(sim, played)}\nDONE: C+++; the game's own profile bar: {json.dumps(saves.bar(sim))}", flush=True)


if __name__ == "__main__":
    main()
