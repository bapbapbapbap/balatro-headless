"""Making a Gold win count (docs/hypotheses-cplusplus.md, 2026-12-23, the win-counts task). Search-free, no training, no copy of the game.

A Gold win ticks the deck's box if it is open and a sticker for every missing joker held. While a win would tick neither, the build is worth
nothing, so Counts overrides goals.Stake to get hold of a missing joker: it buys one on sale or picks one from an open Buffoon pack, selling
for the room or the money if it must, and spends the last shop before the ante 8 boss on rerolls until one turns up. From then on it sells no
missing joker. Everything else is Stake's own move.

    c = Counts(stake, deck_done)          stake: a goals.Stake; deck_done() -> the deck's Gold box is ticked
    a = c.choose(sim, policy, o, a)       a chooser for rollout.play_games (args.chooser)
"""
from rehearse import LUA as SHOP_LUA, LAST_ANTE, Keeping, lines

GOLD = 8
LUA = r"""
local H = ...
-- Sales that give less than H.sales_now says: "<slot> <money lost> <1: the slot is filled again>". Credit Card's credit goes with it
-- (Card:remove_from_deck); an Invisible Joker that is ready leaves a copy of another joker (Card:calculate_joker, selling_self).
function H.sale_catches()
  local out, n = {}, #G.jokers.cards
  for i, c in ipairs(G.jokers.cards) do
    local a = c.ability
    if a.name == "Credit Card" and c.added_to_deck then out[#out + 1] = i .. " " .. a.extra .. " 0" end
    if a.name == "Invisible Joker" and not c.debuff and a.invis_rounds >= a.extra and n > 1 and n <= G.jokers.config.card_limit then
      out[#out + 1] = i .. " 0 1"
    end
  end
  return table.concat(out, "\n")
end
-- The jokers in the open pack: key, place
function H.pack_jokers()
  local out = {}
  for i, c in ipairs(G.pack_cards and G.pack_cards.cards or {}) do
    if c.ability.set == "Joker" then out[#out + 1] = c.config.center.key .. " " .. i end
  end
  return table.concat(out, "\n")
end
function H.shop_ante() return G.GAME.round_resets.ante end
function H.legendary(k) return G.P_CENTERS[k].rarity == 4 end
"""


class Ranked:
    """goals.Stake as a policy: its move, and every move from its best to its worst (rehearse.Keeping asks for both)."""

    def __init__(self, stake, sim, policy, a):
        self.stake, self.sim, self.policy, self.a = stake, sim, policy, a

    def __call__(self, o):
        return self.a

    def ranked(self, o):
        score = self.stake.scores(self.sim, self.policy, o)
        return sorted(range(len(score)), key=lambda i: (-score[i], i))


class Counts:
    name = "counts"

    def __init__(self, stake, deck_done):
        self.stake, self.deck_done, self.moves = stake, deck_done, []

    def start(self, run):
        self.moves = []
        self.stake.start(run)

    @property
    def log(self):
        """Its own moves, and Stake's log; empty when there is neither."""
        return {k: v for k, v in (("moves", self.moves), ("stake", self.stake.log)) if v}

    def choose(self, sim, policy, o, a):
        a = self.stake.choose(sim, policy, o, a)
        if sim.stake != GOLD or sim.challenge or sim.H.game_won or not self.deck_done():
            return a
        if sim.H.final_shop is None:
            sim.env.lua.execute(SHOP_LUA, sim.H)
        if sim.H.sale_catches is None:
            sim.env.lua.execute(LUA, sim.H)
        missing = set(self.stake.programs())
        if all(sim.H.legendary(k) for k in missing):        # none, or only Legendaries: never fires
            return a
        stake = Ranked(self.stake, sim, policy, a)
        if missing & set(sim.env.jokers_held()):
            b = Keeping(sim, stake, missing).keep(o, a)
            if b != a:
                self.note(sim, a, b, "keep")
            return b
        got = self.get(sim, o, stake, missing)
        if got is None:
            return a
        b, why, key = got
        self.note(sim, a, b, why, key)
        return b

    def note(self, sim, a, b, why, key=None):
        """why: take (a missing joker, key), sell (to take one), reroll, keep (Stake would have sold one). own: Stake's move was the same."""
        self.moves.append({"step": sim.steps, "ante": int(sim.H.shop_ante()), "why": why, "key": key, "move": str(sim.H.action_desc(b + 1)), "own": a == b})

    def get(self, sim, o, stake, missing):
        """(move, why, key) that gets hold of a missing joker, none being held, or None: Stake's own move."""
        state = sim.H.state_name()
        if state == "SHOP":
            offers = {f"buy {i}": (key, float(cost), room == "1") for key, i, cost, room in lines(sim.H.shop_jokers_now()) if key in missing}
        elif state == "BUFFOON_PACK":
            offers = {f"pick {i}": (key, 0.0, False) for key, i in lines(sim.H.pack_jokers()) if key in missing}
        else:
            return None
        last = state == "SHOP" and bool(sim.H.final_shop(LAST_ANTE))
        if not offers and not last:
            return None
        at = {}         # an offered move, by its first two words
        for i in range(len(o["act"])):
            at.setdefault(" ".join(str(sim.H.action_desc(i + 1)).split()[:2]), i)

        def best(moves):
            """The one Stake ranks highest, ties by place."""
            score = self.stake.scores(sim, stake.policy, o)
            return max(moves, key=lambda i: (score[i], -i))
        now = {at[m]: key for m, (key, _, _) in offers.items() if m in at}
        if now:
            i = best(now)
            return i, "take", now[i]
        money, sales = float(sim.H.money_now()), self.sales(sim)
        for_one = [at[f"sell_joker {k}"] for k, pays, frees in sales if f"sell_joker {k}" in at
                   and any((room or frees) and (cost <= 0 or cost <= money + pays) for _, cost, room in offers.values())]
        if for_one:
            return best(for_one), "sell", None
        if last and "reroll" in at:
            prices = [float(p) for k, p in lines(sim.H.shop_prices()) if k in missing]
            free = bool(sim.H.joker_room())
            pays = [p for _, p, frees in sales if free or frees] + [0.0] * free
            if prices and pays and money - float(sim.H.reroll_cost()) + max(pays) >= min(prices):
                return at["reroll"], "reroll", None
        return None

    @staticmethod
    def sales(sim):
        """[(slot, money it leaves, it frees the slot)] for every joker that can be sold."""
        catch = {i: (float(lost), filled == "1") for i, lost, filled in lines(sim.H.sale_catches())}
        out = []
        for i, pays, frees in lines(sim.H.sales_now()):
            lost, filled = catch.get(i, (0.0, False))
            out.append((i, float(pays) - lost, frees == "1" and not filled))
        return out
