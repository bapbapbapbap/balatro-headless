-- The player view (docs/hypotheses-cplusplus.md, 2026-12-24, the player-view task). Play reads only this module; the single-issue framing is
-- chud's, the design Claude's, reviewed by chud. Loaded after env.lua into every runtime (harness/env.py). Two halves:
--
--   THE VIEW: what the screen gives the player. H.observe (face-up cards, the HUD, shop, blind, tags, money, hands, discards; face-down cards and
--   jokers with no identity; the deck as sets), the deck screen's "remaining" list (H.view_remaining), the view's own memory of the run, kept from
--   what each decision showed (H.view_note), and every read a chooser makes of the game (the H.view_* and older names below). None of it holds the
--   seed, a random stream, the deck's order, or a face-down card's or joker's identity.
--
--   THE DEALER FROM THE VIEW: H.deal(name) deals everything the view doesn't hold, from the view: the deck screen's unseen pool to its slots (cards
--   drawn face down, the draw pile, face-down discards), face-down jokers into a random order among the slots showing the same sell button and price
--   (which jokers they are, the view's memory knows: Amber Acorn turns over and shuffles the jokers that were face up), and fresh random streams
--   from a made-up seed. H.undeal() puts the real game back exactly. A decision is made in a dealt world (train/rollout.py, fair play), and so is every copy (train/rehearse.py and the
--   searches): what they read there is a sample from what the player knows is possible, never the game's hidden state.
local H = ...
local S = G.STATES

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


-- ---------- the deck screen ----------
-- G.UIDEF.view_deck(true) and the deck preview (UI_definitions.lua 3264, 3295, 513) list as "remaining" every card in the draw pile and every card
-- with ability.wheel_flipped: cardarea.lua 41 sets it on each card drawn face down into the hand (The House, The Wheel, The Mark, The Fish), and
-- Card:flip clears it when the card turns face up. So the screen tells the player the pool, not which of it lies face down in hand.
local function unseen(c) return c.area == G.deck or (c.ability and c.ability.wheel_flipped) and true or false end
function H.view_remaining()
  local out = {}
  for _, c in ipairs(G.playing_cards or {}) do if unseen(c) then out[#out + 1] = c end end
  return as_set(out)
end

-- What lies hidden now, as the screen shows it: "<cards drawn face down, still unseen, outside the draw pile> <jokers face down>".
function H.view_hidden()
  local cards, jokers = 0, 0
  for _, c in ipairs(G.playing_cards or {}) do if c.area ~= G.deck and unseen(c) then cards = cards + 1 end end
  for _, c in ipairs(G.jokers and G.jokers.cards or {}) do if face_down(c) then jokers = jokers + 1 end end
  return cards .. " " .. jokers
end

-- ---------- the view's memory of the run ----------
-- Kept only from what the screen showed at each decision. legendary: a Legendary joker has been on screen this run (held, for sale or in an open
-- pack): The Soul is the only maker of one and its joker comes face up, so this is the player's own knowledge that the run's first Legendary has
-- been made. jokers: the keys of the jokers last seen with none face down, the ones Amber Acorn turns over.
function H.view_reset() H.view_mem = { legendary = false, jokers = {}, odd = 0 } end
H.view_reset()
function H.view_note()
  local m = H.view_mem
  local keys, down = {}, false
  for _, c in ipairs(G.jokers and G.jokers.cards or {}) do
    if face_down(c) then down = true else keys[#keys + 1] = c.config.center.key end
  end
  if not down then m.jokers = keys end
  for _, area in ipairs({ G.jokers, G.shop_jokers, G.pack_cards }) do
    for _, c in ipairs(area and area.cards or {}) do
      if not face_down(c) and c.ability.set == "Joker" and c.config.center.rarity == 4 then m.legendary = true end
    end
  end
end
function H.view_legendary_seen() return H.view_mem.legendary end

-- ---------- the dealer from the view ----------
-- A generator of the dealer's own (Park-Miller, seeded by the game's pseudohash of the name): the game's pseudoshuffle reseeds the global math.random,
-- which a deal in the real game must not touch.
local function generator(name)
  local s = math.floor(pseudohash("view-deal " .. name) * 2147483645) + 1
  return function(n) s = (s * 16807) % 2147483647; return 1 + (s % n) end
end
local function by_sort_id(a, b) return (a.sort_id or 0) < (b.sort_id or 0) end
-- The cards in these places, put in an order that depends on which cards they are and the name, not on where they lie now
local function shuffled(cards, rnd)
  local out = {}
  for i, c in ipairs(cards) do out[i] = c end
  table.sort(out, by_sort_id)
  for i = #out, 2, -1 do local j = rnd(i); out[i], out[j] = out[j], out[i] end
  return out
end
local stack = {}
H.dealt = false
H.view_hides = true        -- tests/fairness_check.py takes it out to show the test sees face-down cards; nothing else touches it
local function areas() return { G.deck, G.hand, G.discard } end

function H.deal(name)
  H.view_note()
  local rnd = generator(tostring(name))
  local saved = { pr = G.GAME.pseudorandom, lists = {}, cards = {}, jokers = nil, hl = nil }
  -- 1. The unseen pool, dealt to its slots. A slot keeps what is shown on it: its facing, and a hand slot's forced selection (Cerulean Bell,
  -- blind.lua 584: the card stays selected, cardarea.lua 188) and highlight; and the discard pile's mark of a discard (state_events.lua 419). The
  -- card brings its identity (base, enhancement, edition, seal, debuff, played this ante, perma_debuff): none of that is drawn on a card face down
  -- (card.lua 4539: a back shows only a joker's sticker).
  local slots, pool = {}, {}
  for _, area in ipairs(areas()) do
    if area and area.cards then
      local list = {}
      for i, c in ipairs(area.cards) do list[i] = c end
      saved.lists[#saved.lists + 1] = { area, list }
      for i, c in ipairs(area.cards) do
        if area == G.deck or (H.view_hides and unseen(c)) then
          slots[#slots + 1] = { area = area, i = i, facing = c.facing, sprite_facing = c.sprite_facing, wf = c.ability.wheel_flipped,
                                fs = c.ability.forced_selection, hl = c.highlighted, dc = c.ability.discarded }
          pool[#pool + 1] = c
          saved.cards[#saved.cards + 1] = { c, c.area, c.facing, c.sprite_facing, c.ability.wheel_flipped,
                                            c.ability.forced_selection, c.highlighted, c.ability.discarded }
        elseif area == G.hand and face_down(c) then
          -- face down without the game's mark: a card the player has seen. A Tarot used on a face-down card turns it face up, changes it
          -- and turns it back (card.lua 1108-1148); Card:flip clears the mark, and the deck screen no longer lists it as unseen. Known, so
          -- not dealt; counted, for the record
          H.view_mem.odd = H.view_mem.odd + 1
        end
      end
    end
  end
  pool = shuffled(pool, rnd)
  for k, s in ipairs(slots) do
    local c = pool[k]
    s.area.cards[s.i] = c
    c.area, c.facing, c.sprite_facing, c.ability.wheel_flipped = s.area, s.facing, s.sprite_facing, s.wf
    c.ability.forced_selection, c.highlighted, c.ability.discarded = s.fs, s.hl, s.dc
  end
  -- the hand's list of highlighted cards, from its cards as now dealt (in hand order; the game plays them sorted by position anyway)
  if #slots > 0 and G.hand and G.hand.cards then
    saved.hl = G.hand.highlighted
    local hl = {}
    for _, c in ipairs(G.hand.cards) do if c.highlighted then hl[#hl + 1] = c end end
    G.hand.highlighted = hl
  end
  -- 2. Face-down jokers in a random order among the slots that show the same sell button (who they are is known: the jokers last seen face up)
  if H.view_hides and G.jokers and G.jokers.cards then
    local at, down = {}, {}
    for i, c in ipairs(G.jokers.cards) do if face_down(c) then at[#at + 1] = i; down[#down + 1] = c end end
    if #down > 1 then
      local list = {}
      for i, c in ipairs(G.jokers.cards) do list[i] = c end
      saved.jokers = list
      -- a face-down joker still shows whether it sells and for how much (its sell button, card.lua 1640): dealt only among slots showing the same
      local groups, order = {}, {}
      for k, c in ipairs(down) do
        local key = tostring(c.ability.eternal and true or false) .. " " .. tostring(c.sell_cost)
        if not groups[key] then groups[key] = { at = {}, cards = {} }; order[#order + 1] = key end
        local g = groups[key]; g.at[#g.at + 1] = at[k]; g.cards[#g.cards + 1] = c
      end
      for _, key in ipairs(order) do
        local g = groups[key]
        local cs = shuffled(g.cards, rnd)
        for k, i in ipairs(g.at) do G.jokers.cards[i] = cs[k] end
      end
      G.jokers:set_ranks()
    end
  end
  -- 3. Fresh random streams: a table holding only a made-up seed. pseudoseed makes each stream the first time it is asked for
  -- (misc_functions.lua 307), so not even which streams exist is left.
  local seed = "VIEW" .. tostring(name)
  G.GAME.pseudorandom = { seed = seed, hashed_seed = pseudohash(seed) }
  for _, area in ipairs(areas()) do if area and area.cards then area:set_ranks() end end
  stack[#stack + 1] = saved
  H.dealt = true
end

-- The older name of a copy's deal (scripts and tests from before the player view): a copy is dealt from the view and never undealt
function H.redeal(name) H.deal(name) end

function H.undeal()
  local saved = table.remove(stack)
  assert(saved, "H.undeal without H.deal")
  for _, x in ipairs(saved.cards) do
    local c = x[1]
    c.area, c.facing, c.sprite_facing, c.ability.wheel_flipped = x[2], x[3], x[4], x[5]
    c.ability.forced_selection, c.highlighted, c.ability.discarded = x[6], x[7], x[8]
  end
  if saved.hl then G.hand.highlighted = saved.hl end
  for _, x in ipairs(saved.lists) do
    local area, list = x[1], x[2]
    for i, c in ipairs(list) do area.cards[i] = c end
    for i = #area.cards, #list + 1, -1 do area.cards[i] = nil end
    area:set_ranks()
  end
  if saved.jokers then
    for i, c in ipairs(saved.jokers) do G.jokers.cards[i] = c end
    G.jokers:set_ranks()
  end
  G.GAME.pseudorandom = saved.pr
  H.dealt = #stack > 0
end

-- After H.undeal: the legal moves of the real game, for the move chosen in the dealt world to be played by its index (env.lua's list, by position:
-- the same in both, which train/rollout.py checks by the move's text).
function H.view_actions()
  H._encoded_actions = H.legal_actions()
  return #H._encoded_actions
end
-- Every listed move's text (H.action_desc), one a line
function H.view_action_texts()
  local out = {}
  for i = 1, #(H._encoded_actions or {}) do out[i] = H.action_desc(i) end
  return table.concat(out, "\n")
end

-- ---------- the reads the choosers make, all of the screen ----------
-- Card definitions and the profile's unlock flags, as the collection shows them (no run state)
function H.view_center(k) return G.P_CENTERS[k] end
function H.view_kind(k) return G.P_BLINDS[k] and "Blind" or G.P_TAGS[k] and "Tag" or (G.P_CENTERS[k] and G.P_CENTERS[k].set) or nil end
function H.legendary(k) return G.P_CENTERS[k].rarity == 4 end
function H.view_set_keys(set)
  local out = {}
  for k, v in pairs(G.P_CENTERS) do if v.set == set then out[#out + 1] = k end end
  table.sort(out)
  return table.concat(out, " ")
end
-- The jokers held, left to right, as one line of keys (in a dealt world, face-down ones in the order dealt)
function H.view_jokers()
  local out = {}
  for i, c in ipairs(G.jokers and G.jokers.cards or {}) do out[i] = c.config.center.key end
  return table.concat(out, " ")
end

-- the last-shop rule and priced (train/rehearse.py, train/priced.py)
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
function H.joker_room() return #G.jokers.cards < G.jokers.config.card_limit end
-- What each joker would sell for, and whether its sale makes room (a Negative one's doesn't). A face-down joker shows no price (card.lua 384):
-- in a dealt world its price is the one of the joker dealt to that slot.
function H.sales_now()
  local out = {}
  for i, c in ipairs(G.jokers.cards) do
    if c:can_sell_card() then out[#out + 1] = table.concat({ i, c.sell_cost, (c.edition and c.edition.negative) and 0 or 1 }, " ") end
  end
  return table.concat(out, "\n")
end
function H.money_now() return G.GAME.dollars - G.GAME.bankrupt_at end
function H.reroll_cost() return G.GAME.current_round.reroll_cost end
-- Every joker the shop can deal now, by the game's own pool of each rarity (a given rarity draws nothing at random; the pool is the game's rules and
-- the cards already seen this run), and its price as Card:set_cost has it, without an edition or a Rental sticker
function H.shop_prices()
  local out = {}
  for _, rarity in ipairs({ 0, 0.8, 1 }) do
    for _, k in ipairs((get_current_pool("Joker", rarity, nil, "sho"))) do
      if k ~= "UNAVAILABLE" then
        local cost = math.floor((G.P_CENTERS[k].cost + G.GAME.inflation + 0.5) * (100 - G.GAME.discount_percent) / 100)
        out[#out + 1] = k .. " " .. math.max(1, cost)
      end
    end
  end
  return table.concat(out, "\n")
end

-- the win-counts rule (train/counts.py)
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

-- priced's look for The Soul (train/priced.py)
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
-- The run's first Legendary is still to come: from the view's memory (no Legendary on screen yet this run), not from the random state (the A2 read)
function H.legendary_ahead() return not H.view_mem.legendary end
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

-- the lock programs (train/goals.py)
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
-- What is on offer and what a skip would give: "<move> <i> <key>"
function H.g_shelf()
  local out = {}
  local function add(k, area) for i, c in ipairs(area and area.cards or {}) do out[#out+1] = k.." "..i.." "..c.config.center.key end end
  if G.STATE == G.STATES.SHOP then add("buy", G.shop_jokers); add("open_pack", G.shop_booster); add("redeem", G.shop_vouchers)
  elseif G.pack_cards then add("pick", G.pack_cards) end
  if G.STATE == G.STATES.BLIND_SELECT and G.GAME.blind_on_deck ~= "Boss" then
    out[#out+1] = "skip_blind 0 "..tostring((G.GAME.round_resets.blind_tags or {})[G.GAME.blind_on_deck]) end
  return table.concat(out, "\n") end

-- the unlock search (train/unlock_search.py: FeatCheck, BossSells; the lock programs' FIRE)
-- The cards an encoded action plays or discards, as card objects (env.lua: a.cards are positions in G.hand.cards).
local function cards_of(a)
  local out = {}
  for _, i in ipairs(a.cards or {}) do out[#out + 1] = G.hand.cards[i] end
  return out
end
-- The entries of the game's lock list whose condition is checked on this kind of event.
local function locked_of(kind)
  local out = {}
  for _, c in ipairs(G.P_LOCKED or {}) do
    if not c.unlocked and c.unlock_condition and c.unlock_condition.type == kind then out[#out + 1] = c end
  end
  return out
end
-- The game's own check_for_unlock for one event, against a copy of its lock list, with unlock_card recording instead of
-- unlocking: the key of the first card it would unlock, or nil. The check for these two kinds reads only the cards
-- (common_events.lua: 'hand_contents' and 'discard_custom' have no achievement branch and change nothing else).
local function would_unlock(kind, cards, listed)
  local real_unlock, real_locked = unlock_card, G.P_LOCKED
  local got = nil
  unlock_card = function(c) if c.unlocked == false and not got then got = c.key end end
  local copy = {}
  for i, c in ipairs(listed) do copy[i] = c end
  G.P_LOCKED = copy
  local ok, err = pcall(check_for_unlock, { type = kind, cards = cards })
  unlock_card, G.P_LOCKED = real_unlock, real_locked
  if not ok then error(err) end
  return got
end
-- The feat check: "<action index> <joker key>" for every offered play or discard that the game's check says unlocks a card, one a line ("" when
-- none). In a dealt world a face-down card is the one dealt to it; the lock programs fire only on face-up cards (H.g_face_up).
function H.feat_moves()
  if G.STATE ~= G.STATES.SELECTING_HAND or not H._encoded_actions then return "" end
  local kinds = { play = "hand_contents", discard = "discard_custom" }
  local listed = { hand_contents = locked_of("hand_contents"), discard_custom = locked_of("discard_custom") }
  if not listed.hand_contents[1] and not listed.discard_custom[1] then return "" end
  local out = {}
  for i, a in ipairs(H._encoded_actions) do
    local kind = kinds[a.type]
    if kind and listed[kind][1] and a.cards then
      local key = would_unlock(kind, cards_of(a), listed[kind])
      if key then out[#out + 1] = i .. " " .. key end
    end
  end
  return table.concat(out, "\n")
end
-- Joker keys the game still marks locked (read each time: an unlock in the run changes it).
function H.locked_joker_keys()
  local out = {}
  for k, v in pairs(G.P_CENTERS) do if v.set == "Joker" and v.unlocked == false then out[#out + 1] = k end end
  table.sort(out)
  return table.concat(out, " ")
end
function H.ante_now() return G.GAME and G.GAME.round_resets and G.GAME.round_resets.ante or 0 end
-- The ante 8 Boss Blind of a run, being played (not won yet).
function H.in_last_boss()
  local g = G.GAME
  return G.STATE == G.STATES.SELECTING_HAND and g.blind and g.blind.boss and g.round_resets.ante == 8 and not g.won and true or false
end

return H
