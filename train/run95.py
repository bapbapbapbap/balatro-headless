"""Network kind `antezero-run95`: AnteZero's Run95 network behind the bot's policy interface (docs/hypotheses-reweight.md, design 2, and the
Changed section of 2027-01-02: B, C).

**AnteZero is not ours.** namecallfilter/antezero (https://github.com/namecallfilter/antezero, MIT), branch run95-gcp, pinned at
31184da5315839aef26db86d3e49b90393e4899d; Run95's checkpoint (checkpoints/az_run95_d384_l8_u11900/last.pt, ksprague) sha256
06e896f762abe94dcbf8bad85b7185d5c6fdf93925c8b97548a7b44f7dd269a8. None of its code is in this repository. This module imports, from the copy
reproduce/antezero/run95_setup.sh installs in the venv (<venv>/az-run95, from the pinned clone, unchanged): `antezero_agent.models.rl_policy.Policy`
(built and loaded as their `train.py` builds it: `d_model`, `layers`, `heads`, `deck_emb`), `Policy.forward`, `Policy.action_dist`,
`Policy.pick_cards`, `Policy.sel_vmap` / `sel_ht`, `antezero_agent.models.hand_select.HandMasker`, `antezero_agent.rl_env._layout`; and our bridge
`run95_bridge` (reproduce/antezero/run95_bridge: their `sim` crate's `Game::from_dump`, `Game::resample_hidden`, `BalEnv`).

**Ours** (Claude's, reviewed by chud): this file. At each decision, in the world the bot's code is in (a world dealt from the player view, or a
copy of one):
  1. the player view of that world (the judge's `view` read; in process, tools/cplus3_judge.py view_message), and nothing else of it;
  2. AnteZero's state dump built from it (`view_dump`): AnteZero's own new-run dump for the deck and stake gives every field the view doesn't
     show; the view overwrites the rest. A challenge run is loaded as AnteZero's convention loads Jokerless, deck b_red (their sim has no
     challenge: the Changed section);
  3. `Game::from_dump`, then `Game::resample_hidden(seed)`, the seed named by the run and the decision count, never the game's seed;
  4. Run95's choice over `sim::balatro`: each action its mask allows, most likely first, with its card picks (greedy at temperature 0), tried
     on a saved copy of the game (`record` gives the game actions it plays), mapped to the harness's move texts;
  5. the bot gets scores over the world's own move list: each harness move gets the log-probability of Run95's best action that plays it, moves
     no action plays get -inf. So the best legal move is Run95's best move among the moves the real game offers (B); a decision where Run95's
     own best isn't legal is counted (`STATS`).
A multi-step decision (an action that plays no game action yet) is stepped inside the copy until one comes; a joker reorder that is several
`move_joker` moves is played one move per decision, the rest kept in order while the state is the one they were planned in.
"""
import contextlib
import hashlib
import json
import os
import sys

import numpy as np

ANTEZERO = "namecallfilter/antezero (MIT), commit 31184da5315839aef26db86d3e49b90393e4899d"
SHA256 = "06e896f762abe94dcbf8bad85b7185d5c6fdf93925c8b97548a7b44f7dd269a8"
KIND = "antezero-run95"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STATS = {"decisions": 0, "sim_best_illegal": {}, "none_mapped": {}, "multi_step": 0, "pending_played": 0}
SEED_CHARS = "123456789ABCDEFGHIJKLMNPQRSTUVWXYZ"

RANK_ID = {"2": 2, "3": 3, "4": 4, "5": 5, "6": 6, "7": 7, "8": 8, "9": 9, "10": 10, "Jack": 11, "Queen": 12, "King": 13, "Ace": 14}
RANK_CODE = {2: "2", 3: "3", 4: "4", 5: "5", 6: "6", 7: "7", 8: "8", 9: "9", 10: "T", 11: "J", 12: "Q", 13: "K", 14: "A"}
SUIT_ORIGINAL = {"Diamonds": 0.001, "Clubs": 0.002, "Hearts": 0.003, "Spades": 0.004}
# the environment settings Run95 trained with (checkpoints/az_run95_d384_l8_u11900/config.json at 31184da), but disable_softlocks, which is off
# here (the game refuses those pack skips): the checkpoint itself holds only the model's shape
ENDLESS_ANTE, HIDE_FACE_DOWN = 16, True
# a blind's multiplier of the ante's base (the game's P_BLINDS .mult): the obs reads it
BLIND_MULT = {"bl_small": 1, "bl_big": 1.5, "bl_wall": 4, "bl_final_vessel": 6, "bl_needle": 1}


