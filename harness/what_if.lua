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

-- ---------------------------------------------------------------- plain tables: note down, and put back in place
-- A snapshot is flat: every table inside t with how many keys it had, and every key with its value, in one list each.
-- Putting back writes what differs, then drops any key that was added. A nested table that was swapped for another comes
-- back as itself. Objects (tables with a metatable) are kept as references, never walked.
local function note(s, t, depth)
  local first = #s.key + 1
  for k, v in pairs(t) do
    local n = #s.key + 1
    s.of[n], s.key[n], s.val[n] = t, k, v
  end
  local last = #s.key
  local i = #s.tab + 1
  s.tab[i], s.size[i], s.first[i] = t, last - first + 1, first
  if depth < 8 then
    for n = first, last do
      local v = s.val[n]
      if type(v) == "table" and getmetatable(v) == nil then note(s, v, depth + 1) end
    end
  end
  return s
end

function W.snap(t) return note({ of = {}, key = {}, val = {}, tab = {}, size = {}, first = {} }, t, 0) end

-- a snapshot for each table in t, by its key
function W.snap_each(t)
  local out = {}
  for k, v in pairs(t) do out[k] = W.snap(v) end
  return out
end

local function drop_added(s, i)
  local t, had = s.tab[i], {}
  for n = s.first[i], s.first[i] + s.size[i] - 1 do had[s.key[n]] = true end
  for k in pairs(t) do if not had[k] then t[k] = nil end end
end

local function put_back(s)
  local of, key, val = s.of, s.key, s.val
  for n = 1, #key do
    local t, k, v = of[n], key[n], val[n]
    if t[k] ~= v then t[k] = v end
  end
  local tab, size = s.tab, s.size
  for i = 1, #tab do
    local n = 0
    for _ in pairs(tab[i]) do n = n + 1 end
    if n ~= size[i] then drop_added(s, i) end
  end
end
W.put_back = put_back

-- ---------------------------------------------------------------- cards
-- {card = its saved state} for every card in the list
function W.snap_cards(cards)
  local snaps = {}
  for _, c in ipairs(cards) do
    snaps[c] = { ability = W.snap(c.ability), debuff = c.debuff, lucky_trigger = c.lucky_trigger, sell_cost = c.sell_cost }
  end
  return snaps
end

function W.restore_cards(cards, snaps)
  for i = 1, #cards do
    local c = cards[i]
    local s = snaps[c]
    put_back(s.ability)
    c.debuff, c.lucky_trigger, c.sell_cost = s.debuff, s.lucky_trigger, s.sell_cost
  end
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
  for i, t in ipairs(borrow.tables) do tables[i] = W.snap(t) end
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
  for i = 1, #tables do put_back(tables[i]) end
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
