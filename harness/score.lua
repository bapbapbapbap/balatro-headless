-- What a play scores: the steps of the game's own G.FUNCS.evaluate_play, calling the game's own scoring functions.
-- For use inside a what-if (what_if.lua), which stubs chance, events and everything that only shows something.
--
--   score(cards, held, live, info) -> chips * mult, the hand's name, whether the held cards acted
--     cards   the played cards, in the order they score
--     held    the rest of the hand
--     live    a play against the blind being fought (play values): the jokers' before step runs and the blind's own
--             changes (The Flint) apply. Without it (phi_build) both are left out, by phi_build's definition.
--     info    G.FUNCS.get_poker_hand_info(cards) as { text, poker hands, scoring cards }, if the caller has it
-- Left out always: DNA's copy (it creates a card and doesn't change this play's score), destruction, dollars.
-- Which card a play turned its cards into, G.GAME.used_jokers and the dollar buffer are put back here. The caller puts
-- back the rest of what a play can touch: the abilities of the jokers, the played cards and (if they acted) the held
-- ones, and the level and counts of the hand played. Nothing else is written while scoring (read from card.lua).
local H = ...

local HELD_JOKERS = { ["Baron"] = true, ["Raised Fist"] = true, ["Shoot the Moon"] = true }

-- The cards that score, in the deal's order (the game sorts by screen position): the hand's own cards, every card
-- with Splash, and Stone cards.
local function scoring_cards(cards, hand)
  local out, pos = {}, {}
  for i, c in ipairs(hand) do out[i] = c end
  local splash = next(find_joker("Splash"))
  for i, c in ipairs(cards) do
    pos[c] = i
    local inside = false
    for _, s in ipairs(out) do if s == c then inside = true end end
    if not inside and (splash or c.ability.effect == "Stone Card") then out[#out + 1] = c end
  end
  table.sort(out, function(a, b) return pos[a] < pos[b] end)
  return out
end

-- Only the before step calls set_ability (Vampire, Midas Mask), which changes a card's center, gives it a new ability
-- table and marks G.GAME.used_jokers. Money a card pays while scoring goes to G.GAME.dollar_buffer (Bull and Bootstraps
-- read it), which the game clears by an event; events are stubbed in a what-if, so it is put back too: one play's money
-- never reaches another play.
local function before_play(cards)
  local s = { used = {} }
  for i, c in ipairs(cards) do
    s[i] = { c.config.center, c.config.center_key, c.sticker_run, c.label, c.base_cost, c.ability, c.vampired }
  end
  for k, v in pairs(G.GAME.used_jokers) do s.used[k] = v end
  return s
end

local function undo_play(cards, s)
  for i, c in ipairs(cards) do
    local u = s[i]
    c.config.center, c.config.center_key, c.sticker_run, c.label, c.base_cost, c.ability, c.vampired =
      u[1], u[2], u[3], u[4], u[5], u[6], u[7]
  end
  local used = G.GAME.used_jokers
  for k in pairs(used) do if s.used[k] == nil then used[k] = nil end end
  for k, v in pairs(s.used) do used[k] = v end
end

-- The jokers' before step, as evaluate_play runs it before reading the hand's chips and mult: Spare Trousers, Square,
-- Runner, Ride the Bus, Obelisk, Green Joker grow or reset; Vampire strips the scoring cards' enhancements; Midas
-- Mask makes scoring faces Gold; To Do List pays; Space Joker levels by chance.
local function jokers_before(text, with)
  local round = G.GAME.current_round
  local hands_played = round.hands_played
  if next(find_joker("DNA")) then round.hands_played = math.max(1, hands_played or 0) end
  for _, j in ipairs(G.jokers.cards) do
    local ef = eval_card(j, with({ cardarea = G.jokers, before = true }))
    if ef.jokers and ef.jokers.level_up then level_up_hand(j, text, true) end
  end
  round.hands_played = hands_played
end

-- the scoring cards, left to right, each with its retriggers
local function score_played(cards, scoring, text, poker_hands, with, chips, mult)
  local jokers = G.jokers.cards
  for _, card in ipairs(scoring) do
    if not card.debuff then
      local times = 1
      local ev = eval_card(card, with({ repetition_only = true, cardarea = G.play, repetition = true }))
      if next(ev) then times = times + ev.seals.repetitions end
      for _, j in ipairs(jokers) do
        local e2 = eval_card(j, with({ cardarea = G.play, other_card = card, repetition = true }))
        if next(e2) and e2.jokers then times = times + e2.jokers.repetitions end
      end
      for _ = 1, times do
        local effects = { eval_card(card, { cardarea = G.play, full_hand = cards, scoring_hand = scoring, poker_hand = text }) }
        for _, j in ipairs(jokers) do
          local e3 = j:calculate_joker(with({ cardarea = G.play, other_card = card, individual = true }))
          if e3 then effects[#effects + 1] = e3 end
        end
        card.lucky_trigger = nil
        for _, ef in ipairs(effects) do
          if ef.chips then chips = mod_chips(chips + ef.chips) end
          if ef.mult then mult = mod_mult(mult + ef.mult) end
          if ef.extra then
            if ef.extra.mult_mod then mult = mod_mult(mult + ef.extra.mult_mod) end
            if ef.extra.chip_mod then chips = mod_chips(chips + ef.extra.chip_mod) end
            if ef.extra.swap then mult, chips = mod_mult(chips), mod_chips(mult) end
          end
          if ef.x_mult then mult = mod_mult(mult * ef.x_mult) end
          if ef.edition then
            chips = mod_chips(chips + (ef.edition.chip_mod or 0))
            mult = mult + (ef.edition.mult_mod or 0)
            mult = mod_mult(mult * (ef.edition.x_mult_mod or 1))
          end
        end
      end
    end
  end
  return chips, mult
end

-- Only Baron, Raised Fist and Shoot the Moon (and Reserved Parking, dollars) act on held cards, and a held card
-- scores only by its own held mult (Steel); with neither there, the game's loop changes nothing and is skipped.
local function held_acts(held)
  for _, j in ipairs(G.jokers.cards) do if HELD_JOKERS[j.ability.name] and not j.debuff then return true end end
  for _, c in ipairs(held) do
    if (c.ability.h_mult or 0) > 0 or (c.ability.h_x_mult or 0) > 0 then return true end
  end
  return false
end

-- the cards held in hand, each with its retriggers (found on its first pass, as the game does)
local function score_held(held, with, mult)
  local jokers = G.jokers.cards
  for _, hc in ipairs(held) do
    local times, pass = 1, 1
    while pass <= times do
      local effects = { eval_card(hc, with({ cardarea = G.hand })) }
      for _, j in ipairs(jokers) do
        local e3 = j:calculate_joker(with({ cardarea = G.hand, other_card = hc, individual = true }))
        if e3 then effects[#effects + 1] = e3 end
      end
      if pass == 1 then
        local ev = eval_card(hc, with({ repetition_only = true, cardarea = G.hand, repetition = true, card_effects = effects }))
        if next(ev) and (next(effects[1]) or #effects > 1) then times = times + ev.seals.repetitions end
        for _, j in ipairs(jokers) do
          local e2 = eval_card(j, with({ cardarea = G.hand, other_card = hc, repetition = true, card_effects = effects }))
          if next(e2) then times = times + e2.jokers.repetitions end
        end
      end
      for _, ef in ipairs(effects) do
        if ef.h_mult then mult = mod_mult(mult + ef.h_mult) end
        if ef.x_mult then mult = mod_mult(mult * ef.x_mult) end
      end
      pass = pass + 1
    end
  end
  return mult
end

-- a joker's effect on the running score
local function add(ef, chips, mult)
  if ef then
    if ef.mult_mod then mult = mod_mult(mult + ef.mult_mod) end
    if ef.chip_mod then chips = mod_chips(chips + ef.chip_mod) end
    if ef.Xmult_mod then mult = mod_mult(mult * ef.Xmult_mod) end
  end
  return chips, mult
end

-- jokers, then consumables: edition, main effect, joker-on-joker, x-mult edition
local function score_jokers(with, chips, mult)
  for _, area in ipairs({ G.jokers, G.consumeables }) do
    for _, c in ipairs(area.cards) do
      local ed = eval_card(c, with({ cardarea = G.jokers, edition = true })).jokers
      if ed then
        if ed.chip_mod then chips = mod_chips(chips + ed.chip_mod) end
        if ed.mult_mod then mult = mod_mult(mult + ed.mult_mod) end
      end
      chips, mult = add(eval_card(c, with({ cardarea = G.jokers, joker_main = true })).jokers, chips, mult)
      for _, j in ipairs(G.jokers.cards) do chips, mult = add(j:calculate_joker(with({ other_joker = c })), chips, mult) end
      if ed and ed.x_mult_mod then mult = mod_mult(mult * ed.x_mult_mod) end
    end
  end
  return chips, mult
end

local function score(cards, held, live, info)
  local text, _, poker_hands, hand_cards
  if info then text, poker_hands, hand_cards = info[1], info[2], info[3]
  else text, _, poker_hands, hand_cards = G.FUNCS.get_poker_hand_info(cards) end
  local scoring = scoring_cards(cards, hand_cards)
  local function with(t)                    -- the context every step shares, plus the step's own
    t.full_hand, t.scoring_hand, t.scoring_name, t.poker_hands = cards, scoring, text, poker_hands
    return t
  end
  local dollar_buffer = G.GAME.dollar_buffer
  local undo = nil
  if live or H._phi_before then             -- _phi_before: measurement only (analysis/before_phi.py)
    undo = before_play(cards)
    jokers_before(text, with)
  end
  local hand = G.GAME.hands[text]
  local mult, chips = mod_mult(hand.mult), mod_chips(hand.chips)
  if live then mult, chips = G.GAME.blind:modify_hand(cards, poker_hands, text, mult, chips) end
  chips, mult = score_played(cards, scoring, text, poker_hands, with, chips, mult)
  -- G.hand.cards is the held cards from here through the jokers: in the game the played cards are in G.play by then,
  -- and Blackboard's joker_main reads G.hand.cards (issue #138)
  local in_hand = G.hand.cards
  G.hand.cards = held
  local acted = held_acts(held)
  if acted then mult = score_held(held, with, mult) end
  chips, mult = score_jokers(with, chips, mult)
  local back_chips, back_mult = G.GAME.selected_back:trigger_effect({ context = "final_scoring_step", chips = chips, mult = mult })
  mult, chips = mod_mult(back_mult or mult), mod_chips(back_chips or chips)
  G.hand.cards = in_hand
  G.GAME.dollar_buffer = dollar_buffer
  if undo then undo_play(cards, undo) end
  local s = chips * mult
  if s ~= s or s < 0 then s = 0 end
  return s, text, acted
end

return score