def venv_dir():
    return os.path.join(sys.prefix, "az-run95")


def import_path():
    """AnteZero's code at 31184da and our bridge, from the venv's az-run95 folder (reproduce/antezero/run95_setup.sh); ahead of the venv's own
    antezero_sim (4fe07f7's), in this process only."""
    d = venv_dir()
    for p in (os.path.join(d, "agent", "src"), os.path.join(d, "site")):
        if p not in sys.path:
            sys.path.insert(0, p)
    mod = sys.modules.get("antezero_sim")
    if mod is not None and not hasattr(mod, "balatro_obs_layout"):
        raise RuntimeError("another antezero_sim (not 31184da's) is already imported in this process")


def is_run95(path):
    """An RLBalatro-policy checkpoint of AnteZero's trainer (Run95's `last.pt`): `model` and `config` = {d_model, layers, heads, deck_emb} (their
    train.py model_config), and no `provenance` (this repository's checkpoints have one)."""
    import torch
    try:
        ck = torch.load(path, map_location="cpu", weights_only=False, mmap=True)
    except Exception:
        return False
    cfg = ck.get("config") if isinstance(ck, dict) else None
    return isinstance(cfg, dict) and "provenance" not in ck and "model" in ck and {"d_model", "layers", "heads", "deck_emb"} <= set(cfg)


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def short_seed(name):
    """An 8-character seed in the game's alphabet, named by `name` (AnteZero's streams take the seed after their keys)."""
    h = hashlib.sha256(str(name).encode()).digest()
    return "".join(SEED_CHARS[b % len(SEED_CHARS)] for b in h[:8])


# ---------------- the dump, from the player view ----------------

def _multiset_minus(pool, taken):
    def key(c):
        return (c.get("suit"), c.get("id"), c.get("enhancement"), c.get("edition"), c.get("seal"), c.get("bonus_chips"))
    left = list(pool)
    for c in taken:
        k = key(c)
        for i, x in enumerate(left):
            if key(x) == k:
                del left[i]
                break
    return left


class Ids:
    def __init__(self):
        self.n = 0

    def __call__(self):
        self.n += 1
        return self.n


def playing_card(c, ids, facing="front", area_card=True):
    enh = c.get("enhancement")
    rank, suit = int(c.get("id") or 2), c.get("suit") or "Spades"
    ab = {"set": "Enhanced" if enh else "Default", "perma_bonus": c.get("bonus_chips") or 0, "forced_selection": False,
          "played_this_ante": False, "wheel_flipped": facing == "back" and not area_card, "couponed": False, "hands_played_at_create": 0}
    return {"ability": ab, "added_to_deck": True, "base_cost": 1, "card": f"{suit[0]}_{RANK_CODE[rank]}", "cost": 1, "sell_cost": 1,
            "debuff": bool(c.get("debuff")), "edition": c.get("edition"), "extra_cost": 0, "facing": facing, "key": enh or "c_base",
            "perma_bonus": c.get("bonus_chips") or 0, "rank": rank, "seal": c.get("seal"), "sort_id": ids(), "suit": suit,
            "suit_nominal_original": SUIT_ORIGINAL.get(suit, 0.004), "times_played": 0}


def item_card(x, ids, facing="front"):
    """A joker, consumable, voucher, booster or shop item of the view as a dump card (its ability as the view shows it, every primitive)."""
    ab = dict(x.get("ability") or {})
    extra = ab.get("extra")
    if isinstance(extra, dict):
        ab["extra"] = {k: v for k, v in extra.items() if not isinstance(v, (dict, list))}
    ab.setdefault("set", x.get("set"))
    for flag in ("eternal", "perishable", "rental"):
        if x.get(flag):
            ab[flag] = True
    if x.get("perish_tally") is not None:
        ab["perish_tally"] = x["perish_tally"]
    ab.setdefault("extra_value", 0)
    ab.setdefault("couponed", False)
    ab.setdefault("hands_played_at_create", 0)
    out = {"ability": ab, "added_to_deck": True, "base_cost": x.get("cost") or 0, "cost": x.get("cost") or 0, "sell_cost": x.get("sell") or 0,
           "debuff": bool(x.get("debuff")), "edition": x.get("edition"), "extra_cost": 0, "facing": facing, "key": x.get("key"), "sort_id": ids()}
    card = x.get("card")
    if ab.get("set") in ("Default", "Enhanced") and isinstance(card, dict):
        pc = playing_card(card, ids)
        pc.update(cost=out["cost"], sell_cost=out["sell_cost"], base_cost=out["base_cost"], sort_id=out["sort_id"])
        return pc
    return out


