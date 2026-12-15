"""Why does the harness sometimes offer no move in a game that isn't over? (docs/hypotheses-v7.md 2026-12-04 and
2026-12-15.) Plays each known case again to the point where it sticks and records:
  1. the game's state there (env.lua H.stuck_report) and the last moves;
  2. whether moves appear if the game just runs on (up to --frames more frames): yes = the harness stopped waiting
     too soon; no = the state itself has no move;
  3. the same route on the game with nothing stripped (fast off): stuck there too = not from the stripping.

  python3 tools/stuck_probe.py --src ~/balatro/local/source --work /mnt/c/Users/<you>/balatro-work
  python3 tools/stuck_probe.py --src ... --work ... --stuck runs/<run>/stuck.jsonl     (a run's own record)

The known cases are temperature-0 Gold evals (2026-12-04 and 12-06), so the same weights walk into them again."""
import argparse
import json
import os
import random
import sys
import traceback
from argparse import Namespace

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "train"))
sys.path.insert(0, os.path.join(ROOT, "harness"))
CASES = [("v7xs", "b_ghost", "2WRUAVF4"), ("v7xs", "b_ghost", "8QDZMAFQ"), ("v7xs", "b_yellow", "BVPG9WP6"),
         ("v7xs", "b_nebula", "BVPG9WP6"), ("v7xs-ctl", "b_ghost", "97PV2WH7")]
RUN_ON = """function(H, frames)
  for i = 1, frames do
    HEADLESS_ADVANCE_CLOCK(1 / 30); G:update(1 / 30)
    if #H.legal_actions() > 0 then return i end
  end
  return -1
end"""


def load(weights, src):
    import torch
    from model import make_model
    from sim import Sim, sim_kwargs
    ck = torch.load(weights, map_location="cpu", weights_only=False)
    cfg = dict(ck["provenance"]["config"])
    cfg.update(src=src, verify_wins=False, save_games="none", eval_temp=0.0, survive=0, shun_stickers=0, no_skip=0,
               backs=[], stakes=[], challenges=[], stake=8, unlock_profile=None, stuck_ends=False)
    args = Namespace(**cfg)
    sim = Sim(src, args.mods, mode=args.actions, enc=args.enc, **sim_kwargs(args))
    model = make_model(args, len(sim.vocab))
    model.load_state_dict(ck["model"])
    model.eval()
    return args, sim, model


def play(m, back, seed):
    """Plays the case; returns the stuck record, or None if the game now ends as a game does."""
    from rewards import REWARDS
    from rollout import NoLegalMove, play_games
    args, sim, model = m
    args.back = back
    try:
        ep = play_games(sim, model, REWARDS[args.reward], random.Random(0), args, 0,
                        (model.state_dict(), [seed], "eval", 0, 0), set())[0]
        return None, {"ended": "won" if ep["progress"]["won"] else "lost", "ante": ep["progress"]["ante"], "moves": ep["n"]}
    except NoLegalMove as e:
        return e.record, None


def replay(src, rec, fast):
    """The route from its seed on a new Sim. Returns (sim, why it stopped early or None)."""
    from sim import Sim
    s = Sim(src, fast=fast, mode=rec["actions"], enc=rec["enc"], unlock_profile=rec.get("unlock_profile"))
    _, n, _, problems = s.replay(rec["seed"], rec["back"], rec["stake"], rec["acts"], rec["desc"], rec.get("challenge"))
    return s, problems[0] if problems else None


def look(src, rec, frames):
    out = {"last_moves": rec["desc"][-8:], "moves": len(rec["acts"]), "state": rec["state"]}
    s, why = replay(src, rec, True)
    if why:
        return out | {"replay": why}
    out["replay"] = f"{len(s.H.legal_actions())} moves offered"
    out["moves_appear_after_frames"] = int(s.env.lua.eval(RUN_ON)(s.H, frames))
    out["state_after"] = s.env.stuck_report()
    s, why = replay(src, rec, False)
    out["nothing_stripped"] = why or f"{len(s.H.legal_actions())} moves offered"
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", required=True)
    ap.add_argument("--work", required=True)
    ap.add_argument("--stuck", default=None, help="a run's stuck.jsonl (under --work or a full path), in place of the known cases")
    ap.add_argument("--frames", type=int, default=3000)
    a = ap.parse_args()
    src = os.path.expanduser(a.src)
    out = os.path.join(a.work, "stuck")
    os.makedirs(out, exist_ok=True)
    path, models = os.path.join(out, "probe.jsonl"), {}
    if a.stuck:
        todo = [(None, r["back"], r["seed"], r) for r in map(json.loads, open(os.path.join(a.work, a.stuck)))]
    else:
        todo = [(*c, None) for c in CASES]
    with open(path, "w") as f:
        for run, back, seed, rec in todo:
            line = {"run": run, "back": back, "seed": seed}
            try:
                if rec is None:
                    if run not in models:
                        models[run] = load(os.path.join(a.work, "runs", run, "best.pt"), src)
                    rec, ended = play(models[run], back, seed)
                    if rec is None:
                        line["not_stuck"] = ended
                    else:
                        rec.update(actions=models[run][0].actions, enc=models[run][0].enc)
                if rec is not None:
                    line.update(look(src, rec, a.frames), route={k: rec[k] for k in ("stake", "actions", "enc", "acts", "desc")})
            except Exception:
                line["error"] = traceback.format_exc()[-2000:]
            f.write(json.dumps(line) + "\n")
            f.flush()
            print(json.dumps({k: v for k, v in line.items() if k != "route"}, indent=1), flush=True)
    print(f"written: {path}")


if __name__ == "__main__":
    main()
