"""Which jokers could a won Gold game still have picked up in its ante 8 shops, and would it still have won?
(docs/hypotheses-v7.md, 2026-12-15, after chud's 20:50 message.) A Gold sticker goes to the jokers held at the win.

Part A replays each recorded win and lists every joker shown at ante 8 (shop slots, rerolls included, and the Buffoon
Packs the run opened) that isn't held at the win, with whether it could be taken there: the money in hand covers it,
and there is a free slot or a joker that can be sold for one.
Part B, for each takeable joker still on display as the run leaves its last shop, copies the process there: buys it,
selling one joker picked at random if there is no room, and plays the rest of the recorded moves by their text.

  python3 tools/late_shops.py --src <game source> --routes "<folder>/*.jsonl" --out <file.jsonl> [--sample N] [--workers 2]

Resumes: wins already in --out are skipped. Nothing here goes into wins/ or counts for a save."""
import argparse
import glob
import hashlib
import json
import os
import random
import sys
import threading
import time
from multiprocessing import Pool

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "train"))
LUA = r"""
local H = ...
-- Plays the legal move whose text (sim.py H.action_desc) is `text`; -2 if it isn't offered.
function H.step_text(text)
  local acts = H.legal_actions()
  local kind = text:match("^%S+")
  H._encoded_actions = acts
  for i = 1, #acts do
    if acts[i].type == kind and H.action_desc(i) == text then H._encoded_actions = nil; return H.step(acts[i]) end
  end
  H._encoded_actions = nil
  return -2
end
local function sellable()
  local out = {}
  for i, c in ipairs(G.jokers.cards) do if c:can_sell_card() then out[#out + 1] = i end end
  return out
end
-- One line per joker on offer now: key, position, cost, money covers it, free slot (or Negative), jokers that can be sold
function H.joker_offers()
  local shop = G.STATE == G.STATES.SHOP
  if not shop and G.STATE ~= G.STATES.BUFFOON_PACK then return "" end
  local area, out = shop and G.shop_jokers or G.pack_cards, {}
  local free = #G.jokers.cards < G.jokers.config.card_limit
  for i, c in ipairs(area and area.cards or {}) do
    if c.ability.set == "Joker" then
      local cost = shop and c.cost or 0
      local money = cost <= 0 or cost <= G.GAME.dollars - G.GAME.bankrupt_at
      local room = free or (c.edition and c.edition.negative) or false
      out[#out + 1] = table.concat({ c.config.center.key, i, cost, money and 1 or 0, room and 1 or 0, #sellable() }, " ")
    end
  end
  return table.concat(out, "\n")
end
function H.sellable() return table.concat(sellable(), " ") end
function H.joker_at(i) local c = G.jokers.cards[i]; return c and c.config.center.key end
function H.ante_now() return G.GAME.round_resets.ante end
"""
_SIM = {}


def sim_for(src, rec):
    from sim import Sim
    key = (rec["actions"], rec["enc"])
    if key not in _SIM:
        _SIM[key] = Sim(src, fast=True, mode=key[0], enc=key[1])
        _SIM[key].env.lua.execute(LUA, _SIM[key].H)
    return _SIM[key]


def offers(H):
    out = []
    for line in filter(None, (H.joker_offers() or "").split("\n")):
        k, i, cost, money, room, sell = line.split()
        out.append({"joker": k, "i": int(i), "cost": int(float(cost)), "free_slot": room == "1",
                    "takeable": money == "1" and (room == "1" or int(sell) > 0)})
    return out


def forked(fn):
    """fn's result, computed in a copy of this process: the game at this point is tried and thrown away."""
    r, w = os.pipe()
    pid = os.fork()
    if pid == 0:
        try:
            msg = json.dumps(fn())
        except BaseException as e:  # noqa: BLE001
            msg = json.dumps({"error": repr(e)[:300]})
        os.close(r)
        with os.fdopen(w, "w") as f:
            f.write(msg)
        os._exit(0)
    os.close(w)
    with os.fdopen(r) as f:
        msg = f.read()
    os.waitpid(pid, 0)
    return json.loads(msg) if msg else {"error": "the copy died"}


