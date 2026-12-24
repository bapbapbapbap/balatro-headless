"""One price for every missing joker in a Gold run (docs/hypotheses-cplusplus.md, 2026-12-24, the priced task). Search-free, no training, no copy of
the game. It plays add7's own move unless taking a missing joker, keeping one add7 would sell, or rerolling the last shop for one pays more:

    p(a) x (what a win ticks after it)  >  p0(a) x (what a win ticks with add7's own move)

p0(a), p(a): the chance of the Gold win from ante a's shop as add7 plays, and after a forced take there (Prices.cost = p0 / p). What a win ticks, in
runs of save time: the values of the missing jokers held, the ones a win tends to hold anyway, and the deck's Gold box while it is open.

A joker's value is E[T(S)] - E[T(S without it)], S being the open jokers and E[T(S)] the runs until each has been held at a Gold win. The waits are
taken as independent although one win ticks several, so this is an approximation. The rates are add7's under goals.Stake; the takes themselves
raise the rare jokers', so the values are a one-step improvement on that play, not the optimum. The numbers are train/prices.json (tools/prices.py).

While every open box is a Legendary (V about 0), it also looks for The Soul (docs/hypotheses-cplusplus.md, 2026-12-24, before fresh-003): an Arcana or
Spectral pack opened where add7 ends the shop, a Small or Big Blind skipped for a Charm or an Ethereal Tag, each worth P(Soul) x the pool's mean value.
The harness gives every run its seed, so the Gold Stake's steer (generate_starting_seed) never runs and The Soul draws from the whole pool, unless
the save deals its Gold seeds by the game's test (play_save.py --gold-steer, steered=True): then a run's first Soul makes an open Legendary.

    c = Priced(open_jokers, deck, deck_open)     open_jokers() -> the jokers without a Gold sticker; deck_open() -> the deck's Gold box is open
    a = c.choose(sim, policy, o, a)              a chooser for rollout.play_games (args.chooser); a: add7's own move
"""
import functools
import json
import math
import os

import numpy as np

from counts import LUA as COUNTS_LUA, Counts
from rehearse import LUA as SHOP_LUA, LAST_ANTE, lines

GOLD, REST_ON = 8, 10           # REST_ON: Gold wins under each pooled p, as under the win-counts test's prices
SOUL = "c_soul"
SOUL_LUA = r"""
local H = ...
-- The Soul in the open pack: its place, or nothing
function H.pack_souls()
  local out = {}
  for i, c in ipairs(G.pack_cards and G.pack_cards.cards or {}) do
    if c.config.center.key == "c_soul" then out[#out + 1] = tostring(i) end
  end
  return table.concat(out, "\n")
end
-- The Legendaries The Soul can make now, by the game's own pool (a given rarity draws nothing at random)
function H.legendary_pool()
  local out = {}
  for _, k in ipairs((get_current_pool("Joker", 1, true, "sou"))) do if k ~= "UNAVAILABLE" then out[#out + 1] = k end end
  return table.concat(out, "\n")
end
-- The run's first Legendary is still to be drawn: create_card hasn't used the Joker4 pool's stream yet
function H.legendary_ahead() return G.GAME.pseudorandom["Joker4"] == nil end
-- create_card rolls a pack's Tarot or Spectral card for The Soul only while it isn't banned and no Soul card exists, unless Showman is held
function H.soul_rolls()
  return not G.GAME.banned_keys["c_soul"] and not (G.GAME.used_jokers["c_soul"] and next(find_joker("Showman")) == nil)
end
-- The Arcana and Spectral packs in the shop: place, cards (Card:open deals ability.extra), price
function H.soul_packs()
  local out = {}
  for i, c in ipairs(G.shop_booster and G.shop_booster.cards or {}) do
    local kind = c.config.center.kind
    if kind == "Arcana" or kind == "Spectral" then out[#out + 1] = table.concat({ i, c.ability.extra, c.cost }, " ") end
  end
  return table.concat(out, "\n")
end
-- The cards of the pack the tag a skip gives opens (the Tag in the blind's box, the one G.FUNCS.skip_blind adds); tag.lua: the Charm Tag opens
-- p_arcana_mega_1 or _2, the Ethereal Tag p_spectral_normal_1. 0 for any other tag
local TAG_PACK = { tag_charm = "p_arcana_mega_1", tag_ethereal = "p_spectral_normal_1" }
function H.skip_pack()
  local deck = G.GAME.blind_on_deck
  local box = (deck == "Small" or deck == "Big") and G.blind_select_opts and G.blind_select_opts[deck:lower()]
  local e = box and box:get_UIE_by_ID("tag_container")
  local pack = e and e.config.ref_table and TAG_PACK[e.config.ref_table.key]
  return pack and G.P_CENTERS[pack].config.extra or 0
end
"""
LOOKS = ("open_pack", "skip_blind")       # moves made only to look for The Soul
SOUL_ROLL = 0.997              # create_card: a card is The Soul when pseudorandom(...) > 0.997


