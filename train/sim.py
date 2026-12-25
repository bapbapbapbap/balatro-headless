"""The sim as the learner sees it: encoded observations and actions, plus progress counters
for rewards. One Sim = one Lua runtime (create it inside the process that uses it)."""
import hashlib
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
HARNESS = os.path.join(HERE, "..", "harness")
sys.path.insert(0, HARNESS)
from env import BalatroEnv  # noqa: E402
sys.path.insert(0, HERE)
import savelist  # noqa: E402

F = 32
ACT_WIDTH = {1: 9, 2: 18, 3: 18, 4: 18}     # action row width per encoding version (encode.lua)

CARD_KINDS = (8, 9, 10, 11, 12, 13)          # token kinds of cards a list box can be on: jokers and consumables held, shop, voucher,
#                                              booster, pack (encode.lua KIND)
GOLD = 8
# Every move any Sim in this process has made, the moves of search copies included: rehearse.in_a_copy adds a copy's moves back when it ends.
# A C+++ entry reports it (docs/cplus3-log.md, sim_steps); tools/play_save.py writes each run's count as "sim_steps" (from 2026-12-24).
SIM_STEPS = [0]


PROGRESS = r"""
local H = ...
-- Outcomes are the game's own, not the harness's reading of it (2026-11-03):
--   won:     the game ran win_game(), its win routine (stickers, deck win, the win screen). Hooked
--            here once per runtime. G.GAME.won alone is not a win: end_round sets it at the end of
--            the ante-8 boss round on a loss too.
--   beaten:  the game's own marks, G.GAME.round_resets.blind_states[Small|Big|Boss] = 'Defeated',
--            set by end_round in the event that opens the cash-out screen ('Skipped' for a skip).
--   final_boss: G.GAME.won, the game's flag that the ante-8 boss round ended (won or lost).
if not H.win_hooked then
  H.win_hooked = true
  local game_win = win_game
  win_game = function(...)
    H.game_won = true
    return game_win(...)
  end
end
H.game_won = false
function H.blind_marks()
  local s = (G.GAME and G.GAME.round_resets and G.GAME.round_resets.blind_states) or {}
  return s.Small, s.Big, s.Boss
end
function H.progress()
  local b = G.GAME.blind
  -- legacy boss test (end_round's own: neither Small nor Big), kept only for the cross-check
  local rb = G.GAME.round_resets.blind
  local boss = rb ~= nil and rb ~= G.P_BLINDS.bl_small and rb ~= G.P_BLINDS.bl_big
  local legacy_won = (G.GAME.won and G.STATE ~= G.STATES.GAME_OVER) and true or false
  local s = G.GAME.round_resets.blind_states or {}
  return H.state_name(), boss, legacy_won,
         G.GAME.round_resets.ante, H.is_terminal(), G.GAME.chips or 0, (b and b.chips) or 0,
         G.GAME.won and true or false, H.game_won and true or false, s.Small, s.Big, s.Boss
end
-- The i-th encoded action (1-based) as readable text, e.g. "play 1,3,5", "buy 2", "move_joker 1>3".
-- Saved with every game next to the action index, so a replay can check each step is the same move.
function H.action_desc(i)
  local a = H._encoded_actions and H._encoded_actions[i]
  if not a then return "?" end
  local s = a.type
  if a.i then s = s .. " " .. a.i end
  if a.j then s = s .. ">" .. a.j end
  if a.cards and a.cards[1] then s = s .. " " .. table.concat(a.cards, ",") end
  if a.lead then s = s .. " lead " .. a.lead end
  if a.src then s = s .. " src " .. a.src end
  return s
end
"""


def parse(buf, act_width=9):
    v = np.array(buf.split(), dtype=np.float32)
    nt, na = int(v[0]), int(v[1])
    tok = v[2:2 + nt * (F + 2)].reshape(nt, F + 2)
    act = v[2 + nt * (F + 2):].reshape(na, act_width)
    return {"kind": tok[:, 0].astype(np.int8), "vocab": tok[:, 1].astype(np.int16),
            "feat": tok[:, 2:].astype(np.float16), "act": act.astype(np.int16)}


