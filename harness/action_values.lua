-- One value (or flag) per legal move, as text Python splits back into a column: what the policy sees beside each
-- action row, and the eval-only filters. Every one is the same template, per_action: a function of the move, run over
-- the list H.encode() last wrote (H._encoded_actions). Numbers are integers x 10000.
--
--   H.offer_values()   phi_build's change from taking an offer            (model v4; train/sim.py offer_values)
--   H.play_values()    a play's score against what the blind still needs   (model v5; play_values)
--   H.survive_flags()  0 = a play that loses a round another could win     (test G; eval only, `survive`)
--   H.sticker_flags()  0 = taking a Perishable or Rental joker             (test X; eval only, `shun_stickers`)
local H, W, score = ...

local function actions() return H._encoded_actions or {} end

local function per_action(value)
  local out = {}
  for k, a in ipairs(actions()) do out[k] = value(a, k) end
  return table.concat(out, " ")
end

local function int(x) return math.floor(x * 10000 + 0.5) end        -- to the nearest 1e-4

-- log2 of a ratio, kept in [lo, hi]
function W.clamped_log2(ratio, lo, hi)
  local x = math.log(ratio) / math.log(2)
  if x ~= x then x = lo end
  if x < lo then x = lo elseif x > hi then x = hi end
  return x
end

-- The card a move takes from the shop or an open pack. Vouchers have their own area.
local AREA = { buy = "shop_jokers", buy_and_use = "shop_jokers", pick = "pack_cards", redeem = "shop_vouchers" }
local function card_taken(a)
  local area = G[AREA[a.type]]
  return area and area.cards[a.i]
end

-- ---------------------------------------------------------------- offers
-- phi_build after taking the offer minus phi_build now, for buying or picking a joker or a planet and redeeming a
-- voucher (a planet valued as used: its hand leveled, Constellation grown, even when bought into a slot to use later);
-- 0 for every other action. The offer is paid for at its price.
local function as_offer(a)
  local c = AREA[a.type] and card_taken(a)
  if not c then return nil end
  local cost = a.type == "pick" and 0 or (c.cost or 0)               -- a pack's cards are free
  local set, planet = c.ability.set, c.ability.consumeable
  if set == "Joker" then return { joker = c, cost = cost }
  elseif set == "Planet" and planet and planet.hand_type then return { level = planet.hand_type, cost = cost }
  elseif set == "Voucher" then return { voucher = c, cost = cost } end
end

function H.offer_values()
  local now, base, deck = nil, nil, nil
  return per_action(function(a)
    local offer = as_offer(a)
    if not offer then return 0 end
    if not base then base, deck = H.build_key_base() end
    now = now or H.build_power(nil, base, deck)
    return int(H.build_power(offer, base, deck) - now)
  end)
end