def soul_chance(cards):
    """The chance a pack of this many Tarot or Spectral cards holds The Soul (the Black Hole roll after it in a Spectral card is left out)."""
    return 1 - SOUL_ROLL ** int(cards)


class Prices:
    """What train/prices.json says, as prices."""

    def __init__(self, path=os.path.join(os.path.dirname(os.path.abspath(__file__)), "prices.json")):
        with open(path) as f:
            d = json.load(f)
        self.rates = {k: (w + 0.5) / d["runs"] for k, w in d["jokers"].items()}
        shown = {k: d["stake"].get(k, (0, 0)) for k in d["jokers"]}
        self.at_a_win = {k: (w + shown[k][1]) / (d["wins"] + shown[k][0]) for k, w in d["jokers"].items()}
        self.decks = {k: runs / wins for k, (runs, wins) in d["decks"].items()}
        # {ante: p0 / p}. Neighbours are pooled until they hold REST_ON forced wins, what is left over joins the last. Both sides cover the
        # same forced games: their wins at p0, ante by ante, over the wins they had
        pools = [[[], 0.0, 0]]
        for a, (games, won, forced, forced_won) in sorted((int(a), x) for a, x in d["antes"].items()):
            if pools[-1][2] >= REST_ON:
                pools.append([[], 0.0, 0])
            pools[-1] = [pools[-1][0] + [a], pools[-1][1] + forced * won / games, pools[-1][2] + forced_won]
        if pools[-1][2] < REST_ON and len(pools) > 1:
            last = pools.pop()
            pools[-1] = [x + y for x, y in zip(pools[-1], last)]
        self.cost = {a: at_p0 / had for antes, at_p0, had in pools for a in antes}
        self._values = frozenset(), {}

    def ratio(self, ante):
        """p0 / p at this ante; an ante below 1 (Hieroglyph) is priced as 1."""
        return self.cost[min(max(int(ante), min(self.cost)), max(self.cost))]

    def values(self, jokers):
        """{joker: runs its box is worth} while these are the open ones."""
        jokers = frozenset(jokers)
        if self._values[0] != jokers:
            keys = sorted(jokers)
            self._values = jokers, dict(zip(keys, race([self.rates[k] for k in keys])[1])) if keys else {}
        return self._values[1]


def race(rates):
    """(E[T], [E[T] - E[T without i]]): T is when the last of independent exponential waits with these rates ends. The integral over t of
    1 - prod(1 - exp(-r t)), and of exp(-r_i t) x prod over the others, by trapezoids in log t."""
    r = np.array(rates, dtype=float)
    u = np.linspace(math.log(1e-7 / r.max()), math.log(60 / r.min()), 6000)
    t = np.exp(u)
    late = np.exp(-np.outer(r, t))                      # the chance that i is still open at t
    done = np.log1p(-late)
    every = done.sum(0)

    def area(f):
        f = f * t
        return float(((f[1:] + f[:-1]) / 2 * np.diff(u)).sum() + f[0])          # f[0]: from 0 to the first t
    return area(-np.expm1(every)), [area(np.exp(every - done[i]) * late[i]) for i in range(len(r))]


@functools.lru_cache(1)
def prices():
    """The one set of prices of this program: a save's values are worked out again only when a box ticks."""
    return Prices()


