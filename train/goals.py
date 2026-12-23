"""C+++ goals compiled into algorithms (docs/hypotheses-cplusplus.md, 2026-12-22, the cplus3-machine task). Search at play time, no training. The idea
that every goal never reached is a condition that becomes an algorithm is chud's; the code is Claude's. Not connected to tools/play_save.py yet.

compile_goals(sim, locked) reads each locked joker's unlock_condition from the game (G.P_CENTERS) and returns a Program for every one. A Program says
which deck, stake and mode to play and what to add to the policy's own play. Seven moves cover them all:
  FIRE   an offered play or discard that the game's own check says unlocks it: take it
  DIG    a set of cards is wanted in hand at once: throw away everything else until they're there
  GET    cards that make what the goal counts, found by reading what each card does (P_CENTERS[k].config): buy, pick, open packs for them
  USE    a held card of that kind, on the cards that don't count yet
  AVOID  never play a hand type
  CAP    never hold more than n jokers
  GO     play on in Endless Mode after the win (a feat that isn't a win), or skip blinds (a win within n rounds)
A run whose deck was dealt too little of the target is given up before its first move.
Everything else is the policy's. Runner(program) is a chooser for rollout.play_games (args.chooser)."""
from dataclasses import dataclass, field

LUA = r"""
local H = ...
local function id(c) return c:get_id() end
function H.g_cards()   -- "<where> <rank> <suit> <enhancement>" for every card: h = in hand (in order), d = elsewhere
  local out, inhand = {}, {}     -- a hand card lying face down is "h 0 ? ?", and counts among the others: a player knows the deck, not its place
  for _, c in ipairs(G.hand and G.hand.cards or {}) do if c.facing == "back" then out[#out+1] = "h 0 ? ?" else inhand[c] = true; out[#out+1] = "h "..id(c).." "..c.base.suit.." "..c.config.center.key end end
  for _, c in ipairs(G.playing_cards or {}) do if not inhand[c] then out[#out+1] = "d "..id(c).." "..c.base.suit.." "..c.config.center.key end end
  return table.concat(out, "\n") end
function H.g_find(kind, cards)   -- index of the offered action of this kind with exactly these hand positions
  for i, a in ipairs(H._encoded_actions or {}) do if a.type == kind and table.concat(a.cards or {}, ",") == cards then return i end end
  return 0 end
function H.g_uses()   -- "<index> <key> <cards>" for each offered use of a held consumable
  local out = {}
  for i, a in ipairs(H._encoded_actions or {}) do if a.type == "use_consumable" then
    out[#out+1] = i.." "..G.consumeables.cards[a.i].config.center.key.." "..((a.cards and #a.cards > 0) and table.concat(a.cards, ",") or "-") end end
  return table.concat(out, "\n") end
function H.g_face_up(i)   -- the offered action i touches no hand card that lies face down
  for _, k in ipairs(H._encoded_actions[i].cards or {}) do if G.hand.cards[k].facing == "back" then return false end end
  return true end
function H.g_sell_up_to(n)   -- the offered sale worth most, if dollars and every offered sale together reach n; else 0
  local total, top, at = G.GAME.dollars, -1, 0
  for i, a in ipairs(H._encoded_actions or {}) do
    local c = a.type == "sell_joker" and G.jokers.cards[a.i] or a.type == "sell_consumable" and G.consumeables.cards[a.i]
    if c then total = total + c.sell_cost; if c.sell_cost > top then top, at = c.sell_cost, i end end end
  return total >= n and at or 0 end
function H.g_offers()   -- "<buy|pick|open_pack|redeem> <i> <key>"; a playing card for sale is "playing_card"
  local out = {}
  local function add(k, area) for i, c in ipairs(area and area.cards or {}) do
    local card = k == "buy" and (c.ability.set == "Default" or c.ability.set == "Enhanced")
    out[#out+1] = k.." "..i.." "..(card and "playing_card" or c.config.center.key) end end
  if G.STATE == G.STATES.SHOP then add("buy", G.shop_jokers); add("open_pack", G.shop_booster); add("redeem", G.shop_vouchers) elseif G.pack_cards then add("pick", G.pack_cards) end
  return table.concat(out, "\n") end
function H.g_turns() local r = G.GAME.current_round; return r.hands_left.." "..r.discards_left end
function H.g_played(h) return G.GAME.hands[h] and G.GAME.hands[h].played or 0 end
function H.g_seen(k) return G.P_CENTERS[k].discovered and 1 or 0 end
function H.g_makers()   -- what each consumable makes, from the game: "<key> suit|mod|planet <what>"
  local out = {}
  for k, v in pairs(G.P_CENTERS) do local c = v.config or {}
    if v.consumeable then
      if c.suit_conv then out[#out+1] = k.."|suit|"..c.suit_conv end
      if c.mod_conv and c.mod_conv:sub(1,2) == "m_" then out[#out+1] = k.."|mod|"..c.mod_conv end
      if v.set == "Planet" and c.hand_type then out[#out+1] = k.."|planet|"..c.hand_type..(c.softlock and "|secret" or "") end
    end end
  table.sort(out); return table.concat(out, "\n") end
"""


