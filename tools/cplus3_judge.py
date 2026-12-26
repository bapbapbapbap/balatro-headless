"""The C+++ judge (docs/cplus3-judge.md; docs/hypotheses-cplusplus.md, 2026-12-25, the cplus3-judge task; the design is Claude's, reviewed by chud).

The judge owns the game. It starts a fresh profile, draws every seed from its own entropy, counts every run and every sim step (search copies
included), times the wall hours and writes the attempt's C+++ log (docs/cplus3-log.md). The agent is another process, started in a sandbox
(tools/sandbox.py), that speaks JSON lines on its stdin and stdout: it gets the player view (harness/view.lua) and the legal moves as plain moves
(train/cplus3log.py), and sends one plain move, an abandon, or search-copy requests. It never holds the game: a copy is a world dealt from the view
by the player view's copy rule (H.deal), served by the judge.

    python3 tools/cplus3_judge.py --src <game source> --agent "<command>" --attempt <name> [--dir DIR] [--runs N]

The judge plays the untouched game, the game `tools/cplus3_verify.py` (Cplus3's `verify`) proves the log on. --fast, the sim with visuals stripped,
is refused outside the checks (CPLUS3_JUDGE_TEST=1): the game picks three pairs of boxes' art (ART) from math.random unseeded, after draws made by
particles and text on the game's frame clock, and the stripped sim reaches the same moment on other frames, so it can tick the other box of a pair
(judge v1.1's fault, docs/cplus3-judge.md).

The attempt's files go to DIR/<name>/ (default $BALATRO_WORK/judged): log.cplus3.jsonl (the C+++ log, a line written only when its run has ended),
runs.jsonl (the judge's run list in tools/play_save.py's format, so saves.replay and the measure tools read it), journal.jsonl (each run's start and
its moves as they are made), judge.json (the counters), judge.log and agent.log (the agent's stderr). None of it is given to the agent. A stopped
judge goes on from its files: the run it stopped in counts, with the moves its journal holds, and the header counts the restarts.

Seeds come from os.urandom, drawn as the game's random_string(8, ...) draws each character; at Gold Stake the judge redraws as the game's
generate_starting_seed does (its own test, the judge's entropy in place of the cursor). The seed is never sent to the agent. --test-seeds FILE takes
the seeds from a file, for the checks only: the judge refuses it unless CPLUS3_JUDGE_TEST=1, and such a log says "judged": false.
"""
import argparse
import hashlib
import json
import os
import platform
import random
import shlex
import signal
import socket
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, "train"), os.path.join(ROOT, "harness"), os.path.join(ROOT, "tools")]

import cplus3log  # noqa: E402

PROTOCOL = 1
GOLD = 8
SEED_LENGTH = 8         # generate_starting_seed's random_string(8, ...) (functions/misc_functions.lua 238, 245)
ACTION_SETS = ("ordered", "ordered-capped")     # the sets whose moves the log's replay set ("ordered") holds (docs/cplus3-log.md)
GROWTH = ("az-gold-a",)
# The boxes whose art the game picks by math.random(1, 2) unseeded: Charm Tag (tag.lua 211), Meteor Tag (226), the first shop's Buffoon Pack
# (functions/common_events.lua 1947). Which one the game picks follows the frames played since the game started, so a restarted judge rebuilds
# the profile by replaying every run, as verify does, until all six are ticked (Judge.resume).
ART = frozenset({"p_arcana_mega_1", "p_arcana_mega_2", "p_celestial_mega_1", "p_celestial_mega_2", "p_buffoon_normal_1", "p_buffoon_normal_2"})


# ---------------- seeds ----------------

def seed_char(rng):
    """One character as the game's random_string draws it (functions/misc_functions.lua 274): 1-9 when a draw is over 0.7, else A-N when the
    next is over 0.45, else P-Z (no 0, no O)."""
    if rng.random() > 0.7:
        return chr(rng.randint(ord("1"), ord("9")))
    if rng.random() > 0.45:
        return chr(rng.randint(ord("A"), ord("N")))
    return chr(rng.randint(ord("P"), ord("Z")))


def judge_seed(rng):
    return "".join(seed_char(rng) for _ in range(SEED_LENGTH)).upper()


STEER_LUA = r"""
local H = ...
-- generate_starting_seed's own test (functions/misc_functions.lua 219-243), on the profile as it stands: the game keeps this seed at stake 8.
-- When no Legendary has a Gold sticker, or all do, the game keeps the first seed it draws.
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


class Seeds:
    """The judge's seeds: os.urandom (random.SystemRandom), or, in the checks only, a file of seeds (--test-seeds)."""

    def __init__(self, test_file=None):
        self.test = None
        if test_file:
            if os.environ.get("CPLUS3_JUDGE_TEST") != "1":
                raise SystemExit("--test-seeds: refused. Seeds come from the judge's own entropy; injected seeds are for tests/cplus3_judge_check.py only "
                                 "(CPLUS3_JUDGE_TEST=1), and such a log is not judged")
            with open(test_file) as f:
                self.test = [ln.strip() for ln in f if ln.strip()]
        self.rng = random.SystemRandom()

    def draw(self, sim, stake, run):
        """(the run's seed, how many were drawn)."""
        if self.test is not None:
            if run > len(self.test):
                raise SystemExit(f"--test-seeds: no seed for run {run}")
            return self.test[run - 1], 1
        seed, drawn = judge_seed(self.rng), 1
        if stake >= GOLD:
            if sim.H["steer_keeps"] is None:
                sim.env.lua.execute(STEER_LUA, sim.H)
            while not sim.H.steer_keeps(seed):
                seed, drawn = judge_seed(self.rng), drawn + 1
        return seed, drawn


