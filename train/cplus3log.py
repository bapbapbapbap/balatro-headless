"""C+++ attempt logs (docs/cplus3-log.md; the cplus3-bench task, 2026-12-24): the plain moves, the log's lines, the game build hash.

A log is what a C+++ entry submits: one header line, then one line per run started on the profile, in order, each with the run's seed and its
moves as a player names them ("play 3,1,5", "buy 2", "next round"), not as indices into the harness's list of legal moves. This module is the
one place that turns harness moves into plain ones and back, and reads and writes the lines. tools/cplus3_log.py converts a run list
(tools/play_save.py) to a log; tools/cplus3_verify.py replays one on the game's own code.
"""
import hashlib
import json
import os
import re

FORMAT = "1.0"
REPLAY_SET = "ordered"          # the harness action set v1 replays in (harness/env.lua "ordered", without the drag cap)
START = "fresh profile"

# Every harness move (harness/env.lua H.apply), what H.action_desc writes for it, and the plain move. docs/cplus3-log.md has this table in prose.
#   kind: subsets = in the ordered/subsets sets; controls = only in the "controls" set (the game's own select-then-press controls)
VOCAB = [
    # harness type     harness text                  plain move                    kind
    ("select_blind",   "select_blind",               "select blind",               "subsets"),
    ("skip_blind",     "skip_blind",                 "skip blind",                 "subsets"),
    ("reroll_boss",    "reroll_boss",                "reroll boss",                "subsets"),
    ("play",           "play C [lead L]",            "play C' (scoring order)",    "subsets"),
    ("discard",        "discard C",                  "discard C",                  "subsets"),
    ("cash_out",       "cash_out",                   "cash out",                   "subsets"),
    ("end_shop",       "end_shop",                   "next round",                 "subsets"),
    ("reroll",         "reroll",                     "reroll",                     "subsets"),
    ("buy",            "buy i",                      "buy i",                      "subsets"),
    ("buy_and_use",    "buy_and_use i",              "buy and use i",              "subsets"),
    ("redeem",         "redeem i",                   "redeem i",                   "subsets"),
    ("open_pack",      "open_pack i",                "open pack i",                "subsets"),
    ("pick",           "pick i [C [src S]]",         "pick i [on C [copy S]]",     "subsets"),
    ("skip_pack",      "skip_pack",                  "skip pack",                  "subsets"),
    ("use_consumable", "use_consumable i [C [src S]]", "use i [on C [copy S]]",    "subsets"),
    ("sell_joker",     "sell_joker i",               "sell joker i",               "subsets"),
    ("sell_consumable", "sell_consumable i",         "sell consumable i",          "subsets"),
    ("move_joker",     "move_joker i>j",             "move joker i to j",          "subsets"),
    ("toggle",         "toggle i",                   "toggle card i",              "controls"),
    ("move_hand",      "move_hand i>j",              "move card i to j",           "controls"),
    ("sort_rank",      "sort_rank",                  "sort by rank",               "controls"),
    ("sort_suit",      "sort_suit",                  "sort by suit",               "controls"),
    ("play",           "play",                       "play selected",              "controls"),
    ("discard",        "discard",                    "discard selected",           "controls"),
]
# Outside play, per run (the run's line, not its moves): reopen_before (close the game and open it again first), endless (press Endless
# Mode at the win screen), continue (quit to the menu at the run's first autosave and press Continue), menu_after (go to the main menu after).
RUN_MOVES = ("reopen_before", "endless", "continue", "menu_after")

SIMPLE = {"select_blind": "select blind", "skip_blind": "skip blind", "reroll_boss": "reroll boss", "cash_out": "cash out",
          "end_shop": "next round", "reroll": "reroll", "skip_pack": "skip pack", "sort_rank": "sort by rank", "sort_suit": "sort by suit",
          "play": "play selected", "discard": "discard selected"}
SLOT = {"buy": "buy", "buy_and_use": "buy and use", "redeem": "redeem", "open_pack": "open pack", "sell_joker": "sell joker",
        "sell_consumable": "sell consumable", "toggle": "toggle card"}
TARGETED = {"pick": "pick", "use_consumable": "use"}
MOVES = {"move_joker": "move joker", "move_hand": "move card"}
CARDS = re.compile(r"^\d+(,\d+)*$")


class Unknown(ValueError):
    """A move this vocabulary doesn't have."""


def _cards(s):
    if not CARDS.match(s):
        raise Unknown(f"not a list of positions: {s!r}")
    return [int(x) for x in s.split(",")]


def to_plain(desc):
    """The plain move for one harness move text (sim.H.action_desc)."""
    p = desc.split()
    if not p:
        raise Unknown("empty move")
    t, rest = p[0], p[1:]
    if not rest and t in SIMPLE:
        return SIMPLE[t]
    if t in SLOT and len(rest) == 1 and rest[0].isdigit():
        return f"{SLOT[t]} {rest[0]}"
    if t in MOVES and len(rest) == 1 and re.match(r"^\d+>\d+$", rest[0]):
        i, j = rest[0].split(">")
        return f"{MOVES[t]} {i} to {j}"
    if t in ("play", "discard") and rest:
        cards = _cards(rest[0])
        if t == "discard" and len(rest) == 1:
            return f"discard {rest[0]}"
        if t == "play" and len(rest) == 1:
            return f"play {rest[0]}"
        if t == "play" and len(rest) == 3 and rest[1] == "lead" and int(rest[2]) in cards:
            lead = int(rest[2])
            return "play " + ",".join(str(c) for c in [lead] + [c for c in cards if c != lead])
    if t in TARGETED and rest and rest[0].isdigit():
        out = f"{TARGETED[t]} {rest[0]}"
        if len(rest) == 1:
            return out
        _cards(rest[1])
        if len(rest) == 2:
            return f"{out} on {rest[1]}"
        if len(rest) == 4 and rest[2] == "src" and rest[3].isdigit():
            return f"{out} on {rest[1]} copy {rest[3]}"
    raise Unknown(f"no plain move for harness move {desc!r}")


