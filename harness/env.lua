-- Legal actions and observations over the headless game. Loaded after boot.lua; extends H.
--
-- Legality comes from the game's own checks (G.FUNCS.can_play, can_discard, can_buy,
-- can_redeem, can_open, can_reroll, can_skip_booster, can_select_card, Card:can_use_consumeable,
-- Card:can_sell_card, check_for_buy_space), evaluated the same way the buttons evaluate them.
-- Actions go through the same G.FUNCS calls replay.py uses, which the replays validate.
--
-- Two action modes (H.mode):
--   "controls" (default)  the game's own controls. Select or deselect one hand card at a time
--                         (toggle), drag hand cards and jokers (move_hand, move_joker), switch the
--                         hand's sort (sort_rank, sort_suit), then play / discard / use / pick with
--                         whatever is selected. Played cards score left to right in hand order,
--                         exactly as in the game (play_cards_from_highlighted sorts by position).
--   "subsets"             one action per selection: play/discard/use/pick carry the hand
--                         positions to select. Same game, fewer steps, ~2000 actions per hand.
--   "ordered"             subsets, plus what card order can change: a play whose score can depend on
--                         card order is offered once per scoring card as the lead (that card is
--                         dragged to the front of the selection, as a player would), Death is
--                         offered with each selected card as the one copied (the game copies the
--                         rightmost), and the boss reroll (Director's Cut / Retcon) is offered.
--                         Lead variants are only listed when order can matter: Hanging Chad held
--                         (it retriggers the first scoring card), or a per-card x-mult source
--                         (Glass, Polychrome, Photograph, The Idol, Bloodstone, Ancient Joker,
--                         Triboulet) together with a per-card +mult source (Mult, Lucky,
--                         Holographic; Smiley Face, Scholar, Walkie Talkie, Fibonacci, Even
--                         Steven, Onyx Agate, the four suit jokers), with Blueprint/Brainstorm
--                         counted as both. Only the lead is chosen; the rest keep hand order.
-- All modes offer move_joker, the shop, packs, blinds and selling.
--
-- H.drag_cap (off by default; set by the "ordered-capped" action set): after k joker drags in a
-- row, no further drag is offered until some other action is taken, with k = (jokers held) - 1.
-- Nothing becomes unreachable: any order of n jokers is n - (longest run already in order) <= n - 1
-- drags away. It only stops chains of free moves that change nothing (v2 spent 43% of its moves
-- in won games dragging jokers, up to 248 in a row).
--
-- An action is a table { type, i, j, cards }: i/j are 1-based positions in the relevant area;
-- cards are hand positions, ascending.
--
-- Not offered (yet): boss reroll (Director's Cut / Retcon), endless mode after a win.

local H = ...
H.mode = H.mode or "controls"

-- ---------- helpers ----------

-- Every subset of {1..n} with size in [lo, hi], ascending, containing every index in `must`.
local function subsets(n, lo, hi, must)
  local out, cur, need = {}, {}, {}
  for _, i in ipairs(must or {}) do need[i] = true end
  local function rec(start, depth)
    if depth >= lo and depth <= hi then
      local got = 0
      for _, j in ipairs(cur) do if need[j] then got = got + 1 end end
      if got == #(must or {}) then local c = {}; for k, v in ipairs(cur) do c[k] = v end; out[#out + 1] = c end
    end
    if depth == hi then return end
    for i = start, n do cur[depth + 1] = i; rec(i + 1, depth + 1); cur[depth + 1] = nil end
  end
  rec(1, 0)
  return out
end

-- A hand of more than HAND_LIMIT cards is offered the plays and discards of the first HAND_LIMIT (in the hand's own order, as on
-- screen), plus any card the game forces into the selection. Every set of 1 to 5 of 30 cards is 174,436 plays and as many discards,
-- and building them ran LuaJIT 2.0 out of memory (docs/hypotheses-v7.md, 2026-12-21, the unlock-rehearsal memory crash). The most any
-- recorded run has been offered fits a 20-card hand, so up to HAND_LIMIT nothing changes.
local HAND_LIMIT = 24
local function hand_subsets(lo, hi, must)
  local n = #G.hand.cards
  if n <= HAND_LIMIT then return subsets(n, lo, math.min(hi, n), must) end
  local pool, inpool = {}, {}
  for i = 1, HAND_LIMIT do pool[#pool + 1] = i; inpool[i] = true end
  for _, i in ipairs(must or {}) do if not inpool[i] then pool[#pool + 1] = i; inpool[i] = true end end
  table.sort(pool)
  local at = {}
  for k, i in ipairs(pool) do at[i] = k end
  local mustk = {}
  for _, i in ipairs(must or {}) do mustk[#mustk + 1] = at[i] end
  local out = subsets(#pool, lo, math.min(hi, #pool), mustk)
  for _, s in ipairs(out) do for k, j in ipairs(s) do s[k] = pool[j] end end
  return out
end
H.HAND_LIMIT = HAND_LIMIT

local function forced_indices()
  local out = {}
  for i, c in ipairs(G.hand and G.hand.cards or {}) do
    if c.ability.forced_selection then out[#out + 1] = i end
  end
  return out
end

-- Runs a game check against a fake button element and reports whether it armed the button.
local function button_check(fn, card)
  local e = { config = { ref_table = card, button = 'x' }, UIBox = { states = {}, alignment = { offset = {} } } }
  local ok = pcall(fn, e)
  return ok and e.config.button ~= nil
end

local function with_highlight(idxs, f)
  local saved = G.hand.highlighted
  local hl = {}
  for _, i in ipairs(idxs) do hl[#hl + 1] = G.hand.cards[i] end
  G.hand.highlighted = hl
  local ok, r = pcall(f)
  G.hand.highlighted = saved
  return ok and r
end

local function card_needs_targets(card)
  local c = card.ability.consumeable
  if not c then return nil end
  if c.max_highlighted then return (c.min_highlighted or 1), c.mod_num or c.max_highlighted end
  if card.ability.name == 'Aura' then return 1, 1 end
  return nil
end

-- Subsets mode: target sets with which `card` can be used right now ({} = no targets).
local function use_targets(card)
  local out = {}
  local lo, hi = card_needs_targets(card)
  if not lo then
    if with_highlight(forced_indices(), function() return card:can_use_consumeable() end) then out[1] = {} end
    return out
  end
  local n = G.hand and #G.hand.cards or 0
  for _, s in ipairs(subsets(n, lo, math.min(hi, n), forced_indices())) do
    if with_highlight(s, function() return card:can_use_consumeable() end) then out[#out + 1] = s end
  end
  return out
end

-- G.FUNCS.check_for_buy_space is the game's own room check, but when there's no room it also
-- calls alert_no_space: the "No space!" popup, which locks the controller and queues events,
-- as if the player had clicked Buy. Listing legal actions must not change the game, so the
-- check runs with only that alert switched off.
local function has_buy_space(card)
  local alert = alert_no_space
  alert_no_space = function() end
  local ok, r = pcall(G.FUNCS.check_for_buy_space, card)
  alert_no_space = alert
  return ok and r
end

local XMULT_JOKERS = { ["Photograph"] = true, ["The Idol"] = true, ["Bloodstone"] = true,
                       ["Ancient Joker"] = true, ["Triboulet"] = true }
local PMULT_JOKERS = { ["Smiley Face"] = true, ["Scholar"] = true, ["Walkie Talkie"] = true, ["Fibonacci"] = true,
                       ["Even Steven"] = true, ["Onyx Agate"] = true, ["Greedy Joker"] = true, ["Lusty Joker"] = true,
                       ["Wrathful Joker"] = true, ["Gluttonous Joker"] = true }
local COPIERS = { ["Blueprint"] = true, ["Brainstorm"] = true }

-- Can the order of these hand positions change what the play scores?
local function order_matters(s)
  if #s < 2 then return false end
  local x, p = false, false
  for _, j in ipairs(G.jokers.cards) do
    local n = j.ability.name
    if not j.debuff then
      if n == "Hanging Chad" then return true end
      if XMULT_JOKERS[n] or COPIERS[n] then x = true end
      if PMULT_JOKERS[n] or COPIERS[n] then p = true end
    end
  end
  for _, i in ipairs(s) do
    local c = G.hand.cards[i]
    local key = c.config.center.key
    if key == "m_glass" or (c.edition and c.edition.polychrome) then x = true end
    if key == "m_mult" or key == "m_lucky" or (c.edition and c.edition.holo) then p = true end
  end
  return x and p
end

-- Hand positions of the cards in s that score, left to right.
local function scoring_positions(s)
  local cards, pos = {}, {}
  for _, i in ipairs(s) do cards[#cards + 1] = G.hand.cards[i]; pos[G.hand.cards[i]] = i end
  local _, _, _, scoring = G.FUNCS.get_poker_hand_info(cards)
  local out = {}
  for _, c in ipairs(scoring or {}) do if pos[c] then out[#out + 1] = pos[c] end end
  table.sort(out)
  return out
end
H.scoring_positions = scoring_positions

local function can_reroll_boss()
  local GG = G.GAME
  return (GG.dollars - GG.bankrupt_at) - 10 >= 0 and
    (GG.used_vouchers["v_retcon"] or (GG.used_vouchers["v_directors_cut"] and not GG.round_resets.boss_rerolled))
end

local function usable_now(card)
  local ok, r = pcall(function() return card:can_use_consumeable() end)
  return ok and r
end

-- ---------- legal actions ----------

local S = G.STATES
local PACK = {}
for _, k in ipairs({ "TAROT_PACK", "PLANET_PACK", "SPECTRAL_PACK", "STANDARD_PACK", "BUFFOON_PACK" }) do
  PACK[S[k]] = true
end
local HAND_SHOWN = { [S.SELECTING_HAND] = true, [S.TAROT_PACK] = true, [S.SPECTRAL_PACK] = true }

function H.is_terminal()
  -- In endless mode (H.endless_entered: the win screen was closed with Endless Mode) a won run goes on to a loss.
  return G.STATE == S.GAME_OVER or ((G.GAME.won and not H.endless_entered) and true or false)
end

local function add(acts, a) acts[#acts + 1] = a end

local function drags_allowed()
  return not H.drag_cap or (H._drags or 0) < math.max(1, #G.jokers.cards - 1)
end

local function add_jokers_and_consumables(acts, controls)
  local nj = drags_allowed() and #G.jokers.cards or 0
  for i = 1, nj do
    for j = 1, nj do if i ~= j then add(acts, { type = "move_joker", i = i, j = j }) end end
  end
  for i, c in ipairs(G.jokers.cards) do
    if c:can_sell_card() then add(acts, { type = "sell_joker", i = i }) end
  end
  for i, c in ipairs(G.consumeables.cards) do
    if c:can_sell_card() then add(acts, { type = "sell_consumable", i = i }) end
    if controls then
      if usable_now(c) then add(acts, { type = "use_consumable", i = i }) end
    else
      for _, s in ipairs(use_targets(c)) do
        if H.mode == "ordered" and c.ability.name == "Death" and #s == 2 then
          for _, src in ipairs(s) do add(acts, { type = "use_consumable", i = i, cards = s, src = src }) end
        else
          add(acts, { type = "use_consumable", i = i, cards = s })
        end
      end
    end
  end
end

local function add_hand_controls(acts)
  local n, lim = #G.hand.cards, G.hand.config.highlighted_limit
  local nh = #G.hand.highlighted
  for i, c in ipairs(G.hand.cards) do
    if c.highlighted then
      if not c.ability.forced_selection then add(acts, { type = "toggle", i = i }) end
    elseif nh < lim then
      add(acts, { type = "toggle", i = i })
    end
  end
  for i = 1, n do
    for j = 1, n do if i ~= j then add(acts, { type = "move_hand", i = i, j = j }) end end
  end
  -- A sort button counts only if pressing it changes the order or the hand's sort setting
  -- (the setting decides how newly drawn cards are placed). Checked with the game's own sort.
  for _, s in ipairs({ { "sort_rank", "desc" }, { "sort_suit", "suit desc" } }) do
    local copy = { cards = {}, config = { sort = G.hand.config.sort } }
    for k, c in ipairs(G.hand.cards) do copy.cards[k] = c end
    CardArea.sort(copy, s[2])
    local changed = G.hand.config.sort ~= s[2]
    for k, c in ipairs(G.hand.cards) do if copy.cards[k] ~= c then changed = true; break end end
    if changed then add(acts, { type = s[1] }) end
  end
end

-- Identity of what's on screen, for no-op checks: hand and joker order, selection, sort setting.
function H.fingerprint()
  local p = { H.state_name(), G.hand.config.sort or "" }
  for _, c in ipairs(G.hand.cards) do p[#p + 1] = c.sort_id .. (c.highlighted and "*" or "") end
  p[#p + 1] = "|"
  for _, c in ipairs(G.jokers.cards) do p[#p + 1] = c.sort_id end
  return table.concat(p, ",")
end

function H.legal_actions()
  local acts = {}
  if H.is_terminal() then return acts end
  local st, controls = G.STATE, H.mode == "controls"

  if st == S.SELECTING_HAND then
    local can_play = not G.GAME.blind.block_play
    local can_discard = G.GAME.current_round.discards_left > 0
    if controls then
      add_hand_controls(acts)
      local nh = #G.hand.highlighted
      if can_play and nh >= 1 and nh <= 5 then add(acts, { type = "play" }) end
      if can_discard and nh >= 1 then add(acts, { type = "discard" }) end
    else
      for _, s in ipairs(hand_subsets(1, G.hand.config.highlighted_limit, forced_indices())) do
        if can_play and #s <= 5 then
          if H.mode == "ordered" and order_matters(s) then
            for _, lead in ipairs(scoring_positions(s)) do add(acts, { type = "play", cards = s, lead = lead }) end
          else
            add(acts, { type = "play", cards = s })
          end
        end
        if can_discard then add(acts, { type = "discard", cards = s }) end
      end
    end
    add_jokers_and_consumables(acts, controls)

  elseif st == S.BLIND_SELECT then
    add(acts, { type = "select_blind" })
    if H.mode == "ordered" and can_reroll_boss() then add(acts, { type = "reroll_boss" }) end
    local deck = G.GAME.blind_on_deck
    if (deck == "Small" or deck == "Big") and G.blind_select_opts and G.blind_select_opts[deck:lower()] then
      add(acts, { type = "skip_blind" })
    end
    add_jokers_and_consumables(acts, controls)

  elseif st == S.SHOP then
    add(acts, { type = "end_shop" })
    if button_check(G.FUNCS.can_reroll) then add(acts, { type = "reroll" }) end
    for i, c in ipairs(G.shop_jokers and G.shop_jokers.cards or {}) do
      if button_check(G.FUNCS.can_buy, c) and has_buy_space(c) then add(acts, { type = "buy", i = i }) end
      if c.ability.consumeable and button_check(G.FUNCS.can_buy_and_use, c) then add(acts, { type = "buy_and_use", i = i }) end
    end
    for i, c in ipairs(G.shop_vouchers and G.shop_vouchers.cards or {}) do
      if button_check(G.FUNCS.can_redeem, c) then add(acts, { type = "redeem", i = i }) end
    end
    for i, c in ipairs(G.shop_booster and G.shop_booster.cards or {}) do
      if button_check(G.FUNCS.can_open, c) then add(acts, { type = "open_pack", i = i }) end
    end
    add_jokers_and_consumables(acts, controls)

  elseif PACK[st] or (S.SMODS_BOOSTER_OPENED and st == S.SMODS_BOOSTER_OPENED) then
    if controls and HAND_SHOWN[st] and G.hand and G.hand.cards[1] then add_hand_controls(acts) end
    for i, c in ipairs(G.pack_cards and G.pack_cards.cards or {}) do
      if c.ability.consumeable then
        if controls then
          if usable_now(c) then add(acts, { type = "pick", i = i }) end
        else
          for _, s in ipairs(use_targets(c)) do
            if H.mode == "ordered" and c.ability.name == "Death" and #s == 2 then
              for _, src in ipairs(s) do add(acts, { type = "pick", i = i, cards = s, src = src }) end
            else
              add(acts, { type = "pick", i = i, cards = s })
            end
          end
        end
      elseif button_check(G.FUNCS.can_select_card, c) then
        add(acts, { type = "pick", i = i })
      end
    end
    if button_check(G.FUNCS.can_skip_booster) then add(acts, { type = "skip_pack" }) end
    add_jokers_and_consumables(acts, controls)

  elseif st == S.ROUND_EVAL then
    add(acts, { type = "cash_out" })
    add_jokers_and_consumables(acts, controls)   -- jokers can be dragged, sold and used here too
  end
  return acts
end

-- The game's state when legal_actions() came back empty: what each move's own check reads, so the record alone
-- shows which of them said no. Reads only.
-- The game's own dead end (docs/hypotheses-v7.md 2026-12-16): a Tarot or Spectral Pack open with a card in it, an
-- empty hand (Immolate on a five-card hand) and so no Skip (can_skip_booster), and no other move. A player can only
-- give the run up. Any other state without a move is a fault of the harness (stuck_report).
function H.dead_end()
  return (G.STATE == S.TAROT_PACK or G.STATE == S.SPECTRAL_PACK)
    and G.pack_cards and G.pack_cards.cards and G.pack_cards.cards[1] ~= nil
    and G.hand and not G.hand.cards[1] and G.hand.config.card_limit > 0
    and not H.is_terminal() and #H.legal_actions() == 0 or false
end

function H.stuck_report()
  local GG, r = G.GAME, {}
  r.state, r.state_complete = H.state_name(), G.STATE_COMPLETE and true or false
  r.stop_use, r.won, r.paused = GG.STOP_USE or 0, GG.won and true or false, G.SETTINGS.paused and true or false
  r.locked = G.CONTROLLER.locked and true or false
  local locks = {}
  for k, v in pairs(G.CONTROLLER.locks or {}) do if v then locks[#locks + 1] = tostring(k) end end
  table.sort(locks)
  r.locks = table.concat(locks, " ")
  r.ante, r.round, r.dollars = GG.round_resets.ante, GG.round, tonumber(GG.dollars)
  r.blind = GG.blind and GG.blind.name or ""
  r.block_play = GG.blind and GG.blind.block_play and true or false
  r.hands_left, r.discards_left = GG.current_round.hands_left, GG.current_round.discards_left
  r.pack_choices = GG.pack_choices or 0
  for _, name in ipairs({ "hand", "deck", "play", "discard", "jokers", "consumeables", "pack_cards" }) do
    local area = G[name]
    local keys = {}
    if area and area.cards then
      for i, c in ipairs(area.cards) do
        if name == "jokers" or name == "consumeables" or name == "pack_cards" then
          local key = c.config and c.config.center and c.config.center.key or "?"
          if c.ability and c.ability.eternal then key = key .. "(eternal)" end
          keys[i] = key
        end
      end
      r["n_" .. name] = #area.cards
      if #keys > 0 then r[name] = table.concat(keys, " ") end
    else
      r["n_" .. name] = -1
    end
  end
  r.hand_size = G.hand and G.hand.config and G.hand.config.card_limit or -1
  local waiting = {}
  for q, evs in pairs(G.E_MANAGER.queues) do if #evs > 0 then waiting[#waiting + 1] = q .. ":" .. #evs end end
  table.sort(waiting)
  r.events = table.concat(waiting, " ")
  return r
end

-- ---------- applying ----------

local function e_for(card, id) return { config = { ref_table = card, id = id } } end

local function set_highlight(idxs)
  G.hand:unhighlight_all()            -- keeps forced selections (Cerulean Bell)
  for _, i in ipairs(idxs or {}) do
    local c = G.hand.cards[i]
    if c and not c.highlighted then G.hand:add_to_highlighted(c, true) end
  end
end

-- A drag: take the card at i out, put it back at j. align_cards lays cards out by index and
-- keeps that order, the same end state as dropping a dragged card into that slot.
local function move(area, i, j)
  local c = table.remove(area.cards, i)
  table.insert(area.cards, j, c)
  area:set_ranks()
  area:align_cards()
end

function H.apply(a)
  local F, t = G.FUNCS, a.type
  local subs = H.mode ~= "controls"
  if t == "toggle" then
    local c = G.hand.cards[a.i]
    if c.highlighted then G.hand:remove_from_highlighted(c) else G.hand:add_to_highlighted(c, true) end
  elseif t == "move_hand" then move(G.hand, a.i, a.j)
  elseif t == "move_joker" then move(G.jokers, a.i, a.j)
  elseif t == "sort_rank" then G.FUNCS.sort_hand_value(nil)
  elseif t == "sort_suit" then G.FUNCS.sort_hand_suit(nil)
  elseif t == "play" then
    if subs then set_highlight(a.cards) end
    -- lead: drag that card to the leftmost selected slot; played cards score in hand order
    if a.lead and a.cards and a.lead ~= a.cards[1] then move(G.hand, a.lead, a.cards[1]) end
    F.play_cards_from_highlighted(nil)
  elseif t == "discard" then if subs then set_highlight(a.cards) end; F.discard_cards_from_highlighted(nil)
  elseif t == "select_blind" then
    local box = G.blind_select_opts[G.GAME.blind_on_deck:lower()]
    F.select_blind(box:get_UIE_by_ID("select_blind_button"))
  elseif t == "skip_blind" then F.skip_blind({ UIBox = G.blind_select_opts[G.GAME.blind_on_deck:lower()] })
  elseif t == "end_shop" then F.toggle_shop(nil)
  elseif t == "reroll" then F.reroll_shop(nil)
  elseif t == "buy" then F.buy_from_shop(e_for(G.shop_jokers.cards[a.i]))
  elseif t == "buy_and_use" then F.buy_from_shop(e_for(G.shop_jokers.cards[a.i], "buy_and_use"))
  elseif t == "redeem" then F.use_card(e_for(G.shop_vouchers.cards[a.i]))
  elseif t == "open_pack" then F.use_card(e_for(G.shop_booster.cards[a.i]))
  elseif t == "pick" then
    if subs then set_highlight(a.cards) end
    if a.src and a.src ~= a.cards[#a.cards] then move(G.hand, a.src, a.cards[#a.cards]) end   -- Death copies the rightmost
    F.use_card(e_for(G.pack_cards.cards[a.i]))
  elseif t == "skip_pack" then F.skip_booster(nil)
  elseif t == "use_consumable" then
    if subs then set_highlight(a.cards) end
    if a.src and a.src ~= a.cards[#a.cards] then move(G.hand, a.src, a.cards[#a.cards]) end   -- Death copies the rightmost
    F.use_card(e_for(G.consumeables.cards[a.i]))
  elseif t == "sell_joker" then F.sell_card(e_for(G.jokers.cards[a.i]))
  elseif t == "sell_consumable" then F.sell_card(e_for(G.consumeables.cards[a.i]))
  elseif t == "cash_out" then F.cash_out({ config = {} })
  elseif t == "reroll_boss" then F.reroll_boss(nil)
  else error("unknown action " .. tostring(t)) end
end

-- settle(), then also wait out the boss-debuff alert: it blocks Play through a non-blocking
-- event, the same pause a player sits through before the Play button lights up.
function H.step(a)
  H._drags = a.type == "move_joker" and (H._drags or 0) + 1 or 0
  H.fresh_save = false                 -- a move leaves the last autosave behind (boot.lua H.save_continue)
  H.apply(a)
  local n = H.settle()
  if n < 0 then return n end
  local extra = 0
  while G.STATE == S.SELECTING_HAND and G.GAME.blind and G.GAME.blind.block_play and extra < 600 do
    HEADLESS_ADVANCE_CLOCK(1 / 30); G:update(1 / 30); extra = extra + 1
  end
  local c = H.maybe_continue()
  if c < 0 then return c end
  return n + extra + c
end

-- ---------- observation ----------
-- Only what the player can see: card faces that are face up, card and joker values shown on
-- hover, the deck view (remaining and full deck, as sets, not in draw order), the HUD, the
-- blind and its effect, shop and pack contents, tags, vouchers and hand levels. Never RNG state.

local function ed(c) local e = c.edition; if not e then return nil end
  for _, k in ipairs({ "foil", "holo", "polychrome", "negative" }) do if e[k] then return k end end end

local function face_down(c) return c.facing == "back" end

local function playing_card(c, area_hides)
  if area_hides and face_down(c) then return { face_down = true, highlighted = c.highlighted or nil } end
  local enh = c.config.center.key
  return { rank = c.base.value, suit = c.base.suit, id = c.base.id, chips = c.base.nominal,
           enhancement = enh ~= "c_base" and enh or nil, edition = ed(c), seal = c.seal,
           bonus_chips = (c.ability.perma_bonus or 0) ~= 0 and c.ability.perma_bonus or nil,
           debuff = c.debuff or nil, highlighted = c.highlighted or nil }
end

local function primitives(t, depth)
  local out = {}
  for k, v in pairs(t or {}) do
    local tv = type(v)
    if tv == "number" or tv == "string" or tv == "boolean" then out[k] = v
    elseif tv == "table" and depth > 0 and k ~= "consumeable" then out[k] = primitives(v, depth - 1) end
  end
  return out
end

local function item(c, area_hides)
  if area_hides and face_down(c) then return { face_down = true } end
  local a = c.ability
  return { key = c.config.center.key, set = a.set, edition = ed(c), cost = c.cost, sell = c.sell_cost,
           eternal = a.eternal or nil, perishable = a.perishable or nil, perish_tally = a.perish_tally,
           rental = a.rental or nil, debuff = c.debuff or nil, ability = primitives(a, 1),
           hand_type = a.consumeable and a.consumeable.hand_type or nil }       -- the hand a Planet levels
end

local function map(list, f, hides) local out = {}; for i, v in ipairs(list or {}) do out[i] = f(v, hides) end; return out end

local function as_set(cards)
  local out, key = map(cards, playing_card, false), {}
  for _, c in ipairs(out) do
    c.highlighted = nil
    key[c] = string.format("%s|%02d|%s|%s|%s", c.suit or "", c.id or 0, c.enhancement or "", c.edition or "", c.seal or "")
  end
  table.sort(out, function(a, b) return key[a] < key[b] end)
  return out
end

function H.observe()
  local GG, cr = G.GAME, G.GAME.current_round
  local hands = {}
  for k, v in pairs(GG.hands) do
    hands[k] = { level = v.level, chips = v.chips, mult = v.mult, l_chips = v.l_chips, l_mult = v.l_mult, played = v.played,
                 played_this_round = v.played_this_round, visible = v.visible }
  end
  local vouchers = {}
  for k, v in pairs(GG.used_vouchers or {}) do if v then vouchers[#vouchers + 1] = k end end
  table.sort(vouchers)
  local o = {
    state = H.state_name(), ante = GG.round_resets.ante, round = GG.round, stake = GG.stake,
    money = GG.dollars, chips = GG.chips, won = GG.won or false, bankrupt_at = GG.bankrupt_at,
    interest_cap = GG.interest_cap, interest_amount = GG.interest_amount,
    no_interest = (GG.modifiers and GG.modifiers.no_interest) and true or false,
    hands_left = cr.hands_left, discards_left = cr.discards_left,
    hand_size = G.hand.config.card_limit, joker_slots = G.jokers.config.card_limit,
    consumable_slots = G.consumeables.config.card_limit, reroll_cost = cr.reroll_cost,
    free_rerolls = cr.free_rerolls, blind_on_deck = GG.blind_on_deck, hand_sort = G.hand.config.sort,
    mode = H.mode,
    back = GG.selected_back and GG.selected_back.effect and GG.selected_back.effect.center
           and GG.selected_back.effect.center.key or nil,                -- deck in play (shown on the run screen)
    challenge = GG.challenge,                                          -- challenge id, if this is a challenge run
    hand = map(G.hand.cards, playing_card, true),
    deck = as_set(G.deck.cards),              -- the deck view's "remaining", in no particular order
    full_deck = as_set(G.playing_cards),
    jokers = map(G.jokers.cards, item, true), -- Amber Acorn turns jokers face down
    consumables = map(G.consumeables.cards, item, false),
    tags = map(GG.tags, function(t) return t.key end),
    vouchers = vouchers,
    hand_levels = hands,
    round_targets = {                          -- shown on The Idol, Mail-In Rebate, Ancient Joker, Castle
      idol = cr.idol_card and { rank = cr.idol_card.rank, suit = cr.idol_card.suit },
      mail = cr.mail_card and cr.mail_card.rank,
      ancient = cr.ancient_card and cr.ancient_card.suit,
      castle = cr.castle_card and cr.castle_card.suit,
    },
  }
  if GG.blind and GG.blind.name and GG.blind.name ~= "" then
    local b = GG.blind
    o.blind = { name = b.name, key = b.config.blind.key, target = b.chips, boss = b.boss or false, dollars = b.dollars,
                disabled = b.disabled or false, hands_sub = b.hands_sub, only_hand = b.only_hand }
  end
  o.blind_choices = { Small = GG.round_resets.blind_choices.Small, Big = GG.round_resets.blind_choices.Big,
                      Boss = GG.round_resets.blind_choices.Boss }
  o.blind_states = primitives(GG.round_resets.blind_states, 0)
  -- what the blind-select screen (and Run Info) shows for each choice: its score requirement, by the screen's own
  -- formula (UI_definitions.lua create_UIBox_blind_choice), and its reward (0 where the stake removes it)
  o.blind_amounts, o.blind_rewards = {}, {}
  for slot, key in pairs(o.blind_choices) do
    local b = G.P_BLINDS[key]
    if b then
      o.blind_amounts[slot] = get_blind_amount(GG.round_resets.blind_ante) * b.mult * GG.starting_params.ante_scaling
      o.blind_rewards[slot] = (GG.modifiers.no_blind_reward and GG.modifiers.no_blind_reward[slot]) and 0 or b.dollars
    end
  end
  o.skip_tags = { Small = GG.round_resets.blind_tags and GG.round_resets.blind_tags.Small,
                  Big = GG.round_resets.blind_tags and GG.round_resets.blind_tags.Big }
  local function shop_item(c)
    local x = item(c, false)
    if c.ability.set == "Default" or c.ability.set == "Enhanced" then x.card = playing_card(c, false) end
    return x
  end
  if G.STATE == S.SHOP then
    o.shop = map(G.shop_jokers and G.shop_jokers.cards, shop_item)
    o.vouchers_for_sale = map(G.shop_vouchers and G.shop_vouchers.cards, item, false)
    o.boosters = map(G.shop_booster and G.shop_booster.cards, item, false)
  end
  if G.pack_cards and G.pack_cards.cards then
    o.pack = map(G.pack_cards.cards, shop_item)
    o.pack_choices = GG.pack_choices
  end
  return o
end

return H