def view_dump(view, template, memory=None, center=None):
    """AnteZero's state dump (the shape of its `state.lua`) of the world this player view shows. `template`: AnteZero's new-run dump for the
    deck and stake (run95_bridge.Env.new_run_dump), for every field the view doesn't show. `memory`: what this adapter kept from the run's
    earlier decisions (the last hand played, the last state before a pack). `center(key)`: a card's definition (the judge's view_center), for a
    face-down joker's values."""
    memory = memory or {}
    o = view["observe"]
    d = json.loads(json.dumps(template))
    ids = Ids()
    state = o.get("state")
    d["state"] = state
    for k, v in (("ante", "ante"), ("round", "round"), ("dollars", "money"), ("chips", "chips"), ("hands_left", "hands_left"),
                 ("discards_left", "discards_left"), ("reroll_cost", "reroll_cost"), ("free_rerolls", "free_rerolls"),
                 ("interest_cap", "interest_cap"), ("interest_amount", "interest_amount"), ("bankrupt_at", "bankrupt_at"),
                 ("hand_limit", "hand_size"), ("joker_limit", "joker_slots"), ("consumable_limit", "consumable_slots")):
        if o.get(v) is not None:
            d[k] = o[v]
    d["hand_real_limit"], d["joker_real_limit"], d["consumable_real_limit"] = d["hand_limit"], d["joker_limit"], d["consumable_limit"]
    d["won"] = bool(o.get("won"))
    d["win_notified"] = d["won"]
    d["sort_mode"] = o.get("hand_sort") or "desc"
    d["blind_on_deck"] = o.get("blind_on_deck")
    d["blind_choices"] = {k: v for k, v in (o.get("blind_choices") or {}).items() if v}
    d["blind_states"] = dict(o.get("blind_states") or d["blind_states"])
    tags = o.get("skip_tags") or {}
    d["blind_tags"] = {k: tags.get(k) for k in ("Small", "Big") if tags.get(k)}
    vouchers = list(o.get("vouchers") or [])
    d["used_vouchers"] = sorted(vouchers)
    has = set(vouchers)
    d["discount_percent"] = 50 if "v_liquidation" in has else 25 if "v_clearance_sale" in has else 0
    d["edition_rate"] = 4 if "v_glow_up" in has else 2 if "v_hone" in has else 1
    d["tarot_rate"] = 32 if "v_tarot_tycoon" in has else 9.6 if "v_tarot_merchant" in has else template["tarot_rate"]
    d["planet_rate"] = 32 if "v_planet_tycoon" in has else 9.6 if "v_planet_merchant" in has else template["planet_rate"]
    if "v_magic_trick" in has:
        d["playing_card_rate"] = 4
    d["shop_joker_max"] = template["shop_joker_max"] + int("v_overstock_norm" in has) + int("v_overstock_plus" in has)
    d["rr_reroll_cost"] = template["rr_reroll_cost"] - 2 * int("v_reroll_surplus" in has) - 2 * int("v_reroll_glut" in has)
    d["rr_hands"] = template["rr_hands"] + int("v_grabber" in has) + int("v_nacho_tong" in has)
    d["rr_discards"] = template["rr_discards"] + int("v_wasteful" in has) + int("v_recyclomancy" in has)
    # the hands, as the run info screen shows them
    levels = o.get("hand_levels") or {}
    for name, h in d["hands"].items():
        lv = levels.get(name)
        if lv:
            d["hands"][name] = {"level": lv.get("level"), "chips": lv.get("chips"), "mult": lv.get("mult"), "played": lv.get("played"),
                                "played_this_round": lv.get("played_this_round"), "visible": bool(lv.get("visible"))}
    d["hands_played"] = sum(h["played"] for h in d["hands"].values())
    d["hands_played_round"] = sum(h["played_this_round"] for h in d["hands"].values())
    most = max(d["hands"].items(), key=lambda kv: (kv[1]["played"], -list(d["hands"]).index(kv[0])))
    if most[1]["played"] > 0:
        d["most_played"] = most[0]
    d["last_hand_played"] = memory.get("last_hand")
    d["discards_used"] = max(0, d["rr_discards"] - (o.get("discards_left") or 0)) if state == "SELECTING_HAND" else 0
    jokers = o.get("jokers") or []
    d["probabilities"] = 2 ** sum(1 for j in jokers if j.get("key") == "j_oops")
    # skips: blinds met (3 an ante, and this ante's met so far) less the rounds played
    states = d["blind_states"]
    met = sum(1 for s in ("Small", "Big", "Boss") if states.get(s) in ("Defeated", "Skipped"))
    if state == "SELECTING_HAND" or (state or "").endswith("_PACK") and states.get(o.get("blind_on_deck") or "") == "Current":
        met += 1
    d["skips"] = max(0, 3 * (int(d["ante"]) - 1) + met - int(d["round"]))
    # round targets
    rt = o.get("round_targets") or {}
    idol = rt.get("idol") or {}
    if idol.get("rank"):
        rid = RANK_ID.get(str(idol["rank"]), 14)
        d["idol_card"] = {"id": rid, "rank": str(idol["rank"]), "suit": idol.get("suit")}
        d["idol"] = {"rank": rid, "suit": idol.get("suit")}
    if rt.get("mail"):
        mid = RANK_ID.get(str(rt["mail"]), 14)
        d["mail_card"], d["mail"] = {"id": mid, "rank": str(rt["mail"])}, mid
    for k in ("ancient", "castle"):
        if rt.get(k):
            d[k] = rt[k]
    # the blind
    b = o.get("blind")
    if b:
        key = b.get("key") or ""
        d["blind"] = {"name": b.get("name"), "chips": b.get("target"), "dollars": b.get("dollars"), "disabled": bool(b.get("disabled")),
                      "mult": BLIND_MULT.get(key, 2), "triggered": False, "prepped": True,
                      "hands": sorted(n for n, h in d["hands"].items() if key == "bl_eye" and h["played_this_round"] > 0),
                      "only_hand": b.get("only_hand") if key == "bl_mouth" and isinstance(b.get("only_hand"), str) else None, "discards_sub": 0, "hands_sub": b.get("hands_sub") or 0}
    else:
        d["blind"] = dict(template["blind"])
    d["facing_blind"] = state == "SELECTING_HAND"
    d["blind_selected"] = b.get("name") if b and state == "SELECTING_HAND" else None
    d["last_blind_boss"] = bool(b and b.get("boss")) and state in ("ROUND_EVAL", "SHOP")
    d["tag_info"] = [{"key": t, "triggered": False, "orbital": None} for t in (o.get("tags") or [])]
    d["orbital_choices"] = []
    # the cards: the hand, the deck screen's unseen pool (dealt over the draw pile and the hand's face-down slots), the discard pile (the full deck
    # less both)
    remaining = list(view.get("remaining") or o.get("deck") or [])
    pool = list(remaining)
    hand = []
    for c in o.get("hand") or []:
        if c.get("face_down"):
            hand.append(("down", c))
        else:
            hand.append(("up", c))
    d["hand"] = []
    for kind, c in hand:
        if kind == "up":
            d["hand"].append(playing_card(c, ids))
        else:
            src = pool.pop() if pool else {"id": 2, "suit": "Spades"}
            pc = playing_card(src, ids, facing="back", area_card=False)
            d["hand"].append(pc)
    d["deck"] = [playing_card(c, ids, facing="back") for c in pool]
    shown = [c for k, c in hand if k == "up"]
    d["discard"] = [playing_card(c, ids) for c in _multiset_minus(_multiset_minus(o.get("full_deck") or [], remaining), shown)]
    # jokers: a face-down one is one the view's memory saw face up (harness/view.lua H.view_note), in its sell-button group
    seen = list((view.get("memory") or {}).get("jokers") or [])
    up = [j.get("key") for j in jokers if not j.get("face_down")]
    unknown = _multiset_minus([{"id": k} for k in seen], [{"id": k} for k in up])
    d["jokers"] = []
    for j in jokers:
        if not j.get("face_down"):
            d["jokers"].append(item_card(j, ids))
            continue
        key = unknown.pop(0)["id"] if unknown else "j_joker"
        defn = (center(key) if center else None) or {}
        cfg = defn.get("config") or {}
        ab = {"set": "Joker", "mult": cfg.get("mult") or 0, "x_mult": cfg.get("Xmult") or 1, "extra": cfg.get("extra") if isinstance(
              cfg.get("extra"), dict) else (cfg.get("extra") or 0), "extra_value": 0, "h_size": cfg.get("h_size") or 0,
              "t_mult": cfg.get("t_mult") or 0, "t_chips": cfg.get("t_chips") or 0, "d_size": cfg.get("d_size") or 0}
        d["jokers"].append(item_card({"key": key, "set": "Joker", "ability": ab, "cost": defn.get("cost") or 0, "sell": 0}, ids, facing="back"))
    d["consumables"] = [item_card(c, ids) for c in o.get("consumables") or []]
    d["shop_open"] = state == "SHOP"
    d["shop_jokers"] = [item_card(c, ids) for c in o.get("shop") or []] if state == "SHOP" else []
    d["shop_vouchers"] = [item_card(c, ids) for c in o.get("vouchers_for_sale") or []] if state == "SHOP" else []
    d["shop_booster"] = [item_card(c, ids) for c in o.get("boosters") or []] if state == "SHOP" else []
    if state == "SHOP":
        for i, c in enumerate(d["shop_booster"]):
            c["ability"].setdefault("booster_pos", i + 1)
        if d["shop_vouchers"]:
            d["voucher"] = d["shop_vouchers"][0]["key"]
        d["used_packs"] = [c["key"] for c in d["shop_booster"]][:2]
        d["used_packs"] += ["USED"] * (2 - len(d["used_packs"]))
        d["reroll_cost_increase"] = max(0, (o.get("reroll_cost") or 0) - d["rr_reroll_cost"]) if not o.get("free_rerolls") else 0
    else:
        d["used_packs"] = []
    d["first_shop_buffoon"] = int(d["round"]) >= 1 or state == "SHOP"
    if o.get("pack") is not None and (state or "").endswith("_PACK"):
        d["pack_cards"] = [item_card(c, ids) for c in o.get("pack") or []]
        d["pack_choices"] = o.get("pack_choices")
        d["pack_size"] = max(len(d["pack_cards"]), 1)
        d["pack_interrupt"] = memory.get("before_pack") or ("SHOP" if int(d["round"]) >= 1 else "BLIND_SELECT")
    else:
        d["pack_cards"], d["pack_choices"], d["pack_interrupt"] = None, None, None
    d["used_jokers"] = sorted({c["key"] for c in d["jokers"]} | {c["key"] for c in d["shop_jokers"] if c.get("key", "").startswith("j_")})
    d["sort_id"] = ids.n + 1
    d["challenge"] = None
    d["locked"], d["tags_locked"] = [], []
    return d