# ---------------- Lua and numpy values as JSON ----------------

def plain(x, depth=3):
    """A Lua value as JSON data: tables to dicts (string keys) or lists (keys 1..n), functions and userdata dropped, `depth` tables deep."""
    if x is None or isinstance(x, (bool, int, str)):
        return x
    if isinstance(x, float):
        return int(x) if x.is_integer() and abs(x) < 2 ** 53 else x
    if isinstance(x, tuple):
        return [plain(v, depth) for v in x]
    if hasattr(x, "items") and not isinstance(x, (str, bytes, dict)):
        if depth <= 0:
            return None
        d = {}
        for k, v in x.items():
            if isinstance(v, (bool, int, float, str)) or v is None or (hasattr(v, "items") and not isinstance(v, (str, bytes))):
                d[k] = plain(v, depth - 1) if hasattr(v, "items") else plain(v)
        if d and all(isinstance(k, int) for k in d):
            return [d[i] for i in sorted(d)]
        return {str(k): v for k, v in d.items()}
    if isinstance(x, dict):
        return {str(k): plain(v, depth) for k, v in x.items()}
    if isinstance(x, list):
        return [plain(v, depth) for v in x]
    return None


def obs_json(o):
    """Sim.observe()'s arrays as lists (float16 values are exact in JSON)."""
    return {k: (v.astype(float).tolist() if k == "feat" else v.tolist()) for k, v in o.items() if hasattr(v, "tolist")}


def dumps(x):
    return json.dumps(x, separators=(",", ":"), default=lambda v: v.item() if hasattr(v, "item") else str(v))


# ---------------- the view and the moves, as the agent gets them ----------------

def view_message(sim):
    """The player view (harness/view.lua) as one JSON object: the screen (H.observe), the deck screen's "remaining" list, what lies hidden now, and the
    view's memory of the run. Nothing else: no seed, no stream, no deck order, no face-down identity."""
    H = sim.H
    H.view_note()
    m = H.view_mem
    o, remaining = plain(H.observe(), 6), plain(H.view_remaining(), 4) or []
    # H.observe's "deck" is the draw pile alone: with cards drawn face down, the remaining list minus it would name them (found by J2). The deck
    # screen shows the draw pile and every card drawn face down as one "remaining" set (harness/view.lua H.view_remaining), so that is the deck here.
    # In a dealt world the draw pile is dealt from that set, so the encoder's reading of it (encode.lua) gives nothing away.
    o["deck"] = remaining
    return {"observe": o, "remaining": remaining, "hidden": str(H.view_hidden()),
            "memory": {"legendary": bool(m.legendary), "jokers": plain(m.jokers) or [], "odd": int(m.odd)}}


def base(text):
    """A harness move's text without its variant: the lead card of a play, the copied card of Death ("play 1,3,5 lead 3" -> "play 1,3,5")."""
    return text.split(" lead ", 1)[0].split(" src ", 1)[0]


def moves_now(sim, hidden=False):
    """(the legal moves as harness texts, as plain moves for the agent); H._encoded_actions is left as this list, so a move is played by its position
    in it. hidden: something lies face down in the hand. Which plays the game offers with a lead card (only where the order changes the score) and
    which Death copies it offers both ways depend on the cards, face-down ones too, so then the agent gets each such move once, without its variant,
    and may name any variant back (find_move)."""
    n = int(sim.H.view_actions())
    texts = str(sim.H.view_action_texts()).split("\n") if n else []
    if not hidden:
        return texts, [cplus3log.to_plain(t) for t in texts]
    out, seen = [], set()
    for t in texts:
        b = base(t)
        if b not in seen:
            seen.add(b)
            out.append(cplus3log.to_plain(b))
    return texts, out


def find_move(texts, move):
    """The position of a plain move among the harness texts, or None. The move as named if the game offers it; else the same cards without the
    variant; else the variant with the lowest lead card (a play in hand order scores as the one led by its first scoring card). The rule of
    train/rollout.py Decision.close, so a move named in a dealt world is played as the in-process bot played it."""
    try:
        wanted = cplus3log.to_harness(move)
    except cplus3log.Unknown:
        return None
    at = {}
    for i, t in enumerate(texts):
        at.setdefault(t, i)
    for t in wanted:
        if t in at:
            return at[t]
    for t in wanted:
        if base(t) in at:
            return at[base(t)]
    led = []
    for t in wanted:
        for i, x in enumerate(texts):
            if base(x) == base(t) and x != base(x):
                tail = x.rsplit(" ", 1)[1]
                led.append((int(tail) if tail.isdigit() else 0, i))
    return min(led)[1] if led else None


def face_down_in_hand(sim):
    return int(str(sim.H.view_hidden()).split()[0]) > 0


# ---------------- what an agent may read ----------------
# In a copy (a world dealt from the view, H.deal): the harness's readers of the view module and the evaluators that run only in a dealt world
# (tools/check_repo.py VIEW_ALLOWED: encode.lua, action_values.lua, build_phi.lua, score.lua, what_if.lua). Arguments are strings and numbers only;
# nothing else in the runtime is reachable. At the menu between runs (the real game, no run being played): the profile as the collection and stake
# screens show it, and the card definitions.

