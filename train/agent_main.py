"""chud's bot as a C+++ judge agent (docs/cplus3-judge.md; docs/hypotheses-cplusplus.md, 2026-12-25, the cplus3-judge task).

The judge (tools/cplus3_judge.py) starts this in its sandbox and speaks JSON lines on its stdin and stdout. The bot is the same code as
tools/play_save.py: add7 (and v7xs-jokerless or other --challenge-weights), priced, the lock programs, FeatCheck, the searches, the C+++ order of
train/savelist.py, at the same temperature and with the same view samples. Only the Sim under it is different: RemoteSim, a stand-in whose every
read goes through the protocol. The real game is read only from the judge's decision message (the player view and the legal moves); a decision's
worlds and every search copy are copies the judge deals from the view (H.deal) and serves; the profile between runs comes from the judge's menu reads.
A read with no protocol form raises FairPlay: there is no side channel, and none is to be added.

    python3 train/agent_main.py --weights <add7 best.pt> [--challenge-weights c_jokerless_1=<weights>] [--priced] [--temp 0] [play_save's flags]

The agent's own randomness is named by --name (default the attempt's name the judge gives), the run's number and the decision count, as play_save
names it by the save's file name; never by the seed, which the agent never gets.
"""
import argparse
import json
import os
import random
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, "train"), os.path.join(ROOT, "harness"), os.path.join(ROOT, "tools")]

import numpy as np  # noqa: E402

import cplus3log  # noqa: E402

PROTOCOL = 1
AGENT = {"name": "balatro-headless add7 (train/agent_main.py)", "link": "https://github.com/bapbapbapbap/balatro-headless"}
FIELDS = ("game_won", "endless_entered")
ENV_READS = ("discovered_keys", "progress_record", "locked_keys", "save_options", "decks_due", "challenge_ids", "deck_keys", "joker_keys",
             "collection_keys")


class FairPlay(RuntimeError):
    """The bot asked for something the protocol doesn't give: a read of the real game outside the view, or a write to the game."""


# ---------------- the line link ----------------

class Link:
    """JSON lines on the descriptors the judge holds. Strictly one answer per request, so after a fork (train/rehearse.py in_a_copy) the copy of this
    process can speak on the same descriptors while the parent waits."""

    def __init__(self, fd_in, fd_out):
        self.fd_in, self.fd_out, self.buf = fd_in, fd_out, b""

    def send(self, msg):
        data = (json.dumps(msg, separators=(",", ":")) + "\n").encode()
        while data:
            data = data[os.write(self.fd_out, data):]

    def recv(self):
        while b"\n" not in self.buf:
            chunk = os.read(self.fd_in, 1 << 20)
            if not chunk:
                raise SystemExit("the judge closed the link")
            self.buf += chunk
        line, self.buf = self.buf.split(b"\n", 1)
        if self.buf:
            raise RuntimeError("the judge sent two messages for one request")
        msg = json.loads(line)
        if msg.get("type") == "error":
            raise RuntimeError(f"the judge refused: {msg.get('error')}")
        return msg

    def ask(self, msg):
        self.send(msg)
        return self.recv()


class Obj:
    """A table from the judge (a card definition, the view's memory) read like the runtime's: attributes and items, nil (None) for what it lacks."""

    def __init__(self, d):
        self.__dict__["_d"] = d

    def __getattr__(self, k):
        v = self._d.get(k)
        return Obj(v) if isinstance(v, dict) else v

    def __getitem__(self, k):
        return self.__getattr__(k)

    def items(self):
        return self._d.items()

    def values(self):
        return self._d.values()

    def get(self, k, default=None):
        return self._d.get(k, default)

    def __bool__(self):
        return True


# ---------------- the Sim, through the protocol ----------------

class RemoteH:
    def __init__(self, sim):
        self.__dict__["_sim"] = sim

    def __getattr__(self, name):
        sim = self._sim
        if name == "deal":
            return sim.deal
        if name == "undeal":
            return sim.undeal
        if name == "dealt":
            return bool(sim.copies)
        if name in FIELDS:
            return sim.field(name)
        if name == "view_mem":
            return sim.view_mem()
        if name.startswith("__"):
            raise AttributeError(name)
        return lambda *args: sim.call(name, args)

    def __getitem__(self, name):
        return getattr(self, name)

    def __setattr__(self, name, value):
        if name == "_phi_cache":            # Sim.reset's cache: the judge's copies keep their own
            return
        raise FairPlay(f"H.{name} = ...: the agent doesn't write to the game")