# ---------------- harness moves ----------------

def _cards(mask):
    return [i + 1 for i in range(32) if mask >> i & 1]


def harness_text(line):
    """A game action as AnteZero writes it (`Action`'s text, `BalEnv`'s script) -> the harness move text (harness/env.lua, 1-based). The same
    table as reproduce/antezero/lockstep.py translate, which Z3 replayed move for move."""
    p = line.split()
    op, args = p[0], [int(x) for x in p[1:] if x.lstrip("-").isdigit()]
    simple = {"select": "select_blind", "skip": "skip_blind", "reroll_boss": "reroll_boss", "cash_out": "cash_out", "end_shop": "end_shop",
              "reroll": "reroll", "skip_pack": "skip_pack"}
    if op in simple:
        return simple[op]
    if op in ("play", "discard"):
        return f"{op} " + ",".join(map(str, _cards(args[0])))
    slot = {"sell_joker": "sell_joker", "sell_consumable": "sell_consumable", "buy": "buy", "redeem": "redeem", "open": "open_pack"}
    if op in slot:
        return f"{slot[op]} {args[0] + 1}"
    targeted = {"use": "use_consumable", "buy_use": "buy_and_use", "pick": "pick"}
    if op in targeted:
        c = _cards(args[1]) if len(args) > 1 else []
        return f"{targeted[op]} {args[0] + 1}" + (" " + ",".join(map(str, c)) if c else "")
    if op in ("move_joker", "move_hand"):
        return f"{op} {args[0] + 1}>{args[1] + 1}"
    if op == "sort":
        return "sort_suit" if args and args[0] == 1 else "sort_rank"
    raise ValueError(f"no harness move for AnteZero's {line!r}")


