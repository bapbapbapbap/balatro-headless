"""The trainer: PPO with parallel workers on the real game (docs/model_v1.md for the base design).

  python3 train.py --src ~/balatro/local/source --run <run> ...      (normally via train/launch.sh <run>)

W worker processes each own a sim and a copy of the model. Every iteration they play games with the
current weights; the learner runs PPO and sends the new weights back. Checkpoints, config and metrics go
to runs/<run>/. Nothing here prefers one outcome over another except --reward; the hand pins (expert runs)
limit which plays the bot may make and leave the reward as it is.

This file is the Trainer: one round is eval (every --eval-every), play, update, report, and it stops by its limits. The
parts, by capability:
  options.py     every command-line setting          begin.py       settings that go together, starting weights
  rollout.py     workers playing games               pool.py        the worker pool, safety exceptions
  seedarms.py    which seeds a round plays           curriculum.py  v4's mid-run starts
  ppo.py         advantages and the PPO update       credit.py      routed credit (v4)
  model.py       the networks                        rewards.py     reward, shaping, discount clocks
  runfolder.py   everything written to the run       common.py      seeds, batching, action codes
  pretrain.py    cloning and imitation before RL     imitate.py     v6's imitation of a teacher
  moe.py         mixture of experts                  pins.py        hand pins (experts, MoE)
  selfimitation.py  the best games, learned again    explore.py     hand-type exploration (off since v4b)
"""
import copy
import hashlib
import json
import math
import os
import platform
import random
import signal
import subprocess
import sys
import time
import traceback

import numpy as np
import torch

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from begin import arch, check_settings, load_start  # noqa: E402
from model import make_model, param_count  # noqa: E402
from rewards import REWARDS, build_shaping, shaping, step_discount  # noqa: E402,F401
# The trainer's parts, by capability. Imported here too so `import train` keeps exposing them (play.py,
# analysis/, tests/ and tools/ use train.<name>).
from common import (DISCARD, HAND_COL, PLAY, SEED_CHARS, collate, eval_seeds, game_config,  # noqa: E402,F401
                    rand_seed, same_config)
from curriculum import (CURRICULUM_ANTES, MidRunStarts, curriculum_entry, held_out_seeds,  # noqa: E402,F401
                        published_starts)
from explore import explore_sample  # noqa: E402,F401
from moe import (enc_compatible, fade_pins, load_moe, load_weights_into, pin_metrics,  # noqa: E402,F401
                 strongest_pin)
from pins import (HAND_RANK, apply_pin, count_pin_move, early_pin, moe_min_plays, moe_pin_rate,  # noqa: E402,F401
                  new_pin_stats, pin_summary, pin_vocab_id)
from pool import Pool, Stop, WorkerFailure, disk_free_gb, mem_available_gb  # noqa: E402,F401
from ppo import (discounted, explained_variance, gae, parse_schedule, per_step, phase_ent, ppo_update, schedule_at,  # noqa: E402,F401
                 taken_logp)
from options import build_parser  # noqa: E402
from pretrain import Agreement, clone, imitate  # noqa: E402
from runfolder import RunFolder  # noqa: E402
from seedarms import ARMS, SeedArms  # noqa: E402
from selfimitation import SelfImitation  # noqa: E402
from rollout import inject_at, play_games, replay_games, verify_route, worker_main  # noqa: E402,F401


# ---------------- bookkeeping ----------------

def find_info(src):
    d = os.path.abspath(src)
    for _ in range(4):
        p = os.path.join(d, "info.txt")
        if os.path.exists(p):
            return open(p, encoding="utf-8", errors="replace").read()
        d = os.path.dirname(d)
    return ""


def provenance(args, vocab):
    info = find_info(args.src)
    exe = next((l.split(":", 1)[1].strip() for l in info.splitlines() if "sha256" in l), "unknown")
    try:
        commit = subprocess.check_output(["git", "-C", HERE, "rev-parse", "HEAD"], text=True).strip()
    except Exception:
        commit = "unknown"
    return {"config": vars(args), "commit": commit, "balatro_exe_sha256": exe,
            "modded": bool(args.mods), "python": platform.python_version(), "torch": torch.__version__,
            "vocab_sha256": hashlib.sha256("\n".join(vocab).encode()).hexdigest(), "host": platform.node()}


