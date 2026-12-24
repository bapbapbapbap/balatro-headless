-- Boots Balatro's own game logic headless. Requires HEADLESS_SRC / HEADLESS_SAVE set
-- and love_stub.lua loaded first.

-- LuaJIT's default room for compiled code (1,000 traces, 512 KB) is far too small for the game: it filled up and was thrown
-- away about 30 times a game, so the sim ran slower than with the compiler off. With room it compiles once. Only code
-- that runs often is worth it, hence the higher counts. The collector waits for memory to grow 4x instead of 2x. None of
-- this changes a result. To run without the compiler (about a fifth slower), put jit.off() here.
if jit and jit.opt then
  jit.opt.start("maxtrace=8000", "maxmcode=32768", "hotloop=500", "hotexit=100")
end
collectgarbage("setpause", 400)

if HEADLESS_MODS then
  -- Lovely + Steamodded, as on the user's machine (see modded_boot.lua).
  dofile(HEADLESS_HARNESS .. "/modded_boot.lua")
else
  package.path = HEADLESS_SRC .. "/?.lua;" .. package.path

  -- Same load order as the game's main.lua, minus love.run / Steam.
  require "engine/object"
  require "bit"
  require "engine/string_packer"
  require "engine/controller"
  require "back"
  require "tag"
  require "engine/event"
  require "engine/node"
  require "engine/moveable"
  require "engine/sprite"
  require "engine/animatedsprite"
  require "functions/misc_functions"
  require "game"
  require "globals"
  require "engine/ui"
  require "functions/UI_definitions"
  require "functions/state_events"
  require "functions/common_events"
  require "functions/button_callbacks"
  require "functions/misc_functions"
  require "functions/test_functions"
  require "card"
  require "cardarea"
  require "blind"
  require "card_character"
  require "engine/particles"
  require "engine/text"
  require "challenges"

  dofile(HEADLESS_SRC .. "/main.lua")     -- defines love.resize etc.; love.run/love.load are never called
end

play_sound = function() end            -- audio is the one thing that would otherwise hit threads
-- The game's per-frame GC helper spins on love.timer until a time budget runs out. Our clock
-- only moves between frames, so it would always hit its 1000-step cap. Let Lua's own GC run.
nuGC = function() end

local H = {}

function H.start_up()
  Game.splash_screen = function() end  -- skip intro; we go straight to runs
  G:start_up()
  G.SETTINGS.tutorial_complete = true
  G.SETTINGS.tutorial_progress = nil
  G.SETTINGS.GAMESPEED = 1000          -- animation delays elapse in one frame; event order is unchanged
end

