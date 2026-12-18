-- The unlock search's reads of the game (docs/hypotheses-v7.md, 2026-12-18 10:15 sections; train/unlock_search.py). Read only:
-- nothing here changes the game.
local H = ...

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

-- Part 2, the feat check: "<action index> <joker key>" for every offered play or discard that the game's check says unlocks a
-- card, one a line ("" when none). The action list is the one last encoded (H.encode), so indices match the observation.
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

-- Part 3: what the game's state is worth for unlocks right now, without the jokers unlocked so far (the rehearsal counts those
-- itself): for every joker still locked, its progress (boot.lua H.unlock_progress). alive = false: the run is over, so only the
-- progress the profile keeps counts (the discovery count, 'discover_amount'); the rest is read off this run.
function H.unlock_worth(alive)
  local w = 0
  for k, p in pairs(H.unlock_progress()) do
    local u = G.P_CENTERS[k].unlock_condition
    if alive or (u and u.type == 'discover_amount') then w = w + p end
  end
  return w
end

function H.ante_now() return G.GAME and G.GAME.round_resets and G.GAME.round_resets.ante or 0 end

-- The consumable slot of each offered use of a held Tarot card, by action index: "<index> <slot>" lines.
function H.tarot_uses()
  local out = {}
  for i, a in ipairs(H._encoded_actions or {}) do
    if a.type == "use_consumable" then
      local c = G.consumeables.cards[a.i]
      if c and c.ability.set == "Tarot" then out[#out + 1] = i .. " " .. a.i end
    end
  end
  return table.concat(out, "\n")
end

-- A key for "this decision point": the state, the round and the hand as it is. Tarot uses are screened once per key.
function H.decision_key()
  local g = G.GAME
  return table.concat({ H.state_name(), g.round or 0, g.round_resets.ante or 0, g.current_round.hands_played or 0,
                        g.current_round.discards_used or 0, #G.consumeables.cards, #(G.hand and G.hand.cards or {}) }, ":")
end

-- Part 4: the ante 8 Boss Blind of a run, being played (not won yet).
function H.in_last_boss()
  local g = G.GAME
  return G.STATE == G.STATES.SELECTING_HAND and g.blind and g.blind.boss and g.round_resets.ante == 8 and not g.won and true or false
end