def summarize(episodes):
    n = len(episodes)
    antes = {}
    for e in episodes:
        a = e["progress"]["ante"]
        antes[a] = antes.get(a, 0) + 1
    return {"games": n,
            "wins": sum(e["progress"]["won"] for e in episodes),
            # near wins: reached the ante-8 boss and lost it; final_boss = wins + near wins
            "near_wins": sum(bool(e["progress"].get("near_win")) for e in episodes),
            "final_boss": sum(bool(e["progress"].get("final_boss")) for e in episodes),
            "reached": sum(e.get("reached", False) for e in episodes),
            "blinds_mean": float(np.mean([e["progress"]["blinds_beaten"] for e in episodes])),
            "bosses_mean": float(np.mean([e["progress"]["bosses_beaten"] for e in episodes])),
            "return_mean": float(np.mean([e["return"] for e in episodes])),
            "decisions_mean": float(np.mean([e["n"] for e in episodes])),
            # jokers sold per game, from the bot's own moves (v4's failure; v4b's --stop-sells)
            "sells_mean": float(np.mean([sum(d.startswith("sell_joker") for d in
                                             e["desc"][(e.get("curriculum") or {}).get("start_step", 0):])
                                         for e in episodes])),
            "capped": sum(e["capped"] for e in episodes),
            "dead_ends": sum(bool(e["progress"].get("dead_end")) for e in episodes),
            "final_ante": dict(sorted(antes.items())),
            # the C+++ list: boxes ticked, by kind, and the two kinds of game apart (a challenge's blinds, a Gold game's wins)
            **(list_summary(episodes) if episodes and "boxes" in episodes[0]["progress"] else {}),
            **pin_summary(episodes)}


def list_summary(episodes):
    kinds = [b.split(":")[0] for e in episodes for b in e["progress"]["boxes"]]
    ch, deck = [e for e in episodes if e["challenge"]], [e for e in episodes if not e["challenge"]]
    return {"boxes": len(kinds), "boxes_by_kind": {k: kinds.count(k) for k in sorted(set(kinds))},
            "challenge_games": len(ch), "challenge_blinds_mean": float(np.mean([e["progress"]["blinds_beaten"] for e in ch])) if ch else None,
            "deck_games": len(deck), "deck_wins": sum(e["progress"]["won"] for e in deck),
            "deck_blinds_mean": float(np.mean([e["progress"]["blinds_beaten"] for e in deck])) if deck else None}


def gpu_report(device):
    """GPU memory around the update. Near the card's size, WSL's driver can spill to shared
    system memory and updates slow ~10x (moe2, 2026-11-04: 46 s -> 3-9 min per update at
    5.9 of 6.1 GB). Releasing the allocator's unused cache each round keeps headroom."""
    if not str(device).startswith("cuda"):
        return {}
    try:
        tot = torch.cuda.get_device_properties(0).total_memory
        gpu = {"peak_allocated_gb": round(torch.cuda.max_memory_allocated() / 2**30, 2),
               "peak_reserved_gb": round(torch.cuda.max_memory_reserved() / 2**30, 2),
               "total_gb": round(tot / 2**30, 2)}
        torch.cuda.empty_cache()
        torch.cuda.reset_peak_memory_stats()
        gpu["reserved_after_gb"] = round(torch.cuda.memory_reserved() / 2**30, 2)
        return gpu
    except Exception as ex:           # bookkeeping only; never stop training for it
        return {"error": str(ex)[:100]}


def pick_device(args):
    device = ("cuda" if torch.cuda.is_available() else "cpu") if args.device == "auto" else args.device
    if str(device).startswith("cuda") and args.gpu_mem_fraction > 0:
        try:
            torch.cuda.set_per_process_memory_fraction(args.gpu_mem_fraction)
        except Exception as ex:
            print(f"could not cap GPU memory: {ex}", flush=True)
    return device


