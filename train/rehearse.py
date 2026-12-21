"""Choosing the final jokers by rehearsal (docs/hypotheses-cplusplus.md, algorithm 2). Search at play time, no training.

A joker gets its Gold sticker for being held when a Gold run is won. So in the shop before the ante 8 boss, when the policy
chooses to leave, this tries what else could be held: each joker on display that still needs a sticker, for a free slot or
for one joker sold. Every choice is played to the end of the boss by the same policy, in copies of this process whose
random streams and deck are dealt again from made-up seeds: a copy knows what a player knows, not what this seed holds (the deck
since 2026-12-21: docs/hypotheses-cplusplus.md, Correction 2026-12-21). The choice with
the most new stickers expected (0 if the run is lost) is played in the real run, as ordinary moves.

    r = Rehearser(needs)                  needs() -> the joker keys that still have no Gold sticker
    a = r.choose(sim, policy, o, a)       policy(o) -> index of the policy's own move; a: that move for this decision

The real game is only read here; everything tried happens in a copy that is thrown away.
"""
import json
import os

LAST_ANTE, GOLD, MOVES = 8, 8, 400
SCREEN, CONFIRM, KEEP, REROLL_N, REROLLS = 4, 20, 4, 8, 8

LUA = r"""
local H = ...
-- Every random stream of the run, dealt again from a made-up seed, the way Game:start_run sets them up; and the deck shuffled from
-- it. Without the shuffle a copy drew the real hidden cards until the game next shuffled (docs/hypotheses-cplusplus.md, Correction
-- 2026-12-21). pseudoshuffle sorts by sort_id first, so the order dealt depends on the seed and the deck's cards, not their real order.
function H.redeal(seed)
  local pr = G.GAME.pseudorandom
  for k in pairs(pr) do if k ~= "seed" and k ~= "hashed_seed" then pr[k] = pseudohash(k .. seed) end end
  pr.seed, pr.hashed_seed = seed, pseudohash(seed)
  if G.deck and G.deck.cards and #G.deck.cards > 1 then G.deck:shuffle("redeal") end
end
-- The shop before the ante 8 boss
function H.final_shop(ante)
  local r = G.GAME.round_resets
  local big = r.blind_states.Big
  return G.STATE == G.STATES.SHOP and r.ante == ante and (big == "Defeated" or big == "Skipped") and not G.GAME.won
end
-- Jokers for sale: key, place, money covers it, room without a sale
function H.shop_jokers_now()
  local out, free = {}, #G.jokers.cards < G.jokers.config.card_limit
  for i, c in ipairs(G.shop_jokers and G.shop_jokers.cards or {}) do
    if c.ability.set == "Joker" and c.facing ~= "back" then
      out[#out + 1] = table.concat({ c.config.center.key, i, c.cost, (free or (c.edition and c.edition.negative)) and 1 or 0 }, " ")
    end
  end
  return table.concat(out, "\n")
end
-- What each joker would sell for, and whether its sale makes room (a Negative one's doesn't)
function H.sales_now()
  local out = {}
  for i, c in ipairs(G.jokers.cards) do
    if c:can_sell_card() then out[#out + 1] = table.concat({ i, c.sell_cost, (c.edition and c.edition.negative) and 0 or 1 }, " ") end
  end
  return table.concat(out, "\n")
end
function H.money_now() return G.GAME.dollars - G.GAME.bankrupt_at end
"""


def lines(text):
    return [x.split() for x in filter(None, str(text or "").split("\n"))]


def in_a_copy(fn):
    """fn()'s result (plain data), from a copy of this process that is then thrown away."""
    r, w = os.pipe()
    pid = os.fork()
    if pid == 0:
        code = 1
        try:
            os.close(r)
            with os.fdopen(w, "w") as f:
                f.write(json.dumps(fn()))
            code = 0
        finally:
            os._exit(code)
    os.close(w)
    with os.fdopen(r) as f:
        msg = f.read()
    _, status = os.waitpid(pid, 0)
    if status or not msg:
        raise RuntimeError("a rehearsal died")
    return json.loads(msg)


