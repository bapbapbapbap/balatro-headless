"""C+++ goals compiled into algorithms (docs/hypotheses-cplusplus.md, 2026-12-22, the cplus3-machine task). Search at play time, no training. The idea
that every goal never reached is a condition that becomes an algorithm is chud's; the code is Claude's. Not connected to tools/play_save.py yet.

compile_goals(sim, locked) reads each locked joker's unlock_condition from the game's card definitions and returns a Program for every one. A Program says
which deck, stake and mode to play and what to add to the policy's own play. Seven moves cover them all:
  FIRE   an offered play or discard that the game's own check says unlocks it: take it
  DIG    a set of cards is wanted in hand at once: throw away everything else until they're there
  GET    cards that make what the goal counts, found by reading what each card does (P_CENTERS[k].config): buy, pick, open packs for them
  USE    a held card of that kind, on the cards that don't count yet
  AVOID  never play a hand type
  CAP    never hold more than n jokers
  GO     play on in Endless Mode after the win (a feat that isn't a win), or skip blinds (a win within n rounds)
Every run dealt is played: none is given up at the deal, so Erratic Deck is never rerolled for a lucky deck (chud, 2026-12-25; the cards a goal
needs are made with GET and USE instead).
Everything else is the policy's. Runner(program) is a chooser for rollout.play_games (args.chooser). Every read is of the player view
(harness/view.lua: the card definitions and the profile as the collection shows them, and the run as the screen shows it)."""
from dataclasses import dataclass, field

import savelist

# the consumables that make a given playing card out of others (game.lua P_CENTERS): Strength ranks two cards up one, Death turns the other card into
# a copy of its source, Cryptid adds two copies of one card; The Moon and the other suit Tarots come from the game's suit_conv (H.g_makers)
CARD_MAKERS = frozenset({"c_strength", "c_death", "c_cryptid"})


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
    deal: int = 0                              # no longer used: a run is never given up at the deal (the erratic-no-reroll task, 2026-12-25)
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
        c = sim.H.view_center(k)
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
                        deck="b_checkered" if s in ("Spades", "Hearts") else "b_erratic", get=make[("suit", s)], packs=("p_arcana",), counts=("suit", s))
        elif t == "modify_deck":
            mods = {w for (kd, w) in make if kd == "mod"} if "tally" in x else {x["e_key"]}
            p = Program(k, f"{x['count']} {x.get('enhancement', 'enhanced')} in the deck", deck="b_magic", endless=True,
                        get=set().union(*(make.get(("mod", m), set()) for m in mods)), packs=("p_arcana",), counts=("mod", tuple(sorted(mods))))
        elif t == "hand_contents" and name == "Golden Ticket":
            p = Program(k, "play 5 Gold Cards", deck="b_magic", endless=True, get=make[("mod", "m_gold")] | {"j_midas_mask"}, packs=("p_arcana",),
                        counts=("mod", ("m_gold",)), dig=[("mod", "m_gold", "play", None)])
        elif t == "hand_contents":
            # the cards are made, not dealt for (no reroll; the erratic-no-reroll task): The Moon, Strength, Death and Cryptid, used where they add 7s of Clubs
            p = Program(k, "play four 7 of Clubs", deck="b_erratic", dig=[("sevens", "Clubs", "play", None)],
                        get=CARD_MAKERS | make[("suit", "Clubs")], packs=("p_arcana", "p_spectral"), counts=("card", (7, "Clubs")))
        elif t == "discard_custom" and name == "Hit the Road":
            p = Program(k, "discard 5 Jacks at once", deck="b_erratic", dig=[("rank", 11, "discard", None)],
                        get=set(CARD_MAKERS), packs=("p_arcana", "p_spectral"), counts=("card", (11, None)))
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
        # every deal is played: no give-up at the first move, so no deck is rerolled (the erratic-no-reroll task, 2026-12-25)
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
        if kind == "card":
            return self.score(c) == 1
        return c[1] == what if kind == "suit" else c[2] in what

    def score(self, c):
        """A card's worth to a ("card", (rank, suit)) target: 1 if it is one, 0.25 one Tarot away (the rank in another suit, for The Moon; the
        rank below in the suit, for Strength), else 0. A card lying face down (rank 0) isn't known."""
        rank, suit = self.p.counts[1]
        if not c[0]:
            return 0.0
        if c[0] == rank and (suit is None or c[1] == suit):
            return 1.0
        if c[0] == rank or c[0] == rank - 1 and (suit is None or c[1] == suit):
            return 0.25
        return 0.0

    def made(self, key, picked, src):
        """What a ("card", ...) target gains from `key` used on the picked hand cards (src: the one Death copies, a position among them)."""
        rank, suit = self.p.counts[1]
        if any(not c[0] for c in picked):
            return 0.0                        # a face-down card: what it is, or becomes, isn't known
        before = sum(map(self.score, picked))
        if key == "c_strength":
            after = [(c[0] + 1 if c[0] < 14 else 2, c[1], c[2]) for c in picked]       # an Ace goes round to a Two
        elif key == "c_death":
            if src is None:
                return 0.0
            after = [src] * len(picked)
        elif key == "c_cryptid":
            return 2 * self.score(picked[0])
        else:                                  # a suit Tarot: to the target's suit
            after = [(c[0], suit or c[1], c[2]) for c in picked]
        return sum(map(self.score, after)) - before

    @staticmethod
    def in_hand(sim):
        return [(int(r), s, m) for w, r, s, m in (ln.split() for ln in str(sim.H.g_cards()).split("\n") if ln) if w == "h"]

    def gain(self, hand, cs, key=None, desc=None):
        """How many of these hand cards ("1,3,5") don't count yet; a card lying face down isn't known to. For a ("card", ...) target, what the
        consumable `key` adds there (desc: the move's text, which names Death's source after "src")."""
        picked = [hand[int(x) - 1] for x in cs.split(",")]
        if self.p.counts[0] == "card":
            d = (desc or "").split()
            src = hand[int(d[d.index("src") + 1]) - 1] if "src" in d else None
            return self.made(key, picked, src)
        return sum(bool(c[0]) and not self.counts(c) for c in picked)

    def use(self, sim, a):
        hand = self.in_hand(sim)
        best = (0, a)
        for ln in filter(None, str(sim.H.g_uses()).split("\n")):
            i, key, cs = ln.split()
            if key in self.p.get and cs != "-":
                best = max(best, (self.gain(hand, cs, key, str(sim.H.action_desc(int(i)))), int(i) - 1))
        return best[1]

    def get(self, sim, o, a):
        want, keys = {}, {}
        for ln in filter(None, str(sim.H.g_offers()).split("\n")):
            kind, i, key = ln.split()
            keys[f"{kind} {i}"] = key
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
                g = self.gain(hand, d[2], keys.get(" ".join(d[:2])), " ".join(d))
                v = v + g / 10 if g > 0 else 0
            best = max(best, (v, i if v else a), key=lambda x: x[0])
        return best[1]

    # ---------------- the chooser ----------------
    def choose(self, sim, policy, o, a):
        from unlock_search import lines
        p, st = self.p, sim.H.state_name()
        if sim.H.view_center(p.goal).unlocked:
            return a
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
        if p.cap and len(str(sim.H.view_jokers()).split()) >= p.cap:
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
    out = {}
    moves = {"blank_redeems": dict(get={"v_blank"}), "c_playing_cards_bought": dict(get={"v_magic_trick", "playing_card"}),
             "run_redeem": dict(get=set(str(sim.H.view_set_keys("Voucher")).split()), deck="b_zodiac", endless=True),
             "ante_up": dict(endless=True)}
    for k in sorted(locked):
        u = to_py(sim.H.view_center(k).unlock_condition)
        out[k] = Program(k, f"{u['type']} {u['extra']}", play_on="" if u["type"] in moves else "comes with play", **moves.get(u["type"], {}))
    return out