@dataclass
class Program:
    goal: str
    why: str                                   # the game's condition, in words
    deck: str = "b_blue"
    stake: int = 1
    endless: bool = False
    dig: list = field(default_factory=list)    # targets, in order: (kind, arg, fire "play"/"discard", done hand or None)
    get: set = field(default_factory=set)      # card keys to buy or pick
    packs: tuple = ()                          # booster keys (prefix) to open for them
    counts: tuple = None                       # ("suit", s) or ("mod", m): what USE raises
    avoid: str = None
    cap: int = None
    skip: bool = False
    deal: int = 0                              # give the run up unless this many cards of the (first) target were dealt
    sell_at: int = None                        # sell everything once dollars and sale prices reach this
    hold: int = 99                             # from this ante on, spend nothing in the shop
    save_continue: bool = False                # one save-and-continue in the run (env.continue_next, set by the player)
    challenge: str = None
    after: str = None                          # what has to be done first
    play_on: str = ""                          # what is left to the policy or the search


def compile_goals(sim, locked):
    """locked: the joker keys a new profile starts without (env.locked_keys()["Joker"] on a new save). Two jokers that start unlocked
    (Dusk, Ride the Bus) still carry an old condition in the game's table, so the condition alone isn't enough."""
    from env import to_py
    G = sim.env.lua.globals().G
    if sim.H.g_makers is None:
        sim.env.lua.execute(LUA, sim.H)
    make, secret, planets = {}, {}, set()
    for line in str(sim.H.g_makers()).split("\n"):
        k, kind, what, *s = line.split("|")
        make.setdefault((kind, what), set()).add(k)
        if kind == "planet":
            planets.add(k)
            if s:
                secret[what] = k
    out = {}
    for k in sorted(locked):
        c = G.P_CENTERS[k]
        u = to_py(c.unlock_condition) if c.unlock_condition else None
        if not u:
            continue
        t, x, name = u.get("type"), u.get("extra"), c.name
        p = Program(k, "")
        if t == "":
            p = Program(k, "found in The Soul", stake=8, get={"c_soul"}, packs=("p_arcana", "p_spectral"), play_on="win at Gold holding it")
        elif t.startswith("c_"):
            p = Program(k, f"career count {t} >= {x}", play_on="comes with play")
        elif t == "modify_deck" and "suit" in x:
            s = x["suit"]
            p = Program(k, f"{x['count']} {s} in the deck", endless=True,
                        **(dict(deck="b_checkered") if s in ("Spades", "Hearts") else dict(deck="b_erratic", deal=22)), get=make[("suit", s)], packs=("p_arcana",), counts=("suit", s))
        elif t == "modify_deck":
            mods = {w for (kd, w) in make if kd == "mod"} if "tally" in x else {x["e_key"]}
            p = Program(k, f"{x['count']} {x.get('enhancement', 'enhanced')} in the deck", deck="b_magic", endless=True,
                        get=set().union(*(make.get(("mod", m), set()) for m in mods)), packs=("p_arcana",), counts=("mod", tuple(sorted(mods))))
        elif t == "hand_contents" and name == "Golden Ticket":
            p = Program(k, "play 5 Gold Cards", deck="b_magic", endless=True, get=make[("mod", "m_gold")] | {"j_midas_mask"}, packs=("p_arcana",),
                        counts=("mod", ("m_gold",)), dig=[("mod", "m_gold", "play", None)])
        elif t == "hand_contents":
            p = Program(k, "play four 7 of Clubs", deck="b_erratic", deal=4, dig=[("sevens", "Clubs", "play", None)])
        elif t == "discard_custom" and name == "Hit the Road":
            p = Program(k, "discard 5 Jacks at once", deck="b_erratic", deal=7, dig=[("rank", 11, "discard", None)])
        elif t == "discard_custom":
            p = Program(k, "discard a Royal Flush", deck="b_checkered", dig=[("royal", None, "discard", None)])
        elif t == "win_no_hand":
            p = Program(k, f"win without playing a {x}", deck="b_blue" if x == "Flush" else "b_checkered", avoid=x)
        elif t == "win" and "n_rounds" in u:
            p = Program(k, f"win within {u['n_rounds']} rounds", skip=True)
        elif t == "win_custom" and name == "Invisible Joker":
            p = Program(k, "win with never more than 4 jokers", cap=4)
        elif t == "win_custom":
            p = Program(k, "win a run", play_on="the policy's own win")
        elif t == "chip_score":
            big = u["chips"] > 1e6
            p = Program(k, f"{u['chips']:,} chips in one hand", deck="b_plasma" if big else "b_blue", endless=big,
                        play_on="many runs" if big else "comes with play")
        elif t == "money":
            p = Program(k, f"hold ${x}", deck="b_yellow", endless=True, sell_at=x, hold=6)
        elif t == "discover_amount" and "planet_count" in u:
            p = Program(k, "discover every Planet", deck="b_erratic", endless=True, get=planets, packs=("p_celestial",),
                        dig=[("rank", None, "play", "Five of a Kind"), ("house", None, "play", "Flush House"), ("same", None, "play", "Flush Five")])
            p.secret = secret
        elif t == "discover_amount":
            p = Program(k, "discover every Tarot", packs=("p_arcana",), play_on="comes with play")
        elif t == "continue_game":
            p = Program(k, "one save-and-continue", save_continue=True)
        elif t in ("round_win", "ante_up", "play_all_hearts", "double_gold", "modify_jokers"):
            p = Program(k, f"{t} {x or u.get('ante') or ''}".strip(), play_on="comes with play")
        else:
            raise SystemExit(f"no algorithm for {k}: {u}")
        out[k] = p
    return out