def _base(t):
    return t.split(" lead ", 1)[0].split(" src ", 1)[0]


def play_forms(moves_hand, play_line):
    """A play after `move_hand` reorders: the harness forms of the same cards in the order they score (led by the first of them)."""
    order = list(range(1, 33))
    for ln in moves_hand:
        a, b = [int(x) for x in ln.split()[1:3]]
        c = order.pop(a)
        order.insert(b, c)
    played = [order[i - 1] for i in _cards(int(play_line.split()[1]))]
    cards = sorted(played)
    s = ",".join(map(str, cards))
    return [f"play {s} lead {played[0]}", f"play {s}"]


def own_lines(lines):
    """The game actions an environment step's own action played, without the ones auto_advance played after it: leading reorders
    (move_hand / move_joker), then at most one other action unless the reorders were the action."""
    out = []
    for ln in lines:
        op = ln.split()[0]
        if op in ("move_hand", "move_joker"):
            out.append(ln)
            continue
        if out and out[-1].split()[0] == "move_joker":
            break
        out.append(ln)
        break
    return out


def find_text(texts, forms):
    at = {}
    for i, t in enumerate(texts):
        at.setdefault(t, i)
    for f in forms:
        if f in at:
            return at[f]
    for f in forms:
        if _base(f) in at:
            return at[_base(f)]
    for f in forms:
        led = [(int(t.rsplit(" ", 1)[1]), i) for i, t in enumerate(texts) if t != _base(t) and _base(t) == _base(f)
               and t.rsplit(" ", 1)[1].isdigit()]
        if led:
            return min(led)[1]
    return None