class RemoteEnv:
    def __init__(self, sim):
        self.__dict__["_sim"] = sim
        self.__dict__["endless"] = False
        self.__dict__["continue_next"] = False

    def __getattr__(self, name):
        if name in ENV_READS:
            return lambda: self._sim.call("env." + name, ())
        raise FairPlay(f"env.{name}: no protocol form (the menu, reopen and the run's moves are messages to the judge)")

    def __setattr__(self, name, value):
        if name in ("endless", "continue_next"):       # saves.set_moves: sent with the start of the run
            self.__dict__[name] = value
            return
        raise FairPlay(f"env.{name} = ...: the agent doesn't write to the game")


class RemoteSim:
    """What the bot's code uses of train/sim.py Sim, served by the judge."""

    def __init__(self, link, ready):
        self.link = link
        s = ready["settings"]
        self.vocab, self.act_width = list(ready["vocab"]), int(ready["act_width"])
        self.enc, self.mode = s["enc"], s["actions"]
        self.offer_values, self.play_values, self.growth = s["offer_values"], s["play_values"], s["growth"]
        self.phi_loaded, self.build_phi = bool(self.offer_values or self.play_values), False
        self.sticker_input, self.lists, self.win_boxes, self.has_list, self.unlock_set = s["sticker_input"], None, None, False, None
        self.fair, self.compare, self.mismatches = True, False, []
        self.env, self.H = RemoteEnv(self), RemoteH(self)
        self.copies = []            # the copies this process has dealt and not put back, bottom first (H.deal / H.undeal)
        self.where = "menu"         # "menu" between runs, "run" in one
        self.msg = None             # the judge's last message in the run: decision, win or run_end
        self.steps, self.route, self.desc, self._prog = 0, [], [], {}
        self.stake = self.challenge = None
        self.pending = None         # a move named in a dealt world with something face down: the judge plays it by Decision.close's rule

    # -- reads --
    def read(self, where, fn, args=()):
        return self.link.ask({"read": {"id": where, "fn": fn, "args": list(args)}})["value"]

    def call(self, name, args):
        if self.copies:
            v = self.read(self.copies[-1], name, args)
        elif self.where == "menu":
            v = self.read("menu", name, args)
        else:
            v = self.real(name, args)
        return Obj(v) if name == "view_center" and isinstance(v, dict) else v      # a card definition, read like the runtime's table

    def real(self, name, args):
        """A read of the real game in a run: only what the decision message holds."""
        view = self.msg["view"]
        if name == "view_hidden":
            return view["hidden"]
        if name == "state_name":
            return view["observe"]["state"]
        if name == "view_jokers":
            return " ".join(j.get("key") or "?" for j in view["observe"].get("jokers") or [])
        raise FairPlay(f"H.{name}(): a read of the real game outside the player view (no protocol form)")

    def field(self, name):
        if self.copies:
            return self.read(self.copies[-1], name)
        if self.where == "run":
            if name == "game_won":
                return self.msg["type"] == "win" or bool(self.msg.get("progress", {}).get("won"))
            if name == "endless_entered":
                return bool(self.msg.get("progress", {}).get("endless_entered", False)) or self.went_endless
        raise FairPlay(f"H.{name}: no protocol form here")

    def view_mem(self):
        if self.copies:
            return Obj(self.read(self.copies[-1], "view_mem"))
        return Obj(self.msg["view"]["memory"])

    # -- copies --
    def deal(self, name):
        rep = self.link.ask({"copy": {"of": self.copies[-1] if self.copies else 0, "name": str(name)}})
        self.copies.append(rep["id"])

    def undeal(self):
        self.link.ask({"drop": self.copies.pop()})

    def observe(self):
        if not self.copies:
            raise FairPlay("an observation of the real game: play reads only a world dealt from the player view")
        v = self.read(self.copies[-1], "observe")
        w = self.act_width + int(self.offer_values) + 2 * int(self.play_values)
        return {"kind": np.array(v["kind"], dtype=np.int8), "vocab": np.array(v["vocab"], dtype=np.int16),
                "feat": np.array(v["feat"], dtype=np.float16), "act": np.array(v["act"], dtype=np.int16).reshape(-1, w)}

    # -- the run --
    def on_message(self, msg):
        if msg.get("type") not in ("decision", "win", "run_end"):
            raise RuntimeError(f"in a run, the judge sent {msg.get('type')}")
        self.msg = msg

    def begin(self, first):
        """The run the judge has started: its first decision message."""
        self.where, self.went_endless, self.pending = "run", False, None
        self.on_message(first)

    def reset(self, seed, back, stake, challenge=None):
        """The judge started the run (the seed argument is play_games's made-up name, never used)."""
        assert self.where == "run" and self.msg["type"] == "decision" and not self.copies
        self.stake, self.challenge = stake, challenge
        self.steps, self.route, self.desc = 0, [], []
        self._prog = dict(self.msg["progress"])
        return None

    def real_bases(self):
        """The base forms (harness texts, train/rollout.py base) of the moves the judge offers in this decision: the player's list, which
        Decision.open masks the dealt world's moves by."""
        import rollout
        return {rollout.base(h) for m in self.msg["moves"] for h in cplus3log.to_harness(m)}

    def choose_real(self, text, hidden):
        """Decision.close's mapping, made by the judge: the index the step below plays."""
        moves = self.msg["moves"]
        plain = cplus3log.to_plain(text)
        if hidden:
            self.pending = plain
            return -1
        if plain not in moves:
            raise RuntimeError(f"fair play: move {text} of the dealt world isn't offered in the real game")
        return moves.index(plain)

    def step(self, index):
        prev = dict(self._prog)
        if self.copies:
            rep = self.link.ask({"step": {"id": self.copies[-1], "index": int(index)}})
            self.steps += 1
            self._prog = rep["progress"]
            return prev, dict(self._prog), bool(rep["done"])
        if self.msg["type"] != "decision":
            raise RuntimeError("a move with no decision pending")
        move = self.pending if index == -1 else self.msg["moves"][index]
        self.pending = None
        self.route.append(int(index))
        self.desc.append(move)
        self.steps += 1
        self.on_message(self.link.ask({"move": move}))
        self._prog = dict(self.msg["progress"])
        return prev, dict(self._prog), self.msg["type"] != "decision"

    def go_endless(self):
        if self.msg["type"] != "win":
            raise RuntimeError("Endless Mode is pressed at the win screen")
        self.went_endless = True
        self.on_message(self.link.ask({"endless": True}))
        self._prog = dict(self.msg["progress"])

    def finish(self, cut):
        """Ends the run with the judge as the bot left it; returns the run_end message."""
        while self.copies:
            self.undeal()
        if self.msg["type"] == "decision":
            self.on_message(self.link.ask({"abandon": cut or "abandoned"}))
        elif self.msg["type"] == "win":
            self.on_message(self.link.ask({"endless": False}))
        self.where = "menu"
        return self.msg

    @property
    def progress(self):
        return dict(self._prog)

    def final_hash(self):
        return None