class GiveUp(Exception):
    """The deck wasn't dealt what the goal needs: the player starts a new run (kept in the list as an abandoned run)."""


class Runner:
    name = "program"

    def __init__(self, program):
        self.p, self.log = program, []

    def start(self, run):
        self.log = []

    def after_win(self, sim, policy):
        """At a win: the feat isn't a win, so play on in Endless Mode."""
        return self.p.endless

    # ---------------- DIG: which hand cards belong to the target ----------------
    @staticmethod
    def target(kind, arg, hand, deck):
        """(positions in hand that belong to the best target, cards it takes), or None: these cards can't make it."""
        every = hand + deck

        def best(groups, need):
            ok = [(len([i for i, c in enumerate(hand) if g(c)][:need]), sum(map(g, every)), n) for n, g in enumerate(groups) if sum(map(g, every)) >= need]
            if not ok:
                return None
            g = groups[max(ok)[2]]
            return [i for i, c in enumerate(hand) if g(c)][:need], need
        if kind == "rank":
            return best([lambda c, r=r: c[0] == r for r in ([arg] if arg else range(2, 15))], 5)
        if kind == "mod":
            return best([lambda c: c[2] == arg], 5)
        if kind == "sevens":
            return best([lambda c: c[0] == 7 and c[1] == arg], 4)
        if kind == "same":
            return best([lambda c, q=q: c[:2] == q for q in sorted({c[:2] for c in every if c[0]})], 5)
        if kind in ("royal", "house"):
            top = None
            for s in ("Spades", "Hearts", "Clubs", "Diamonds"):
                h = {}
                for i, c in enumerate(hand):
                    if c[1] == s:
                        h.setdefault(c[0], []).append(i)
                n = {}
                for c in every:
                    if c[1] == s:
                        n[c[0]] = n.get(c[0], 0) + 1
                if kind == "royal":
                    if all(n.get(r) for r in range(10, 15)):
                        got = [h[r][0] for r in range(10, 15) if r in h]
                        top = max(top or [], got, key=len)
                        top = top if top is not None else got
                    continue
                for a in n:
                    for b in n:
                        if a != b and n[a] >= 3 and n[b] >= 2:
                            got = h.get(a, [])[:3] + h.get(b, [])[:2]
                            top = got if top is None or len(got) > len(top) else top
            return None if top is None else (sorted(top), 5)
        raise ValueError(kind)

    def dig(self, sim, policy, o, a):
        cards = [ln.split() for ln in str(sim.H.g_cards()).split("\n") if ln]
        hand = [(int(r), s, m) for w, r, s, m in cards if w == "h"]
        deck = [(int(r), s, m) for w, r, s, m in cards if w == "d"]
        hands, discards = map(int, str(sim.H.g_turns()).split())
        open_ = [d for d in self.p.dig if not d[3] or not (int(sim.H.g_played(d[3])) or int(sim.H.g_seen(self.p.secret[d[3]])))]
        if sim.steps == 0:       # nothing drawn yet: the deck view decides whether this deal is worth playing
            kind, arg = self.p.dig[0][:2] if self.p.dig else self.p.counts
            wanted = {"rank": lambda c: c[0] == arg, "sevens": lambda c: c[:2] == (7, arg), "suit": lambda c: c[1] == arg}
            short = self.p.deal and sum(map(wanted[kind], deck)) < self.p.deal
            if short or self.p.deck == "b_erratic" and open_ and not any(self.target(d[0], d[1], hand, deck) for d in open_):
                raise GiveUp
            return a
        for kind, arg, fire, done in self.p.dig:
            if done and (int(sim.H.g_played(done)) or int(sim.H.g_seen(self.p.secret[done]))):
                continue
            t = self.target(kind, arg, hand, deck)
            if t is None:
                continue
            keep, need = t
            if len(keep) >= need:
                i = int(sim.H.g_find(fire, ",".join(str(x + 1) for x in sorted(keep))))
                if i:
                    self.log.append(f"{fire} {kind}")
                    return i - 1
                return a
            junk = [i for i in range(len(hand)) if i not in keep][:5]
            act = "discard" if discards > (fire == "discard") else "play" if hands > 1 else None
            if act and junk:
                i = int(sim.H.g_find(act, ",".join(str(x + 1) for x in junk)))
                if i:
                    return i - 1
            return a
        return a

    # ---------------- GET and USE ----------------
    def counts(self, c):
        kind, what = self.p.counts
        return c[1] == what if kind == "suit" else c[2] in what

    @staticmethod
    def in_hand(sim):
        return [(int(r), s, m) for w, r, s, m in (ln.split() for ln in str(sim.H.g_cards()).split("\n") if ln) if w == "h"]

    def gain(self, hand, cs):
        """How many of these hand cards ("1,3,5") don't count yet; a card lying face down isn't known to."""
        picked = [hand[int(x) - 1] for x in cs.split(",")]
        return sum(bool(c[0]) and not self.counts(c) for c in picked)

    def use(self, sim, a):
        hand = self.in_hand(sim)
        best = (0, a)
        for ln in filter(None, str(sim.H.g_uses()).split("\n")):
            i, key, cs = ln.split()
            if key in self.p.get and cs != "-":
                best = max(best, (self.gain(hand, cs), int(i) - 1))
        return best[1]

    def get(self, sim, o, a):
        want = {}
        for ln in filter(None, str(sim.H.g_offers()).split("\n")):
            kind, i, key = ln.split()
            done = self.p.goal == "j_astronomer" and int(sim.H.g_seen(key))       # a Planet already discovered
            if key in self.p.get and not done:
                want[f"{kind} {i}"] = 2
            elif kind == "open_pack" and key.startswith(self.p.packs or ("-",)):
                want[f"{kind} {i}"] = 1
        best, hand = (0, a), self.in_hand(sim) if self.p.counts else []
        for i in range(len(o["act"])):
            d = str(sim.H.action_desc(i + 1)).replace("buy_and_use", "buy").split()
            v = want.get(" ".join(d[:2]), 0)
            if v and hand and d[0] == "pick" and len(d) > 2:
                v = v if self.gain(hand, d[2]) else 0
                v += self.gain(hand, d[2]) / 10
            best = max(best, (v, i if v else a), key=lambda x: x[0])
        return best[1]

    # ---------------- the chooser ----------------
    def choose(self, sim, policy, o, a):
        from unlock_search import lines, load_lua
        load_lua(sim)
        if sim.H.g_makers is None:
            sim.env.lua.execute(LUA, sim.H)
        p, st = self.p, sim.H.state_name()
        if sim.env.lua.globals().G.P_CENTERS[p.goal].unlocked:
            return a
        if sim.steps == 0 and (p.dig or p.deal):
            self.dig(sim, policy, o, a)
        if p.sell_at:
            i = int(sim.H.g_sell_up_to(p.sell_at))
            if i:
                self.log.append("sell")
                return i - 1
            if st == "SHOP" and int(sim.H.ante_now()) >= p.hold:
                a = next(i for i in policy.ranked(o) if str(sim.H.action_desc(i + 1)).split()[0] not in ("buy", "buy_and_use", "open_pack", "redeem", "reroll"))
        if st == "SELECTING_HAND":
            for i, key in lines(sim.H.feat_moves()):
                if key == p.goal and sim.H.g_face_up(int(i)):
                    self.log.append("fire")
                    return int(i) - 1
            if p.counts:
                b = self.use(sim, a)
                if b != a:
                    self.log.append("use")
                    return b
            if p.dig:
                a = self.dig(sim, policy, o, a)
        elif p.get or p.packs:
            b = self.get(sim, o, a)
            if b != a:
                self.log.append(str(sim.H.action_desc(b + 1)))
            a = b
        if p.skip and st == "BLIND_SELECT":
            for i in range(len(o["act"])):
                if sim.H.action_desc(i + 1) == "skip_blind":
                    return i
        if p.avoid and st == "SELECTING_HAND" and self.hand(sim, o, a) == p.avoid:
            a = next((i for i in policy.ranked(o) if self.hand(sim, o, i) != p.avoid), a)
            self.log.append("avoid")
        if p.cap and len(sim.env.jokers_held()) >= p.cap:
            offers = {f"{k} {i}": c for k, i, c in (ln.split() for ln in str(sim.H.g_offers()).split("\n") if ln)}
            bad = lambda i: offers.get(" ".join(str(sim.H.action_desc(i + 1)).split()[:2]), "").startswith("j_")
            if bad(a):
                a = next((i for i in policy.ranked(o) if not bad(i)), a)
                self.log.append("cap")
        return a

    @staticmethod
    def hand(sim, o, i):
        from common import HAND_COL, PLAY
        return sim.vocab[int(o["act"][i][HAND_COL])].removeprefix("hand:") if int(o["act"][i][0]) == PLAY else None