COPY_H = frozenset("""action_desc state_name view_hidden view_jokers view_actions view_action_texts view_kind view_set_keys legendary
view_legendary_seen final_shop shop_jokers_now joker_room sales_now money_now reroll_cost shop_prices sale_catches pack_jokers shop_ante pack_souls
legendary_pool legendary_ahead soul_rolls soul_packs skip_pack g_cards g_find g_uses g_face_up g_sell_up_to g_offers g_turns g_played g_seen
g_makers g_shelf feat_moves locked_joker_keys ante_now in_last_boss dead_end survive_flags sticker_flags blind_marks encode offer_values
play_values build_power profile_bar""".split())
FIELDS = frozenset(("game_won", "endless_entered", "dealt"))
ENV_READS = frozenset(("discovered_keys", "progress_record", "locked_keys", "save_options", "decks_due", "challenge_ids", "deck_keys",
                       "joker_keys", "collection_keys"))
MENU_H = frozenset(("view_center", "view_kind", "view_set_keys", "legendary", "g_seen", "g_makers", "locked_joker_keys", "profile_bar"))


class Refused(Exception):
    """A request the protocol doesn't allow: answered with an error, and the judge stops the attempt."""


def check_args(args):
    if not isinstance(args, list) or not all(a is None or isinstance(a, (bool, int, float, str)) for a in args):
        raise Refused("read: arguments must be a list of strings and numbers")
    return args


def read_in_copy(sim, fn, args):
    args = check_args(args)
    if fn == "observe":
        return obs_json(sim.observe())
    if fn == "progress":
        return sim.progress
    if fn == "view":
        return view_message(sim)
    if fn == "moves":
        return moves_now(sim)[1]
    if fn == "view_mem":
        return plain(sim.H.view_mem)
    if fn == "view_center":
        return plain(sim.H.view_center(*args), 3)
    if fn in FIELDS:
        return plain(sim.H[fn])
    if fn.startswith("env.") and fn[4:] in ENV_READS:
        return plain(getattr(sim.env, fn[4:])())
    if fn in COPY_H:
        return plain(sim.H[fn](*args))
    raise Refused(f"read: {fn!r} isn't a reader a copy offers (docs/cplus3-judge.md)")


def read_at_menu(sim, fn, args):
    args = check_args(args)
    if fn.startswith("env.") and fn[4:] in ENV_READS:
        return plain(getattr(sim.env, fn[4:])())
    if fn == "view_center":
        return plain(sim.H.view_center(*args), 3)
    if fn in MENU_H:
        return plain(sim.H[fn](*args))
    raise Refused(f"read: {fn!r} isn't a reader the menu offers (docs/cplus3-judge.md)")


# ---------------- copies ----------------

class Child:
    """A forked process serving one copy and the copies dealt from it."""

    def __init__(self, pid, sock):
        self.pid, self.sock, self.f = pid, sock, sock.makefile("rwb")

    def ask(self, req):
        self.f.write(dumps(req).encode() + b"\n")
        self.f.flush()
        line = self.f.readline()
        if not line:
            raise RuntimeError("a copy's process died")
        return json.loads(line)

    def close(self):
        try:
            self.f.write(b'{"op":"exit"}\n')
            self.f.flush()
            self.f.readline()
        except OSError:
            pass
        self.f.close()
        self.sock.close()
        os.waitpid(self.pid, 0)