SIM = None


def patch_for_remote():
    """Two of the bot's helpers, for a Sim served by the judge: the decision's close names the move for the judge to play by the same rule, and a
    copy of this process puts back every copy it dealt before it ends."""
    import rehearse
    import rollout
    close = rollout.Decision.close

    def remote_close(self, a):
        if not isinstance(self.sim, RemoteSim):
            return close(self, a)
        H = self.sim.H
        text = str(H.action_desc(a + 1)) if a is not None else None
        H.undeal()
        if text is None:
            return None
        return self.sim.choose_real(text, self.hidden)
    rollout.Decision.close = remote_close

    in_a_copy = rehearse.in_a_copy

    def remote_in_a_copy(fn):
        def wrapped():
            depth = len(SIM.copies)
            try:
                return fn()
            finally:
                while len(SIM.copies) > depth:
                    SIM.undeal()
        return in_a_copy(wrapped)
    rehearse.in_a_copy = remote_in_a_copy


# ---------------- the bot ----------------

def settings_of(cfg):
    return {"actions": cfg["actions"], "enc": cfg["enc"], "offer_values": bool(cfg.get("offer_values")), "play_values": bool(cfg.get("play_values")),
            "growth": cfg.get("growth"), "sticker_input": bool(cfg.get("sticker_input"))}