# ---------------- the 16 vouchers, the 15 decks, the 20 challenges ----------------

def compile_vouchers(sim, locked):
    """{voucher: Program} for every locked voucher. cplus2u, 891 runs in, still lacks three: they have moves. The others come with play."""
    from env import to_py
    G, out = sim.env.lua.globals().G, {}
    moves = {"blank_redeems": dict(get={"v_blank"}), "c_playing_cards_bought": dict(get={"v_magic_trick", "playing_card"}),
             "run_redeem": dict(get={k for k, v in G.P_CENTERS.items() if v.set == "Voucher"}, deck="b_zodiac", endless=True),
             "ante_up": dict(endless=True)}
    for k in sorted(locked):
        u = to_py(G.P_CENTERS[k].unlock_condition)
        out[k] = Program(k, f"{u['type']} {u['extra']}", play_on="" if u["type"] in moves else "comes with play", **moves.get(u["type"], {}))
    return out


def compile_decks(sim, gold):
    """{deck: Program} for every deck without a Gold win: win on it, stake by stake as the game opens them, after its own lock."""
    G = sim.env.lua.globals().G
    return {d: Program("gold " + d, "win at Gold", deck=d, stake=8, after=None if G.P_CENTERS[d].unlocked else d)
            for d in sim.env.deck_keys() if d not in gold}