def swap(sim, o, sell, rest):
    """From the last shop, about to leave it: sell joker number `sell` (None = no sale), buy offer `o`, play `rest`."""
    H, why = sim.H, None
    sold = H.joker_at(sell) if sell else None
    if sell and H.step_text(f"sell_joker {sell}") < 0:
        why = "sale not offered"
    if why is None and H.step_text(f"buy {o['i']}") < 0:
        why = "buy not offered"
    for d in rest if why is None else []:
        if sim.env.done:
            break
        if H.step_text(d) < 0:
            why = f"not offered: {d}"
            break
    end = sim.env.jokers_held()
    holds = why is None and bool(H.game_won) and o["joker"] in end
    return {"joker": o["joker"], "sell": sell, "sold": sold, "holds": holds, "won": bool(H.game_won),
            "why": why or (None if holds else "lost" if not H.game_won else "gone by the win"), "end": end}


def one(job):
    src, r, rid, swaps, every = job
    t0 = time.time()
    out = {"id": rid, "seed": r["seed"], "back": r["back"], "from": r["_file"], "every_sale": every}
    try:
        sim = sim_for(src, r)
        desc, seen, tried = r["desc"], {}, []
        sim.env.reset(r["seed"], r["back"], r["stake"], None)
        H = sim.H
        H.game_won = False
        last = max((k for k, d in enumerate(desc) if d == "end_shop"), default=None)
        rng = random.Random("late-shops-" + rid)
        for k, d in enumerate(desc):
            if H.ante_now() == 8:
                now = offers(H)
                for o in now:
                    s = seen.setdefault(o["joker"], {"takeable": False, "free_slot": False})
                    s["takeable"] |= o["takeable"]
                    s["free_slot"] |= o["takeable"] and o["free_slot"]
                if k == last and swaps:
                    for o in now:
                        if not o["takeable"] or o["joker"] in r["jokers_held"]:
                            continue
                        can = [None] if o["free_slot"] else [int(x) for x in H.sellable().split()]
                        pick = rng.choice(can)               # the registered swap: one at random
                        for c in can if every else [pick]:
                            tried.append(forked(lambda: swap(sim, o, c, desc[last:])) | {"registered": c == pick})
            if k == last:
                out["last_shop_ante"] = int(H.ante_now())
            if H.step_text(d) < 0:
                return out | {"error": f"move {k} '{d}' not offered on the plain replay"}
        held = sim.env.jokers_held()
        if not H.game_won or sorted(held) != sorted(r["jokers_held"]):
            return out | {"error": f"plain replay: won {bool(H.game_won)}, held {held}, recorded {r['jokers_held']}"}
        out.update(held=held, passed_up={j: s for j, s in sorted(seen.items()) if j not in held}, swaps=tried)
    except Exception as e:  # noqa: BLE001
        return out | {"error": repr(e)[:500]}
    return out | {"seconds": round(time.time() - t0, 2)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", required=True)
    ap.add_argument("--routes", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--sample", type=int, default=0, help="the first N of a fixed random order (0 = all)")
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--no-swaps", action="store_true")
    ap.add_argument("--every-sale", action="store_true", help="with no room, try selling each joker, not one at random")
    ap.add_argument("--minutes", type=float, default=0, help="stop handing out wins after this long (0 = no limit)")
    a = ap.parse_args()
    recs = []
    for f in sorted(glob.glob(os.path.expanduser(a.routes))):
        for line in open(f):
            r = json.loads(line)
            if r.get("verified") and r["stake"] == 8:
                r["_file"] = os.path.basename(f)
                recs.append((hashlib.sha1(f"{r['_file']} {r['seed']} {r['back']}".encode()).hexdigest()[:16], r))
    recs.sort(key=lambda x: x[0])           # a fixed random order: by hash
    total = len(recs)
    recs = recs[:a.sample] if a.sample else recs
    done = {json.loads(line)["id"] for line in open(a.out)} if os.path.exists(a.out) else set()
    todo = [(a.src, r, i, not a.no_swaps, a.every_sale) for i, r in recs if i not in done]
    print(f"{total} wins, {len(recs)} asked for, {len(done)} done, {len(todo)} to do", flush=True)
    t0 = time.time()

    def feed():
        for j in todo:
            if a.minutes and time.time() - t0 > 60 * a.minutes:
                return
            yield j
    n = 0
    with open(a.out, "a") as f, Pool(a.workers) as pool:
        # one win at a time per worker, so the time limit holds
        gate = threading.Semaphore(a.workers * 2)

        def gated():
            for j in feed():
                gate.acquire()
                yield j
        for out in pool.imap_unordered(one, gated()):
            gate.release()
            f.write(json.dumps(out) + "\n")
            f.flush()
            n += 1
    print(f"{n} done in {time.time() - t0:.0f} s")


if __name__ == "__main__":
    main()