def load(a, sim, others):
    """play_save.load's model and settings, on the judge's vocabulary."""
    from argparse import Namespace
    from model import make_model, warm_start_state
    from play_save import checkpoint
    ck = checkpoint(a.weights)
    cfg = dict(ck["provenance"]["config"])
    cfg["sticker_input"] = any(checkpoint(p)["provenance"]["config"].get("sticker_input") for p in others) or bool(cfg.get("sticker_input"))
    cfg.update(src=None, verify_wins=False, save_games="none", eval_temp=a.temp, survive=0, shun_stickers=0, no_skip=0, backs=[], stakes=[],
               challenges=[], stuck_ends=True, unlock_profile=None, lists=None, win_boxes=None)
    args = Namespace(**cfg)
    if list(sim.vocab) != list(ck["vocab"]):
        raise SystemExit(f"{a.weights}: checkpoint vocabulary differs from the judge's game")
    model = make_model(args, len(sim.vocab))
    model.load_state_dict(warm_start_state(ck["model"], model.state_dict()))
    model.eval()
    return args, model, ck.get("iteration", 0)


def restore(played, pick):
    """The runs the judge has no note for (the run a stopped judge was in) get the step and round of the order (docs/hypotheses-cplusplus.md,
    2026-12-29, the turns-in-games task), so a resumed attempt counts its turns as an unbroken one: what a later note's "restored" says, else
    pick(the runs before it) on the profile as it stands. That is the unbroken attempt's unless the run changed what the order reads (the protocol
    gives the agent nothing else about it). Returns {run: [step, round]} of each run so given, to send back in the next run's note."""
    told = {}
    for r in played:
        told.update(r.get("restored") or {})
    out = {}
    for i, r in enumerate(played):
        if r.get("phase") is not None:
            continue
        got = told.get(str(r["run"]))
        if got is None:
            nxt, _, note = pick(played[:i])
            got = [nxt.step, note] if nxt else None
        if got:
            r["phase"], r["round"] = got
            out[str(r["run"])] = list(got)
    return out