class Host:
    """The worlds of one process: its base (the real game in the judge, a copy in a forked process), the copies dealt on it in place, and the
    forked processes that serve the others.

    A copy of the base is dealt in place (H.deal, as the in-process bot deals its decision's worlds); dealing saves H._encoded_actions, and putting
    the copy back (H.undeal) restores it. Anything that would change a world in place is done in a fork instead: a copy of a copy is dealt in a
    child forked at its parent, and the first step in a copy dealt in place forks it out first. So the base's runtime goes through exactly the deals
    and reads the bot in one process makes, and every search happens in a process that is thrown away, as tools/play_save.py's copies did
    (train/rehearse.py in_a_copy)."""

    def __init__(self, sim, base, real):
        self.sim, self.base, self.real = sim, base, real
        self.stack = []         # [(copy id, H._encoded_actions of the world under it)], in place on the base, bottom first
        self.remote = {}        # copy id -> Child serving it
        self.kids = {}          # copy id -> ids dealt from it (in this host's view)
        self.steps = 0          # steps taken in copies through this host (the judge's count)

    # -- in place --
    def _push(self, cid, name):
        saved = self.sim.H._encoded_actions
        self.sim.H.deal(name)
        self.stack.append((cid, saved))

    def _pop(self):
        cid, saved = self.stack.pop()
        self.sim.H.undeal()
        self.sim.H._encoded_actions = saved
        return cid

    def _fork_top(self):
        """The top in-place copy moves to a child process; this one puts it back."""
        cid = self.stack[-1][0]
        a, b = socket.socketpair()
        pid = os.fork()
        if pid == 0:
            a.close()
            serve(Host(self.sim, cid, False), b)
        b.close()
        self.remote[cid] = Child(pid, a)
        self._pop()

    def _on_top(self, cid):
        """World cid (the base or an in-place copy) on top of the runtime: the in-place copies above it are forked out."""
        while self.stack and self.stack[-1][0] != cid:
            self._fork_top()

    def _fork_at(self, cid, new, name):
        """A child forked at world cid (on top) that deals copy `new` from it and serves it (as train/rehearse.py in_a_copy forked and dealt)."""
        self._on_top(cid)
        a, b = socket.socketpair()
        pid = os.fork()
        if pid == 0:
            a.close()
            self.sim.H.deal(name)
            serve(Host(self.sim, new, False), b)
        b.close()
        return Child(pid, a)

    def local(self, cid):
        return cid == self.base or any(c == cid for c, _ in self.stack)

    # -- requests --
    def handle(self, req):
        op = req.get("op")
        target = req.get("of") if op == "copy" else req.get("id")
        if op == "drop":
            if target == self.base or not (target in self.remote or self.local(target)):
                raise Refused(f"drop: no copy {target!r}")
            return {"dropped": self.drop(target)}
        if target in self.remote:
            child = self.remote[target]
            rep = child.ask(req)
            if op == "copy" and "id" in rep:
                self.remote[rep["id"]] = child
                self.kids.setdefault(target, []).append(rep["id"])
            if "error" in rep:
                raise Refused(rep["error"])
            if op == "step":
                self.steps += 1
            return rep
        if not self.local(target):
            raise Refused(f"{op}: no copy {target!r}")
        if op == "copy":
            new, name = req["new"], str(req.get("name", ""))
            if target == self.base:
                self._on_top(self.base)
                self._push(new, name)
            else:
                self.remote[new] = self._fork_at(target, new, name)
            self.kids.setdefault(target, []).append(new)
            return {"id": new}
        if op == "read":
            if target == self.base and self.real:
                raise Refused("read: the real game is read only through the decision message")
            self._on_top(target)
            return {"value": read_in_copy(self.sim, str(req.get("fn")), req.get("args") or [])}
        if op == "step":
            if target == self.base and self.real:
                raise Refused("step: the real game takes a move, not a step")
            if target != self.base:
                self._on_top(target)
                self._fork_top()
                return self.handle(req)
            self._on_top(target)
            if "move" in req:
                texts, _ = moves_now(self.sim)
                i = find_move(texts, str(req["move"]))
                if i is None:
                    raise Refused(f"step: {req['move']!r} isn't offered in copy {target}")
            else:
                i = int(req["index"])
                if not 0 <= i < int(self.sim.H.view_actions_count()):
                    raise Refused(f"step: no move {i} in copy {target}")
            prev, cur, done = self.sim.step(i)
            self.steps += 1
            return {"prev": prev, "progress": cur, "done": bool(done)}
        raise Refused(f"unknown op {op!r}")

    def drop(self, cid):
        """Drops copy cid and every copy dealt from it; returns their ids."""
        gone = [cid]
        for k in self.kids.pop(cid, []):
            if k in self.remote or self.local(k):
                gone += self.drop(k)
        if cid in self.remote:
            child = self.remote.pop(cid)
            if not any(c is child for c in self.remote.values()):
                child.close()           # cid was the copy it served: everything in it goes
            else:
                rep = child.ask({"op": "drop", "id": cid})
                gone += [d for d in rep.get("dropped", []) if d not in gone]
                for d in gone:
                    self.remote.pop(d, None)
        elif any(c == cid for c, _ in self.stack):
            self._on_top(cid)
            self._pop()
        return gone

    def drop_all(self):
        for cid in list(self.kids.get(self.base, [])):
            self.drop(cid)
        for child in {id(c): c for c in self.remote.values()}.values():
            child.close()
        self.remote.clear()
        while self.stack:
            self._pop()
        self.kids.clear()


VIEW_COUNT_LUA = r"""
local H = ...
function H.view_actions_count() return #(H._encoded_actions or {}) end
"""


def serve(host, sock):
    """A forked copy's loop: one request a line, one answer a line, until "exit" or the judge goes. Never returns."""
    code = 1
    try:
        for s in (signal.SIGINT, signal.SIGTERM):
            signal.signal(s, signal.SIG_DFL)
        f = sock.makefile("rwb")
        for line in f:
            req = json.loads(line)
            if req.get("op") == "exit":
                host.drop_all()
                f.write(b"{}\n")
                f.flush()
                break
            try:
                rep = host.handle(req)
            except Refused as e:
                rep = {"error": str(e)}
            f.write(dumps(rep).encode() + b"\n")
            f.flush()
        code = 0
    finally:
        os._exit(code)


# ---------------- the judge ----------------

def machine():
    """The header's hardware: CPU, logical CPUs, memory, OS. Read from the machine, never typed."""
    cpu = next((ln.split(":", 1)[1].strip() for ln in open("/proc/cpuinfo") if ln.startswith("model name")), cplus3log.NOT_RECORDED)
    mem = next((round(int(ln.split()[1]) / 2 ** 20, 1) for ln in open("/proc/meminfo") if ln.startswith("MemTotal")), None)
    return f"{cpu}, {os.cpu_count()} logical CPUs, {mem} GB RAM ({platform.system()} {platform.release()})"


OTHERS = ("tools/play_save", "tools/play_saves", "tools/cplus3_judge", "cplus3_verify", "verify_games", "replay")


def other_attempts():
    """Other processes on this machine that play or replay a save or an attempt (their command lines), this judge and its own processes left out."""
    me = {os.getpid(), os.getppid()}
    out = []
    for pid in os.listdir("/proc"):
        if not pid.isdigit() or int(pid) in me:
            continue
        try:
            cmd = open(f"/proc/{pid}/cmdline", "rb").read().replace(b"\0", b" ").decode(errors="replace")
            ppid = int(open(f"/proc/{pid}/stat").read().rsplit(")", 1)[1].split()[1])
        except (OSError, ValueError, IndexError):
            continue
        if ppid in me or "cplus3_judge" in cmd and str(os.getpid()) in cmd:
            continue
        if any(o in cmd for o in OTHERS) and "python" in cmd:
            out.append(cmd.strip())
    return out


def public(text):
    """A command line as the log may show it: no home folder, so no user name, no host name, no local path (AGENTS.md)."""
    import re
    text = text.replace(os.path.expanduser("~"), "~")
    return re.sub(r"/mnt/[a-z]/Users/[^/\s]+", "~", text)