# ---------------- the network ----------------

@contextlib.contextmanager
def greedy_draws():
    """Their Policy.act / pick_cards draw with torch.multinomial; at temperature 0 each draw is its most likely outcome."""
    import torch
    real = torch.multinomial

    def argmax(p, n=1, replacement=False, **kw):
        return p.argmax(-1, keepdim=True)
    torch.multinomial = argmax
    try:
        yield
    finally:
        torch.multinomial = real


class Run95:
    """AnteZero's Run95 network and one run's sim::balatro environment. `decide(view, texts)` -> (scores over `texts`, value)."""

    def __init__(self, path, temp=0.0, check_sha=True):
        import_path()
        import torch
        import run95_bridge
        from antezero_agent.models.rl_policy import Policy
        from antezero_agent.rl_env import HS_CTX, SEL_FEATURES, SEL_VERBS, _layout
        from antezero_agent.models import hand_select as HS
        self.torch, self.B, self.HS = torch, run95_bridge, HS
        self.path, self.sha256 = os.path.abspath(path), sha256(path)
        if check_sha and self.sha256 != SHA256:
            print(f"run95: {path} sha256 {self.sha256} is not Run95's ({SHA256}); loaded as kind {KIND}", file=sys.stderr, flush=True)
        ck = torch.load(path, map_location="cpu", weights_only=False)
        c = ck["config"]
        self.cfg = c
        groups, self.obs_size = _layout()
        self.model = Policy(groups, c["d_model"], c["layers"], c["heads"], deck_emb=bool(c["deck_emb"]))
        self.model.load_state_dict(ck["model"])
        self.model.eval()
        del ck
        self.temp = float(temp)
        self.n_sel, self.n_verbs, self.hs_ctx = len(SEL_FEATURES), len(SEL_VERBS), HS_CTX
        self.env = run95_bridge.Env(endless_ante=ENDLESS_ANTE, disable_softlocks=False, hide_face_down=HIDE_FACE_DOWN)
        self.templates = {}
        self.run, self.calls, self.memory, self.pending, self.last_key = "", 0, {}, [], None
        self.g0 = os.environ.get("RUN95_G0") == "1"

    # -- the run --
    def start_run(self, name):
        self.run, self.calls, self.memory, self.pending, self.last_key = str(name), 0, {}, [], None
        self.env = self.B.Env(endless_ante=ENDLESS_ANTE, disable_softlocks=False, hide_face_down=HIDE_FACE_DOWN)

    def template(self, back, stake):
        k = (back, int(stake))
        if k not in self.templates:
            self.templates[k] = json.loads(self.B.Env.new_run_dump("RUN95TPL", back, int(stake)))
        return self.templates[k]

    def load(self, view, resample, center=None):
        o = view["observe"]
        back = o.get("back") or "b_red"
        if o.get("challenge") or back == "b_challenge":
            back = "b_red"            # AnteZero's convention for a challenge (rl_env.py): their sim has no challenge rules
        dump = view_dump(view, self.template(back, int(o.get("stake") or 1)), self.memory, center)
        self.env.load(json.dumps(dump), resample)
        # the environment's own record of this phase (sim::balatro masks a second joker reorder in one phase): kept by this adapter
        side = self.env.side()
        side["joker_ordered_in_phase"] = self.memory.get("ordered_in") == o.get("state")
        self.env.set_side(side)
        return dump

    # -- one decision --
    def arrays(self):
        obs = np.zeros(self.obs_size, dtype=np.float32)
        sel = np.zeros(self.n_sel, dtype=np.float32)
        mask = np.zeros(152, dtype=np.uint8)
        specs = np.zeros((self.n_verbs, 3), dtype=np.int32)
        hctx = np.zeros(self.hs_ctx, dtype=np.int32)
        self.env.observe(obs, sel, mask, specs, hctx)
        return obs, sel, mask, specs, hctx

    def candidates(self, depth=0):
        """[(log-prob, action, picks, own game-action lines)] for every action the copy's mask allows, most likely first."""
        torch, m = self.torch, self.model
        obs, sel, mask, specs, hctx = self.arrays()
        x = torch.from_numpy(np.concatenate([obs, sel]))[None]
        mk = torch.from_numpy(mask.astype(bool))[None]
        sp = torch.from_numpy(specs).long()[None]
        hc = torch.from_numpy(hctx)[None]
        out = []
        with torch.no_grad():
            f = m(x, extra=True)
            logits, value = f[0], f[1]
            lp_a, _ = m.action_dist(logits, f[3], mk)
            lp = lp_a[0].float()
            legal = [int(a) for a in torch.argsort(lp, descending=True) if mask[int(a)]]
            for a in legal:
                at = torch.tensor([a])
                vi = m.sel_vmap[at]
                lo, hi, el = sp.gather(1, vi.clamp(min=0)[:, None, None].expand(-1, 1, 3)).squeeze(1).unbind(1)
                hi = torch.where(vi >= 0, hi, torch.full_like(hi, -1))
                picks, lp_pk = [], 0.0
                if int(vi[0]) >= 0 and int(hi[0]) >= 0:
                    tgt = torch.where((vi >= 0) & (hi >= 0), m.sel_ht[vi.clamp(min=0)], -1)
                    msk = self.HS.HandMasker(hc, tgt, boss=True, ctx_host=hctx[None])
                    draws = greedy_draws() if self.temp == 0.0 else contextlib.nullcontext()
                    with draws:
                        pk, lpk, _ = m.pick_cards(f[2].float(), f[3].float(), vi, lo, hi, el, hand_info=f[4], masker=msk,
                                                  joker_h=f[5].float())[:3]
                    picks, lp_pk = [int(c) for c in pk[0] if int(c) >= 0], float(lpk[0])
                self.env.save()
                info, lines = self.env.step(a, picks)
                own = own_lines(lines)
                if not own and not info["illegal"] and depth < 3 and not self.env.over:
                    sub = self.candidates(depth + 1)[0]          # a step that plays nothing yet: the copy steps on to its next choice
                    own = sub[0][3] if sub else []
                    STATS["multi_step"] += 1
                self.env.restore()
                out.append((float(lp[a]) + lp_pk, a, picks, own, bool(info["illegal"])))
        out.sort(key=lambda t: -t[0])
        return out, float(value.reshape(-1)[0])

    def score(self, texts):
        """On the game loaded now: (scores over `texts`, value, the game actions of the best action that plays a listed move, whether Run95's
        own best action plays none)."""
        scores = np.full(len(texts), -np.inf, dtype=np.float64)
        cands, value = self.candidates()
        first, chosen, best_illegal = True, None, False
        for lp, a, picks, own, illegal in cands:
            if illegal or not own:
                continue
            if own[-1].split()[0] == "play" and len(own) > 1:
                forms = play_forms(own[:-1], own[-1])
            else:
                forms = [harness_text(own[0])]
                if forms[0].startswith("play "):
                    forms = [forms[0], forms[0] + " lead " + forms[0].split()[1].split(",")[0]]
            i = find_text(texts, forms)
            if i is None:
                best_illegal = best_illegal or first
                first = False
                continue
            first = False
            if lp > scores[i]:
                scores[i] = lp
                if chosen is None:
                    chosen = own
        return scores, value, chosen, best_illegal

    def decide(self, view, texts, center=None, kind="run"):
        """Scores over `texts` (the world's own move list) and Run95's value: each move the log-probability of Run95's best action that plays
        it, -inf where none does."""
        key = json.dumps(view, sort_keys=True)[:100000]
        new = key != self.last_key
        self.last_key = key
        if new:
            self.calls += 1
            # the last hand played: the one whose play count went up since the run's previous decision (the run info screen's counts)
            played = {k: (v or {}).get("played") or 0 for k, v in (view["observe"].get("hand_levels") or {}).items()}
            before = self.memory.get("played")
            if before:
                up = [k for k, n in played.items() if n > before.get(k, 0)]
                if up:
                    self.memory["last_hand"] = up[0]
            self.memory["played"] = played
        self.load(view, short_seed(f"{self.run}-{self.calls}"), center)
        scores = np.full(len(texts), -np.inf, dtype=np.float64)
        if self.pending and new:
            t = self.pending.pop(0)
            i = find_text(texts, [t])
            if i is not None:
                scores[i] = 0.0
                STATS["pending_played"] += 1
                return scores, 0.0
            self.pending = []
        scores, value, chosen, best_illegal = self.score(texts)
        if self.g0 and new:
            # G0 (docs/hypotheses-reweight.md): the same world refilled from another seed must give the same move
            self.load(view, short_seed(f"g0-{self.run}-{self.calls}"), center)
            other = self.score(texts)[0]
            STATS["g0_checked"] = STATS.get("g0_checked", 0) + 1
            if np.isfinite(scores).any() and int(np.argmax(other)) != int(np.argmax(scores)):
                STATS.setdefault("g0_diff", []).append({"run": self.run, "decision": self.calls, "state": view["observe"].get("state"),
                                                        "move": texts[int(np.argmax(scores))], "other": texts[int(np.argmax(other))]})
        if new and best_illegal:
            STATS["sim_best_illegal"][kind] = STATS["sim_best_illegal"].get(kind, 0) + 1
        if new:
            STATS["decisions"] += 1
            if chosen is None:
                STATS["none_mapped"][kind] = STATS["none_mapped"].get(kind, 0) + 1
            elif chosen[0].split()[0] == "move_joker":
                self.pending = [harness_text(ln) for ln in chosen[1:]]
                self.memory["ordered_in"] = view["observe"].get("state")
            st = view["observe"].get("state") or ""
            if self.memory.get("ordered_in") not in (None, st):
                self.memory["ordered_in"] = None
            if not st.endswith("_PACK"):
                self.memory["before_pack"] = st
        if not np.isfinite(scores).any():
            scores[:] = 0.0                 # no action of Run95's plays a move the game offers: the game's first move (counted)
        return scores, value