# ---------------- training ----------------

class Trainer:
    """One run. train() goes round by round until a limit, a safety stop or Ctrl+C, and always leaves final.pt."""

    def __init__(self, args):
        self.args = args
        torch.manual_seed(args.seed)
        random.seed(args.seed)
        np.random.seed(args.seed)      # self-imitation's batches (ppo.py); unseeded until 2026-12-16
        self.device = pick_device(args)
        self.run = run = RunFolder(args, args.out or os.path.join(HERE, "runs", args.run))
        alert = run.alert
        # Size the pool to the memory actually free (resource allocation).
        avail = mem_available_gb()
        fit = int(max(1, (avail - args.min_mem_gb - 1.0) // args.worker_mem_gb))
        if fit < args.workers:
            alert(f"{avail:.1f} GB free fits {fit} workers, not {args.workers}; using {fit}")
            args.workers = fit
        if disk_free_gb(run.out) < args.min_disk_gb:
            raise SystemExit(f"only {disk_free_gb(run.out):.1f} GB free on disk; need {args.min_disk_gb}")
        self.stop_requested = []
        signal.signal(signal.SIGINT, lambda *_: self.stop_requested.append("interrupted (Ctrl+C)"))
        signal.signal(signal.SIGTERM, lambda *_: self.stop_requested.append("terminated"))

        self.pool = Pool(args)
        self.pool.start()
        self.vocab = vocab = self.pool.vocab
        check_settings(args)
        self.model = make_model(args, len(vocab)).to(self.device)
        self.opt = torch.optim.Adam(self.model.parameters(), lr=args.lr)
        self.resumed = resumed = load_start(args, self.model, self.opt, vocab, self.device, alert)
        self.start_it = resumed["iteration"] + 1 if resumed else 0
        self.prov = provenance(args, vocab)
        run.open(self.prov)
        print(f"model {param_count(self.model):,} params on {self.device}; {args.workers} workers; reward '{args.reward}' "
              f"(shaping {args.shaping}); {args.back} stake {args.stake}; {'modded' if args.mods else 'unmodded'}; "
              f"{avail:.1f} GB free; run dir {run.out}", flush=True)
        self.eval_seeds = eval_seeds(args.eval_games)
        self.nan_at = inject_at(args, "nan")

        # the run's counters; the first six go on from a resumed checkpoint
        r = resumed or {}
        self.best_eval = r.get("best_eval", -1.0)
        self.evals_since_best = r.get("evals_since_best", 0)      # --stall-evals
        self.games_total, self.wins_total = r.get("games_total", 0), r.get("wins_total", 0)
        self.critic_fit = r.get("critic_fit", 0)                  # --critic-fit: rounds in a row the critics explained the returns
        self.decisions_total = r.get("decisions_total", 0)        # training decisions (both networks): v4's shop entropy schedule
        self.it, self.strikes = self.start_it, 0
        self.t_start = self.best_time = time.time()
        self.train_hist, self.best_roll = [], -1.0
        self.rates = []                # decisions per second of play, for the throttling flag
        if resumed:
            alert(f"resumed from {args.resume} at round {self.start_it} (best eval {self.best_eval:.2f} blinds/game, "
                  f"{self.games_total:,} games and {self.wins_total:,} wins so far)")
        self.sil = SelfImitation(args, self.start_it, resumed, alert)
        run.open_games(self.start_it)
        self.seeds = SeedArms(args, self.start_it, resumed)
        self.starts = MidRunStarts(args, self.start_it, resumed)
        self.agreement = Agreement(args, run)
        self.pending = None            # --overlap: the round already sent to the workers
        # resumed runs: what's already on disk is done
        self.save_at = [g for g in sorted(int(x) for x in str(args.save_at_games).replace(" ", "").split(",") if x)
                        if not os.path.exists(run.path(f"games_{g}.pt"))]
        self.force_eval = False
        self.pins0_evaled = os.path.exists(run.path("pins0.pt"))
        self.pins0_done = self.pins0_evaled or not (args.moe and args.eval_at_pins_zero)

    # ---------------- parts of a round ----------------

    @property
    def lr(self):
        return self.opt.param_groups[0]["lr"]

    def why_stop(self):
        return self.stop_requested[0] if self.stop_requested else None

    def weights(self):
        return {k: v.detach().cpu() for k, v in self.model.state_dict().items()}

    def write_health(self, **kw):
        self.run.write_health(self.lr, **kw)

    def save(self, it, tag):
        s = self.seeds
        self.run.write_checkpoint(
            {"model": self.model.state_dict(), "opt": self.opt.state_dict(), "iteration": it, "vocab": self.vocab,
             "provenance": self.prov, "arch": arch(self.args),
             "best_eval": self.best_eval, "evals_since_best": self.evals_since_best, "games_total": self.games_total,
             "wins_total": self.wins_total, "decisions_total": self.decisions_total, "critic_fit": self.critic_fit,
             "lr": self.lr, "sil_buffer": self.sil.buffer, "retry_pools": s.pools, "arms": s.arms,
             "beaten_seeds": sorted(s.beaten), "curriculum_own": {str(a): v for a, v in self.starts.own.items()}}, tag)

    def restart_pool(self):
        self.pool.stop()
        try:
            self.pool.start()
        except WorkerFailure as e:
            raise Stop(f"workers could not restart: {e}")

    def run_round(self, seeds, mode, it):
        for attempt in (1, 2):
            try:
                return self.pool.play(self.weights(), seeds, mode, it, self.args.round_timeout, self.why_stop)
            except WorkerFailure as e:
                self.run.alert(f"workers failed in round {it} (attempt {attempt}): {str(e)[-1500:]}")
                if attempt == 2:
                    self.pool.stop()
                    raise Stop("workers failed twice in a row")
                self.restart_pool()

    def check_limits(self):
        args = self.args
        if self.stop_requested:
            raise Stop(self.stop_requested[0])
        if (time.time() - self.t_start) / 3600 > args.hours:
            raise Stop(f"time limit ({args.hours} h)")
        if args.max_games and self.games_total >= args.max_games:
            raise Stop(f"reached {self.games_total:,} training games (limit {args.max_games:,})")
        if args.max_wins and self.wins_total >= args.max_wins:
            raise Stop(f"reached {self.wins_total:,} won games (limit {args.max_wins:,})")
        if mem_available_gb() < args.min_mem_gb:
            raise Stop(f"free memory below {args.min_mem_gb} GB ({mem_available_gb():.2f} GB)")
        if disk_free_gb(self.run.out) < args.min_disk_gb:
            raise Stop(f"free disk below {args.min_disk_gb} GB")

    def evaluate(self, it):
        """Plays the eval seeds, keeps the best weights, and stops a run that fails its eval rules."""
        args, run, te = self.args, self.run, time.time()
        split = [self.eval_seeds[w::args.workers] for w in range(args.workers)]
        eps = run.keep_stuck(it, "eval", self.run_round(split, "eval", it))
        ev = summarize(eps)
        run.record(it, "eval", eps)
        self.seeds.beaten.update(e["seed"] for e in eps if e["progress"]["won"])
        ev.update(self.agreement.measure(self.model, self.device))
        print(f"[eval {it}] {json.dumps(ev)}", flush=True)
        run.write_metrics({"iteration": it, "eval": ev, "eval_seconds": round(time.time() - te, 1)})
        self.save(it, f"ckpt_{it:05d}")
        if self.force_eval:
            self.save(it, "pins0")
            run.alert(f"every MoE pin is 0 (at {self.games_total:,} games): eval {it} is the first without pins, "
                      f"{ev['blinds_mean']:.3f} blinds/game, {ev['wins']} wins; weights in pins0.pt")
            self.force_eval = False
            self.pins0_evaled = True
        score = (ev["reached"] / max(ev["games"], 1) if args.best_by == "reached" else
                 ev["wins"] / max(ev["games"], 1) + ev["blinds_mean"] / 1e4 if args.best_by == "wins" else
                 ev["blinds_mean"])
        if args.best_by == "none":
            pass
        elif score > self.best_eval:
            self.best_eval = score
            self.evals_since_best = 0
            self.save(it, "best")
        else:
            self.evals_since_best += 1
        if args.stop_sells and ev["sells_mean"] > args.stop_sells:
            raise Stop(f"eval {it} sold {ev['sells_mean']:.2f} jokers per game (--stop-sells {args.stop_sells}: "
                       f"v4's failure is back)")
        if args.stall_evals and self.evals_since_best >= args.stall_evals:
            raise Stop(f"no new best eval in {self.evals_since_best} evals (best {self.best_eval:.3f}; --stall-evals {args.stall_evals})")
        capped = [e for e in eps if e["capped"]][:20]
        if capped:
            with open(run.path("eval_capped.jsonl"), "a") as f:
                for e in capped:
                    f.write(json.dumps({"iteration": it, "seed": e["seed"], "progress": e["progress"],
                                        "last_moves": e["tail"]}) + "\n")
        run.health["last_eval"] = ev
        run.health["best_eval_blinds"] = self.best_eval
        if args.imitate_only:
            self.save(it, "latest")
            raise Stop(f"stage 1 scored: eval {it} won {ev['wins']}/{ev['games']}, {ev['blinds_mean']:.2f} "
                       f"blinds/game" + (f", agreement {ev['agreement']:.1%}" if "agreement" in ev else ""))

    def deal(self):
        """The next round: seeds per worker, the retried seeds' arms, and their pool entries as they stand now."""
        seeds, source = self.seeds.deal()
        return self.starts.add(seeds), source, self.seeds.entries(source)

    def play(self, it):
        """A round's training games, and the arms their seeds came from."""
        if self.pending is None:
            seeds, source, entries = self.deal()
            eps = self.run_round(seeds, "train", it)
        else:
            # sent last round, before the update: played with weights one update old
            ticket, seeds, source, entries = self.pending
            self.pending = None
            try:
                eps = self.pool.collect(ticket, self.args.round_timeout, self.why_stop)
            except WorkerFailure as e:
                self.run.alert(f"workers failed in overlapped round {it}: {str(e)[-1500:]}; restarting and replaying the round")
                self.restart_pool()
                eps = self.run_round(seeds, "train", it)
        return self.run.keep_stuck(it, "train", eps), source, entries

    def book(self, it, eps, source, entries):
        """Files the round's games: seeds and arms, saved games, new curriculum starts, MoE pins."""
        for e in eps:
            e["retry"] = not e.get("curriculum") and e["seed"] in source
            e["_prev_entry"] = None if e.get("curriculum") else entries.get(e["seed"])
            if e.get("curriculum"):
                e["arm"] = "curriculum"
        # curriculum games train but are in no stat, arm, retry pool or tally (v4 registration)
        self.seeds.settle(it, [e for e in eps if not e.get("curriculum")], source)
        self.run.record(it, "train", eps)
        self.starts.harvest(eps)
        if self.args.moe:
            fade_pins(self.model, self.args, eps, self.games_total)

    def send_next(self, it):
        """--overlap: sends the next round now, so the workers play while the learner updates."""
        if self.args.overlap and not self.stop_requested:
            seeds, source, entries = self.deal()
            self.pending = (self.pool.send(self.weights(), seeds, "train", it + 1), seeds, source, entries)

    def update(self, it, eps, sil):
        """The PPO update, guarded: a copy is kept, and an update that is non-finite or moves too far is undone."""
        args, model, opt = self.args, self.model, self.opt
        snap_m = {k: v.detach().clone() for k, v in model.state_dict().items()}
        snap_o = copy.deepcopy(opt.state_dict())
        args.decisions_done = self.decisions_total     # the shop's entropy schedule (v4) counts training decisions
        ev = explained_variance(eps) if args.phase_split else {}
        critic_only = it < args.critic_rounds
        if self.critic_fit < args.critic_fit:
            self.critic_fit = self.critic_fit + 1 if min(ev.values()) > 0 else 0
            critic_only = critic_only or self.critic_fit < args.critic_fit
            if self.critic_fit == args.critic_fit:
                self.run.alert(f"round {it}: the critics have explained the returns {args.critic_fit} rounds in a row "
                               + ", ".join(f"{k} {v:.2f}" for k, v in ev.items()) + "; the policy trains from now on"
                               + (f" (after round {args.critic_rounds - 1})" if critic_only else ""))
        st = ppo_update(model, opt, eps, args, self.device, sil, critic_only=critic_only)
        st.update({f"explained_{k}": v for k, v in ev.items()})
        if critic_only:
            # v6g's guard: a critic round must leave the policy exactly as it was
            from ppo import value_param
            now_sd = model.state_dict()
            changed = [k for k, v in snap_m.items() if not value_param(k) and not torch.equal(v, now_sd[k])]
            if changed:
                raise Stop(f"critic round {it} changed {len(changed)} policy weights (first: {changed[0]})")
            st["critic_only"] = 1.0
        self.decisions_total += sum(len(e["steps"]) for e in eps)
        if it in self.nan_at:
            with torch.no_grad():
                next(model.parameters()).fill_(float("nan"))
        finite = all(torch.isfinite(p).all() for p in model.parameters()) and \
            all(math.isfinite(v) for v in st.values())
        moved = st["kl_update"] if args.target_kl else abs(st["kl"])   # this update's own change
        if finite and moved <= args.max_kl:
            self.strikes = 0
            return st
        model.load_state_dict(snap_m)
        opt.load_state_dict(snap_o)
        for g in opt.param_groups:
            g["lr"] *= 0.5
        self.strikes += 1
        why = "non-finite loss or weights" if not finite else f"kl {moved:.3f} > {args.max_kl}"
        self.run.alert(f"update {it} rejected ({why}); "
                       f"reverted, learning rate now {self.lr:.2e} (strike {self.strikes}/{args.max_strikes})")
        if self.strikes >= args.max_strikes:
            raise Stop(f"{self.strikes} rejected updates in a row")
        return st

    def milestones(self, it):
        """--save-at-games checkpoints, and MoE's first eval without pins."""
        while self.save_at and self.games_total >= self.save_at[0]:
            g = self.save_at.pop(0)
            self.save(it, f"games_{g}")
            self.run.alert(f"saved games_{g}.pt at round {it}, {self.games_total:,} training games")
        if not self.pins0_done and strongest_pin(self.model) == 0:
            self.pins0_done = self.force_eval = True          # the next round starts with the eval

    def check_stall(self, blinds_mean):
        args = self.args
        self.train_hist.append(blinds_mean)
        roll = float(np.mean(self.train_hist[-10:]))
        if args.moe and strongest_pin(self.model) > 0:
            self.best_time = time.time()     # the stall clock starts once every MoE pin has faded to 0
        if len(self.train_hist) >= 10 and roll > self.best_roll + 0.05:
            self.best_roll, self.best_time = roll, time.time()
        elif not args.stall_evals and len(self.train_hist) >= 10 and (time.time() - self.best_time) / 3600 > args.stall_hours:
            raise Stop(f"training score flat for {args.stall_hours} h (best 10-round average "
                       f"{self.best_roll:.2f} blinds/game)")

    def check_speed(self, rate, ms_sim, t_update, gpu):
        """Alerts when the machine is much slower than in the run's first half hour."""
        self.rates.append((time.time() - self.t_start, rate, ms_sim, t_update))
        early = [r for r in self.rates if r[0] < 1800]
        if (time.time() - self.t_start) > 3600 and early:
            med = lambda k: sorted(r[k] for r in early)[len(early) // 2]
            if ms_sim > 1.6 * med(2):
                self.run.alert(f"sim time {ms_sim:.1f} ms per decision is over 1.6x the first half hour's "
                               f"({med(2):.1f} ms); likely CPU heat throttling")
            if t_update > 3 * med(3) and t_update > 60:
                self.run.alert(f"model update took {t_update:.0f} s, over 3x the first half hour's ({med(3):.0f} s); "
                               f"GPU memory peak {gpu.get('peak_reserved_gb', '?')} of {gpu.get('total_gb', '?')} GB reserved")

    def report(self, it, eps, source, st, sil_info, gpu, t_play, t_update):
        """Counts the round and writes it: metrics.jsonl, the log line, latest.pt, health.json."""
        args, run, arms, pools = self.args, self.run, self.seeds.arms, self.seeds.pools
        own = [e for e in eps if not e.get("curriculum")]
        s = summarize([e for e in own if not e["retry"]] or own or eps)   # the learning curve stays on fresh seeds only
        sr = summarize([e for e in eps if e["retry"]]) if source else None
        round_alloc = {a: sum(1 for e in eps if e["arm"] == a) for a in ARMS}
        self.wins_total += sum(e["progress"]["won"] for e in own)
        cur_rec = self.starts.report(eps)
        self.check_stall(s["blinds_mean"])
        decisions = sum(e["n"] for e in eps)
        ms_model = 1000 * sum(e.get("t_model", 0) for e in eps) / max(decisions, 1)   # per decision, in a worker
        ms_sim = 1000 * sum(e.get("t_sim", 0) for e in eps) / max(decisions, 1)
        # Decisions per second of the whole round (wait for games + update). With overlap the workers
        # play during the previous update, so the wait alone can be ~0 s and gave rates like 77,000/s.
        rate = decisions / max(t_play + t_update, 1e-6)
        self.check_speed(rate, ms_sim, t_update, gpu)
        if st["entropy"] < 0.05:
            run.alert(f"policy entropy {st['entropy']:.3f}: the policy has become nearly deterministic")
        rec = {**(pin_metrics(self.model) if args.moe else {}),
               "iteration": it, "train": s, "ppo": st, "wins_total": self.wins_total, "play_seconds": round(t_play, 1),
               "update_seconds": round(t_update, 1), "gpu_memory": gpu, "games_per_hour": round(len(eps) / (t_play + t_update) * 3600),
               "decisions_per_second": round(rate, 1), "games_total": self.games_total, "decisions_total": self.decisions_total,
               "hours": round((time.time() - self.t_start) / 3600, 3), "sil": sil_info, "saved": dict(run.saved),
               "ms_model": round(ms_model, 2), "ms_sim": round(ms_sim, 2),
               "retry": sr, "alloc": round_alloc, "arms": {a: dict(v) for a, v in arms.items()},
               "pools": {a: len(v) for a, v in pools.items()}, "beaten_seeds": len(self.seeds.beaten),
               **({"curriculum": cur_rec} if cur_rec else {})}
        run.write_metrics(rec)
        print(round_line(rec, eps), flush=True)
        self.save(it, "latest")
        self.write_health(iteration=it, hours=rec["hours"], games_total=self.games_total, wins_total=self.wins_total, last_train=s,
                          decisions_per_second=rec["decisions_per_second"], saved=dict(run.saved), sil=sil_info,
                          last_retry=sr, alloc=round_alloc, arms=rec["arms"], pools=rec["pools"], beaten_seeds=rec["beaten_seeds"])

    # ---------------- the run ----------------

    def round(self, it):
        args = self.args
        self.check_limits()
        if it % args.eval_every == 0 or self.force_eval:
            self.evaluate(it)
        t0 = time.time()
        eps, source, entries = self.play(it)
        t1 = time.time()
        self.book(it, eps, source, entries)
        sil, sil_info = self.sil.sample(it, self.run_round)
        self.sil.add(it, eps)        # after sampling: this round's games are already in the PPO batch
        self.send_next(it)
        st = self.update(it, eps, sil)
        gpu = gpu_report(self.device)
        t2 = time.time()
        self.games_total += len(eps)
        self.milestones(it)
        stop_pins0 = args.moe and args.stop_after_pins0 and self.pins0_evaled and not self.save_at
        self.report(it, eps, source, st, sil_info, gpu, t1 - t0, t2 - t1)
        if stop_pins0:
            raise Stop(f"every pin at 0: the pins-zero eval is done (pins0.pt) and the checkpoints are saved "
                       f"(--stop-after-pins0), at {self.games_total:,} games")

    def train(self):
        reason = "finished"
        try:
            if self.args.imitate and self.resumed is None:
                imitate(self)
            if self.args.bc and self.resumed is None:
                clone(self)
            for self.it in range(self.start_it, self.args.iterations):
                self.round(self.it)
        except Stop as e:
            reason = str(e)
        except Exception:
            reason = "crashed: " + traceback.format_exc()[-1500:]
        finally:
            try:
                self.save(self.it, "final")
            except Exception as e:
                reason += f" (final save failed: {e})"
            self.run.alert(f"stopped: {reason}")
            self.write_health(status=f"stopped: {reason}", iteration=self.it)
            self.pool.stop()
            print("done", flush=True)


def round_line(rec, eps):
    """One round as a line of train.log. tools/watch.ps1 and the run pages read these."""
    s, st, sr, sil, cur, saved = rec["train"], rec["ppo"], rec["retry"], rec["sil"], rec.get("curriculum"), rec["saved"]
    ent_txt = (f" (table {st['entropy_table']:.2f}, shop {st['entropy_shop']:.2f} at coef {st['ent_coef_shop']:.4f})"
               if "entropy_shop" in st else "")
    early = f" (stopped early at {st['minibatches']} minibatches)" if st.get("early_stop") else ""
    won = [f"{e['seed']} #{e['attempt']}" for e in eps if e["progress"]["won"] and e.get("attempt")]
    return (f"[it {rec['iteration']}] blinds {s['blinds_mean']:.2f} wins {s['wins']}/{s['games']} (total {rec['wins_total']:,}) "
            f"near wins {s['near_wins']} (reached the final boss {s['final_boss']}) ante {s['final_ante']} "
            + (f"boxes {s['boxes']} {s['boxes_by_kind']} " if "boxes" in s else "")
            + ("critic only " if st.get("critic_only") else "")
            + (f"explained table {st['explained_table']:.2f} shop {st['explained_shop']:.2f} " if "explained_table" in st else "")
            + f"ent {st['entropy']:.2f}{ent_txt} kl {st['kl']:.4f} moved {st.get('kl_update', 0):.4f}{early} | {rec['games_per_hour']} games/h "
            f"{rec['decisions_per_second']:.0f} dec/s (play {rec['play_seconds']}s, update {rec['update_seconds']}s; "
            f"per decision: model {rec['ms_model']:.1f} ms, sim {rec['ms_sim']:.1f} ms)"
            + (f" | sil buffer {sil['buffer']} ({sil['buffer_wins']} wins, min return {sil['buffer_min_return']:.0f}) "
               f"pos {st.get('sil_pos', 0):.2f}" if sil else "")
            + (f" | retry {sr['games']} games ante {sr['final_ante']} wins {sr['wins']}" if sr else "")
            + (" | won on attempt " + ", ".join(won) if won else "")
            + " | alloc " + " ".join(f"{a[0] if a == 'fresh' else a}:{rec['alloc'][a]}" for a in ARMS if rec["alloc"][a])
            + f" | waiting {sum(rec['pools'].values())} beaten seeds {rec['beaten_seeds']}"
            + (f" | curriculum {cur['games']} games (replay {cur['replay_share_of_play']:.0%} of play)" if cur else "")
            + f" | saved {saved['games']:,} games, {saved['wins_verified']}/{saved['wins']} wins verified")


def main():
    Trainer(build_parser().parse_args()).train()


if __name__ == "__main__":
    main()