def commit():
    return subprocess.run(["git", "-C", ROOT, "describe", "--always", "--dirty", "--abbrev=40", "--exclude", "*"], capture_output=True, text=True,
                          check=True).stdout.strip()


class AgentGone(Exception):
    pass


class Link:
    """The judge's end of the agent's stdin and stdout."""

    def __init__(self, proc, log):
        self.proc, self.log = proc, log
        self.sent = self.received = 0

    def send(self, msg):
        data = dumps(msg).encode() + b"\n"
        try:
            self.proc.stdin.write(data)
            self.proc.stdin.flush()
        except (BrokenPipeError, OSError):
            raise AgentGone("the agent closed its input")
        self.sent += 1
        if self.log:
            self.log(">", data)

    def recv(self):
        line = self.proc.stdout.readline()
        if not line:
            raise AgentGone(f"the agent ended (exit {self.proc.poll()})")
        self.received += 1
        if self.log:
            self.log("<", line)
        try:
            msg = json.loads(line)
        except json.JSONDecodeError:
            raise Refused(f"not a JSON line: {line[:200]!r}")
        if not isinstance(msg, dict):
            raise Refused("a message is a JSON object")
        return msg


def agent_paths(argv, refuse, visible=()):
    """The files and folders the agent's command names (its weights): made visible read-only in the sandbox. Never a path in `refuse`."""
    out = []
    for tok in argv:
        for part in [tok] + ([tok.split("=", 1)[1]] if "=" in tok else []):
            if part.startswith("-") or not os.path.exists(part):
                continue
            p = os.path.realpath(part)
            if any(p == d or p.startswith(d + os.sep) for d in visible):
                continue
            for r in refuse:
                r = os.path.realpath(r)
                if p == r or p.startswith(r + os.sep) or r.startswith(p + os.sep):
                    raise SystemExit(f"the agent's command names {part}, which holds or is inside {r}: the agent may not see it")
            out.append(os.path.abspath(part))
    return out