class Rehearser:
    name = "last_boss"

    def __init__(self, needs, screen=SCREEN, confirm=CONFIRM, keep=KEEP, rerolls=REROLLS, tag="rehearsal"):
        self.needs, self.screen, self.confirm, self.keep, self.rerolls, self.tag = needs, screen, confirm, keep, rerolls, tag
        self.run, self.plan, self.rolled, self.shops, self.log = None, [], 0, 0, []

    def start(self, run):
        """A new run: run names it, so its made-up futures are its own and the same every time."""
        self.run, self.plan, self.rolled, self.shops, self.log = run, [], 0, 0, []

    # ---------------- moves, by their text (sim.H.action_desc) ----------------

    @staticmethod
    def find(sim, o, text):
        kind = text.split()[0]
        for i in range(len(o["act"])):
            d = sim.H.action_desc(i + 1)
            if d == text or (kind == "end_shop" and d.split()[0] == kind):
                return i
        return None

    def choices(self, sim, needs):
        """[(moves, what)]: what could be held besides leaving as it is."""
        money, sales, out = float(sim.H.money_now()), lines(sim.H.sales_now()), []
        for key, i, cost, room in lines(sim.H.shop_jokers_now()):
            if key not in needs:
                continue
            if room == "1":
                if float(cost) <= money:
                    out.append(([f"buy {i}"], {"take": key, "sell": None}))
                continue
            for k, price, makes_room in sales:
                if makes_room == "1" and float(cost) <= money + float(price):
                    out.append(([f"sell_joker {k}", f"buy {i}"], {"take": key, "sell": sim.env.jokers_held()[int(k) - 1]}))
        return out

    # ---------------- rehearsing ----------------

    def future(self, sim, policy, moves, seed, needs):
        """New stickers this run earns if `moves` are played, then the policy to the end, in one re-dealt future. None: a move
        isn't offered."""
        def play():
            # Garbage is collected as usual: with it stopped, a long rehearsal hit LuaJIT 2.0's memory ceiling (4 of 596 rehearsal-test
            # games, 2026-12-17).
            sim.H.redeal(seed)
            sim.build_phi = False
            o = sim.observe()
            for text in moves:
                i = self.find(sim, o, text)
                if i is None:
                    return None
                _, _, done = sim.step(i)
                if done:
                    break
                o = sim.observe()
            else:
                done = False
            n = 0
            while not done and n < MOVES and len(o["act"]):
                _, _, done = sim.step(policy(o))
                n += 1
                if sim.H.game_won:                  # with Endless Mode on, the run would go on
                    break
                if not done:
                    o = sim.observe()
            return len(set(sim.env.jokers_held()) & needs) if sim.H.game_won else 0
        return in_a_copy(play)

    def value(self, sim, policy, moves, needs, stage, n):
        got = []
        for k in range(n):
            v = self.future(sim, policy, moves, f"{self.tag}-{self.run}-{self.shops}-{stage}-{k}", needs)
            if v is None:
                return None
            got.append(v)
        return sum(got) / len(got)

    def decide(self, sim, policy):
        """The moves to play now: [] = leave."""
        needs = set(self.needs())
        options, leave = self.choices(sim, needs), ["end_shop"]
        note = {"shop": self.shops, "choices": len(options), "pick": None}
        if options:
            rough = [(self.value(sim, policy, m, needs, "screen", self.screen), -j, m, w) for j, (m, w) in enumerate(options)]
            rough = sorted((x for x in rough if x[0] is not None), reverse=True)[:self.keep]
            base = self.value(sim, policy, leave, needs, "confirm", self.confirm)
            final = [(self.value(sim, policy, m, needs, "confirm", self.confirm), j, m, w) for _, j, m, w in rough]
            best = max(final, default=None)
            note["leave"] = base
            if best and best[0] > base:
                note.update(pick=best[3], value=best[0])
                self.log.append(note)
                return best[2]
        if self.rolled < self.rerolls:
            pay = self.value(sim, policy, ["reroll"] + leave, needs, "reroll", REROLL_N)
            if pay is not None and pay >= self.value(sim, policy, leave, needs, "reroll", REROLL_N):
                self.rolled += 1
                note["pick"] = "reroll"
                self.log.append(note)
                return ["reroll"]
        self.log.append(note)
        return []

    def choose(self, sim, policy, o, a):
        """The move for this decision: the policy's own, except where a rehearsal found something better."""
        if not self.plan:
            if sim.stake != GOLD or not sim.H.action_desc(a + 1).startswith("end_shop") or not self.final(sim):
                return a
            self.shops += 1
            self.plan = list(self.decide(sim, policy))
            if not self.plan:
                return a
        i = self.find(sim, o, self.plan.pop(0))
        if i is None:
            raise RuntimeError("a rehearsed move isn't offered in the real run")
        return i

    def final(self, sim):
        if sim.H.final_shop is None:
            sim.env.lua.execute(LUA, sim.H)
        return bool(sim.H.final_shop(LAST_ANTE))
