"""The chance that one look at the shop shows a joker, from the game itself (docs/hypotheses-cplusplus.md, 2026-12-23, the last-shop task).

  python3 tools/shop_odds.py --src <game source> [--joker j_dna] [--looks 60000] [--workers 8]

Two ways, on Blue Deck at Gold with everything unlocked and no joker held:
- rule: the game's rates and pool as the run has them (create_card_for_shop, get_current_pool): cards a look x a card is a joker x its
  rarity x 1 of that rarity's pool. The rarity cuts, 0.7 and 0.95, are read from the source.
- dealt: the game's own reroll button pressed that many times, and the looks that showed it.
Prints one JSON line.
"""
import argparse
import json
import math
import multiprocessing as mp
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, d) for d in ("train", "harness")]

LUA = r"""
local H = ...
function H.odds_rates()
  local g = G.GAME
  return table.concat({ g.joker_rate, g.tarot_rate, g.planet_rate, g.playing_card_rate, g.spectral_rate or 0, g.shop.joker_max }, " ")
end
function H.odds_pool(rarity)      -- how many jokers of this rarity the game can deal now
  local n = 0
  for _, k in ipairs((get_current_pool("Joker", ({ 0, 0.8, 1 })[rarity], nil, "sho"))) do if k ~= "UNAVAILABLE" then n = n + 1 end end
  return n
end
function H.odds_looks(key, looks)      -- the game's reroll, pressed with the money for it put back each time
  local hits = 0
  for _ = 1, looks do
    G.GAME.dollars, G.GAME.current_round.reroll_cost_increase, G.GAME.current_round.reroll_cost = 1000, 0, 5
    G.FUNCS.reroll_shop(nil)
    if H.settle() < 0 then error("never settled") end
    for _, c in ipairs(G.shop_jokers.cards) do if c.config.center.key == key then hits = hits + 1; break end end
  end
  return hits
end
"""


def in_shop(src, seed):
    """A game at its first shop. How it got there doesn't matter to the odds, so the first blind is made to need 1 chip."""
    from env import BalatroEnv
    env = BalatroEnv(src, mode="subsets")
    env.reset(seed, "b_blue", 8)
    for _ in range(50):
        state = env.H.state_name()
        if state == "SHOP":
            return env
        if state == "SELECTING_HAND":
            env.lua.globals().G.GAME.blind.chips = 1
        acts = env.legal_actions()
        env.step(next((x for x in acts if x[0] in ("select_blind", "play")), acts[0]))
    raise SystemExit("no shop reached")


def deal(job):
    src, key, looks, w = job
    env = in_shop(src, f"ODDS{w}")
    env.lua.execute(LUA, env.H)
    rates = [float(x) for x in str(env.H.odds_rates()).split()]
    c = env.lua.globals().G.P_CENTERS[key]
    return {"rates": rates, "rarity": int(c.rarity), "pool": int(env.H.odds_pool(c.rarity)), "hits": int(env.H.odds_looks(key, looks)), "looks": looks}


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--src", required=True)
    ap.add_argument("--joker", default="j_dna")
    ap.add_argument("--looks", type=int, default=60000)
    ap.add_argument("--workers", type=int, default=8)
    a = ap.parse_args()
    with open(os.path.join(a.src, "functions", "common_events.lua")) as f:
        rare, uncommon = map(float, re.search(r"rarity > ([\d.]+) and 3\) or \(rarity > ([\d.]+) and 2\) or 1", f.read()).groups())
    with mp.get_context("spawn").Pool(a.workers) as pool:
        got = pool.map(deal, [(a.src, a.joker, a.looks // a.workers, w) for w in range(a.workers)])
    *rates, cards = got[0]["rates"]
    share = {1: uncommon, 2: rare - uncommon, 3: 1 - rare}[got[0]["rarity"]]
    card = rates[0] / sum(rates) * share / got[0]["pool"]
    hits, looks = sum(g["hits"] for g in got), sum(g["looks"] for g in got)
    p, half = hits / looks, 1.96 * math.sqrt(hits) / looks
    print(json.dumps({"joker": a.joker, "cards_a_look": cards, "joker_share": round(rates[0] / sum(rates), 4), "rarity_share": round(share, 4),
                      "pool": got[0]["pool"], "rule_percent": round(100 * cards * card, 4), "looks": looks, "hits": hits,
                      "dealt_percent": round(100 * p, 4), "dealt_low95": round(100 * (p - half), 4), "dealt_high95": round(100 * (p + half), 4)}))


if __name__ == "__main__":
    main()