class Judge:
    def __init__(self, a):
        self.a = a
        self.dir = os.path.join(a.dir, a.attempt)
        os.makedirs(self.dir, exist_ok=True)
        self.path = {k: os.path.join(self.dir, f) for k, f in (("log", "log.cplus3.jsonl"), ("runs", "runs.jsonl"), ("journal", "journal.jsonl"),
                                                                 ("state", "judge.json"), ("judge_log", "judge.log"), ("agent_log", "agent.log"))}
        self.seeds = Seeds(a.test_seeds)
        self.code = commit()
        self.trace = None
        if a.trace:
            tf = open(a.trace, "ab")
            self.trace = lambda d, data: (tf.write(d.encode() + b" " + data), tf.flush())
        self.say_f = open(self.path["judge_log"], "a")

    def say(self, msg):
        line = f"{time.strftime('%Y-%m-%d %H:%M:%S')}  {msg}"
        print(line, flush=True)
        self.say_f.write(line + "\n")
        self.say_f.flush()

    # -- the agent --
    def start_agent(self):
        argv = shlex.split(self.a.agent)
        cwd = os.path.realpath(self.a.agent_dir or ROOT)
        refuse = [self.dir, self.a.src]
        if any(os.path.realpath(r).startswith(cwd + os.sep) or os.path.realpath(r) == cwd for r in refuse):
            raise SystemExit(f"the agent's folder {cwd} holds the attempt's files or the game: the agent may not see them")
        ro = [cwd, *agent_paths(argv, refuse, [cwd])]
        if self.a.no_sandbox:
            if os.environ.get("CPLUS3_JUDGE_TEST") != "1":
                raise SystemExit("--no-sandbox: refused outside tests (tests/cplus3_judge_check.py J1's sensitivity)")
            cmd = argv
            self.sandbox = "none (test)"
        else:
            import sandbox
            if not sandbox.available()["userns"]:
                raise SystemExit("no sandbox: this machine has no unprivileged user namespaces (tools/sandbox.py --check)")
            cmd = sandbox.command(argv, ro, cwd)
            self.sandbox = "user namespaces (tools/sandbox.py): no network, own PID namespace, new root with read-only system, venv and agent files"
        env = None if not self.a.no_sandbox else dict(os.environ)
        # stderr through a pipe the judge copies into agent.log: a file there would show the agent the attempt's folder (/proc/self/fd/2, found by J1)
        self.proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, cwd=cwd, env=env, bufsize=0,
                                     start_new_session=True)
        import threading

        def drain(src, path):
            with open(path, "ab") as out:
                for chunk in iter(lambda: os.read(src.fileno(), 1 << 16), b""):
                    out.write(chunk)
                    out.flush()
        threading.Thread(target=drain, args=(self.proc.stderr, self.path["agent_log"]), daemon=True).start()
        self.link = Link(self.proc, self.trace)

    def ask(self, msg):
        self.link.send(msg)
        return self.link.recv()

    def error(self, why):
        try:
            self.link.send({"type": "error", "error": why})
        except AgentGone:
            pass

    # -- the files --
    def load_state(self):
        try:
            with open(self.path["state"]) as f:
                return json.load(f)
        except FileNotFoundError:
            return {"restarts": -1, "wall_seconds": 0.0, "sim_steps": 0, "attempts_seen": 1, "started_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ",
                                                                                                                        time.gmtime())}

    def save_state(self):
        with open(self.path["state"] + ".tmp", "w") as f:
            json.dump(self.state, f, indent=1)
        os.replace(self.path["state"] + ".tmp", self.path["state"])

    def header(self):
        s = self.state
        head = cplus3log.header(self.build, f"balatro-headless {self.code}", self.agent.get("name", "not recorded"), self.agent.get("link", "not recorded"),
                                hardware=self.hardware, workers=1, attempts=s["attempts_seen"], sim_steps=s["sim_steps"],
                                wall_hours=round(s["wall_seconds"] / 3600, 3))
        head["judged"] = self.seeds.test is None
        head["judge"] = {"commit": self.code, "game": "fast sim" if self.a.fast else "untouched", "sandbox": self.sandbox,
                         "agent_command": public(self.a.agent), "settings": self.settings, "restarts": s["restarts"], "started_utc": s["started_utc"],
                         "runs_limit": self.a.runs or None, "stopped": s.get("stopped")}
        if self.seeds.test is not None:
            head["judge"]["test_seeds"] = True
        return head

    def write_log(self):
        cplus3log.write(self.path["log"], self.header(), [cplus3log.run_line(r["run"], r) for r in self.played])

    def journal(self, x):
        self.jf.write(dumps(x) + "\n")
        self.jf.flush()

    # -- the game --
    def make_sim(self):
        from sim import Sim
        s = self.settings
        sim = Sim(self.a.src, fast=self.a.fast, mode=s["actions"], enc=s["enc"], save_mode=True, offer_values=s["offer_values"],
                  play_values=s["play_values"], growth=s["growth"], sticker_input=s["sticker_input"])
        sim.build_phi = False           # training's shaping; play reads only the offer and play values (train/rollout.py play_games)
        sim.fair = True
        sim.env.lua.execute(VIEW_COUNT_LUA, sim.H)
        return sim

    def settings_from(self, msg):
        s = msg.get("settings") or {}
        out = {"actions": s.get("actions", "ordered"), "enc": int(s.get("enc", 4)), "offer_values": bool(s.get("offer_values")),
               "play_values": bool(s.get("play_values")), "growth": s.get("growth"), "sticker_input": bool(s.get("sticker_input"))}
        if out["actions"] not in ACTION_SETS or out["enc"] not in (1, 2, 3, 4) or out["growth"] not in (None, *GROWTH) \
                or (out["play_values"] and not out["offer_values"]):
            raise Refused(f"settings: {out} (actions one of {ACTION_SETS}, enc 1-4, growth one of {GROWTH} or none, play values with offer values)")
        return out

    def resume(self):
        """Puts the profile back after the runs already played (and the run the journal says was being played when the judge stopped)."""
        import saves
        self.played = saves.read(self.path["runs"]) if os.path.exists(self.path["runs"]) else []
        sha = hashlib.sha256(open(self.path["runs"], "rb").read()).hexdigest() if self.played else None
        n = saves.resume(self.sim, self.path["runs"]) if self.played and not self.art_open() else 0
        if self.played[n:]:
            self.say(f"rebuilding the profile from runs {n + 1} to {len(self.played)}")
            saves.replay(self.a.src, self.played[n:], sim=self.sim, strict=True, say=self.say, first=n + 1)
        cut = self.unfinished()
        if cut:
            self.say(f"run {cut['run']} was being played when the judge stopped: it counts, with the {len(cut['acts'])} moves its journal holds")
            import savelist
            before = savelist.done(self.sim)
            _, rep = saves.replay(self.a.src, [cut], sim=self.sim, strict=True, say=self.say, first=cut["run"])
            if rep["mismatches"] or rep["unselectable"]:
                raise SystemExit(f"run {cut['run']} from the journal doesn't replay: {rep}")
            cut["ticked"] = sorted(savelist.done(self.sim) - before)
            self.finish_run(cut)
        elif sha and self.played:
            saves.write_snapshot(self.sim, self.path["runs"], len(self.played), sha)

    def art_open(self):
        """True when the snapshot's profile still lacks one of the ART boxes: the game's next pick of that art depends on every frame played since
        the game started, so the profile is rebuilt from run 1 (as verify replays it), not put back from the snapshot."""
        import saves
        try:
            with open(saves.snapshot_path(self.path["runs"])) as f:
                found = set(json.load(f)["discovered"].get("centers", []))
        except (FileNotFoundError, json.JSONDecodeError, KeyError):
            return False
        if ART <= found:
            return False
        self.say("an art box is still open (Charm Tag, Meteor Tag, the first Buffoon Pack): the profile is rebuilt from run 1, as verify replays it")
        return True

    def unfinished(self):
        """The journal's last run if it has no end: as a run record, cut short (the judge stopped)."""
        if not os.path.exists(self.path["journal"]):
            return None
        start, acts, desc = None, [], []
        with open(self.path["journal"]) as f:
            for ln in f:
                try:
                    x = json.loads(ln)
                except json.JSONDecodeError:
                    break
                if "start" in x:
                    start, acts, desc = x["start"], [], []
                elif "move" in x and start:
                    acts.append(x["move"][0])
                    desc.append(x["move"][1])
                elif "end" in x:
                    start = None
        if not start or start["run"] <= len(self.played):
            return None
        return dict(start, endless=start["endless_set"], **{"continue": start["continue_set"]}, acts=acts, desc=desc, abandoned="the judge stopped", progress={"won": False}, n=len(acts), menu_after=True,
                    seconds=0.0, found_utc=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()))

    # -- the attempt --
    def run(self):
        import saves
        import savelist
        self.state = self.load_state()
        self.state["restarts"] += 1
        others = other_attempts()
        self.state["attempts_seen"] = max(self.state["attempts_seen"], 1 + len(others))
        if others:
            self.say(f"other attempts on this machine: {len(others)} ({'; '.join(o[:120] for o in others)})")
        self.hardware = machine()
        self.build = cplus3log.build_hash(self.a.src)
        self.start_agent()
        self.say(f"judge {self.code}, attempt {self.a.attempt}, sandbox: {self.sandbox}")
        t_session = time.time()
        try:
            hello = self.ask({"type": "hello", "protocol": PROTOCOL, "attempt": self.a.attempt, "game_version": "1.0.1o-FULL",
                              "action_sets": list(ACTION_SETS)})
            if hello.get("protocol") != PROTOCOL:
                raise Refused(f"protocol {hello.get('protocol')!r}, the judge speaks {PROTOCOL}")
            self.agent = hello.get("agent") or {}
            self.settings = self.settings_from(hello)
            self.sim = self.make_sim()
            self.host = Host(self.sim, 0, True)
            self.next_copy = 1
            self.resume()
            self.jf = open(self.path["journal"], "a")
            self.link.send({"type": "ready", "vocab": list(self.sim.vocab), "act_width": self.sim.act_width, "settings": self.settings,
                            "runs_played": len(self.played), "notes": [r.get("agent_notes") for r in self.played]})
            self.write_log()
            while True:
                if savelist.finished(self.sim):
                    self.state["stopped"] = "C+++: all 525 boxes"
                    break
                if self.a.runs and len(self.played) >= self.a.runs:
                    self.state["stopped"] = f"--runs {self.a.runs}"
                    break
                t0 = time.time()
                if not self.one_run():
                    break
                self.state["wall_seconds"] += time.time() - t0
                t_session = time.time()
                self.save_state()
            self.link.send({"type": "done", "why": self.state.get("stopped")})
        except (Refused, AgentGone) as e:
            self.say(f"STOP: {e}")
            self.state["stopped"] = f"the agent: {e}"
            if isinstance(e, Refused):
                self.error(str(e))
        finally:
            self.state["wall_seconds"] += time.time() - t_session if self.state.get("stopped") else 0
            if hasattr(self, "host"):
                self.host.drop_all()
            if hasattr(self, "sim"):
                self.save_state()
                self.write_log()
            try:
                self.proc.stdin.close()
                self.proc.wait(timeout=10)
            except (OSError, subprocess.TimeoutExpired):
                os.killpg(self.proc.pid, signal.SIGKILL)
        if not hasattr(self, "played"):
            return
        self.say(f"{len(self.played)} runs; {len(savelist.done(self.sim))}/{len(savelist.boxes(self.sim))} boxes; sim steps {self.state['sim_steps']}; "
                 f"wall {self.state['wall_seconds'] / 3600:.3f} h; stopped: {self.state.get('stopped')}; log {self.path['log']}")

    def menu(self):
        """The menu between runs: answers the agent's reads until it starts a run or stops. Returns its choice."""
        import saves
        n, reopened = len(self.played) + 1, False
        self.link.send({"type": "menu", "run": n, "options": self.sim.env.save_options()})
        while True:
            msg = self.link.recv()
            if msg.get("reopen") and "start" not in msg:          # the player closes the game and opens it again (boot.lua H.reopen)
                self.sim.env.reopen()
                reopened = True
                self.link.send({"type": "reopened", "options": self.sim.env.save_options()})
                continue
            if "read" in msg:
                r = msg["read"]
                self.link.send({"type": "read", "value": read_at_menu(self.sim, str(r.get("fn")), r.get("args") or [])})
                continue
            if "stop" in msg:
                return None
            if "start" in msg:
                st = msg["start"] or {}
                run = {"back": "b_challenge" if st.get("challenge") else st.get("deck"), "stake": 1 if st.get("challenge") else int(st.get("stake", 1)),
                       "challenge": st.get("challenge"), "reopen_before": bool(msg.get("reopen")) or reopened}
                if msg.get("reopen"):
                    self.sim.env.reopen()
                if not saves.selectable(self.sim, run):
                    raise Refused(f"start: {st} can't be started on the profile as it stands")
                return dict(run, endless=bool(msg.get("endless")), cont=bool(msg.get("continue")))
            raise Refused(f"at the menu: expected read, start or stop, got {sorted(msg)}")

    def copy_op(self, msg):
        """A search-copy request during a run: the answer to send."""
        if "copy" in msg:
            c = msg["copy"] or {}
            new = self.next_copy
            self.next_copy += 1
            rep = self.host.handle({"op": "copy", "of": int(c.get("of", 0)), "new": new, "name": str(c.get("name", new))})
            return {"type": "copy", **rep}
        if "read" in msg:
            r = msg["read"]
            rep = self.host.handle({"op": "read", "id": r.get("id"), "fn": str(r.get("fn")), "args": r.get("args") or []})
            return {"type": "read", **rep}
        if "step" in msg:
            r = msg["step"]
            req = {"op": "step", "id": r.get("id"), **({"move": r["move"]} if "move" in r else {"index": r.get("index")})}
            steps = self.host.steps
            rep = self.host.handle(req)
            self.state["sim_steps"] += self.host.steps - steps
            return {"type": "stepped", **rep}
        if "drop" in msg:
            return {"type": "dropped", **self.host.handle({"op": "drop", "id": msg["drop"]})}
        return None

    def one_run(self):
        """Plays one run with the agent; False when the agent stops."""
        import saves
        import savelist
        choice = self.menu()
        if choice is None:
            self.state["stopped"] = "the agent stopped"
            return False
        n = len(self.played) + 1
        seed, drawn = self.seeds.draw(self.sim, choice["stake"], n)
        saves.set_moves(self.sim, choice["endless"], choice["cont"])
        before, t0 = savelist.done(self.sim), time.time()
        start = {"run": n, "seed": seed, "back": choice["back"], "stake": choice["stake"], "challenge": choice["challenge"],
                 "reopen_before": choice["reopen_before"], "actions": self.settings["actions"], "enc": self.settings["enc"], "mode": "save",
                 "steered": drawn, "endless_set": choice["endless"], "continue_set": choice["cont"]}
        self.journal({"start": start})
        self.sim.reset(seed, choice["back"], choice["stake"], choice["challenge"])
        abandoned, notes, done = None, None, False
        while True:
            hidden = face_down_in_hand(self.sim)
            texts, plains = moves_now(self.sim, hidden)
            self.link.send({"type": "decision", "run": n, "step": self.sim.steps, "view": view_message(self.sim), "moves": plains,
                            "progress": self.sim.progress})
            while True:
                msg = self.link.recv()
                rep = self.copy_op(msg)
                if rep is None:
                    break
                self.link.send(rep)
            self.host.drop_all()
            if "abandon" in msg:
                abandoned = str(msg["abandon"] or "abandoned")
                break
            if "move" not in msg:
                raise Refused(f"in a run: expected a move, abandon or a copy request, got {sorted(msg)}")
            texts, _ = moves_now(self.sim)          # the copies put back; the real game's list again
            i = find_move(texts, str(msg["move"]))
            if i is None:
                raise Refused(f"move {msg['move']!r} isn't offered ({len(texts)} moves)")
            self.journal({"move": [i, texts[i]]})
            _, _, done = self.sim.step(i)
            self.state["sim_steps"] += 1
            if done and self.sim.H.game_won and not self.sim.H.endless_entered:
                self.link.send({"type": "win", "run": n, "view": view_message(self.sim), "progress": self.sim.progress})
                msg = self.link.recv()
                if msg.get("endless"):
                    self.sim.go_endless()
                    done = False
                    continue
            if done:
                break
        r = dict(start, acts=list(self.sim.route), desc=list(self.sim.desc), final=self.sim.final_hash(), n=self.sim.steps, progress=self.sim.progress,
                 abandoned=abandoned, endless=bool(choice["endless"] or self.sim.H.endless_entered), seconds=round(time.time() - t0, 1),
                 found_utc=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), menu_after=True, commit=self.code,
                 jokers_held=str(self.sim.H.view_jokers()).split())
        r["continue"], r["continued"] = self.sim.env.continue_next, self.sim.env.continued
        final = {"type": "run_end", "run": n, "view": view_message(self.sim), "progress": self.sim.progress, "abandoned": abandoned}
        self.sim.env.main_menu()
        r["ticked"] = sorted(savelist.done(self.sim) - before)
        self.link.send(final)
        ack = self.link.recv()
        r["agent_notes"] = ack.get("notes")
        self.finish_run(r)
        return True

    def finish_run(self, r):
        """The run's line in the run list and the log, the snapshot after it, its end in the journal."""
        import saves
        import savelist
        r.setdefault("agent_notes", None)
        line = dumps(r) + "\n"
        with open(self.path["runs"], "a") as f:
            f.write(line)
        self.played.append(r)
        saves.write_snapshot(self.sim, self.path["runs"], len(self.played), hashlib.sha256(open(self.path["runs"], "rb").read()).hexdigest())
        with open(self.path["log"], "a") as f:          # the log's line, written only now that the run has ended
            f.write(json.dumps(cplus3log.run_line(r["run"], r)) + "\n")
        if hasattr(self, "jf"):
            self.journal({"end": r["run"]})
        out = "WON" if r["progress"].get("won") else (f"cut short ({r['abandoned']})" if r.get("abandoned") else "lost")
        self.say(f"run {r['run']}: {r['challenge'] or r['back']} stake {r['stake']}: {out} at ante {r['progress'].get('ante')} ({r['seconds']} s)"
                 + (f"; ticked {len(r['ticked'])}" if r.get("ticked") else "") + f"; {len(savelist.done(self.sim))} boxes")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--src", required=True, help="the game's files as unzipped from your Balatro.exe")
    ap.add_argument("--agent", required=True, help="the agent's one start command, run in the sandbox from --agent-dir")
    ap.add_argument("--attempt", required=True, help="the attempt's name: its files go to DIR/<name>/")
    ap.add_argument("--fast", action="store_true", help=argparse.SUPPRESS)
    ap.add_argument("--dir", default=os.path.join(os.environ.get("BALATRO_WORK", os.path.expanduser("~/balatro-work")), "judged"))
    ap.add_argument("--agent-dir", default="", help="the agent's folder, visible read-only (default this repository)")
    ap.add_argument("--runs", type=int, default=0, help="stop after this many runs of the attempt (checks); 0 = until C+++ or the agent stops")
    ap.add_argument("--test-seeds", default="", help=argparse.SUPPRESS)
    ap.add_argument("--no-sandbox", action="store_true", help=argparse.SUPPRESS)
    ap.add_argument("--trace", default="", help="write every message both ways to this file (checks)")
    a = ap.parse_args()
    a.src = os.path.realpath(os.path.expanduser(a.src))
    if a.fast and os.environ.get("CPLUS3_JUDGE_TEST") != "1":
        raise SystemExit("--fast: refused. The judge plays the untouched game: the stripped sim can tick another art box than the game "
                         "(docs/cplus3-judge.md, judge v1.1's faults); --fast is for tests/cplus3_judge_check.py only (CPLUS3_JUDGE_TEST=1)")
    Judge(a).run()


if __name__ == "__main__":
    main()