def compile_challenges(sim, won):
    """{challenge: Program} for every challenge not won. The menu offers the first (challenges won + 5) of the game's list."""
    ids = sim.env.challenge_ids()
    return {c: Program("win " + c, "win the challenge", deck="b_challenge", challenge=c,
                       after=f"{i - 4} challenges won" if i - 4 > len(won) else None) for i, c in enumerate(ids) if c not in won}


# ---------------- the 150 Gold stickers ----------------

def compile_stakes(sim, gold, locks):
    """{joker: Program} for every joker without a Gold sticker. The condition is the game's set_joker_win: held when a run is won, at that run's
    stake. So: GET it, HOLD it, win at Gold. A locked joker isn't dealt, so its unlock program (locks: compile_goals) comes first (`after`).
    Legendaries are only made by The Soul, from Arcana and Spectral packs."""
    G, out = sim.env.lua.globals().G, {}
    for k in sorted(set(sim.env.joker_keys()) - set(gold)):
        c = G.P_CENTERS[k]
        soul = c.rarity == 4
        p = Program("stake " + k, f"win at Gold holding {c.name}", deck="b_blue", stake=8, get={"c_soul"} if soul else {k},
                    packs=("p_arcana", "p_spectral") if soul else ("p_buffoon",), play_on="the policy wins the run")
        p.joker, p.after = k, k if k in locks and not soul else None
        out[p.goal] = p
    return out