class Priced:
    name = "priced"

    def __init__(self, open_jokers, deck, deck_open, table=None, steered=False):
        self.open_jokers, self.deck, self.deck_open, self.steered = open_jokers, deck, deck_open, steered
        self.prices, self.log = table or prices(), []

    def start(self, run):
        self.log = []

    # ---------------- what a win is worth ----------------
    def worth(self, held, among=()):
        """Runs of save time a Gold win saves with these jokers held. `among`: the jokers a decision is about, not counted as coming anyway."""
        v, q = self.v, self.prices.at_a_win
        return math.fsum([v[k] for k in held if k in v] + [v[k] * q[k] for k in v if k not in held and k not in among]
                         + [self.prices.decks[self.deck]] * self.deck_open())

    def gain(self, ante, after, now):
        """How much a deviation pays, in what a win is worth with add7's own move: above 0, it is played."""
        return after / self.prices.ratio(ante) - now

    # ---------------- the choice ----------------
    def choose(self, sim, policy, o, a):
        if sim.stake != GOLD or sim.challenge or sim.H.game_won:
            return a
        state, own = sim.H.state_name(), str(sim.H.action_desc(a + 1)).split()
        packs = state in ("BUFFOON_PACK", "TAROT_PACK", "SPECTRAL_PACK")
        if not (state in ("SHOP", "BLIND_SELECT") or packs or own[0] == "sell_joker"):
            return a
        self.v = self.prices.values(self.open_jokers())
        if not self.v:
            return a
        for name, code in (("final_shop", SHOP_LUA), ("sale_catches", COUNTS_LUA), ("soul_packs", SOUL_LUA)):
            if sim.H[name] is None:
                sim.env.lua.execute(code, sim.H)
        if state == "BLIND_SELECT" and own[0] != "sell_joker" and not self.hunting(sim):
            return a
        cards, ante = sim.env.jokers_held(), int(sim.H.shop_ante())
        found = self.deviation(sim, policy, o, own, state, cards, ante)
        if found is None:
            return a
        b, why, key, gain, v, now = found
        if b == a:
            return a
        self.log.append({"step": sim.steps, "ante": ante, "why": why, "key": key, "move": str(sim.H.action_desc(b + 1)), "own": " ".join(own),
                         "v": round(v, 3), "V": round(now, 3), "gain": round(gain, 3)})
        return b

    def deviation(self, sim, policy, o, own, state, cards, ante):
        """(move, why, key, gain, v, V) of what pays over add7's own move, or None. A joker worth keeping is kept first, and a take then has to pay by
        itself over add7's best move that keeps it: else a common one would come along on the value of the rare one kept."""
        held, offers = set(cards), self.offers(sim, state, set(cards), own)
        moves = [str(sim.H.action_desc(i + 1)).split() for i in range(len(o["act"]))]
        at = {}
        for i, d in enumerate(moves):
            at.setdefault(" ".join(d[:2]), i)

        def without(slot):
            return set(cards[:slot - 1] + cards[slot:])         # the other copy of a joker held twice stays

        def leads(d):
            """(the jokers held after this move, what its Soul is worth)."""
            if d[0] == "sell_joker":
                return without(int(d[1])), 0.0
            key, value, *_ = offers.get(" ".join(d[:2]), (None, 0.0))
            return (held, value) if key == SOUL else (held | {key} if key else held, 0.0)

        ranked, keep = None, None
        lost = held - leads(own)[0]
        if any(self.keeps(ante, held, k) for k in lost):
            key = min(lost)
            ranked = policy.ranked(o)
            move = next(i for i in ranked if not any(self.keeps(ante, held, k) for k in held - leads(moves[i])[0]))
            now = self.worth(held - lost, lost)
            keep, own = (move, "keep", key, self.gain(ante, self.worth(held, lost), now), self.v[key], now), moves[move]
        mine, soul = leads(own)

        found = []
        last = state == "SHOP" and bool(sim.H.final_shop(LAST_ANTE))
        sales = self.sales(sim) if offers or last else []
        for name, (key, value, among, cost, room) in offers.items():
            now = soul + self.worth(mine, among)
            if name in at:
                ways = [(at[name], "look" if name.split()[0] in LOOKS else "take", held)]
            elif name.split()[0] in LOOKS:      # a pack or a skip only with the money there is, never a sale for it
                continue
            else:
                money = float(sim.H.money_now())
                ways = [(at[f"sell_joker {slot}"], "sell", without(slot)) for slot, leaves, frees in sales
                        if f"sell_joker {slot}" in at and (room or frees) and (cost <= 0 or cost <= money + leaves)]
            for move, why, left in ways:        # left & mine: no credit for a joker that add7's own move lets go
                found.append((move, why, key, self.gain(ante, value + self.worth(left & mine, among), now), value, now))
        found = [f for f in found if f[3] > 0]
        if found:
            top = max(f[3] for f in found)
            best = [f for f in found if f[3] == top]
            if len(best) > 1:                   # the one add7 ranks first
                place = {i: n for n, i in enumerate(ranked or policy.ranked(o))}
                best.sort(key=lambda f: place[f[0]])
            return best[0]
        if last and "reroll" in at and mine <= held and not any(self.keeps(ante, held, k) for k in held & set(self.v)):
            return self.look(sim, ante, held, mine, without, sales, at["reroll"])
        return keep

    def keeps(self, ante, held, key):
        """Holding on to this joker pays."""
        return key in self.v and self.gain(ante, self.worth(held, {key}), self.worth(held - {key}, {key})) > 0

    def look(self, sim, ante, held, mine, without, sales, reroll):
        """The last shop with nothing worth keeping: reroll while a joker the shop can deal would pay, and the money after the reroll and the
        best sale that makes it pay covers its price."""
        money, room = float(sim.H.money_now()) - float(sim.H.reroll_cost()), bool(sim.H.joker_room())
        ways = [(leaves, without(slot)) for slot, leaves, frees in sales if room or frees] + [(0.0, held)] * room
        best = None
        for key, price in lines(sim.H.shop_prices()):
            if key not in self.v or key in held:
                continue
            for leaves, left in ways:
                now = self.worth(mine, {key})
                gain = self.gain(ante, self.v[key] + self.worth(left & mine, {key}), now)
                if gain > 0 and money + leaves >= float(price) and (best is None or gain > best[3]):
                    best = reroll, "reroll", key, gain, self.v[key], now
        return best

    def offers(self, sim, state, held, own):
        """{move: (key, value, the jokers it is about, cost, room without a sale)} for each missing joker, and The Soul, that can be had here; while
        every open box is a Legendary, also each pack opened at add7's end of the shop and each skip that may bring The Soul."""
        v, out = self.v, {}
        if state == "SHOP":
            out = {f"buy {i}": (key, v[key], {key}, float(cost), room == "1") for key, i, cost, room in lines(sim.H.shop_jokers_now()) if key in v}
        elif state == "BUFFOON_PACK":
            out = {f"pick {i}": (key, v[key], {key}, 0.0, bool(sim.H.joker_room())) for key, i in lines(sim.H.pack_jokers()) if key in v}
        elif state in ("TAROT_PACK", "SPECTRAL_PACK"):
            for i in str(sim.H.pack_souls()).split():
                worth, pool = self.soul(sim)
                if worth:
                    out[f"pick {i}"] = SOUL, worth, pool, 0.0, bool(sim.H.joker_room())
        if state in ("SHOP", "BLIND_SELECT") and self.hunting(sim) and sim.H.soul_rolls():
            worth, pool = self.soul(sim)
            if worth and state == "SHOP" and own[0] == "end_shop":
                money = float(sim.H.money_now())
                out.update({f"open_pack {i}": (SOUL, soul_chance(cards) * worth, pool, float(cost), True)
                            for i, cards, cost in lines(sim.H.soul_packs()) if float(cost) <= money})
            elif worth and state == "BLIND_SELECT" and int(sim.H.skip_pack()):
                out["skip_blind"] = SOUL, soul_chance(sim.H.skip_pack()) * worth, pool, 0.0, True
        return {m: x for m, x in out.items() if x[0] not in held}

    def soul(self, sim):
        """(what The Soul is worth, the Legendaries it can make): the mean value over the game's own pool, 0 for a ticked one. With steered
        (play_save.py --gold-steer) and the run's first Legendary still to come, the mean over the open ones in the pool: the seed was dealt so that
        it is one of them. Else the harness's seed wasn't steered, or a later Soul isn't, and the whole pool's mean stands."""
        pool = str(sim.H.legendary_pool()).split()
        open_ = [k for k in pool if k in self.v]
        if self.steered and open_ and sim.H.legendary_ahead():
            return math.fsum(self.v[k] for k in open_) / len(open_), set(pool)
        return math.fsum(self.v.get(k, 0.0) for k in pool) / max(len(pool), 1), set(pool)

    def hunting(self, sim):
        """Every open box is a Legendary: the deck's Gold box is ticked and each open joker is of rarity 4."""
        return not self.deck_open() and all(sim.H.legendary(k) for k in self.v)

    @staticmethod
    def sales(sim):
        """[(slot, money it leaves, it frees the slot)] for every joker that can be sold."""
        return [(int(slot), leaves, frees) for slot, leaves, frees in Counts.sales(sim)]
