-- Model v4's build-strength potential, phi_build, and each shop offer's value (docs/hypotheses.md:
-- v4, its 2026-11-09 amendment, and the definitions entry written before training).
--
-- B (board power) = the mean, over K deals of hand-size cards drawn from the whole deck, of the best
-- score any poker hand in the deal makes (each hand the deal contains, by the game's own evaluator,
-- played; the rest of the deal held), on a board whose scaling jokers are projected PROJECT_ROUNDS
-- rounds ahead. Scores come from the game's own scoring functions, called as G.FUNCS.evaluate_play
-- calls them, minus what belongs to the blind being played (its debuffs and modifiers), what a play
-- changes (the `before` context, destruction, dollars) and chance (pseudorandom returns its midpoint,
-- so chance effects at 1 in 2 or rarer never trigger).
--   phi_build = (clamp(log2(hands_per_round * B / T8), -10, 2) + 10) / 4   in [0, 3]
-- T8 = the ante-8 boss target: 0 at hands * B = T8 / 1024, 2.5 at T8, 3 at 4 x T8. One doubling = +0.25. Computed only from what a player can see:
-- the deck as a set (sorted by card, never draw order), jokers, consumables, hand levels, vouchers.
-- Computing it changes nothing in the game: it runs as a what-if (tests/v4_phi_check.py).
--
-- The parts: what_if.lua (borrow the game's state, put it back), score.lua (what a play scores), this file (phi_build
-- and its cache), action_values.lua (the per-move columns and flags). Loading this file loads them all.
local H = ...
local function part(name, ...) return assert(loadfile(HEADLESS_HARNESS .. "/" .. name .. ".lua"))(...) end
local W = part("what_if")
local score = part("score", H, W)
part("action_values", H, W, score)
H.W = W                                      -- for tests/what_if_check.py