def to_harness(plain):
    """The harness move texts a plain move can be, most likely first: the one the harness offers is the move. A play in hand order is offered
    as "play C", or as "play C lead <first>" where the order can change the score (the same move: the first card leads)."""
    p = plain.split()
    if not p:
        raise Unknown("empty move")
    simple = {v: k for k, v in SIMPLE.items()}
    if plain in simple:
        return [simple[plain]]
    for t, name in SLOT.items():
        n = name.split()
        if p[:len(n)] == n and len(p) == len(n) + 1 and p[-1].isdigit():
            return [f"{t} {p[-1]}"]
    for t, name in MOVES.items():
        n = name.split()
        if p[:len(n)] == n and len(p) == len(n) + 3 and p[-2] == "to" and p[-3].isdigit() and p[-1].isdigit():
            return [f"{t} {p[-3]}>{p[-1]}"]
    if p[0] == "discard" and len(p) == 2:
        cards = _cards(p[1])
        if cards != sorted(set(cards)):
            raise Unknown(f"a discard's positions go left to right: {plain!r}")
        return [f"discard {p[1]}"]
    if p[0] == "play" and len(p) == 2:
        order = _cards(p[1])
        cards = sorted(set(order))
        if len(cards) != len(order):
            raise Unknown(f"a card played twice: {plain!r}")
        lead, s = order[0], ",".join(map(str, cards))
        if order == cards:
            return [f"play {s}", f"play {s} lead {lead}"]
        if order[1:] == [c for c in cards if c != lead]:
            return [f"play {s} lead {lead}"]
        raise Unknown(f"v1 replays a play's order as one card led and the rest in hand order: {plain!r}")
    for t, name in TARGETED.items():
        if p[0] == name and len(p) >= 2 and p[1].isdigit():
            if len(p) == 2:
                return [f"{t} {p[1]}"]
            if len(p) >= 4 and p[2] == "on":
                cards = _cards(p[3])
                if cards != sorted(set(cards)):
                    raise Unknown(f"targets go left to right: {plain!r}")
                if len(p) == 4:
                    return [f"{t} {p[1]} {p[3]}"]
                if len(p) == 6 and p[4] == "copy" and p[5].isdigit() and int(p[5]) in cards:
                    return [f"{t} {p[1]} {p[3]} src {p[5]}"]
    raise Unknown(f"not a move: {plain!r}")


# ---------------- the game build ----------------

def build_hash(src):
    """SHA-256 of the game's files as unzipped from Balatro.exe (everything but the top-level resources/): over the lines "<sha256 of the file>  <path>",
    paths relative to src with forward slashes, each line ending in a newline, sorted by path as Python sorts strings, joined. The same files give the
    same hash on any machine."""
    lines = []
    for root, dirs, files in os.walk(src):
        dirs[:] = sorted(d for d in dirs if not (root == src and d == "resources"))     # only the top-level resources/ (images, sounds, fonts)
        for f in files:
            path = os.path.join(root, f)
            with open(path, "rb") as fh:
                lines.append(f"{hashlib.sha256(fh.read()).hexdigest()}  {os.path.relpath(path, src).replace(os.sep, '/')}\n")
    if not lines:
        raise SystemExit(f"no game files under {src}")
    return hashlib.sha256("".join(sorted(lines, key=lambda x: x.split("  ", 1)[1])).encode()).hexdigest()


# ---------------- the lines ----------------

HEADER_FIELDS = ("cplus3_log", "start", "game_build", "game_version", "harness", "replay_set", "agent", "hardware", "workers",
                 "attempts_on_machine", "sim_steps", "wall_hours")
NOT_RECORDED = "not recorded"


def header(game_build, harness, agent, link, hardware=NOT_RECORDED, workers=NOT_RECORDED, attempts=NOT_RECORDED, sim_steps=NOT_RECORDED,
           wall_hours=NOT_RECORDED, game_version="1.0.1o-FULL"):
    return {"cplus3_log": FORMAT, "start": START, "game_build": game_build, "game_version": game_version, "harness": harness,
            "replay_set": REPLAY_SET, "agent": {"name": agent, "link": link}, "hardware": hardware, "workers": workers,
            "attempts_on_machine": attempts, "sim_steps": sim_steps, "wall_hours": wall_hours}


def run_line(n, r):
    """A log line from one run of a run list (tools/play_save.py): its seed, what it was started as, the moves outside play, its moves in plain
    words, and what the run list says it ticked (checked by the verifier, not needed by it)."""
    return {"run": n, "seed": r["seed"], "deck": r["back"], "stake": r["stake"], "challenge": r.get("challenge"),
            "reopen_before": bool(r.get("reopen_before")), "endless": bool(r.get("endless")), "continue": bool(r.get("continue")),
            "menu_after": bool(r.get("menu_after", True)), "moves": [to_plain(d) for d in r["desc"]], "ticked": sorted(r.get("ticked") or [])}


def read(path):
    """(header, [run lines]). Raises ValueError on a line that isn't JSON."""
    with open(path) as f:
        lines = [json.loads(ln) for ln in f if ln.strip()]
    if not lines:
        raise ValueError("empty log")
    return lines[0], lines[1:]


def write(path, head, runs):
    with open(path + ".tmp", "w") as f:
        f.write(json.dumps(head) + "\n")
        for r in runs:
            f.write(json.dumps(r) + "\n")
    os.replace(path + ".tmp", path)
