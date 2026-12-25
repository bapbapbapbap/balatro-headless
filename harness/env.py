"""Gym-style environment over the headless game.

    env = BalatroEnv(src)
    obs = env.reset(seed="ABC123", back="b_red", stake=1)
    while not env.done:
        acts = env.legal_actions()          # list of hashable tuples
        obs = env.step(random.choice(acts))

An action tuple is (type, i, j, cards), plus (lead, src) for the ordered mode's lead-card plays
and Death directions: i is a 1-based position in the relevant area (hand, shop,
pack, jokers, consumables), j the destination of a move, cards the 1-based hand positions to select
(subsets mode only). Legality comes from the game's own button checks (see env.lua).

mode="controls" (default) uses the game's own controls: toggle a hand card, move hand cards and
jokers, switch the hand's sort, then play/discard/use/pick with what's selected.
mode="subsets" folds the selection into the action: one step per play, ~2000 actions per hand.

One BalatroEnv is one Lua runtime. Booting takes a few seconds, so reuse it across runs:
reset() starts a new run in the same runtime.
"""
import os

from run import make_runtime

HERE = os.path.dirname(os.path.abspath(__file__))


def to_py(x):
    """Lua table -> dict/list, recursively."""
    if hasattr(x, "items") and not isinstance(x, (str, bytes, dict)):
        d = {k: to_py(v) for k, v in x.items()}
        if d and all(isinstance(k, int) for k in d):
            return [d[i] for i in sorted(d)]
        return d
    return x