class Stake:
    """One Gold run serves every open sticker at once, so this runs all their programs together and pays for each at play time:
    score of a move = log p(move) + reward x (stickers it adds to what is held). Buying or picking a missing joker +1, The Soul or using it +1,
    selling a missing joker -1, opening a pack that can hold one +pack. The policy's own log p stands for winning, so a joker is taken when the
    reward outweighs what the policy thinks it costs. No joker is forced. reward = 0 is the policy's own play."""
    name = "stake"

    def __init__(self, open_programs, reward=2.0, pack=0.25):
        self.programs, self.reward, self.pack, self.log = open_programs, reward, pack, []

    def start(self, run):
        self.log = []

    def choose(self, sim, policy, o, a):
        import math
        st = sim.H.state_name()
        if sim.stake != 8 or not self.reward or st == "SELECTING_HAND" and not sim.env.jokers_held():
            return a
        if sim.H.g_makers is None:
            sim.env.lua.execute(LUA, sim.H)
        ps = list(self.programs().values())
        missing, held = {p.joker for p in ps}, sim.env.jokers_held()
        soul = any("c_soul" in p.get for p in ps)
        packs = tuple({x for p in ps for x in p.packs})
        offer = {f"{k} {i}": c for k, i, c in (ln.split() for ln in str(sim.H.g_offers()).split("\n") if ln)}
        uses = {int(i) - 1: k for i, k, _ in (ln.split() for ln in str(sim.H.g_uses()).split("\n") if ln)}
        pay = {}
        for i in range(len(o["act"])):
            d = str(sim.H.action_desc(i + 1)).split()
            c = offer.get(" ".join([d[0].replace("buy_and_use", "buy")] + d[1:2]), "")
            if d[0] in ("buy", "pick") and (c in missing and c not in held or c == "c_soul" and soul) or uses.get(i) == "c_soul" and soul:
                pay[i] = 1
            elif d[0] == "sell_joker" and held[int(d[1]) - 1] in missing:
                pay[i] = -1
            elif d[0] == "open_pack" and packs and c.startswith(packs):
                pay[i] = self.pack
        if not pay:
            return a
        score = [math.log(max(q, 1e-9)) + self.reward * pay.get(i, 0) for i, q in enumerate(policy.probs(o))]
        b = max(range(len(score)), key=lambda i: (score[i], i == a))
        if b != a:
            self.log.append([str(sim.H.action_desc(a + 1)), str(sim.H.action_desc(b + 1)), offer.get(" ".join(str(sim.H.action_desc(b + 1)).split()[:2]), "")])
        return b