def main():
    global SIM
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--weights", required=True)
    ap.add_argument("--name", default="", help="names the agent's own randomness (default: the attempt's name)")
    ap.add_argument("--temp", type=float, default=0.0)
    ap.add_argument("--to-cplus", action="store_true")
    ap.add_argument("--endless", action="store_true")
    ap.add_argument("--finish-weights", default="")
    ap.add_argument("--rehearse", action="store_true")
    ap.add_argument("--last-shop", action="store_true")
    ap.add_argument("--win-counts", action="store_true")
    ap.add_argument("--priced", action="store_true")
    ap.add_argument("--feats", action="store_true")
    ap.add_argument("--boss-sells", action="store_true")
    ap.add_argument("--challenge-weights", action="append", default=[], metavar="CHALLENGE=WEIGHTS")
    ap.add_argument("--challenge-temp", action="append", default=[], metavar="CHALLENGE=T")
    ap.add_argument("--challenge-search", action="append", default=[], metavar="CHALLENGE")
    ap.add_argument("--view-samples", type=int, default=0, help="default play_save's VIEW_SAMPLES")
    a = ap.parse_args()

    # the protocol owns stdin and stdout; anything the bot prints goes to stderr (the judge's agent.log)
    link = Link(os.dup(0), os.dup(1))
    os.dup2(2, 1)
    sys.stdout = sys.stderr

    import torch
    torch.set_num_threads(1)
    import counts  # noqa: F401
    import goals
    import play_save as ps
    import savelist
    from play_save import GOLD
    from rewards import REWARDS
    from rollout import play_games
    from shop_search import ShopSearch
    from unlock_search import BossSells, Chain, FeatCheck
    patch_for_remote()
    a.gold_steer = False            # the judge deals every seed (Gold's steer included); the agent never sees one
    if a.priced:
        import priced
        priced.prices()

    hello = link.recv()
    if hello.get("type") != "hello" or hello.get("protocol") != PROTOCOL:
        raise SystemExit(f"not a protocol {PROTOCOL} judge: {hello}")
    name = a.name or hello["attempt"]
    others = [s.split("=", 1)[1] for s in a.challenge_weights] + [p for p in [a.finish_weights] if p]
    ck_cfg = dict(ps.checkpoint(a.weights)["provenance"]["config"])
    ck_cfg["sticker_input"] = any(ps.checkpoint(p)["provenance"]["config"].get("sticker_input") for p in others) or bool(ck_cfg.get("sticker_input"))
    link.send({"protocol": PROTOCOL, "agent": AGENT, "settings": settings_of(ck_cfg)})
    ready = link.recv()
    if ready.get("type") != "ready":
        raise SystemExit(f"expected ready, got {ready.get('type')}")
    SIM = sim = RemoteSim(link, ready)
    args, model, it = load(a, sim, others)
    args.fair, args.view_samples = True, a.view_samples or ps.VIEW_SAMPLES
    temps = ps.challenge_temps(a.challenge_temp)
    main_weights = os.path.abspath(a.weights), ps.frozen(model)
    finish = (os.path.abspath(a.finish_weights), ps.challenge_state(a, a.finish_weights, args, sim, model)) if a.finish_weights else main_weights
    by_challenge = {}
    for spec in a.challenge_weights:
        ch, path = spec.split("=", 1)
        by_challenge[ch] = (os.path.abspath(path), ps.challenge_state(a, path, args, sim, model))
    reads = {w: bool(ps.checkpoint(w)["provenance"]["config"].get("sticker_input")) for w in {main_weights[0], finish[0]}}
    played = [r or {"run": i + 1, "back": None, "stake": 0, "challenge": None, "progress": {"won": False}, "round": None, "phase": None,
                    "seconds": 0.0, "goal": None} for i, r in enumerate(ready.get("notes") or [])]
    need, step, restored = lambda: savelist.left(sim, "joker"), None, None
    print(f"agent: {len(played)} runs already played; name {name}", file=sys.stderr, flush=True)

    while True:
        msg = link.recv()
        if msg.get("type") == "done":
            print(f"agent: the judge says done: {msg.get('why')}", file=sys.stderr, flush=True)
            return
        if msg.get("type") != "menu":
            raise SystemExit(f"expected the menu, got {msg.get('type')}")
        sim.where = "menu"
        if restored is None:                # the first menu: the profile can be read now
            restored = restore(played, lambda runs: ps.pick(sim, runs))
            if restored:
                print(f"agent: runs with no note given their step and round: {restored}", file=sys.stderr, flush=True)
        if a.to_cplus and not savelist.left(sim, "deck"):
            link.send({"stop": "Completionist+ (--to-cplus)"})
            continue
        nxt, reopen, note = ps.pick(sim, played)
        if nxt is None:
            link.send({"stop": note})
            continue
        step = nxt.step
        if reopen:
            link.ask({"reopen": True})
        challenge, program = nxt.challenge, nxt.program
        args.back, args.stake = nxt.back, nxt.stake
        args.challenges, args.challenge_share = [challenge] if challenge else [], 1.0
        cont = bool(program and program.save_continue)
        weights, run_state = by_challenge.get(challenge) or (finish if step in savelist.FINISH else main_weights)
        boss = ps.last_boss(a, need) if nxt.stake == GOLD and not program else None
        search = ShopSearch() if challenge in a.challenge_search else None
        own = ps.watched(goals.Runner(program), lambda: sim.H.view_center(program.goal).unlocked) if program else \
            goals.Collect() if step == "collection" else None
        if own is None and nxt.stake == GOLD and not reads[weights]:
            own = ps.sticker_pay(a, sim, nxt.back)
        parts = [FeatCheck() if a.feats else None, search, own, boss, BossSells(need) if boss and a.boss_sells else None]
        args.chooser = Chain(parts) if any(parts) else None
        args.eval_temp = ps.run_temp(challenge, temps, a.temp)
        args.agent_run = f"{name}-{len(played) + 1}"
        start = {"challenge": challenge} if challenge else {"deck": nxt.back, "stake": nxt.stake}
        sim.begin(link.ask({"start": start, "endless": bool(a.endless), "continue": cont}))
        t0, cut, ep = time.time(), None, {}
        try:
            ep = play_games(sim, model, REWARDS[args.reward], random.Random(0), args, 0, (run_state, [None], "eval", it, 0), set())[0]
            cut = "dead end" if ep["progress"].get("dead_end") else ("stuck" if ep.get("stuck") else "step cap") if ep["capped"] else None
        except goals.GiveUp:
            cut = "given up at the deal"
        except ps.Opened:
            cut = "its lock opened"
        end = sim.finish(cut)
        r = {"run": len(played) + 1, "back": nxt.back, "stake": nxt.stake, "challenge": challenge, "progress": end["progress"], "round": note,
             "phase": step, "goal": program.goal if program else None, "seconds": round(time.time() - t0, 1), "reopen_before": reopen,
             "abandoned": cut, "view_stats": ep.get("view")}
        if restored:                        # kept in the judge's notes, so a later restart reads it (restore)
            r["restored"] = restored
        if args.chooser:
            r["search"] = {k: v for k, v in args.chooser.log.items() if v and not (boss and k == boss.name)}
        link.send({"notes": r})
        played.append(r)


if __name__ == "__main__":
    main()