class BalatroEnv:
    def __init__(self, src, mods=None, fast=True, unlock_all=True, mode="controls", save_mode=False,
                 count_progress=False):
        """save_mode: a real save. The profile starts as the game makes a new one (nothing unlocked
        beyond the defaults), unlocks and stickers accrue as the game awards them, and runs count
        for progress (see boot.lua start_run). Published routes were played all-unlocked and won't
        replay in save mode."""
        self.lua, self.H = make_runtime(src, mods)
        self.H.start_up()
        if fast:
            self.H.strip_visuals()
        if unlock_all and not save_mode:
            self.H.unlock_all()
        # count_progress: runs count toward the profile, as in save mode, but the profile keeps
        # everything unlocked (to read what the game credits to a published, all-unlocked route).
        self.H.save_mode = bool(save_mode or count_progress)
        self.H.mode = mode   # "controls" (the game's own controls) or "subsets" (see env.lua)
        self.lua.execute(open(os.path.join(HERE, "env.lua")).read(), self.H)
        # the player view: the observation, the deck screen, the run's memory, the dealer from the view, the choosers' reads
        self.lua.execute(open(os.path.join(HERE, "view.lua")).read(), self.H)
        self._acts = None
        self.frames = 0
        self.steps = 0
        self.locked = None      # set_locked(): a save profile's locked centers, re-applied before every run
        self.discovered, self.pack, self.snapped = None, None, False    # set_profile(): the rest of the profile
        self.accrue = False     # set_profile(accrue=True): the profile is put on once and games change it, as on a save
        self.endless = False    # keep playing after a win (the win screen's Endless Mode), from the next reset
        self.continue_next = False  # the next run makes one save-and-continue (boot.lua H.save_continue)

    def reset(self, seed, back="b_red", stake=1, challenge=None):
        """challenge: a challenge id (see challenge_ids()); the run then uses the challenge's own deck,
        rules and stake 1, as the game's challenge menu starts it."""
        G = self.lua.globals().G
        if G.STAGE == G.STAGES.RUN:
            G.delete_run(G)
        self.H._drags = 0
        if self.locked is not None:
            # The first game puts the profile on and copies it; every later one puts that copy back, so no game starts from
            # what the games before it unlocked, discovered or counted (docs/hypotheses-v7.md 2026-12-18 10:15, part 1).
            if self.snapped:
                if not self.accrue:
                    self.H.restore_profile()
            else:
                self.H.apply_locked(self.lua.table_from(self.locked))
                if self.discovered is not None:
                    self.H.apply_discovered(self.lua.table_from({k: self.lua.table_from(v) for k, v in self.discovered.items()}))
                if self.pack is not None:
                    self.H.apply_profile_pack(self.pack)
                self.H.snapshot_profile()
                self.snapped = True
        self.H.endless = bool(self.endless)
        self.H.continue_pending = bool(self.continue_next)
        n = self.H.start_run(back, stake, seed, challenge)
        if n < 0:
            raise RuntimeError("run never settled at start")
        self.H.view_reset()         # a new run: the player view's memory starts empty (harness/view.lua)
        self._acts = None
        self.frames, self.steps = n, 0
        return self.observe()

    def challenge_ids(self):
        return list(to_py(self.H.challenge_ids()) or [])

    def joker_keys(self):
        return list(to_py(self.H.joker_keys()) or [])

    def clear_progress(self):
        self.H.clear_progress()

    def progress_record(self):
        r = to_py(self.H.progress_record()) or {}
        return {"jokers": dict(r.get("jokers") or {}), "decks": dict(r.get("decks") or {}),
                "challenges": list(r.get("challenges") or [])}

    def save_options(self):
        r = to_py(self.H.save_options()) or {}
        return {"decks": dict(r.get("decks") or {}), "challenges": list(r.get("challenges") or [])}

    def unlock_progress(self):
        """{joker key: 0..1} toward each still-locked joker's unlock (boot.lua H.unlock_progress)."""
        return {k: float(v) for k, v in (to_py(self.H.unlock_progress()) or {}).items()}

    def stuck_report(self):
        """What the game looks like when no move is offered (env.lua H.stuck_report). Reads only."""
        return to_py(self.H.stuck_report())

    @property
    def continued(self):
        """This run made its save-and-continue."""
        return bool(self.H.continued)

    def main_menu(self):
        """The player goes to the main menu (boot.lua H.main_menu_checks): career unlocks are checked. The finished
        run is left for reset() to delete, as before; nothing the checks read depends on it."""
        self.H.main_menu_checks()

    def reopen(self):
        """The player closes the game and opens it again (boot.lua H.reopen): the game's list of cards its unlock check can
        still unlock is built again, then the main menu's checks run."""
        self.H.reopen()

    def dropped_locks(self):
        """Locked cards no unlock check can reach until the game is opened again (boot.lua H.dropped_locks). Read only."""
        return list(to_py(self.H.dropped_locks()) or [])

    def decks_due(self):
        """Locked decks the game's record already earns, which the next win would unlock (boot.lua H.decks_due)."""
        return list(to_py(self.H.decks_due()) or [])

    def locked_keys(self):
        """{set: [keys]} of every center the profile still marks locked (boot.lua H.locked_keys)."""
        return {k: list(v) for k, v in (to_py(self.H.locked_keys()) or {}).items()}

    def set_locked(self, keys):
        """Play as a save's profile would: these centers locked, every other unlocked, from the next reset on. Every game
        starts from the same profile (reset)."""
        self.locked, self.snapped = list(keys), False

    def set_profile(self, prof, accrue=False):
        """Play every game from a save's profile (tools/save_profile.py JSON): its locks, and where it has them its discoveries
        and profile table. A profile written before 2026-12-18 has locks only; the rest is then what a new profile has."""
        self.set_locked(k for keys in prof["locked"].values() for k in keys)
        self.accrue = accrue
        self.discovered, self.pack = prof.get("discovered"), prof.get("profile_pack")

    def kept(self):
        """What a save keeps between two runs, as JSON (boot.lua H.kept): "locked", "discovered" and "profile_pack" as in tools/save_profile.py's
        file, so it can be played from as one too, the rest of the profile, and the moves set for the next run."""
        k = to_py(self.H.kept())
        return {"locked": self.locked_keys(), "discovered": self.discovered_keys(), "profile_pack": k["profile_pack"],
                "alerted": {name: list(v or []) for name, v in sorted(k["alerted"].items())}, "p_locked": list(k["p_locked"] or []),
                "backs": list(k["backs"]), "achievements": list(k["achievements"] or []), "career": list(k["career"]),
                "challenge": k.get("challenge"),
                "continue_next": self.continue_next, "endless": self.endless}

    def put_kept(self, kept):
        """Goes on from kept(), in a game that has just started in save mode."""
        table = self.lua.table_from
        lists = lambda d: table({k: table(v) for k, v in d.items()})
        self.H.put_kept(table([k for keys in kept["locked"].values() for k in keys]), lists(kept["discovered"]),
                        table({"alerted": lists(kept["alerted"]), "p_locked": table(kept["p_locked"]), "backs": table(kept["backs"]),
                               "achievements": table(kept["achievements"]),
                               "profile_pack": kept["profile_pack"], "challenge": kept["challenge"]}))
        self.continue_next, self.endless = kept["continue_next"], kept["endless"]

    def discovered_keys(self):
        """{"centers"|"blinds"|"tags": [keys]} the profile has discovered (boot.lua H.discovered_keys)."""
        return {k: list(v) for k, v in (to_py(self.H.discovered_keys()) or {}).items()}

    def collection_keys(self):
        """Every card, blind and tag the game's collection counts (boot.lua H.collection_keys): 340."""
        return list(to_py(self.H.collection_keys()) or [])

    def jokers_held(self):
        return list(to_py(self.H.jokers_held()) or [])

    def deck_keys(self):
        return list(to_py(self.H.deck_keys()) or [])

    @property
    def done(self):
        return bool(self.H.is_terminal())

    @property
    def won(self):
        # The game sets G.GAME.won at the end of the ante-8 boss round even when the boss wasn't
        # beaten (end_round, state_events.lua); a loss then goes to GAME_OVER. See train/sim.py.
        G = self.lua.globals().G
        return bool(G.GAME.won) and G.STATE != G.STATES.GAME_OVER

    def legal_actions(self):
        raw = self.H.legal_actions()
        self._acts = {}
        out = []
        for i in range(1, len(raw) + 1):
            a = raw[i]
            cards = tuple(a.cards[j] for j in range(1, len(a.cards) + 1)) if a.cards else ()
            key = (a.type, a.i, a.j, cards)
            if a.lead or a.src:                    # ordered mode: lead card / card Death copies
                key = key + (a.lead, a.src)
            self._acts[key] = a
            out.append(key)
        return out

    def step(self, action):
        if self._acts is None:
            self.legal_actions()
        a = self._acts.get(action)
        if a is None:
            raise ValueError(f"illegal action {action}")
        n = self.H.step(a)
        self._acts = None
        if n < 0:
            raise RuntimeError(f"game never settled after {action} (state {self.H.state_name()})")
        self.frames += n
        self.steps += 1
        return self.observe()

    def observe(self):
        return to_py(self.H.observe())

    def state(self):
        return self.H.state_name()