# ---------------- the collection: pick everything up once ----------------

COLLECT = r"""
local H = ...
-- Everything the collection counts (misc_functions.lua set_discover_tallies: 340) that this profile hasn't discovered: "<set> <key> <locked>"
function H.g_missing()
  local out = {}
  for k, v in pairs(G.P_CENTERS) do
    if not v.omit and not v.discovered and (v.set == "Joker" or v.consumeable or v.set == "Edition" or v.set == "Voucher" or v.set == "Back" or v.set == "Booster") then
      out[#out+1] = v.set.." "..k.." "..(v.unlocked == false and 1 or 0) end end
  for k, v in pairs(G.P_BLINDS) do if not v.discovered then out[#out+1] = "Blind "..k.." 0" end end
  for k, v in pairs(G.P_TAGS) do if not v.discovered then out[#out+1] = "Tag "..k.." 0" end end
  table.sort(out); return table.concat(out, "\n") end
-- What is on offer and what a skip would give: "<move> <i> <key>"
function H.g_shelf()
  local out = {}
  local function add(k, area) for i, c in ipairs(area and area.cards or {}) do out[#out+1] = k.." "..i.." "..c.config.center.key end end
  if G.STATE == G.STATES.SHOP then add("buy", G.shop_jokers); add("open_pack", G.shop_booster); add("redeem", G.shop_vouchers)
  elseif G.pack_cards then add("pick", G.pack_cards) end
  if G.STATE == G.STATES.BLIND_SELECT and G.GAME.blind_on_deck ~= "Boss" then
    out[#out+1] = "skip_blind 0 "..tostring((G.GAME.round_resets.blind_tags or {})[G.GAME.blind_on_deck]) end
  return table.concat(out, "\n") end
"""


def compile_collection(sim):
    """{key: Program} for everything not picked up yet. A tag is discovered by skipping the blind that offers it, a voucher by redeeming it (an
    upgrade needs its base voucher in the same run), a pack by opening it, a card by taking it, a blind by meeting it."""
    from env import to_py
    if sim.H.g_missing is None:
        sim.env.lua.execute(COLLECT, sim.H)
    G, out = sim.env.lua.globals().G, {}
    how = {"Tag": "skip the blind that offers it", "Voucher": "redeem it", "Booster": "open it", "Blind": "meet it", "Edition": "take a card that has it",
           "Back": "unlock the deck"}
    for ln in filter(None, str(sim.H.g_missing()).split("\n")):
        st, k, locked = ln.split()
        p = Program("collect " + k, how.get(st, "take it"), get={k})
        if st == "Voucher":
            c = G.P_CENTERS[k]
            p.needs = list((to_py(c.requires) or {}).values()) if isinstance(to_py(c.requires), dict) else list(to_py(c.requires) or [])
            p.condition = to_py(c.unlock_condition) if locked == "1" else None
        out[k] = p
    return out


class Collect:
    """In a White run: take whatever is offered that the collection lacks. A missing voucher's base counts too, since the upgrade needs it."""
    name = "collect"

    def __init__(self):
        self.log, self.want = [], None

    def start(self, run):
        self.log, self.want = [], None

    def choose(self, sim, policy, o, a):
        if sim.H.state_name() == "SELECTING_HAND":
            return a
        ps = compile_collection(sim)
        want = set(ps) | {b for p in ps.values() for b in getattr(p, "needs", [])}
        shelf = {f"{m} {i}" if m != "skip_blind" else m: k for m, i, k in (ln.split() for ln in str(sim.H.g_shelf()).split("\n") if ln)}
        for i in policy.ranked(o):
            d = str(sim.H.action_desc(i + 1)).split()
            k = shelf.get("skip_blind") if d[0] == "skip_blind" else shelf.get(" ".join([d[0].replace("buy_and_use", "buy")] + d[1:2]))
            if k in want:
                self.log.append(k)
                return i
        return a