local K_DEALS = 16
local PROJECT_ROUNDS = 6
-- Per-round growth of scaling jokers (ability field -> per round). The planner's table
-- (roshantaneja/balatro-gym env/planner.py GROWTH, "rough community-consensus rates for a spam-hand
-- build"), mapped onto the real game's fields; the decays (Ice Cream, Popcorn, Ramen) are ours.
local GROWTH = {
  ["Green Joker"] = { mult = 2.0 }, ["Ride the Bus"] = { mult = 2.0 },
  ["Castle"] = { ["extra.chips"] = 9.0 }, ["Wee Joker"] = { ["extra.chips"] = 12.0 },
  ["Runner"] = { ["extra.chips"] = 4.0 }, ["Square Joker"] = { ["extra.chips"] = 12.0 },
  ["Spare Trousers"] = { mult = 0.5 }, ["Constellation"] = { x_mult = 0.04 },
  ["Hologram"] = { x_mult = 0.05 }, ["Vampire"] = { x_mult = 0.04 }, ["Lucky Cat"] = { x_mult = 0.05 },
  ["Glass Joker"] = { x_mult = 0.05 }, ["Campfire"] = { x_mult = 0.1 }, ["Obelisk"] = { x_mult = 0.05 },
  ["Yorick"] = { x_mult = 0.15 }, ["Flash Card"] = { mult = 1.0 }, ["Red Card"] = { mult = 0.5 },
  ["Ice Cream"] = { ["extra.chips"] = -20.0, floor = 0 }, ["Popcorn"] = { mult = -4.0, floor = 0 },
  ["Ramen"] = { x_mult = -0.1, floor = 1 },
}
-- Hand levels per round for the most-played hand (the planner's): Burnt Joker 1, Space Joker 1.
-- Supernova's count: that hand's plays + 3 per round.
local LEVELS_PER_ROUND = { ["Burnt Joker"] = 1, ["Space Joker"] = 1 }
local SPAM_PLAYS_PER_ROUND = 3

-- Vouchers: only what phi_build reads (hand size, hands, discards, joker slots, Observatory's flag).
local VOUCHER = {
  ["Paint Brush"] = { hs = 1 }, ["Palette"] = { hs = 1 },
  ["Grabber"] = { hands = 1 }, ["Nacho Tong"] = { hands = 1 },
  ["Wasteful"] = { discards = 1 }, ["Recyclomancy"] = { discards = 1 },
  ["Hieroglyph"] = { hands = -1 }, ["Petroglyph"] = { discards = -1 },
  ["Antimatter"] = { slots = 1 },
}

-- ---------------------------------------------------------------- serialization (cache keys)
-- Card fields that change during a round and that no scoring reads: left out of the keys.
local SKIP = { discarded = true, played_this_ante = true, forced_selection = true }
local function ser(v, out, depth)
  depth = depth or 0
  local t = type(v)
  if t == "table" then
    if getmetatable(v) ~= nil or depth > 6 then out[#out + 1] = "<o>"; return end
    local ks, strings = {}, true
    for k in pairs(v) do if not SKIP[k] then ks[#ks + 1] = k; strings = strings and type(k) == "string" end end
    if strings then table.sort(ks) else table.sort(ks, function(a, b) return tostring(a) < tostring(b) end) end
    out[#out + 1] = "{"
    for _, k in ipairs(ks) do
      out[#out + 1] = tostring(k); out[#out + 1] = "="
      ser(v[k], out, depth + 1); out[#out + 1] = ","
    end
    out[#out + 1] = "}"
  elseif t == "number" then out[#out + 1] = string.format("%.17g", v)
  else out[#out + 1] = tostring(v) end
end

local function card_sig(c)
  local o = {}
  ser({ c.base and c.base.suit, c.base and c.base.id, c.base and c.base.nominal, c.config and c.config.center
        and c.config.center.key, c.edition, c.seal, c.ability }, o)
  return table.concat(o)
end

-- the hand that counts as "most played" for the projection: most plays, ties to the weaker hand
local function spam_hand()
  local best, n = "High Card", -1
  for i = #G.handlist, 1, -1 do
    local h = G.handlist[i]
    local p = G.GAME.hands[h] and G.GAME.hands[h].played or 0
    if p > n then best, n = h, p end
  end
  return best
end

local function in_manacle()
  local b = G.GAME.blind
  return G.STATE == G.STATES.SELECTING_HAND and b and b.name == "The Manacle" and not b.disabled
end

-- opts: nil, or a change to evaluate (an offer): {joker = card} | {level = hand} | {voucher = card}
local function effective(opts)
  local e = {
    hs = (G.hand and G.hand.config.card_limit or 8) + (in_manacle() and 1 or 0),
    hands = G.GAME.round_resets.hands, discards = G.GAME.round_resets.discards,
    slots = G.jokers.config.card_limit, prob = G.GAME.probabilities.normal,
    dollars = G.GAME.dollars - (opts and opts.cost or 0),      -- an offer is paid for (Bull, Bootstraps)
  }
  if opts and opts.joker then
    local a = opts.joker.ability
    e.hs = e.hs + (a.h_size or 0)
    if (a.d_size or 0) > 0 then e.discards = e.discards + a.d_size end
    if a.name == "Turtle Bean" then e.hs = e.hs + a.extra.h_size end
    if a.name == "Troubadour" then e.hs = e.hs + a.extra.h_size; e.hands = e.hands + a.extra.h_plays end
    if a.name == "Stuntman" then e.hs = e.hs - a.extra.h_size end
    if a.name == "Oops! All 6s" then e.prob = e.prob * 2 end
    if opts.joker.edition and opts.joker.edition.negative then e.slots = e.slots + 1 end
  end
  if opts and opts.voucher then
    local v = VOUCHER[opts.voucher.ability.name] or {}
    e.hs, e.hands = e.hs + (v.hs or 0), e.hands + (v.hands or 0)
    e.discards, e.slots = e.discards + (v.discards or 0), e.slots + (v.slots or 0)
  end
  e.hs = math.max(1, e.hs)
  return e
end

-- Game counters that change every few moves enter the key only when a held joker reads them.
local COUNTER_READERS = { ["Bull"] = "dollars", ["Bootstraps"] = "dollars", ["Fortune Teller"] = "usage",
                          ["Throwback"] = "skips", ["Swashbuckler"] = "sell", ["Supernova"] = "played",
                          ["Burnt Joker"] = "played", ["Space Joker"] = "played",
                          ["Ancient Joker"] = "ancient", ["The Idol"] = "idol" }
local function counters(reads, o)
  local g = G.GAME
  ser({ reads.dollars and g.dollars, reads.skips and g.skips, reads.usage and g.consumeable_usage_total,
        reads.ancient and g.current_round.ancient_card, reads.idol and g.current_round.idol_card }, o)
end

-- The deck as a set, for one observation: its cards in a fixed order (by what they are, never draw order), and the deals
-- made from it so far (see deals_for). Every offer valued at that moment shares it.
local function deck_now()
  local sorted = {}
  for i, c in ipairs(G.playing_cards) do sorted[i] = { sig = card_sig(c), c = c } end
  table.sort(sorted, function(a, b) return a.sig < b.sig end)
  return { sorted = sorted, deals = {} }
end

-- the board's part of the key (everything but the offer), and the deck it was read from; built once per observation
function H.build_key_base()
  local o, g, deck = {}, G.GAME, deck_now()
  local sigs = {}
  for i, x in ipairs(deck.sorted) do sigs[i] = x.sig end
  o[#o + 1] = table.concat(sigs, "|")
  local reads = {}
  for _, c in ipairs(G.jokers.cards) do
    local r = COUNTER_READERS[c.ability.name]; if r then reads[r] = true end
  end
  for _, c in ipairs(G.jokers.cards) do
    ser({ c.config.center.key, c.ability, c.edition, reads.sell and c.sell_cost or 0,
          (c.ability.perishable and (c.ability.perish_tally or 1) <= 0) and true or false }, o)
  end
  for _, c in ipairs(G.consumeables.cards) do ser({ c.config.center.key, c.edition }, o) end
  local hands = {}
  -- plays per hand: read by Supernova, and by the projection's most-played hand (Burnt, Space)
  for k, h in pairs(g.hands) do hands[k] = { h.level, h.chips, h.mult, reads.played and h.played or 0 } end
  ser(hands, o)
  counters(reads, o)
  ser({ g.starting_params.ante_scaling, g.starting_deck_size, g.used_vouchers, g.selected_back and g.selected_back.name,
        #G.jokers.cards, #G.consumeables.cards, in_manacle(), G.hand and G.hand.config.card_limit,
        g.round_resets.hands, g.round_resets.discards, G.jokers.config.card_limit, g.probabilities.normal }, o)
  return table.concat(o), deck
end

-- Everything build_power reads, as one string: the board, and the offer if one is being valued.
function H.build_key(opts, base)
  if not base then base = H.build_key_base() end
  if not opts then return base end
  local o = { base }
  if opts.joker then
    o[#o + 1] = "+J"; o[#o + 1] = card_sig(opts.joker)
    local reads, r = {}, COUNTER_READERS[opts.joker.ability.name]
    if r then reads[r] = true; counters(reads, o) end
    if r == "played" then
      for _, h in ipairs(G.handlist) do o[#o + 1] = tostring(G.GAME.hands[h].played) end
    end
    if r == "sell" then for _, c in ipairs(G.jokers.cards) do o[#o + 1] = tostring(c.sell_cost) end end
  end
  if opts.level then o[#o + 1] = "+L" .. opts.level end
  o[#o + 1] = "$" .. tostring(opts.cost or 0)
  if opts.voucher then o[#o + 1] = "+V" .. opts.voucher.config.center.key end
  return table.concat(o, ";")
end

-- ---------------------------------------------------------------- the potential
local function get_path(t, path)
  local a, b = path:match("^([^.]+)%.(.+)$")
  if a then return t[a] and t[a][b], function(v) t[a][b] = v end end
  return t[path], function(v) t[path] = v end
end

local function project(spam)
  for _, c in ipairs(G.jokers.cards) do
    local g = GROWTH[c.ability.name]
    -- H._growth_override: measurement only (docs/hypotheses-v6.md, 2026-12-01 18:35): a per-round rate per joker
    -- name for this state, used in place of GROWTH's (nil = GROWTH, as defined)
    local ov = H._growth_override and H._growth_override[c.ability.name]
    -- H.growth_rates: a run's growth table (train/sim.py growth=, harness/growth/<name>.json); nil = GROWTH
    if ov == nil and H.growth_rates then ov = H.growth_rates[c.ability.name] end
    if g and not (c.debuff) then
      for path, rate in pairs(g) do
        if ov ~= nil then rate = ov end
        if path ~= "floor" then
          local v, set = get_path(c.ability, path)
          if type(v) == "number" then
            v = v + rate * PROJECT_ROUNDS
            if g.floor and v < g.floor then v = g.floor end
            set(v)
          end
        end
      end
    end
    local lv = LEVELS_PER_ROUND[c.ability.name]
    if lv and not c.debuff then level_up_hand(nil, spam, true, lv * PROJECT_ROUNDS) end
  end
  G.GAME.hands[spam].played = G.GAME.hands[spam].played + SPAM_PLAYS_PER_ROUND * PROJECT_ROUNDS
end

-- Values the game keeps in a joker's ability and refreshes every frame (Card:update) from the board: after
-- an offer changes the board, they are refreshed as Card:update would (the offer counted as bought).
local function refresh_board()
  for _, c in ipairs(G.jokers.cards) do
    local a = c.ability
    if a.name == "Joker Stencil" then
      a.x_mult = G.jokers.config.card_limit - #G.jokers.cards
      for _, x in ipairs(G.jokers.cards) do if x.ability.name == "Joker Stencil" then a.x_mult = a.x_mult + 1 end end
    elseif a.name == "Swashbuckler" then
      local sc = 0
      for _, x in ipairs(G.jokers.cards) do if x ~= c then sc = sc + x.sell_cost end end
      a.mult = sc
    end
  end
end

local ORDER = { "Flush Five", "Flush House", "Five of a Kind", "Straight Flush", "Four of a Kind", "Full House",
                "Flush", "Straight", "Three of a Kind", "Two Pair", "Pair", "High Card" }

-- The deals: K_DEALS hands of `size` cards from the deck in its fixed order, by a fixed generator.
local function make_deals(sorted, size)
  local out, n = {}, #sorted
  local state = 12345
  local function rnd(m) state = (state * 1103515245 + 12345) % 2147483648; return state % m + 1 end
  for d = 1, K_DEALS do
    local idx, chosen, deal, rest, in_deal = {}, {}, {}, {}, {}
    for i = 1, n do idx[i] = i end
    for i = 1, size do local j = i - 1 + rnd(n - i + 1); idx[i], idx[j] = idx[j], idx[i] end
    for i = 1, size do chosen[i] = idx[i] end
    table.sort(chosen)
    for i = 1, size do deal[i] = sorted[chosen[i]].c; in_deal[deal[i]] = true end
    for _, x in ipairs(sorted) do if not in_deal[x.c] then rest[#rest + 1] = x.c end end
    out[d] = { cards = deal, rest = rest }
  end
  return out
end

-- the deal's cards that make the hand, and the others, both in the deal's order
local function split(deal, hand)
  local played, held, mark = {}, {}, {}
  for _, c in ipairs(hand) do mark[c] = true end
  for _, c in ipairs(deal) do
    if mark[c] then played[#played + 1] = c else held[#held + 1] = c end
  end
  return played, held
end

-- The deals at this hand size with every poker hand each one makes: { played, held, info } per hand, played and detected
-- once, then shared by all the offers of one observation. Which hands a deal makes depends on the cards and on three
-- jokers (misc_functions.lua evaluate_poker_hand, Card:is_suit), so those and the size are the key. Called with the
-- blind's debuffs already off.
local DETECTION_JOKERS = { "Four Fingers", "Shortcut", "Smeared Joker" }
local function deals_for(deck, size)
  size = math.min(size, #deck.sorted)
  local key = tostring(size)
  for _, name in ipairs(DETECTION_JOKERS) do key = key .. (next(find_joker(name)) and "y" or "n") end
  if deck.deals[key] then return deck.deals[key] end
  local deals = make_deals(deck.sorted, size)
  for _, d in ipairs(deals) do
    local found = evaluate_poker_hand(d.cards)
    for _, t in ipairs(ORDER) do
      local hand = found[t] and found[t][1]
      if hand and #hand > 0 then
        local played, held = split(d.cards, hand)
        local text, _, poker_hands, scoring = G.FUNCS.get_poker_hand_info(played)
        d[#d + 1] = { played = played, held = held, text = text, info = { text, poker_hands, scoring } }
      end
    end
  end
  deck.deals[key] = deals
  return deals
end

-- The board being valued: the build with the offer taken, at the start of a round, projected ahead.
local function set_board(opts, e, deck)
  local g, jokers = G.GAME, G.jokers
  g.probabilities.normal, g.dollars = e.prob, e.dollars
  jokers.config.card_limit = e.slots
  g.round_resets.hands, g.round_resets.discards = e.hands, e.discards
  if opts then
    if opts.joker then jokers.cards = W.join(jokers.cards, { opts.joker }) end
    if opts.voucher then g.used_vouchers[opts.voucher.config.center.key] = true end
    if opts.level then
      level_up_hand(nil, opts.level, true, 1)
      -- using a planet also grows Constellation (its using_consumeable effect)
      for _, c in ipairs(jokers.cards) do
        if c.ability.name == "Constellation" and not c.debuff then c.ability.x_mult = c.ability.x_mult + c.ability.extra end
      end
    end
    refresh_board()
  end
  g.current_round.hands_left, g.current_round.discards_left = e.hands, e.discards
  for _, h in pairs(g.hands) do h.played_this_round = 0 end
  -- the blind's debuffs are not the build's; an expired perishable joker stays debuffed
  for _, c in ipairs(deck) do c.debuff = false end
  for _, c in ipairs(jokers.cards) do
    c.debuff = (c.ability.perishable and (c.ability.perish_tally or 1) <= 0) and true or false
  end
  project(spam_hand())
end

-- B: the mean over the deals of the best score any poker hand in the deal makes
local function board_power(hand_size, deck)
  local jokers = G.jokers.cards
  local start = W.snap_cards(W.join(jokers, G.playing_cards))   -- scoring changes some counters; each play starts fresh
  local hands = W.snap_each(G.GAME.hands)
  local total = 0
  for _, deal in ipairs(deals_for(deck, hand_size)) do
    G.deck.cards = deal.rest
    local best = 0
    for _, p in ipairs(deal) do
      local s, _, acted = score(p.played, p.held, false, p.info)
      if s > best then best = s end
      W.restore_cards(jokers, start)
      W.restore_cards(p.played, start)
      if acted then W.restore_cards(p.held, start) end
      W.put_back(hands[p.text])
    end
    total = total + best
  end
  return total / K_DEALS
end

-- The phi value and B for the current state, or with one offer taken (opts). Changes nothing. deck: the deck as
-- build_key_base read it for this observation; read again if it isn't given.
function H.build_power_fresh(opts, deck)
  local g, cards = G.GAME, G.playing_cards
  if #cards == 0 then return 0, 0 end
  local e = effective(opts)
  deck = deck or deck_now()
  local B = W.what_if("build_power", {
    cards = W.join(cards, G.jokers.cards, G.consumeables.cards, { opts and opts.joker }),
    tables = { g.hands, g.current_round, g.round_resets, g.probabilities, g.used_vouchers },
    fields = { { G.jokers, "cards" }, { G.jokers.config, "card_limit" }, { G.hand.config, "card_limit" },
               { G.hand, "cards" }, { G.deck, "cards" } },
  }, function()
    set_board(opts, e, cards)
    return board_power(e.hs, deck)
  end)
  local t8 = get_blind_amount(8) * 2 * g.starting_params.ante_scaling
  return (W.clamped_log2(math.max(e.hands, 1) * B / t8, -10, 2) + 10) / 4, B
end

-- cached by everything it reads (most recent first; joker drags come back to earlier orders)
function H.build_power(opts, base, deck)
  if not base then base, deck = H.build_key_base() end
  local key = H.build_key(opts, base)
  local C = H._phi_cache or {}
  H._phi_cache = C
  for i, en in ipairs(C) do
    if en.key == key then
      if i > 1 then table.remove(C, i); table.insert(C, 1, en) end
      return en.phi, en.B
    end
  end
  local phi, B = H.build_power_fresh(opts, deck)
  table.insert(C, 1, { key = key, phi = phi, B = B })
  C[33] = nil
  return phi, B
end
