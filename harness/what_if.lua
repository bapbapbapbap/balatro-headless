-- The template for a what-if: borrow the game's state, try something on it, put everything back.
--
--   W.what_if(name, borrow, fn)   runs fn on the live game and returns its results (up to two). Whatever fn did to
--                                 what was borrowed is undone, whether fn returned or failed.
--     borrow.cards    cards whose ability, debuff, lucky_trigger and sell_cost fn may change
--     borrow.tables   plain tables fn may change, put back in place (G.GAME.hands, ...)
--     borrow.fields   {table, key} pairs fn may reassign (G.hand's cards, ...)
--   Borrowed every time: G.GAME's own plain values, the functions that only show things (STUBS), chance, and the
--   event queue. So no what-if draws from the game's random streams, queues an event, or moves the run on.
--
-- Two rules that a hand-written copy of this broke in v7xs-noent's round 28 (docs/hypotheses-v7.md, 2026-12-16):
--   1. State goes back through references taken at the start, never through the global G.
--   2. The first error is the one reported, with its own stack trace.
-- If G is gone when fn is done, it is put back and the what-if fails with what can be read of the cause.
local W = {}

local NOOP = function() end
local STUBS = { "update_hand_text", "card_eval_status_text", "juice_card", "delay", "highlight_card",
                "play_sound", "attention_text", "check_for_unlock", "ease_dollars", "set_hand_usage",
                "discover_card" }

-- ---------------------------------------------------------------- plain tables: copy, and put back in place
-- Objects (tables with a metatable) are kept as references, never walked.
local function copy(t, depth)
  local c = {}
  for k, v in pairs(t) do
    if type(v) == "table" and getmetatable(v) == nil and (depth or 0) < 8 then c[k] = copy(v, (depth or 0) + 1)
    else c[k] = v end
  end
  return c
end

local function restore(t, s, depth)
  for k in pairs(t) do if s[k] == nil then t[k] = nil end end
  for k, v in pairs(s) do
    local cur = t[k]
    if type(v) == "table" and getmetatable(v) == nil and type(cur) == "table" and getmetatable(cur) == nil
        and (depth or 0) < 8 then
      restore(cur, v, (depth or 0) + 1)
    else
      t[k] = v
    end
  end
end
W.copy, W.restore = copy, restore

-- ---------------------------------------------------------------- cards
local CARD_FIELDS = { "debuff", "lucky_trigger", "sell_cost" }

-- {card = its saved state} for every card in the list
function W.snap_cards(cards)
  local snaps = {}
  for _, c in ipairs(cards) do
    local s = { ability = copy(c.ability) }
    for _, f in ipairs(CARD_FIELDS) do s[f] = c[f] end
    snaps[c] = s
  end
  return snaps
end

local function restore_card(c, s)
  restore(c.ability, s.ability)
  for _, f in ipairs(CARD_FIELDS) do c[f] = s[f] end
end

function W.restore_cards(cards, snaps)
  for _, c in ipairs(cards) do restore_card(c, snaps[c]) end
end

-- the cards of several lists, as one list
function W.join(...)
  local out = {}
  for _, list in ipairs({ ... }) do for _, c in ipairs(list) do out[#out + 1] = c end end
  return out
end

-- ---------------------------------------------------------------- chance, at its midpoint
local function mid_random(_, lo, hi) if lo and hi then return math.floor((lo + hi) / 2) end return 0.5 end
local function mid_seed() return 0.5 end
local function first_element(t)
  local ks = {}
  for k in pairs(t) do ks[#ks + 1] = k end
  table.sort(ks, function(a, b) return tostring(a) < tostring(b) end)
  return t[ks[1]], ks[1]
end
local function counting_random()            -- Stone cards' ids: distinct, as the game's are
  local ctr = 0
  return function(lo, hi)
    ctr = ctr + 1
    if lo and hi then return lo + (ctr % (hi - lo + 1)) end
    return 0.5
  end
end

-- ---------------------------------------------------------------- when one goes wrong
local KNOWN = {}                            -- the globals there were when this file was loaded
for k in pairs(_G) do KNOWN[#KNOWN + 1] = k end

local function first_error(e)
  return { text = tostring(e), trace = debug.traceback("", 2), no_G = G == nil }
end

local function error_text(e)                -- e: first_error's table, or bare text if the handler itself couldn't run
  if type(e) ~= "table" then return tostring(e) end
  return e.text .. (e.no_G and " [the global G was already nil here]" or "") .. e.trace
end

-- Read before G is put back. Walking the table and looking a key up are different paths through it: a key the walk
-- finds and a lookup doesn't is a broken hash chain; one that neither finds was set to nil.
local function lost_G(name, ok, e)
  local stored = "no longer in the table of globals"
  for k, v in next, _G do
    if k == "G" then stored = "still in the table of globals as " .. tostring(v) .. ", but a lookup gives " .. tostring(G) end
  end
  local missing = {}
  for _, k in ipairs(KNOWN) do if k ~= "G" and rawget(_G, k) == nil then missing[#missing + 1] = tostring(k) end end
  table.sort(missing)
  return name .. ": the global G was lost during a what-if: it is " .. stored
    .. "; other globals missing: " .. (missing[1] and table.concat(missing, ", ") or "none")
    .. "; what-ifs so far: " .. W.count .. "; JIT on: " .. tostring(jit and jit.status())
    .. "; Lua memory: " .. math.floor(collectgarbage("count")) .. " KB"
    .. "; first error: " .. (ok and "none, the what-if itself finished" or error_text(e))
end

-- ---------------------------------------------------------------- the template
W.count = 0

function W.what_if(name, borrow, fn)
  local game, run, manager = G, G.GAME, G.E_MANAGER
  W.count = W.count + 1
  -- take note of everything before changing anything
  local snaps = W.snap_cards(borrow.cards)
  local tables, fields, scalars, shown = {}, {}, {}, {}
  for i, t in ipairs(borrow.tables) do tables[i] = copy(t) end
  for i, f in ipairs(borrow.fields) do fields[i] = f[1][f[2]] end
  for k, v in pairs(run) do if type(v) ~= "table" then scalars[k] = v end end
  local pr, ps, pe, mr, add_event = pseudorandom, pseudoseed, pseudorandom_element, math.random, manager.add_event

  for _, k in ipairs(STUBS) do shown[k] = _G[k]; _G[k] = NOOP end
  pseudorandom, pseudoseed, pseudorandom_element, math.random = mid_random, mid_seed, first_element, counting_random()
  manager.add_event = NOOP

  local ok, a, b = xpcall(fn, first_error)

  manager.add_event = add_event
  pseudorandom, pseudoseed, pseudorandom_element, math.random = pr, ps, pe, mr
  for _, k in ipairs(STUBS) do _G[k] = shown[k] end
  for i, f in ipairs(borrow.fields) do f[1][f[2]] = fields[i] end
  W.restore_cards(borrow.cards, snaps)
  for i, t in ipairs(borrow.tables) do restore(t, tables[i]) end
  for k, v in pairs(scalars) do run[k] = v end
  for k, v in pairs(run) do if type(v) ~= "table" and scalars[k] == nil then run[k] = nil end end

  if G ~= game then
    local report = lost_G(name, ok, a)
    G = game
    error(report, 0)
  end
  if not ok then error(name .. ": " .. error_text(a), 0) end
  return a, b
end

return W