def compile_decks(sim, gold):
    """{deck: Program} for every deck without a Gold win: win on it, stake by stake as the game opens them, after its own lock."""
    return {d: Program("gold " + d, "win at Gold", deck=d, stake=8, after=None if sim.H.view_center(d).unlocked else d)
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
    out = {}
    for k in sorted(set(sim.env.joker_keys()) - set(gold)):
        c = sim.H.view_center(k)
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

    def pays(self, sim, o):
        """({move: stickers it adds}, {offer: card key}) for the moves that add or lose one."""
        held = str(sim.H.view_jokers()).split()
        if sim.stake != 8 or not self.reward or sim.H.state_name() == "SELECTING_HAND" and not held:
            return {}, {}
        ps = list(self.programs().values())
        missing = {p.joker for p in ps}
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
        return pay, offer

    def scores(self, sim, policy, o, pay=None):
        """Every move's score: log p(move) + reward x (stickers it adds)."""
        import math
        pay = self.pays(sim, o)[0] if pay is None else pay
        return [math.log(max(q, 1e-9)) + self.reward * pay.get(i, 0) for i, q in enumerate(policy.probs(o))]

    def choose(self, sim, policy, o, a):
        pay, offer = self.pays(sim, o)
        if not pay:
            return a
        score = self.scores(sim, policy, o, pay)
        b = max(range(len(score)), key=lambda i: (score[i], i == a))
        if b != a:
            self.log.append([str(sim.H.action_desc(a + 1)), str(sim.H.action_desc(b + 1)), offer.get(" ".join(str(sim.H.action_desc(b + 1)).split()[:2]), "")])
        return b


# ---------------- the collection: pick everything up once ----------------



def compile_collection(sim):
    """{key: Program} for everything not picked up yet. A tag is discovered by skipping the blind that offers it, a voucher by redeeming it (an
    upgrade needs its base voucher in the same run), a pack by opening it, a card by taking it, a blind by meeting it."""
    from env import to_py
    out = {}
    how = {"Tag": "skip the blind that offers it", "Voucher": "redeem it", "Booster": "open it", "Blind": "meet it", "Edition": "take a card that has it",
           "Back": "unlock the deck"}
    for k in sorted(savelist.left(sim, "collect")):
        st = str(sim.H.view_kind(k))
        p = Program("collect " + k, how.get(st, "take it"), get={k})
        if st == "Voucher":
            c = sim.H.view_center(k)
            p.needs = list((to_py(c.requires) or {}).values()) if isinstance(to_py(c.requires), dict) else list(to_py(c.requires) or [])
            p.condition = to_py(c.unlock_condition) if c.unlocked is False else None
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
