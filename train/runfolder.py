"""A run's folder and everything written to it: alerts, health.json, metrics.jsonl, checkpoints, saved games, wins, stuck
games. Also where they go when the main drive fills up (--spill-dir) and the second copy of the wins (--mirror-dir)."""
import gzip
import json
import os
import time

import torch

from pool import Stop, disk_free_gb, mem_available_gb


class RunFolder:
    def __init__(self, args, out):
        self.args, self.out = args, out
        os.makedirs(out, exist_ok=True)
        self.alerts, self.drive_note = [], {}
        self.health = {"status": "running", "started": time.strftime("%Y-%m-%d %H:%M:%S")}
        self.saved = {"games": 0, "wins": 0, "wins_verified": 0}
        self.metrics, self.prov = None, None

    def path(self, name):
        return os.path.join(self.out, name)

    def alert(self, msg):
        line = f"ALERT {time.strftime('%Y-%m-%d %H:%M:%S')} {msg}"
        self.alerts.append(line)
        del self.alerts[:-30]
        print(line, flush=True)

    def open(self, prov):
        """Records what the run is played on, and opens its metrics."""
        self.prov = prov
        json.dump(prov, open(self.path("provenance.json"), "w"), indent=2)
        self.metrics = open(self.path("metrics.jsonl"), "a")

    def write_metrics(self, rec):
        self.metrics.write(json.dumps(rec) + "\n")
        self.metrics.flush()

    def write_health(self, lr, **kw):
        self.health.update(kw, alerts=self.alerts[-10:], mem_available_gb=round(mem_available_gb(), 2),
                           disk_free_gb=round(disk_free_gb(self.out), 1), lr=lr,
                           updated=time.strftime("%Y-%m-%d %H:%M:%S"))
        tmp = self.path(".health.json.tmp")
        json.dump(self.health, open(tmp, "w"), indent=2)
        os.replace(tmp, self.path("health.json"))

    # ---------------- drives ----------------

    def usable(self, d):
        try:
            os.makedirs(d, exist_ok=True)
            t = os.path.join(d, f".write_test_{os.getpid()}")      # per process: two runs may check at once
            open(t, "w").write("ok"); os.remove(t)
            return True
        except OSError:
            return False

    def spilling(self):
        """True when the main drive is low and the spill drive is writable."""
        args = self.args
        if not args.spill_dir or disk_free_gb(self.out) >= args.spill_at_gb:
            return False
        ok = self.usable(args.spill_dir)
        if self.drive_note.get("spill") != ok:
            self.drive_note["spill"] = ok
            self.alert(f"main drive under {args.spill_at_gb} GB free; " + (f"writing games and checkpoints to {args.spill_dir}"
                       if ok else f"spill drive {args.spill_dir} not writable, staying on the main drive"))
        return ok

    def mirror_win(self, line, name="wins.jsonl"):
        args = self.args
        if not args.mirror_dir:
            return
        try:
            os.makedirs(args.mirror_dir, exist_ok=True)
            with open(os.path.join(args.mirror_dir, name), "a") as f:
                f.write(line)
            if self.drive_note.get("mirror") is False:
                self.alert(f"mirror {args.mirror_dir} writable again")
            self.drive_note["mirror"] = True
        except OSError as ex:
            if self.drive_note.get("mirror") is not False:
                self.alert(f"couldn't copy a win to {args.mirror_dir} ({ex}); the main copy is saved")
            self.drive_note["mirror"] = False

    # ---------------- checkpoints and games ----------------

    def write_checkpoint(self, ck, tag):
        d = self.out
        if tag.startswith("ckpt_") and self.spilling():
            d = os.path.join(self.args.spill_dir, "runs", self.args.run)
            os.makedirs(d, exist_ok=True)
        tmp = os.path.join(d, f".{tag}.pt.tmp")
        torch.save(ck, tmp)
        os.replace(tmp, os.path.join(d, f"{tag}.pt"))      # never leaves a half-written file

    def open_games(self, start_it):
        """The folder of saved games, with what every game from this launch on was played on (meta.jsonl)."""
        args = self.args
        if args.save_games != "none":
            os.makedirs(self.path("games"), exist_ok=True)
            with open(os.path.join(self.path("games"), "meta.jsonl"), "a") as f:
                f.write(json.dumps({"from_iteration": start_it, "started": time.strftime("%Y-%m-%d %H:%M:%S"),
                                    "back": args.back, "stake": args.stake, "backs": args.backs, "stakes": args.stakes,
                                    "challenges": args.challenges, "challenge_share": args.challenge_share,
                                    "mode": args.actions, "enc": args.enc,
                                    "profile": "unlocked", "fast": True, "provenance": self.prov}) + "\n")
        if args.mirror_dir:
            self.alert(f"wins also copied to {args.mirror_dir}" if self.usable(args.mirror_dir)
                       else f"mirror {args.mirror_dir} not writable now; wins stay on the main drive until it is")

    def game_record(self, it, mode, e):
        args = self.args
        return {"iteration": it, "mode": mode, "seed": e["seed"], "back": e["back"], "stake": e["stake"],
                **({"challenge": e["challenge"]} if e.get("challenge") else {}),
                **({"jokers_held": e["jokers_held"]} if e.get("jokers_held") is not None else {}),
                "found_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                "n": e["n"], "capped": e["capped"], "return": e["return"], "progress": e["progress"],
                "verified": e["verified"], "final": e["final"], "acts": e["acts"], "desc": e["desc"],
                "retry": e.get("retry", False), "arm": e.get("arm"), "attempt": e.get("attempt"), "actions": args.actions, "enc": args.enc,
                **({"curriculum": e["curriculum"]} if e.get("curriculum") else {}),
                **({"moe": e.get("moe")} if args.moe else {}),
                **({"stop_ante": args.stop_ante, "reached": e.get("reached", False)} if args.stop_ante else {}),
                **({"pin_hand": args.pin_hand, "pin_rate": args.pin_rate, "pin": e.get("pin")} if args.pin_hand else {})}

    def append(self, name, rec):
        """Adds one game to wins.jsonl or a file like it. Returns the line."""
        # win_check 2: won by the game's own test (G.GAME.won and not GAME_OVER, sim.py);
        # wins saved before 2026-11-03 lack it and are replayed again before publishing.
        line = json.dumps(rec | {"commit": self.prov["commit"][:12], "win_check": 2}) + "\n"
        with open(self.path(name), "a") as f:
            f.write(line)
        return line

    def record(self, it, mode, eps):
        """Writes each game exactly. Wins also go to wins.jsonl, flagged if they didn't replay."""
        args, saved = self.args, self.saved
        if args.save_games == "none":
            return
        keep = [e for e in eps if args.save_games == "all" or e["progress"]["won"] or e["progress"].get("near_win")]
        recs = [self.game_record(it, mode, e) for e in keep]
        if recs:
            gd = os.path.join(args.spill_dir, "runs", args.run, "games") if self.spilling() else self.path("games")
            os.makedirs(gd, exist_ok=True)
            path = os.path.join(gd, f"r{it:05d}_{mode}.jsonl.gz")
            tmp = path + ".tmp"
            with gzip.open(tmp, "wt") as f:
                for r in recs:
                    f.write(json.dumps(r) + "\n")
            os.replace(tmp, path)
            saved["games"] += len(recs)
        for r in recs:
            if r.get("curriculum"):
                # a curriculum game began on another game's moves: never a win of this run's (v4 registration);
                # its wins are kept apart, replayed from the seed like any other
                if r["progress"]["won"]:
                    self.mirror_win(self.append("curriculum_wins.jsonl", r), "curriculum_wins.jsonl")
                    saved["curriculum_wins"] = saved.get("curriculum_wins", 0) + 1
            elif r["progress"]["won"]:
                self.mirror_win(self.append("wins.jsonl", r))
                saved["wins"] += 1
                if r["verified"]:
                    saved["wins_verified"] += 1
                else:
                    self.alert(f"won game (seed {r['seed']}, round {it}) did NOT replay exactly; saved, flagged unverified")
            elif r["progress"].get("near_win"):
                # Near wins (reached the ante-8 boss, lost it) are kept like wins, in near_wins.jsonl.
                self.append("near_wins.jsonl", r)
                saved["near_wins"] = saved.get("near_wins", 0) + 1

    def keep_stuck(self, it, mode, eps):
        """Games the harness offered no move in (rollout.py): each is written to stuck.jsonl with its route and the
        game's state. A training game is dropped, since its ending isn't the game's; an eval game stays, as not won.
        Also alerts on a worker's retry after a Lua error (rollout.play_round).
        Returns the games to go on with. Stops the run if a quarter of a round is stuck: that isn't the rare fault."""
        args = self.args
        for e in eps:
            fault = e.pop("fault", None)
            if fault:
                self.alert(f"a worker got a Lua error in round {it} ({mode}) and played its games again, whole this time: "
                           + fault[-1200:])
        bad = [e for e in eps if e.get("stuck")]
        if not bad:
            return eps
        with open(self.path("stuck.jsonl"), "a") as f:
            for e in bad:
                f.write(json.dumps(e["stuck"] | {"commit": self.prov["commit"][:12], "actions": args.actions, "enc": args.enc,
                                                 "unlock_profile": args.unlock_profile}) + "\n")
        self.alert(f"{len(bad)} {mode} game(s) in round {it} had no legal move (kept in stuck.jsonl): "
                   + ", ".join(f"{e['seed']} {e['back']} in {e['stuck']['state'].get('state')}" for e in bad[:5]))
        if len(bad) * 4 >= len(eps):
            raise Stop(f"{len(bad)} of {len(eps)} {mode} games in round {it} had no legal move")
        return [e for e in eps if not e.get("stuck")] if mode == "train" else eps