def sim_kwargs(cfg):
    """The Sim options a run's settings (train.py args or a checkpoint's config) call for (model v4)."""
    return {"build_phi": bool(getattr(cfg, "build_shaping", 0)), "offer_values": bool(getattr(cfg, "offer_values", False)),
            "play_values": bool(getattr(cfg, "play_values", False)), "growth": getattr(cfg, "growth", None) or None,
            "unlock_profile": getattr(cfg, "unlock_profile", None) or None,
            "sticker_input": bool(getattr(cfg, "sticker_input", False)),
            "lists": getattr(cfg, "lists", None) or None, "win_boxes": getattr(cfg, "win_boxes", None) or None}


class Sim:
    def __init__(self, src, mods=None, fast=True, mode="subsets", enc=1, save_mode=False, count_progress=False,
                 build_phi=False, offer_values=False, play_values=False, growth=None, unlock_profile=None,
                 sticker_input=False, lists=None, win_boxes=None):
        """mode: "subsets" (v1), "ordered" (v2: lead card, Death direction, boss reroll), or
        "ordered-capped" (ordered, plus env.lua's cap on consecutive joker drags).
        enc: encoding version, 1 (v1) or 2 (v2: fixed joker slots, hand table, scoring cards).
        build_phi: progress carries phi_build, model v4's build potential (harness/build_phi.lua).
        offer_values: each action row gets one more number, phi_build after taking that offer minus now
        (buying or picking a joker or planet, redeeming a voucher; 0 elsewhere), as int x 10000.
        play_values (model v5, docs/hypotheses-v5.md; needs offer_values): two more numbers per action row, what
        a play scores against what the blind still needs (build_phi.lua H.play_values; 0 0 for other moves).
        growth: name of a growth table in harness/growth/ (e.g. "az-gold-a"), the per-round rates phi_build projects
        scaling jokers by; None = build_phi.lua's GROWTH (every run before 2026-12-01).
        unlock_profile: a save's profile (tools/save_profile.py JSON). Every game starts from its unlock state, in save
        mode so the game's unlock checks fire, and progress carries `unlocked` (jokers of that profile's locked set
        unlocked this game) and `phi_unlock`, the stage 2 potential (docs/hypotheses-v7.md 2026-12-14 16:53).
        sticker_input: every token gets a 33rd feature, 1 on a visible card that would tick an open box of the C+++ list
        (train/savelist.py) in this game: a joker without Gold in a run at Gold, or a card not collected yet, where the game
        collects (in a challenge it doesn't, and credits no sticker). A card's edition isn't looked at. Progress then carries
        `boxes`, the ones this game ticked. The list is the game's own profile in save mode.
        lists: "practice" or "real" (savelist.draw): each game's open list is drawn from its seed and put on the game's profile,
        everything unlocked. Carries `boxes` too.
        win_boxes: how many boxes a Gold win ticks on these lists. Progress then carries `pay`, what a blind is worth (rewards.save):
        1/24 of that, or 1/24 in a challenge, whose win ticks its box.
        docs/hypotheses-cplusplus.md 2026-12-23, the cplus3-list task."""
        lua_mode = "ordered" if mode == "ordered-capped" else mode
        save_mode = save_mode or bool(unlock_profile)
        count_progress = count_progress or bool(lists)
        self.env = BalatroEnv(src, mods=mods, fast=fast, mode=lua_mode, save_mode=save_mode,
                              count_progress=count_progress)
        self.H = self.env.H
        self.H.drag_cap = mode == "ordered-capped"
        self.H.enc = enc
        lua = self.env.lua
        lua.execute(open(os.path.join(HARNESS, "encode.lua")).read(), self.H)
        lua.execute(PROGRESS, self.H)
        # action row width from encode.lua itself (it sets H.ACT_WIDTH for the encoding loaded)
        self.enc, self.mode, self.act_width = enc, mode, int(self.H.ACT_WIDTH)
        assert self.act_width == ACT_WIDTH[enc], (enc, self.act_width)
        self.vocab = self.H.vocab().split("\n")
        # build_phi: computed into progress at every move (training's shaping; evals switch it off)
        self.build_phi, self.offer_values, self.play_values = bool(build_phi), bool(offer_values), bool(play_values)
        assert self.offer_values or not self.play_values, "play values come after the offer value (model v5 = v4b + them)"
        self.phi_loaded = self.build_phi or self.offer_values or self.play_values
        if self.phi_loaded:
            lua.execute(open(os.path.join(HARNESS, "build_phi.lua")).read(), self.H)
        self.growth = growth
        if growth:
            assert self.phi_loaded, "a growth table changes phi_build: it needs build_phi, offer or play values"
            with open(os.path.join(HARNESS, "growth", growth.replace("-", "_") + ".json")) as f:
                self.H.growth_rates = lua.table_from(json.load(f)["rates"])
        self.compare, self.mismatches = False, []     # tests/outcome_check.py: cross-check the old counters
        self.unlock_profile, self.unlock_set = unlock_profile, None
        if unlock_profile:
            with open(unlock_profile) as f:
                prof = json.load(f)
            self.env.set_profile(prof)
            self.unlock_set = sorted(prof["locked"].get("Joker", []))

        self.sticker_input, self.lists, self.win_boxes = bool(sticker_input), lists, win_boxes
        self.has_list = bool(sticker_input or lists)
        assert not (lists and save_mode), "a drawn list would overwrite a save's record"
        # Fair play (docs/hypotheses-cplusplus.md, 2026-12-24, the player-view task): every observation is of a world dealt from the player view
        # (harness/view.lua H.deal), never of the real game; reset then observes nothing, and observe() refuses outside a dealt world.
        # Set by tools/play_save.py for a save's play; training, evals and replays leave it off.
        self.fair = False

    def _mark(self):
        """The input's value for every vocabulary entry: 1 where taking or holding that card can tick an open box in this game."""
        now = set() if self.challenge else {n.split(":", 1)[1] for n in self.boxes - self.list_done
                                            if n.startswith("collect:") or n.startswith("joker:") and self.stake == GOLD}
        self._needs = np.array([v in now for v in self.vocab], dtype=np.float16)

    def reset(self, seed, back, stake, challenge=None):
        while self.H.dealt:         # a decision left by an error (GiveUp, a lock opened): the real game back before the run ends
            self.H.undeal()
        if self.lists:
            savelist.put(self, savelist.draw(self.lists, seed, self.env.joker_keys(), challenge))
        self.env.reset(seed, back, stake, challenge)
        self.stake, self.challenge = stake, challenge
        self.steps = 0
        self._prog = {"blinds_beaten": 0, "bosses_beaten": 0, "won": False, "ante": 1, "phi": 0.0, "hardest": 0,
                      "final_boss": False, "near_win": False, "blinds_passed": 0}
        if self.phi_loaded:
            self.H._phi_cache = None
        if self.build_phi:
            self._prog["phi_build"] = float(self.H.build_power()[0])
        self.H.game_won = False
        self._marks = dict(zip(("Small", "Big", "Boss"), self.H.blind_marks()))
        self._marks_prev = dict(self._marks)
        self._legacy = {"blinds_beaten": 0, "bosses_beaten": 0, "won": False}
        self._last_state = self.H.state_name()
        self.route, self.desc = [], []      # every action taken, as encoded index and as text
        if self.unlock_set is not None:
            self._prog.update(self._unlock_terms(False))
        if self.has_list:
            self.boxes, self.list_done = savelist.boxes(self), savelist.done(self)
            self.list_start = self.list_done
            self._prog["boxes"] = []
            if self.win_boxes:
                self._prog["pay"] = (1.0 if challenge else self.win_boxes) / 24
            self._mark()
        return None if self.fair else self.observe()

    def _unlock_terms(self, done):
        """Stage 2 (docs/hypotheses-v7.md 2026-12-14 16:53): which of the profile's locked jokers are unlocked now,
        and the potential: per joker 1 if unlocked, else its progress (boot.lua H.unlock_progress); 0 at the end."""
        G = self.env.lua.globals().G
        now = [k for k in self.unlock_set if G.P_CENTERS[k].unlocked]
        if done:
            return {"unlocked": len(now), "unlocked_keys": now, "phi_unlock": 0.0}
        prog = self.env.unlock_progress()
        phi = len(now) + sum(prog.get(k, 0.0) for k in self.unlock_set if k not in now)
        return {"unlocked": len(now), "unlocked_keys": now, "phi_unlock": float(phi)}

    def fast_forward(self, acts, desc, ante=None):
        """Model v4's curriculum start (docs/hypotheses.md, 2026-11-09 amendment, change 1): replays a saved
        game's moves from the seed (reset first), each checked against its saved text, and stops before the
        first move made in a SHOP at ante `ante` (None: after every move given). The game itself, replayed:
        nothing is loaded. phi_build and offer values are skipped while replaying and computed again at the
        start. Returns the observation there, or None if the moves ran out or differ before it."""
        bp, ov, pv = self.build_phi, self.offer_values, self.play_values
        self.build_phi = self.offer_values = self.play_values = False
        try:
            for k, a in enumerate(acts):
                if ante is not None and self.H.state_name() == "SHOP" and self._prog["ante"] == ante:
                    break
                o = parse(self.H.encode(), self.act_width)
                if a >= len(o["act"]) or self.H.action_desc(a + 1) != desc[k]:
                    return None
                _, _, done = self.step(a)
                if done:
                    return None
            else:
                if ante is not None and not (self.H.state_name() == "SHOP" and self._prog["ante"] == ante):
                    return None
        finally:
            self.build_phi, self.offer_values, self.play_values = bp, ov, pv
        if self.phi_loaded:
            self.H._phi_cache = None
        if self.build_phi:
            self._prog["phi_build"] = float(self.H.build_power()[0])
        return self.observe()

    def observe(self):
        if self.fair and not self.H.dealt:
            raise RuntimeError("fair play: an observation of the real game; play reads only a world dealt from the player view (harness/view.lua)")
        o = parse(self.H.encode(), self.act_width)
        if self.sticker_input:
            # a face-down joker has vocabulary id 0 (<none>), so it shows 0 here too
            need = np.where(np.isin(o["kind"], CARD_KINDS), self._needs[o["vocab"]], np.float16(0))
            o["feat"] = np.concatenate([o["feat"], need.reshape(-1, 1).astype(np.float16)], 1)
        if self.offer_values:
            v = np.array(self.H.offer_values().split(), dtype=np.int16).reshape(-1, 1)
            assert len(v) == len(o["act"]), (len(v), len(o["act"]))
            o["act"] = np.concatenate([o["act"], v], 1)
        if self.play_values:
            pv = np.array(self.H.play_values().split(), dtype=np.int16).reshape(-1, 2)
            assert len(pv) == len(o["act"]), (len(pv), len(o["act"]))
            o["act"] = np.concatenate([o["act"], pv], 1)
        return o

    def step(self, index):
        """index: 0-based into the last observed action list."""
        SIM_STEPS[0] += 1
        self.route.append(int(index))
        self.desc.append(self.H.action_desc(index + 1))
        if self.H.step_index(index + 1) < 0:
            raise RuntimeError("game never settled")
        self.steps += 1
        (state, boss, legacy_won, ante, done, chips, target, final_boss, game_won,
         m_small, m_big, m_boss) = self.H.progress()
        p = dict(self._prog)
        if not done and state in ("TAROT_PACK", "SPECTRAL_PACK") and self.H.dead_end():
            done = p["dead_end"] = True       # Immolate with a pack open: the run can only be given up, so it's a loss
        marks = {"Small": m_small, "Big": m_big, "Boss": m_boss}
        newly = [k for k, v in marks.items() if v == "Defeated" and self._marks.get(k) != "Defeated"]
        self._marks = marks
        p["blinds_beaten"] += len(newly)
        # Blinds passed, beaten or skipped: the game-time clock for --gamma-blind (rewards.step_discount).
        p["blinds_passed"] += sum(1 for k, v in marks.items() if v in ("Defeated", "Skipped")
                                  and self._marks_prev.get(k) not in ("Defeated", "Skipped"))
        self._marks_prev = marks
        p["bosses_beaten"] += 1 if "Boss" in newly else 0
        # The hardest blind beaten (docs/hypotheses-v7.md, 2026-12-21, the shop search): 3 x (ante - 1) + 1, 2, 3 for Small, Big, Boss,
        # in the ante the blind was played in. Hieroglyph lowers the ante, so unlike blinds_beaten it can't grow by playing antes again.
        for k in newly:
            p["hardest"] = max(p["hardest"], 3 * (int(self._prog["ante"]) - 1) + {"Small": 1, "Big": 2, "Boss": 3}[k])
        won = bool(game_won)
        if won:
            p["won"] = True
        if self.has_list:
            now = savelist.done(self)
            if now != self.list_done:
                self.list_done = now
                p["boxes"] = sorted(now - self.list_start)
                self._mark()
        if self.compare:
            # the counters as they were before 2026-11-03 (corrected win test), for tests/outcome_check.py
            L = self._legacy
            if state == "ROUND_EVAL" and self._last_state != "ROUND_EVAL":
                L["blinds_beaten"] += 1
                L["bosses_beaten"] += 1 if boss else 0
            if legacy_won and not L["won"]:
                L["won"] = True
                if self._last_state != "ROUND_EVAL" and state != "ROUND_EVAL":
                    L["blinds_beaten"] += 1
                    L["bosses_beaten"] += 1
            if any(L[k] != p[k] for k in L):
                self.mismatches.append({"step": self.steps, "state": state, "game": {k: p[k] for k in L}, "legacy": dict(L)})
        if final_boss and not p.get("final_boss"):
            # The ante-8 boss round ended. Not won = a near win: reached the last fight and lost it.
            # Logged in every game so the win rate can be read against the reach-the-boss rate.
            p["final_boss"] = True
            if not won:
                p["near_win"] = True
                p["boss_chips"], p["boss_target"] = float(chips), float(target)
        p["ante"] = ante
        # Potential for shaping (see rewards.py): progress toward the blind being played, from what
        # the HUD shows (chips scored, blind target). Zero outside a blind and at the end.
        p["phi"] = min(chips / target, 1.0) if (state == "SELECTING_HAND" and target and target > 0 and not done) else 0.0
        if self.build_phi:
            # model v4's build potential: how strong the build is (harness/build_phi.lua); 0 at the end
            p["phi_build"] = 0.0 if done else float(self.H.build_power()[0])
        if self.unlock_set is not None:
            p.update(self._unlock_terms(bool(done)))
        self._last_state = state
        prev, self._prog = self._prog, p
        return prev, p, bool(done)

    def go_endless(self):
        """At the win screen (the step that won returned done): press Endless Mode and play on (boot.lua H.go_endless). The run's
        record then says endless, and its replay sets Endless Mode from the start, which presses the button at the same frame."""
        if self.H.go_endless() < 0:
            raise RuntimeError("game never settled after Endless Mode")

    @property
    def progress(self):
        return dict(self._prog)

    def final_hash(self):
        """Hash of everything the player sees at this point (the encoded observation and actions)."""
        return hashlib.sha1(self.H.encode().encode()).hexdigest()[:16]

    def replay(self, seed, back, stake, acts, desc=None, challenge=None, watch=None):
        """Plays a saved game again, exactly as play_games does (observe before every action).
        Returns (progress, steps, final_hash, problems); problems is empty when every step was the
        same move as saved. watch: called after the deal and after every move, to read the game. A replay plays logged moves, not the bot, so
        it reads the real game even on a fair sim (fair is set aside for it and put back)."""
        fair, self.fair = self.fair, False
        try:
            return self._replay(seed, back, stake, acts, desc, challenge, watch)
        finally:
            self.fair = fair

    def _replay(self, seed, back, stake, acts, desc, challenge, watch):
        o = self.reset(seed, back, stake, challenge)
        if watch:
            watch()
        problems, done = [], False
        for k, a in enumerate(acts):
            if done:
                problems.append(f"game ended at step {k}, {len(acts) - k} saved actions left")
                break
            if a >= len(o["act"]):
                problems.append(f"step {k}: action {a} not offered ({len(o['act'])} legal)")
                break
            if desc is not None and self.H.action_desc(a + 1) != desc[k]:
                problems.append(f"step {k}: saved '{desc[k]}', sim offers '{self.H.action_desc(a + 1)}'")
                break
            _, _, done = self.step(a)
            if watch:
                watch()
            if not done:
                o = self.observe()
        return self.progress, self.steps, self.final_hash(), problems