-- ---------------------------------------------------------------- plays
-- docs/hypotheses-v5.md (2026-11-15). S = what a play scores now, by score.lua with the blind being played (its debuffs
-- on cards as the game set them, debuff_hand with check = true, The Arm's level loss, modify_hand), the played cards in
-- the order the move leaves them (the lead dragged to the first selected slot), the rest of the hand held, the hand
-- counted as played (hands_left, the type's play counts), chance at its midpoint. Changes nothing in the game
-- (tests/v5_play_check.py).
local function play_order(a)
  local pos = {}
  for _, hi in ipairs(a.cards or {}) do pos[#pos + 1] = hi end
  table.sort(pos)
  if a.lead and a.lead ~= pos[1] then
    local t = { a.lead }
    for _, p in ipairs(pos) do if p ~= a.lead then t[#t + 1] = p end end
    pos = t
  end
  return pos
end
H.play_order = play_order

-- start, hands: the state every play starts from (snapshots); what the play touched is put back to it
local function score_play(a, in_hand, start, hands)
  local g, blind = G.GAME, G.GAME.blind
  local cards, held, sel = {}, {}, {}
  for _, p in ipairs(play_order(a)) do
    local c = in_hand[p]
    cards[#cards + 1] = c
    sel[c] = true
  end
  for _, c in ipairs(in_hand) do if not sel[c] then held[#held + 1] = c end end
  -- H.encode detected this hand already, for the same cards in the same order unless a lead is dragged to the front
  local info = (not a.lead or a.lead == a.cards[1]) and a.info
  if not info then
    local text, _, poker_hands, scoring = G.FUNCS.get_poker_hand_info(cards)
    info = { text, poker_hands, scoring }
  end
  local text, poker_hands = info[1], info[2]
  local hand = g.hands[text]
  hand.played, hand.played_this_round = hand.played + 1, hand.played_this_round + 1
  g.last_hand_played = text
  local s, _, acted = 0
  if not blind:debuff_hand(cards, poker_hands, text, true) then
    if blind.name == "The Arm" and not blind.disabled and hand.level > 1 then level_up_hand(nil, text, true, -1) end
    s, _, acted = score(cards, held, true, info)
    W.restore_cards(G.jokers.cards, start)
    W.restore_cards(cards, start)
    if acted then W.restore_cards(held, start) end
  end
  W.put_back(hands[text])
  return s
end

-- {index of a play in the action list = its S}
function H.play_scores()
  local acts, S, any = actions(), {}, false
  for _, a in ipairs(acts) do if a.type == "play" then any = true end end
  if not any or not (G.hand and G.hand.cards and G.GAME.blind) then return S end
  local g, blind, in_hand = G.GAME, G.GAME.blind, G.hand.cards
  local cards = W.join(in_hand, G.jokers.cards, G.consumeables.cards)
  W.what_if("play_scores", {
    cards = cards,
    tables = { g.hands, g.current_round },
    fields = { { G.hand, "cards" }, { blind, "triggered" } },
  }, function()
    -- as the game has it when it scores: the hand already counted (play_cards_from_highlighted's
    -- ease_hands_played(-1): Acrobat), the hand type's play counts raised (evaluate_play: Card Sharp, Supernova)
    local start, hands, triggered = W.snap_cards(cards), W.snap_each(g.hands), blind.triggered
    g.current_round.hands_left = g.current_round.hands_left - 1
    for k, a in ipairs(acts) do
      if a.type == "play" then
        S[k] = score_play(a, in_hand, start, hands)
        blind.triggered = triggered
        G.hand.cards = in_hand
      end
    end
  end)
  return S
end

-- chips the blind still needs
local function still_needed()
  local b = G.GAME.blind
  return b and math.max((b.chips or 0) - (G.GAME.chips or 0), 0) or 0
end

-- Two numbers per move, N = chips still needed: clamp(log2((S + 1) / (N + 1)), -12, 3) / 4, and 1 if S >= N. Every move
-- that isn't a play: 0 0.
function H.play_values()
  local S, need = H.play_scores(), still_needed()
  return per_action(function(_, k)
    local s = S[k]
    if not s then return "0 0" end
    return int(W.clamped_log2((s + 1) / (need + 1), -12, 3) / 4) .. (s >= need and " 10000" or " 0")
  end)
end

-- ---------------------------------------------------------------- eval-only filters at move choice, off by default
-- Test G (docs/hypotheses-v6.md, 2026-11-21 23:42 section): the game's rule that a run ends when a blind is not beaten.
-- "0" = a play that leaves the round unwinnable (its score + best * (hands left - 1) < chips still needed) while some
-- other play keeps it winnable; "1" otherwise (every non-play, and every play when none is safe).
function H.survive_flags()
  local S, need = H.play_scores(), still_needed()
  local n = #actions()
  local hands_left = (G.GAME.current_round and G.GAME.current_round.hands_left) or 1
  local best = 0
  for k = 1, n do if S[k] and S[k] > best then best = S[k] end end
  local function safe(k) return S[k] + best * math.max(hands_left - 1, 0) >= need end
  local any_safe = false
  for k = 1, n do if S[k] and safe(k) then any_safe = true end end
  return per_action(function(_, k) return (S[k] and any_safe and not safe(k)) and "0" or "1" end)
end

-- Test X (docs/hypotheses-v6.md, 2026-11-22 19:15 section): keep the student off jokers carrying a Perishable or Rental
-- sticker. "0" = buying (buy, buy_and_use) or picking (pack) such a joker; "1" otherwise. Eternal is not flagged.
function H.sticker_flags()
  return per_action(function(a)
    local c = AREA[a.type] and a.type ~= "redeem" and card_taken(a)
    local ab = c and c.ability
    return (ab and (ab.perishable or ab.rental)) and "0" or "1"
  end)
end