# ---------------- behind the bot's model interface ----------------

def current_view(sim):
    """The player view of the world the bot is in: the judge's `view` read in a copy it serves (train/agent_main.py RemoteSim), else the same
    message built in process (tools/cplus3_judge.py view_message)."""
    if hasattr(sim, "link"):
        return sim.call("view", ())
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    from cplus3_judge import view_message
    return view_message(sim)


class Run95Model:
    """What train/rollout.py calls as the model: model(*batch) -> (scores over the current world's moves, value). It reads the world itself
    (current_view, H.view_action_texts), so the batch (this repository's encoding) isn't used. state_dict / load_state_dict keep nothing: its
    weights are Run95's, loaded once."""

    def __init__(self, sim, path, temp=0.0):
        self.sim, self.net = sim, Run95(path, temp)
        self.kind = KIND

    def start_run(self, name, kind="run"):
        self.net.start_run(name)
        self.run_kind = kind

    def __call__(self, *batch):
        import torch
        H = self.sim.H
        n = int(H.view_actions())
        texts = str(H.view_action_texts()).split("\n") if n else []
        view = current_view(self.sim)
        center = (lambda k: _plain(H.view_center(k)))
        scores, value = self.net.decide(view, texts, center, getattr(self, "run_kind", "run"))
        return torch.tensor(scores, dtype=torch.float32)[None], torch.tensor([value])

    def eval(self):
        return self

    def state_dict(self):
        return {}

    def load_state_dict(self, state, strict=True):
        return None

    def parameters(self):
        return iter(())


def _plain(x):
    if x is None:
        return None
    if isinstance(x, dict):
        return x
    try:
        return {k: (_plain(v) if hasattr(v, "items") else v) for k, v in x.items()}
    except Exception:
        return None