-- Strip work that only produces visuals. Each cut is kept only if the replays still match the real game exactly (see
-- replay.py, diff_check.py); the game mixes logic into some visual code, so this is a list of specific functions, not
-- "turn off the UI".
--   what nothing reads     sprites (card art, stickers, chips), text, particles and card shadows: never laid out, updated
--                          or walked.
--   the deck and discard   cards lying face down in a pile: turned over as the game does, but not laid out. A card is
--                          placed afresh when it is drawn.
--   a playing card's update  all it does for a card that isn't a joker or consumable is keep a permanent debuff on.
--   UIElement              the parts of a UI box: not walked or updated. Laid out only when something attached to one is
--                          (move pulls what an object hangs from), which is how an open pack's card area finds its place.
--   Moveable:move          eases VT (drawn position) toward T (layout position). Snapping VT to T keeps the few logic
--                          checks that compare them (shop/round-eval/pack slide-ins) true at once, as after the animation.
-- UIBox:recalculate stays: an open pack's card area sits inside a UIBox, and its position gates when the pack's cards
-- are placed.
function H.strip_visuals()
  local cos, sin = math.cos, math.sin
  -- Same layout (T) as the real move(): alignment to majors, minors following their major, glued objects sharing their
  -- major's T. Only the easing of VT and juice/parallax go. Runs for every object every frame, so it reads each table once.
  function Moveable:move(dt)
    local frame, now = self.FRAME, G.FRAMES.MOVE
    if frame.MOVE >= now then return end
    frame.OLD_MAJOR, frame.MAJOR, frame.MOVE = frame.MAJOR, nil, now
    if G.SETTINGS.paused and not self.created_on_pause then return end
    local al = self.alignment
    local to, was = al.offset, al.prev_offset
    if al.type ~= al.prev_type or was.x ~= to.x or was.y ~= to.y then self:align_to_major() end   -- its own early exit
    local role, T, VT = self.role, self.T, self.VT
    local major, kind = role.major, role.role_type
    if major and kind ~= 'Major' then
      if major.FRAME.MOVE < now then major:move(dt) end
      if kind == 'Glued' then
        T = major.T
        self.T = T
      elseif kind == 'Minor' then
        local mt = major:get_major()
        local MT, by, off = mt.major.T, role.offset, mt.offset
        local ox, oy, r = by.x + off.x, by.y + off.y, MT.r
        if (r > 0.0001 or r < -0.0001) and role.r_bond ~= 'Weak' then
          local c, s = cos(r), sin(r)
          local ww, hh = -T.w / 2 + MT.w / 2, -T.h / 2 + MT.h / 2
          local x0, y0 = ox - ww, oy - hh
          ox, oy = x0 * c - y0 * s + ww, x0 * s + y0 * c + hh
        end
        T.x, T.y = MT.x + ox, MT.y + oy
      end
    end
    VT.x, VT.y, VT.w, VT.h, VT.r, VT.scale = T.x, T.y, T.w, T.h, T.r, T.scale
    if al.lr_clamp then self:lr_clamp() end
    self.NEW_ALIGNMENT = false
  end

  local function nothing() end
  local function no_move(self) self.FRAME.MOVE = G.FRAMES.MOVE end
  Sprite.move, DynaText.move = no_move, no_move
  UIElement.update, DynaText.update = nothing, nothing
  if Particles then Particles.move, Particles.update = no_move, nothing end

  local align_cards = CardArea.align_cards
  function CardArea:align_cards()
    local kind = self.config.type
    if kind ~= 'deck' and kind ~= 'discard' then return align_cards(self) end
    if (self == G.deck or self == G.discard) and G.view_deck and G.view_deck[1] and G.view_deck[1].cards then return end
    for k, card in ipairs(self.cards) do
      if card.facing == 'front' then card:flip() end
      card.rank = k
    end
  end
  local card_move, card_update = Card.move, Card.update
  function Card:move(dt)
    local area = self.area
    if area and (area == G.deck or area == G.discard) then self.FRAME.MOVE = G.FRAMES.MOVE; return end
    return card_move(self, dt)
  end
  function Card:update(dt)
    local ability = self.ability
    if (ability.set == 'Default' or ability.set == 'Enhanced') and G.STAGE == G.STAGES.RUN and not self.children.focused_ui then
      if ability.perma_debuff then self.debuff = true end
      return
    end
    return card_update(self, dt)
  end

  -- The game walks G.MOVEABLES twice a frame. Objects with nothing to do there don't join it: the classes above, and bare
  -- Moveables of no size (a card's shadow, the flames behind the score).
  local idle = { [Sprite] = true, [AnimatedSprite] = true, [DynaText] = true, [UIElement] = true }
  if Particles then idle[Particles] = true end
  local function is_idle(o)
    local class = getmetatable(o)
    return idle[class] or (class == Moveable and o.T.w == 0 and o.T.h == 0)
  end
  local init = Moveable.init
  function Moveable:init(...)
    init(self, ...)
    if is_idle(self) then
      table.remove(G.MOVEABLES)                                  -- init has just put it last
      if getmetatable(self) == Moveable then table.remove(G.I.MOVEABLE) end
    end
  end
  for i = #G.MOVEABLES, 1, -1 do if is_idle(G.MOVEABLES[i]) then table.remove(G.MOVEABLES, i) end end
  H.visuals_stripped = true
end

-- Mirrors the second branch of G.FUNCS.unlock_all (the profile button).
function H.unlock_all()
  G.PROFILES[G.SETTINGS.profile].all_unlocked = true
  for _, pool in ipairs({ G.P_CENTERS, G.P_BLINDS, G.P_TAGS }) do
    for _, v in pairs(pool) do
      if not v.demo and not v.wip then v.alerted = true; v.discovered = true; v.unlocked = true end
    end
  end
end

-- States where the game waits for the player.
local DECISION = {}
for _, k in ipairs({ "SELECTING_HAND", "BLIND_SELECT", "SHOP", "ROUND_EVAL", "GAME_OVER",
                     "TAROT_PACK", "PLANET_PACK", "SPECTRAL_PACK", "STANDARD_PACK", "BUFFOON_PACK",
                     "SMODS_BOOSTER_OPENED" }) do   -- Steamodded routes every pack through this state
  if G.STATES[k] then DECISION[G.STATES[k]] = true end
end

local function queue_busy()
  for _, q in pairs(G.E_MANAGER.queues) do
    for _, ev in ipairs(q) do
      if ev.blocking or ev.blockable then return true end
    end
  end
  return false
end

-- A booster's cards are put into the pack area by a non-blocking event (card.lua, Card:open),
-- so an open pack isn't waiting on the player until its cards are actually there.
local PACK = {}
for _, k in ipairs({ "TAROT_PACK", "PLANET_PACK", "SPECTRAL_PACK", "STANDARD_PACK", "BUFFOON_PACK",
                     "SMODS_BOOSTER_OPENED" }) do
  if G.STATES[k] then PACK[G.STATES[k]] = true end
end
local function pack_ready()
  if not PACK[G.STATE] then return true end
  return G.pack_cards ~= nil and G.pack_cards.cards[1] ~= nil
end

-- Pump the game loop one frame at a time (one event-queue pass per frame, as in the real
-- game) until the game is waiting for input: a decision state, its state handler done,
-- and nothing blocking left in the queues.
function H.settle(max_steps)
  max_steps = max_steps or 5000
  local dt = 1 / 30
  local quiet = 0
  for i = 1, max_steps do
    HEADLESS_ADVANCE_CLOCK(dt)
    G:update(dt)
    if G.STATE == G.STATES.GAME_OVER or (G.GAME.won and G.OVERLAY_MENU) then
      quiet = quiet + 1                  -- game over, or the win screen: its UI events never drain
      if quiet >= 5 then
        if H.endless and H.game_won and G.OVERLAY_MENU and G.STATE ~= G.STATES.GAME_OVER and not H.endless_entered then
          G.FUNCS.exit_overlay_menu()    -- the win screen's Endless Mode button: play goes on from cash-out
          H.endless_entered, quiet = true, 0
        else
          return i
        end
      end
    elseif DECISION[G.STATE] and G.STATE_COMPLETE and not queue_busy() and pack_ready() then
      quiet = quiet + 1
      if quiet >= 2 then return i end
    else
      quiet = 0
    end
  end
  return -max_steps   -- negative: never settled
end

-- The win screen's Endless Mode, pressed when settle() has returned at the win screen (a choice made at the win; train/unlock_search.py).
-- settle() returns there after the same quiet frames at which, with H.endless set before the run, it presses the button and
-- goes on, so the game sees the same frames either way, and a replay with H.endless set from the start matches.
function H.go_endless()
  assert(H.game_won and G.OVERLAY_MENU and G.STATE ~= G.STATES.GAME_OVER and not H.endless_entered, "not at the win screen")
  H.endless = true
  G.FUNCS.exit_overlay_menu()
  H.endless_entered = true
  return H.settle()
end

-- challenge: a challenge id from G.CHALLENGES. Started the way the game's challenge menu does
-- (G.FUNCS.start_challenge_run): stake 1, the challenge passed to start_run, which applies its
-- deck, rules, starting jokers and bans.
function H.start_run(back_name, stake, seed, challenge)
  G.GAME = G.GAME or G:init_game_object()
  local ch = nil
  if challenge then
    for _, c in ipairs(G.CHALLENGES) do if c.id == challenge then ch = c end end
    assert(ch, "no such challenge: " .. tostring(challenge))
    back_name, stake = "b_challenge", 1
  end
  G.GAME.viewed_back = G.P_CENTERS[back_name] and { name = G.P_CENTERS[back_name].name } or { name = back_name }
  H.endless_entered, H.continued, H.fresh_save = false, false, false
  G:start_run({ stake = stake, seed = seed, challenge = ch })
  if H.save_mode then
    -- A save counts progress (unlocks, stickers, deck and challenge wins) only for unseeded runs.
    -- The seed still drives every random draw; only the flag the game checks before recording
    -- progress is cleared, so a run from a random seed counts as an ordinary run would.
    G.GAME.seeded = false
  end
  local n = H.settle()
  if n < 0 then return n end
  local c = H.maybe_continue()
  if c < 0 then return c end
  return n + c
end

function H.challenge_ids()
  local out = {}
  for _, c in ipairs(G.CHALLENGES or {}) do out[#out + 1] = c.id end
  return out
end

function H.joker_keys()
  local out = {}
  for k, v in pairs(G.P_CENTERS) do if v.set == "Joker" then out[#out + 1] = k end end
  table.sort(out)
  return out
end

-- Progress toward each still-locked joker's unlock, 0..1, read from the same fields the game's own check reads
-- (common_events.lua check_for_unlock; docs/hypotheses-v7.md 2026-12-14 16:18 section). Everything here is on
-- screen for a player (the deck view, the hand, money, the run info, the collection). A key with no reader is left
-- out. Proxies, where the game's test is an event, say so.
local function count_cards(pred)
  local n = 0
  for _, v in pairs(G.playing_cards or {}) do if pred(v) then n = n + 1 end end
  return n
end
local function hand_count(pred)
  local n = 0
  for _, v in ipairs((G.hand and G.hand.cards) or {}) do if pred(v) then n = n + 1 end end
  return n
end
local function clamp(x) return math.max(0, math.min(1, x)) end

function H.unlock_progress()
  local out = {}
  if not (G.GAME and G.playing_cards) then return out end
  for _, c in ipairs(G.P_LOCKED or {}) do
    local u = c.unlock_condition
    if c.set == 'Joker' and not c.unlocked and u then
      local p = nil
      local x = u.extra
      if u.type == 'modify_deck' and type(x) == 'table' and x.suit then        -- v.base.suit, as the game counts
        p = count_cards(function(v) return v.base.suit == x.suit end) / x.count
      elseif u.type == 'modify_deck' and type(x) == 'table' and x.enhancement then
        p = count_cards(function(v) return v.ability.name == x.enhancement end) / x.count
      elseif u.type == 'hand_contents' and c.name == 'Seeing Double' then      -- proxy: 7 of Clubs in the deck
        p = count_cards(function(v) return v:get_id() == 7 and v:is_suit('Clubs') end) / 4
      elseif u.type == 'hand_contents' and c.name == 'Golden Ticket' then      -- proxy: Gold Cards in the deck
        p = count_cards(function(v) return v.ability.name == 'Gold Card' end) / 5
      elseif u.type == 'discard_custom' and c.name == 'Hit the Road' then      -- Jacks in the deck, then in hand
        local jack = function(v) return v:get_id() == 11 end
        p = 0.5 * clamp(count_cards(jack) / 5) + 0.5 * hand_count(jack) / 5
      elseif u.type == 'discard_custom' and c.name == 'Brainstorm' then        -- 10-A of one suit held at once
        local best = 0
        for _, suit in ipairs({'Spades', 'Hearts', 'Clubs', 'Diamonds'}) do
          local seen = {}
          for _, v in ipairs((G.hand and G.hand.cards) or {}) do
            local id = v:get_id()
            if id >= 10 and id <= 14 and v:is_suit(suit) then seen[id] = true end
          end
          local n = 0
          for _ in pairs(seen) do n = n + 1 end
          best = math.max(best, n)
        end
        p = best / 5
      elseif u.type == 'chip_score' then                                       -- best hand this run, log scale
        local best = (G.GAME.round_scores and G.GAME.round_scores.hand and G.GAME.round_scores.hand.amt) or 0
        p = math.log10(math.max(1, best)) / math.log10(u.chips)
      elseif u.type == 'money' then
        p = (G.GAME.dollars or 0) / x
      elseif u.type == 'win' and u.n_rounds then                               -- blinds skipped vs what it needs
        local need = math.max(1, 24 - u.n_rounds)
        p = (G.GAME.skips or 0) / need
      elseif u.type == 'win_no_hand' and G.GAME.hands and G.GAME.hands[x] then -- not played yet, how far along
        p = (G.GAME.hands[x].played == 0 and 1 or 0) * (G.GAME.round_resets.ante or 1) / 8
      elseif u.type == 'discover_amount' and u.planet_count then
        local n = 0
        for _, v in pairs(G.P_CENTER_POOLS.Planet or {}) do if v.discovered then n = n + 1 end end
        p = n / u.planet_count
      elseif u.type == 'continue_game' then
        p = 0
      end
      if p then out[c.key] = clamp(p) end
    end
  end
  return out
end

-- Save and continue (docs/hypotheses-v7.md, 2026-12-14 16:02 section). The game autosaves with save_run(),
-- which leaves the run's table in G.ARGS.save_run; quitting to the main menu and pressing Continue reads that file
-- back (STR_UNPACK) and calls Game:start_run{savetext = ...}, which fires the continue_game unlock (Throwback).
-- H.fresh_save: true from the game's own save_run() until the next move, so a continue resumes exactly the state
-- the player is looking at. H.continue_pending: make one save-and-continue at the first such point of this run.
if not H.save_hooked then
  H.save_hooked = true
  local game_save_run = save_run
  save_run = function(...)
    local r = game_save_run(...)
    H.fresh_save = (G.ARGS and G.ARGS.save_run) and true or false
    return r
  end
end

function H.save_continue()
  assert(H.fresh_save and G.ARGS and G.ARGS.save_run, "no fresh autosave to continue from")
  local text = STR_UNPACK(STR_PACK(G.ARGS.save_run))   -- the file round trip, without the compression
  G:delete_run()
  H.main_menu_checks()                                  -- the player passes through the main menu
  G:start_run({ savetext = text })
  H.fresh_save, H.continue_pending, H.continued = false, false, true
  return H.settle()
end

function H.maybe_continue()
  if H.continue_pending and H.fresh_save then return H.save_continue() end
  return 0
end

-- What going to the main menu does to a profile: the same calls Game:main_menu makes (game.lua), the only place
-- the game checks the career-stat unlocks (Mr. Bones, Acrobat, the career vouchers ...) and blind discoveries.
-- The menu itself draws nothing that changes the profile, so it isn't built. docs/hypotheses-v7.md 2026-12-14.
function H.main_menu_checks()
  for k, _ in pairs(G.PROFILES[G.SETTINGS.profile].career_stats) do
    check_for_unlock({ type = 'career_stat', statname = k })
  end
  check_for_unlock({ type = 'blind_discoveries' })
  set_discover_tallies()
  set_profile_progress()
end

-- The player closes the game and opens it again (docs/hypotheses-v7.md, 2026-12-17 16:29 section). A save's profile is
-- read back as it was written, so the one thing start-up changes is G.P_LOCKED, the list the game's unlock check walks: it
-- is built again from every center still locked, as game.lua init_item_prototypes builds it. This matters because the
-- check can drop a card from that list while it is still locked: an unlock inside the walk (a deck that unlocks is
-- discovered, and the discovery count can unlock another deck) shifts the list under it, and the outer walk then removes
-- the next card. Until the game is opened again, that card can't unlock. Then the game opens at the main menu.
function H.reopen()
  if G.STAGE == G.STAGES.RUN then G:delete_run() end
  G.P_LOCKED = {}
  for k, v in pairs(G.P_CENTERS) do
    if not v.wip and not v.demo and not v.unlocked
       and (string.find(k, '^j_') or string.find(k, '^b_') or string.find(k, '^v_')) then
      G.P_LOCKED[#G.P_LOCKED + 1] = v
    end
  end
  table.sort(G.P_LOCKED, function(a, b) return not a.order or not b.order or a.order < b.order end)
  H.main_menu_checks()
end

-- Keys of the centers that are locked but missing from G.P_LOCKED, so no unlock check can reach them (read only; for tests).
function H.dropped_locks()
  local listed, out = {}, {}
  for _, v in ipairs(G.P_LOCKED or {}) do listed[v] = true end
  for k, v in pairs(G.P_CENTERS) do
    if not v.wip and not v.demo and v.unlocked == false and not listed[v]
       and (string.find(k, '^j_') or string.find(k, '^b_') or string.find(k, '^v_')) then
      out[#out + 1] = k
    end
  end
  table.sort(out)
  return out
end

-- Locked decks whose unlock the game's own record already earns, on a condition the next win checks again (state_events.lua
-- win_game: win_deck and win_stake). A deck here is one the game dropped from G.P_LOCKED (H.reopen). Read only.
function H.decks_due()
  local out = {}
  for k, v in pairs(G.P_CENTERS) do
    local u = v.unlock_condition
    if v.set == 'Back' and v.unlocked == false and not v.wip and not v.demo and u then
      if (u.type == 'win_deck' and u.deck and get_deck_win_stake(u.deck) > 0)
         or (u.type == 'win_stake' and u.stake and get_deck_win_stake() >= u.stake) then
        out[#out + 1] = k
      end
    end
  end
  table.sort(out)
  return out
end

-- Keys of every center the profile still marks locked, by set (a save's profile: tools/save_profile.py).
function H.locked_keys()
  local out = {}
  for k, v in pairs(G.P_CENTERS) do
    if v.unlocked == false then
      out[v.set] = out[v.set] or {}
      out[v.set][#out[v.set] + 1] = k
    end
  end
  for _, t in pairs(out) do table.sort(t) end
  return out
end

-- Put a profile's unlock state on this runtime (eval_ladder.py --profile): the given keys locked, every other
-- center unlocked. Applied before every run, so a run's own unlocks never reach the next.
function H.apply_locked(keys)
  local lock = {}
  for _, k in ipairs(keys) do lock[k] = true end
  for k, v in pairs(G.P_CENTERS) do
    if lock[k] then v.unlocked = false elseif v.unlocked == false then v.unlocked = true end
  end
  G.PROFILES[G.SETTINGS.profile].all_unlocked = false
  -- G.P_LOCKED is the list the game's unlock check walks (and removes a card from when it unlocks), built once at
  -- start-up (game.lua, init_item_prototypes): rebuilt here the same way, so a card unlocked in one run can
  -- unlock again in the next.
  G.P_LOCKED = {}
  for k, v in pairs(G.P_CENTERS) do
    if not v.unlocked and (string.find(k, '^j_') or string.find(k, '^b_') or string.find(k, '^v_')) then
      G.P_LOCKED[#G.P_LOCKED + 1] = v
    end
  end
  table.sort(G.P_LOCKED, function(a, b) return not a.order or not b.order or a.order < b.order end)
end

-- A profile as the game keeps it between sessions (docs/hypotheses-v7.md, 2026-12-18 10:15 section, part 1): for every card,
-- blind and tag whether it is unlocked and discovered (the game's meta file), and the profile table (G.PROFILES[n], profile.jkr).
local POOLS = { centers = "P_CENTERS", blinds = "P_BLINDS", tags = "P_TAGS" }

-- The discovery tallies, counted again from the flags without running the unlock check that set_discover_tallies ends with.
local function quiet_tallies()
  local check = check_for_unlock
  check_for_unlock = nil
  set_discover_tallies()
  check_for_unlock = check
end

-- G.P_LOCKED as start-up builds it for this runtime's locks (as H.apply_locked).
local function build_p_locked()
  G.P_LOCKED = {}
  for k, v in pairs(G.P_CENTERS) do
    if not v.unlocked and (string.find(k, '^j_') or string.find(k, '^b_') or string.find(k, '^v_')) then
      G.P_LOCKED[#G.P_LOCKED + 1] = v
    end
  end
  table.sort(G.P_LOCKED, function(a, b) return not a.order or not b.order or a.order < b.order end)
end

-- {centers = {keys}, blinds = {keys}, tags = {keys}}: what the profile has discovered. Read only.
function H.discovered_keys()
  local out = {}
  for name, pool in pairs(POOLS) do
    local t = {}
    for k, v in pairs(G[pool]) do if v.discovered then t[#t + 1] = k end end
    table.sort(t)
    out[name] = t
  end
  return out
end

-- Every card, blind and tag the collection counts (misc_functions.lua set_discover_tallies: 340). Read only.
function H.collection_keys()
  local out = {}
  for k, v in pairs(G.P_CENTERS) do
    if not v.omit and (v.set == "Joker" or v.consumeable or v.set == "Edition" or v.set == "Voucher" or v.set == "Back" or v.set == "Booster") then
      out[#out + 1] = k end end
  for k in pairs(G.P_BLINDS) do out[#out + 1] = k end
  for k in pairs(G.P_TAGS) do out[#out + 1] = k end
  table.sort(out)
  return out
end

-- A practice game's list (train/savelist.py put): the profile's record holds exactly these, as collected, won at Gold with (decks),
-- held in a Gold win (jokers) and won (challenges).
function H.put_list(collected, decks, jokers, challenges)
  local set = {}
  for _, k in ipairs(collected) do set[k] = true end
  for _, k in ipairs(H.collection_keys()) do
    local v = G.P_CENTERS[k] or G.P_BLINDS[k] or G.P_TAGS[k]
    v.discovered = set[k] or false
  end
  local p = G.PROFILES[G.SETTINGS.profile]
  local function gold(ks)
    local t = {}
    for _, k in ipairs(ks) do t[k] = { count = 1, order = G.P_CENTERS[k].order, wins = { [8] = 1 }, losses = {} } end
    return t
  end
  p.deck_usage, p.joker_usage = gold(decks), gold(jokers)
  p.challenge_progress = { completed = {}, unlocked = p.challenge_progress and p.challenge_progress.unlocked or {} }
  for _, id in ipairs(challenges) do p.challenge_progress.completed[id] = true end
  quiet_tallies()
end

-- The profile table in the game's own packing (what it writes to profile.jkr). Read only.
function H.profile_pack() return STR_PACK(G.PROFILES[G.SETTINGS.profile]) end

-- Put a recorded profile's discoveries (H.discovered_keys) and table (H.profile_pack) on this runtime.
function H.apply_discovered(lists)
  for name, pool in pairs(POOLS) do
    local set = {}
    for _, k in ipairs(lists[name] or {}) do set[k] = true end
    for k, v in pairs(G[pool]) do v.discovered = set[k] or false end
  end
  quiet_tallies()
end
function H.apply_profile_pack(text)
  G.PROFILES[G.SETTINGS.profile] = STR_UNPACK(text)
  quiet_tallies()
end

-- A copy of everything a profile holds, taken once it is put on (BalatroEnv.reset), and put back before every later game, so a
-- practice game starts from the profile and not from what the games before it unlocked, discovered or counted.
function H.snapshot_profile()
  local meta = {}
  for _, pool in pairs(POOLS) do
    for _, v in pairs(G[pool]) do meta[#meta + 1] = { v, v.unlocked, v.discovered, v.alerted } end
  end
  local backs = {}
  for i, v in ipairs(G.P_CENTER_POOLS["Back"]) do backs[i] = v end
  H._profile_snap = { meta = meta, pack = STR_PACK(G.PROFILES[G.SETTINGS.profile]), backs = backs }
end
function H.restore_profile()
  local s = H._profile_snap
  for _, m in ipairs(s.meta) do m[1].unlocked, m[1].discovered, m[1].alerted = m[2], m[3], m[4] end
  G.PROFILES[G.SETTINGS.profile] = STR_UNPACK(s.pack)
  build_p_locked()
  for i, v in ipairs(s.backs) do G.P_CENTER_POOLS["Back"][i] = v end     -- unlock_card sorts this pool
  quiet_tallies()
end

-- Everything a save's profile holds between two runs, for tools/play_save.py to go on from without replaying the save
-- (docs/hypotheses-cplusplus.md, 2026-12-24, the lock-turns task). Beside the flags and the profile table:
--   p_locked   the list the unlock check walks, in its order. A card can be locked and missing from it (H.reopen says how; also a
--              chip-score unlock whose event the run's end cut off), so it can't be built again from the flags
--   backs      the order of the deck pool, which unlock_card sorts
--   challenge  the last run's challenge: the unlock check does nothing in one, also at the menu's checks after it (H.reopen)
--   career     the order pairs() walks the career counts in, which is the order the menu checks them in (H.main_menu_checks)
-- The table is packed as STR_PACK does, but by key, with every digit, and inf and nan as numbers. Read only.
local function exact(v)
  if type(v) == "table" then
    local out = {}
    for k, x in pairs(v) do out[#out + 1] = "[" .. (type(k) == "string" and string.format("%q", k) or tostring(k)) .. "]=" .. exact(x) .. "," end
    table.sort(out)
    return "{" .. table.concat(out) .. "}"
  elseif type(v) == "number" then
    if v ~= v then return "0/0" elseif v == math.huge then return "1/0" elseif v == -math.huge then return "-1/0" end
    return string.format("%.17g", v)
  end
  return type(v) == "string" and string.format("%q", v) or tostring(v)
end
function H.kept()
  local out = { alerted = {}, p_locked = {}, backs = {}, profile_pack = "return " .. exact(G.PROFILES[G.SETTINGS.profile]),
                challenge = G.GAME and G.GAME.challenge or nil }
  for name, pool in pairs(POOLS) do
    local t = {}
    for k, v in pairs(G[pool]) do if v.alerted then t[#t + 1] = k end end
    table.sort(t)
    out.alerted[name] = t
  end
  out.career = {}
  for k in pairs(G.PROFILES[G.SETTINGS.profile].career_stats) do out.career[#out.career + 1] = k end
  out.achievements = {}      -- one earned again would be shown again, and the game waits while it is
  for k in pairs(G.SETTINGS.ACHIEVEMENTS_EARNED or {}) do out.achievements[#out.achievements + 1] = k end
  table.sort(out.achievements)
  for i, v in ipairs(G.P_LOCKED or {}) do out.p_locked[i] = v.key end
  for i, v in ipairs(G.P_CENTER_POOLS["Back"]) do out.backs[i] = v.key end
  return out
end
-- Makes table t hold what `new` does, keeping the tables it has: the ones start-up made then keep their order (career, above).
local function fill(t, new)
  for k in pairs(t) do if new[k] == nil then t[k] = nil end end
  for k, v in pairs(new) do
    if type(v) == "table" and type(t[k]) == "table" then fill(t[k], v) else t[k] = v end
  end
end
-- Puts it on a runtime that has just started, in save mode (locked and discovered: H.locked_keys' keys and H.discovered_keys).
function H.put_kept(locked, discovered, kept)
  H.apply_locked(locked)
  for name, pool in pairs(POOLS) do
    local on = {}
    for _, k in ipairs(kept.alerted[name] or {}) do on[k] = true end
    for k, v in pairs(G[pool]) do if on[k] then v.alerted = true elseif v.alerted then v.alerted = false end end
  end
  fill(G.PROFILES[G.SETTINGS.profile], STR_UNPACK(kept.profile_pack))
  G.P_LOCKED = {}
  for i, k in ipairs(kept.p_locked) do G.P_LOCKED[i] = G.P_CENTERS[k] end
  for i, k in ipairs(kept.backs) do G.P_CENTER_POOLS["Back"][i] = G.P_CENTERS[k] end
  G.SETTINGS.ACHIEVEMENTS_EARNED, G.ACHIEVEMENTS = {}, nil       -- nil: the game reads them again when it next needs them
  for _, k in ipairs(kept.achievements) do G.SETTINGS.ACHIEVEMENTS_EARNED[k] = true end
  G.GAME = G.GAME or G:init_game_object()
  G.GAME.seeded, G.GAME.challenge = false, kept.challenge
  H.apply_discovered(discovered)
end

-- The four parts of the game's own profile bar (UI_definitions.lua create_progress_box), by the game's own counts, "<part> <tally> <of>". The
-- profile is left as it was.
function H.profile_bar()
  local p, was = G.PROFILES[G.SETTINGS.profile], nil
  was = p.progress
  p.progress = {}
  quiet_tallies()
  set_profile_progress()
  local d, g = G.DISCOVER_TALLIES.total, G.PROGRESS
  local out = {}
  for _, x in ipairs({ { "collection", d }, { "deck_stakes", g.deck_stakes }, { "joker_stickers", g.joker_stickers }, { "challenges", g.challenges } }) do
    out[#out + 1] = x[1] .. " " .. x[2].tally .. " " .. x[2].of
  end
  p.progress = was
  return table.concat(out, "\n")
end

-- Keys of the jokers held right now, in slot order (what earns a joker its win sticker).
function H.jokers_held()
  local out = {}
  for i, c in ipairs(G.jokers and G.jokers.cards or {}) do out[i] = c.config.center.key end
  return out
end

-- The game's own progress record (the profile): which jokers and decks it has credited with a win
-- at which stake, and which challenges it marks completed. clear_progress empties it, so the
-- record after one replay is what the game credits to that run alone.
function H.clear_progress()
  local p = G.PROFILES[G.SETTINGS.profile]
  p.joker_usage, p.deck_usage = {}, {}
  p.challenge_progress = { completed = {}, unlocked = p.challenge_progress and p.challenge_progress.unlocked or {} }
end

local function best_stake(wins)
  local m = 0
  for s, n in pairs(wins or {}) do
    s = tonumber(s)
    if s and type(n) == "number" and n > 0 and s > m then m = s end
  end
  return m
end

function H.progress_record()
  local p = G.PROFILES[G.SETTINGS.profile]
  local out = { jokers = {}, decks = {}, challenges = {} }
  for k, v in pairs(p.joker_usage or {}) do local m = best_stake(v.wins); if m > 0 then out.jokers[k] = m end end
  for k, v in pairs(p.deck_usage or {}) do local m = best_stake(v.wins); if m > 0 then out.decks[k] = m end end
  for id, done in pairs((p.challenge_progress or {}).completed or {}) do
    if done then out.challenges[#out.challenges + 1] = id end
  end
  return out
end

-- What a player could start next on this profile, by the game's own unlock state: each unlocked deck
-- with the highest stake selectable on it (one above the highest the game has recorded a win on,
-- get_deck_win_stake), and each unlocked challenge (the first challenges_unlocked of G.CHALLENGES).
function H.save_options()
  local p = G.PROFILES[G.SETTINGS.profile]
  local out = { decks = {}, challenges = {} }
  for k, v in pairs(G.P_CENTERS) do
    if v.set == "Back" and k ~= "b_challenge" and (v.unlocked or p.all_unlocked) then
      local won = get_deck_win_stake and (get_deck_win_stake(k) or 0) or best_stake((p.deck_usage[k] or {}).wins)
      out.decks[k] = p.all_unlocked and 8 or math.min(8, won + 1)
    end
  end
  for i, c in ipairs(G.CHALLENGES or {}) do
    if p.all_unlocked or i <= (p.challenges_unlocked or 0) then out.challenges[#out.challenges + 1] = c.id end
  end
  return out
end

function H.deck_keys()
  local out = {}
  for k, v in pairs(G.P_CENTERS) do
    if v.set == "Back" and k ~= "b_challenge" then out[#out + 1] = k end
  end
  table.sort(out)
  return out
end

function H.state_name()
  for k, v in pairs(G.STATES) do if v == G.STATE then return k end end
  return tostring(G.STATE)
end

return H
