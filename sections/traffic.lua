-- M1 unbroken: traffic for the game's own "Spawn traffic" button.
-- Gives the game both carriageways as its road network (this level has no road objects), places cars only where the ground is solid,
-- keeps them going when the map changes its centre, and mixes in trucks with trailers. Nothing outside this level is changed.
local M = {}

local TRUCKS = 3                       -- every third vehicle is a truck
local NEAR, FAR = 170, 430             -- metres from the player where cars appear
local LOST = 560                       -- further away than this a car is brought back (the ground is solid for about 600 m)
local KMH = 1 / 3.6

local TRACTORS = {
  { 'us_semi', 't83_sleeper' }, { 'percheron', 's310_fifthwheel_m', true }, { 'us_semi', 'tc83_longhaul' },
  { 'percheron', 'l370_4x2_fifthwheel_A', true }, { 'us_semi', 't83_longhaul' }, { 'us_semi', 'tc83_ext' },
}
local RIGIDS = { { 'md_series', 'md_60_cargobox' }, { 'percheron', 's310_4x2_box_A' }, { 'us_semi', 'tc83s_tanker' }, { 'md_series', 'md_60_flatbed' }, { 'us_semi', 'tc82s_cargobox' } }
local HEAVY = { us_semi = true, percheron = true, md_series = true, citybus = true }
local TRAILERS = { { 'dryvan', '53ft' }, { 'tanker', 'petroleum_3' }, { 'dryvan', '48ft' }, { 'flatbed', '48ft_wood' }, { 'tanker', 'milk_3' } }
local CARS = { 'covet_base', 'van_cargobox', 'pickup_d45', 'covet_base' }   -- only if the game finds no cars itself
local EURO = { { 'eu_trailers', 'box3a' }, { 'eu_trailers', 'flatbed3a_container_40ft' } }

local on, lanes, frame, dirty, ready
local clock = 0
local wraps, trailers, queue, checks, kicks, calls = {}, {}, {}, {}, {}, {}
local seen = 0
local gears = {}
local drivers, spots = {}, {}          -- what each car is like and where it drives now

local function object(id) if getObjectByID then return getObjectByID(id) end return be:getObjectByID(id) end
local function state() return gameplay_traffic and gameplay_traffic.getState() or 'off' end
local function busy() return state() ~= 'off' or (gameplay_traffic and #gameplay_traffic.getTrafficList() > 0) end

-- ---------------------------------------------------------------- road network

local function name(f, side, i) return string.format('m1_%d_%s_%d', f, side, i) end

-- The game empties the table it was given before, so every call makes a new one.
local function network(f)
  local nodes = {}
  for _, side in ipairs({ 'nb', 'sb' }) do
    local list = lanes[side]
    for i, p in ipairs(list) do nodes[name(f, side, i)] = { pos = vec3(p[1], p[2], p[3]), radius = p[4] * 1.75, links = {} } end
    for i = 1, #list - 1 do
      local a, b = name(f, side, i), name(f, side, i + 1)
      local p, q = list[i], list[i + 1]
      nodes[b].links[a] = {
        inNode = a, outNode = b, inPos = vec3(p[1], p[2], p[3]), outPos = vec3(q[1], q[2], q[3]), inRadius = p[4] * 1.75, outRadius = q[4] * 1.75,
        drivability = 1, oneWay = true, lanes = string.rep('+', math.min(p[4], q[4])), speedLimit = p[5] * KMH, hiddenInNavi = true,
      }
    end
  end
  return nodes
end

local function load(f)
  if frame ~= f or not lanes then
    lanes = jsonReadFile('/levels/m1_unbroken/traffic/' .. f .. '.json')
    for _, side in ipairs({ 'nb', 'sb' }) do                            -- metres along the carriageway
      local s, q = 0, nil
      for _, p in ipairs(lanes[side]) do
        if q then s = s + math.sqrt((p[1] - q[1]) ^ 2 + (p[2] - q[2]) ^ 2) end
        p.s, q = s, p
      end
    end
    spots = {}
    frame = f
    dirty = true
  end
end

local function apply()
  if not lanes or not map or not map.reset then return end
  dirty = false
  local t = hptimer()
  map.reset(network(frame))
  for _, v in ipairs(getAllVehicles()) do map.request(v:getID(), -1) end
  if state() == 'on' and gameplay_traffic.onTrafficStarted then gameplay_traffic.onTrafficStarted() end   -- it keeps its own pointer to the network
  M.cost = t:stop()
  M.resets = (M.resets or 0) + 1
  log('I', 'm1_traffic', string.format('road network of section %d: %d + %d points, %.0f ms', frame, #lanes.nb, #lanes.sb, M.cost))
end

function M.onNavgraphReloaded()        -- the game has built its own, empty network: put ours back in the next frame
  if not on then return end
  ready = true
  local m = map.getMap and map.getMap()
  if not (frame and m and m.nodes and m.nodes[name(frame, 'nb', 1)]) then dirty = true end
end

-- ---------------------------------------------------------------- places on the road

-- Nearest point of a carriageway: index of the piece, metres along it, distance
local function nearest(side, x, y)
  local list, best, bd = lanes[side], 1, math.huge
  for i = 1, #list do
    local p = list[i]
    local d = (p[1] - x) ^ 2 + (p[2] - y) ^ 2
    if d < bd then best, bd = i, d end
  end
  local bi, bt, be2 = best, 0, math.huge
  for i = math.max(1, best - 1), math.min(#list - 1, best) do
    local p, q = list[i], list[i + 1]
    local dx, dy = q[1] - p[1], q[2] - p[2]
    local l2 = dx * dx + dy * dy
    local t = math.max(0, math.min(1, ((x - p[1]) * dx + (y - p[2]) * dy) / l2))
    local d = (p[1] + dx * t - x) ^ 2 + (p[2] + dy * t - y) ^ 2
    if d < be2 then bi, bt, be2 = i, t * math.sqrt(l2), d end
  end
  return bi, bt, math.sqrt(be2)
end

-- The place so many metres further along (or back, if negative), in the middle of the carriageway
local function along(side, i, t, metres)
  local list = lanes[side]
  t = t + metres
  while true do
    if i < 1 or i >= #list then return nil end
    local p, q = list[i], list[i + 1]
    local l = math.sqrt((q[1] - p[1]) ^ 2 + (q[2] - p[2]) ^ 2)
    if t < 0 then
      i = i - 1
      if i < 1 then return nil end
      t = t + math.sqrt((list[i + 1][1] - list[i][1]) ^ 2 + (list[i + 1][2] - list[i][2]) ^ 2)
    elseif t > l then t, i = t - l, i + 1
    else
      local k = t / l
      local dz = q[3] - p[3]
      local n = math.sqrt(l * l + dz * dz)
      return { x = p[1] + (q[1] - p[1]) * k, y = p[2] + (q[2] - p[2]) * k, z = p[3] + dz * k, dx = (q[1] - p[1]) / n, dy = (q[2] - p[2]) / n, dz = dz / n, i = i, lanes = math.min(p[4], q[4]), side = side }
    end
  end
end

-- Height of the solid road at a place, or nil where the ground is not solid
local function ground(x, y, z)
  local d = castRayStatic(vec3(x, y, z + 3), vec3(0, 0, -1), 8)
  if d and d > 0.5 and d < 6 then return z + 3 - d end
end

local function others()
  local r = {}
  for _, v in ipairs(getAllVehicles()) do if v:getActive() then local p, s = v:getPosition(), v:getVelocity(); r[#r + 1] = { p.x, p.y, s.x, s.y } end end
  for _, r2 in ipairs(M.recent or {}) do r[#r + 1] = r2 end
  return r
end

local function room(list, x, y)        -- metres to the next car
  local d = math.huge
  for _, p in ipairs(list) do d = math.min(d, (p[1] - x) ^ 2 + (p[2] - y) ^ 2) end
  return math.sqrt(d)
end

-- How free a place in a lane is, as metres to spare: negative means too close. Somebody coming up behind needs time to brake,
-- because a new car stands there for a second and a truck gets its trailer behind it.
local function spareRoom(list, x, y, dx, dy)
  local d = 300
  for _, p in ipairs(list) do
    local rx, ry = p[1] - x, p[2] - y
    local f, side = rx * dx + ry * dy, math.abs(rx * dy - ry * dx)
    if side < 2.7 then
      local v = (p[3] or 0) * dx + (p[4] or 0) * dy
      if f >= 0 then d = math.min(d, f - 32) else d = math.min(d, -f - 45 - 2 * math.max(0, v)) end
    elseif side < 5 then d = math.min(d, math.abs(f) - 22) end
  end
  return d
end

local function hidden(x, y, z)
  local c = core_camera.getPosition()
  local dx, dy, dz = x - c.x, y - c.y, z + 1.5 - c.z
  local l = math.sqrt(dx * dx + dy * dy + dz * dz)
  if l < 5 then return false end
  return castRayStatic(vec3(c.x, c.y, c.z), vec3(dx / l, dy / l, dz / l), l) < l - 3
end

local function me()                    -- the player: place, carriageway, sense of travel on it, speed
  local veh = getPlayerVehicle(0)
  if not veh then return end
  local p, v, d = veh:getPosition(), veh:getVelocity(), veh:getDirectionVector()
  local i1, t1, d1 = nearest('nb', p.x, p.y)
  local i2, t2, d2 = nearest('sb', p.x, p.y)
  local own = d1 <= d2 and 'nb' or 'sb'
  local r = { pos = p, speed = math.min(v:length(), 90), own = own, nb = { i1, t1 }, sb = { i2, t2 }, away = math.min(d1, d2) }
  local q = along(own, r[own][1], r[own][2], 0)
  r.with = not q or (q.dx * d.x + q.dy * d.y) >= 0      -- false: driving against the traffic
  return r
end

local function other(side) return side == 'nb' and 'sb' or 'nb' end

-- Which carriageway needs a car most: a little more than half on the player's side
local function pick(p)
  local n = { nb = 0, sb = 0 }
  for _, id in ipairs(gameplay_traffic.getTrafficList()) do
    local v = object(id)
    if v and v:getActive() then
      local q = v:getPosition()
      if math.abs(q.x - p.pos.x) < LOST and math.abs(q.y - p.pos.y) < LOST then
        local _, _, a = nearest('nb', q.x, q.y)
        local _, _, b = nearest('sb', q.x, q.y)
        local s = a <= b and 'nb' or 'sb'
        n[s] = n[s] + 1
      end
    end
  end
  return n[p.own] * 0.45 <= n[other(p.own)] * 0.55 and p.own or other(p.own)
end

-- A free, solid and if possible unseen place in a lane, 170 to 430 m from the player (up to 530 m if it is crowded)
local function place()
  local p = lanes and me()
  if not p then return end
  local first, cars = pick(p), others()
  local best, score, spare, most
  for try = 1, 70 do
    local side = try <= 24 and first or try <= 40 and other(first) or math.random() < 0.5 and first or other(first)
    local metres = NEAR + ((try > 40 and 530 or FAR) - NEAR) * math.random()
    if side == p.own then
      local ahead = p.speed > 12 or math.random() < 0.3                 -- behind a moving player a new car would never catch up
      if try > 55 then ahead = math.random() < 0.5 end
      if ahead ~= p.with then metres = -metres end
    elseif p.with or p.speed < 12 then metres = -metres end             -- the other side: cars come towards the player
    local q = along(side, p[side][1], p[side][2], metres)
    if q then
      local h = math.sqrt(q.dx ^ 2 + q.dy ^ 2)
      q.lane = math.random() < 0.65 and 1 or math.random(1, q.lanes)    -- keep left
      local lat = (q.lane - (q.lanes + 1) / 2) * 3.5
      q.lx, q.ly = q.x + q.dy / h * lat, q.y - q.dx / h * lat
      q.z = ground(q.lx, q.ly, q.z)
      if q.z and math.sqrt((q.x - p.pos.x) ^ 2 + (q.y - p.pos.y) ^ 2) > 110 then
        local free = spareRoom(cars, q.lx, q.ly, q.dx / h, q.dy / h)
        if not most or free > most then spare, most = q, free end       -- if nothing else is left
        if free >= 0 then
          local s = (side == first and 2 or 0) + math.min(free, 60) / 60 + (hidden(q.lx, q.ly, q.z) and 1.5 or math.min(1, math.abs(metres) / FAR))
          if not score or s > score then best, score = q, s end
          if s > 4.4 then break end
        end
      end
    end
    if best and try >= 40 then break end
  end
  if not best then best, calls.tight = spare, (calls.tight or 0) + 1 end
  if best then
    M.recent = M.recent or {}
    table.insert(M.recent, { best.lx, best.ly, best.dx * 15, best.dy * 15 })
    if #M.recent > 3 then table.remove(M.recent, 1) end
  end
  M.chosen = best
  return best
end

-- Places for the first cars: both ways, 45 m apart in each lane
local function grid(count)
  local p = me()
  if not p then return end
  local list, cars = {}, others()
  for m = 80, FAR + 40, 45 do
    for _, side in ipairs({ p.own, other(p.own) }) do
      for _, sense in ipairs({ 1, -1 }) do
        local base = along(side, p[side][1], p[side][2], sense * m)
        for l = 1, base and math.min(base.lanes, 3) or 0 do
          local q = along(side, p[side][1], p[side][2], sense * m + (l % 2) * 20)
          if q and l <= q.lanes then
            local lat = (l - (q.lanes + 1) / 2) * 3.5                    -- lane 1 is the left one
            local n = math.sqrt(q.dx ^ 2 + q.dy ^ 2)
            local x, y = q.x + q.dy / n * lat, q.y - q.dx / n * lat
            local z = ground(x, y, q.z)
            if z and room(cars, x, y) > 30 then list[#list + 1] = { o = m + l * 200, go = sense * m, pos = vec3(x, y, z + 0.1), rot = quatFromDir(vec3(q.dx, q.dy, q.dz), vec3(0, 0, 1)) } end
          end
        end
      end
    end
  end
  table.sort(list, function(a, b) return a.o < b.o end)                 -- left lanes first, near ones first
  if #list == 0 then return end
  for i = #list, count + 1, -1 do list[i] = nil end
  table.sort(list, function(a, b) return a.go > b.go end)               -- cars appear one after another: the front one first, or those behind run into it
  local out = {}
  for i = 1, #list do out[i] = { pos = list[i].pos, rot = list[i].rot } end
  return out
end

-- ---------------------------------------------------------------- the game's own functions, on this level only

local function wrap(ext, key, make)
  if not ext or not ext[key] then return end
  for _, w in ipairs(wraps) do if w.ext == ext and w.key == key then return end end
  local w = { ext = ext, key = key, old = ext[key] }
  w.new = make(w.old)
  ext[key] = w.new
  wraps[#wraps + 1] = w
end

local function unwrap()
  for _, w in ipairs(wraps) do if w.ext[w.key] == w.new then w.ext[w.key] = w.old end end
  wraps = {}
end

local function safe(what, f, ...)      -- an error in here must never stop the game's own spawning
  local ok, r = pcall(f, ...)
  if ok then return r end
  M.error = what .. ': ' .. tostring(r)
  log('E', 'm1_traffic', M.error)
end

local function mix(group, amount)
  if type(group) ~= 'table' then return group end
  for i = #group + 1, math.min(tonumber(amount) or 0, 60) do group[i] = { model = 'simple_traffic', config = CARS[(i + seen) % #CARS + 1] } end   -- the game found none
  local n, k, r = #group, 0, 0
  for i = 2, n, TRUCKS do
    if i < n or n == 2 then
      k = k + 1
      local c
      if k % 3 == 0 then r = r + 1; c = RIGIDS[(r + seen - 1) % #RIGIDS + 1] else c = TRACTORS[(k + seen - 1) % #TRACTORS + 1] end
      group[i] = { model = c[1], config = c[2] }
    end
  end
  seen = seen + 1
  return group
end

local function install()
  wrap(gameplay_traffic_trafficUtils, 'createTrafficGroup', function(old)
    return function(...)
      local group = old(...)
      if on then
        safe('prepare', function()
          load(m1_stream.info().frame or 1)
          if dirty then apply() end
          m1_stream.wide(true)
        end)
        safe('trucks', mix, group, (...))
      end
      return group
    end
  end)
  wrap(gameplay_traffic_trafficUtils, 'findSafeSpawnPoint', function(old)
    return function(...)
      local q = on and lanes and safe('place', place)
      if q then
        calls.own = (calls.own or 0) + 1
        return { pos = vec3(q.x, q.y, q.z), dir = vec3(q.dx, q.dy, q.dz), n1 = name(frame, q.side, q.i), n2 = name(frame, q.side, q.i + 1) }, true
      end
      calls.game = (calls.game or 0) + 1
      return old(...)
    end
  end)
  wrap(gameplay_traffic_trafficUtils, 'finalizeSpawnPoint', function(old)   -- the game would take any lane
    return function(pos, ...)
      local q = on and M.chosen
      if q and pos and math.abs(pos.x - q.x) < 0.5 and math.abs(pos.y - q.y) < 0.5 then return vec3(q.lx, q.ly, q.z), vec3(q.dx, q.dy, q.dz) end
      return old(pos, ...)
    end
  end)
  wrap(core_multiSpawn, 'spawnGroup', function(old)
    return function(group, amount, options, ...)
      if on and lanes and type(options) == 'table' and options.name == 'autoTraffic' and not options.customTransforms then
        local n = tonumber(amount) or #group
        local list = safe('grid', grid, n)
        if list then
          options.customTransforms = list
          if #list < n then amount = #list end
        end
      end
      return old(group, amount, options, ...)
    end
  end)
end

-- ---------------------------------------------------------------- trailers

local COUPLER = 'fifthwheel_v2'

-- The node of the fifth wheel (plate on a tractor) or of the kingpin under a trailer
local function coupler(id, plate)
  for node, c in pairs(core_vehicles.getCouplerOffset(id, COUPLER) or {}) do
    if plate and c.couplerTag == COUPLER or not plate and c.couplerTag ~= COUPLER then return node end
  end
end

function M.onVehicleGroupSpawned(ids, _, group)
  if not on or group ~= 'autoTraffic' then return end
  for _, id in ipairs(ids) do
    local v = object(id)
    if v and not trailers[id] and coupler(id, true) then queue[#queue + 1] = { id = id, at = clock + 1 + #queue * 0.7 } end
  end
end

local function pair(id)                -- the game's own list of coupled pairs: it places the trailer again whenever the truck is placed
  local t = trailers[id]
  local list = core_trailerRespawn and core_trailerRespawn.getTrailerData()
  if t and list and not list[id] then list[id] = { trailerId = t.id, node = t.node, trailerNode = t.trailerNode } end
end

local function send(id)                -- brings a car back to the player
  local p = getPlayerVehicle(0)
  if p then gameplay_traffic.forceTeleport(id, p:getPosition(), p:getDirectionVector(), NEAR, FAR) end
end

local function forget(id, delete)
  local t = trailers[id]
  trailers[id], checks[id] = nil, nil
  local list = core_trailerRespawn and core_trailerRespawn.getTrailerData()
  if list then list[id] = nil end
  local d = gameplay_traffic and gameplay_traffic.getTrafficData()[id]
  if d then d.hasTrailer = false end
  local o = delete and t and object(t.id)
  if o then o:delete() end
end

local function hitch(id)               -- makes a trailer for a truck
  local truck = object(id)
  local d = gameplay_traffic.getTrafficData()[id]
  if not truck or not d then return end
  local node = coupler(id, true)
  if not node then return end
  local q = place()
  if not q then return 'later' end
  M.made = (M.made or 0) + 1
  local euro = truck:getJBeamFilename() == 'percheron'
  local list = euro and EURO or TRAILERS
  local c = list[(M.made + seen) % #list + 1]
  local o = core_vehicles.spawnNewVehicle(c[1], { config = c[2], pos = vec3(q.lx, q.ly, q.z + 0.2), rot = quatFromDir(vec3(q.dx, q.dy, q.dz), vec3(0, 0, 1)), autoEnterVehicle = false, safeSpawn = false })
  if not o then return end
  local tid = o:getID()
  local mine = coupler(tid, false)
  if not mine then o:delete(); log('W', 'm1_traffic', c[1] .. ' ' .. c[2] .. ' has no kingpin'); return end
  o:setDynDataFieldbyName('isTraffic', 0, 'true')
  o.playerUsable = false
  if gameplay_walk and gameplay_walk.addVehicleToBlacklist then gameplay_walk.addVehicleToBlacklist(tid) end
  trailers[id] = { id = tid, node = node, trailerNode = mine, fails = 0, attached = false }
  d.hasTrailer = true
  checks[id] = { at = clock + 0.3, go = true }
end

local function owner(tid) for id, t in pairs(trailers) do if t.id == tid then return id, t end end end

local function coupled(a, b, yes)
  local t = trailers[a] and trailers[a].id == b and trailers[a] or trailers[b] and trailers[b].id == a and trailers[b]
  if t then t.attached = yes; if yes then t.fails = 0; M.coupled = (M.coupled or 0) + 1 end end
end
function M.onCouplerAttached(a, b) if on then coupled(a, b, true) end end
function M.onCouplerDetached(a, b) if on then coupled(a, b, false) end end

local function listed(id)
  for _, i in ipairs(gameplay_traffic and gameplay_traffic.getTrafficList() or {}) do if i == id then return true end end
end

function M.onVehicleResetted(id)       -- a traffic car has been placed again
  if not on or not listed(id) then return end
  drivers[id], spots[id] = nil, nil
  kicks[id] = { from = clock, n = 1 }
  if trailers[id] then pair(id); checks[id] = { at = clock + 4 } end
end

function M.onVehicleDestroyed(id)
  if not on then return end
  kicks[id], drivers[id], spots[id] = nil, nil, nil
  if trailers[id] then M.orphans = M.orphans or {}; table.insert(M.orphans, trailers[id].id); trailers[id], checks[id] = nil, nil end
  local o = owner(id)
  if o then forget(o) end
end

-- ---------------------------------------------------------------- speeds and overtaking
-- The game's traffic drives at exactly the limit and never passes a moving car. Here every car gets a speed of its own,
-- and one that comes up behind a slower one changes to the right, passes, and goes back to the left.

local LANE = 3.5

local function driver(id)
  local d = drivers[id]
  if not d then
    local v = object(id)
    local heavy = trailers[id] or (v and v:getJBeamFilename() ~= 'simple_traffic' and HEAVY[v:getJBeamFilename()])
    d = { heavy = heavy and true or false, changed = -99, sent = -99 }
    if d.heavy then d.factor = 0.82 + 0.10 * math.random() else d.factor = 0.87 + 0.20 * math.random() end
    drivers[id] = d
  end
  return d
end

local function wish(d, limit)          -- m/s
  local w = limit * KMH * d.factor
  return d.heavy and math.min(w, 100 * KMH) or w
end

-- Where a vehicle is on the road: side, metres along, lane (1 is the left one), number of lanes, speed limit
local function spot(v)
  local id, p = v:getID(), v:getPosition()
  local h = spots[id]
  local best, bi
  for _, side in ipairs({ 'nb', 'sb' }) do
    local list = lanes[side]
    local from, to = 1, #list - 1
    if h and clock - h.t < 2 and h.side == side then from, to = math.max(1, h.i - 4), math.min(to, h.i + 6)
    elseif h and clock - h.t < 2 then from, to = 1, 0 end
    for i = from, to do
      local a = list[i]
      local d = (a[1] - p.x) ^ 2 + (a[2] - p.y) ^ 2
      if not best or d < best then best, bi, h = d, i, { side = side, t = h and h.side == side and h.t or -99, i = i, near = d } end
    end
  end
  if not bi then spots[id] = nil; return end
  local list = lanes[h.side]
  local res
  for i = math.max(1, bi - 1), math.min(#list - 1, bi) do
    local a, b = list[i], list[i + 1]
    local l = b.s - a.s
    local ux, uy = (b[1] - a[1]) / l, (b[2] - a[2]) / l
    local x, y = p.x - a[1], p.y - a[2]
    local f = x * ux + y * uy
    if (f >= -1 and f <= l + 1) or not res then
      local n = math.min(a[4], b[4])
      res = { side = h.side, i = i, s = a.s + f, lat = x * uy - y * ux, n = n, limit = a[5], ux = ux, uy = uy, t = clock }
      res.lane = math.floor(res.lat / LANE + (n + 1) / 2 + 0.5)
    end
  end
  if math.abs(res.lat) > res.n * LANE / 2 + 5 or math.abs(p.z - list[res.i][3]) > 12 then spots[id] = nil; return end   -- not on the motorway
  spots[id] = res
  return res
end

local function lanesAhead(q, metres)   -- the smallest number of lanes over the next metres
  local list, n = lanes[q.side], q.n
  for i = q.i, #list do
    n = math.min(n, list[i][4])
    if list[i].s > q.s + metres then break end
  end
  return n
end

local function steer()
  local all = {}
  local towed = {}
  for id, t in pairs(trailers) do towed[t.id] = id end
  for _, v in ipairs(getAllVehicles()) do
    if v:getActive() then
      local q = spot(v)
      if q then
        local id, vel = v:getID(), v:getVelocity()
        q.id, q.v, q.veh = id, vel.x * q.ux + vel.y * q.uy, v
        q.half = towed[id] and 8 or trailers[id] and 4 or 3
        q.of = towed[id]
        all[#all + 1] = q
      end
    end
  end
  local mine = {}
  for _, id in ipairs(gameplay_traffic.getTrafficList()) do mine[id] = true end
  -- the nearest one ahead and behind in a lane: clear metres and speed
  local function look(q, lane)
    local ahead, av, behind, bv = math.huge, 0, math.huge, 0
    for _, o in ipairs(all) do
      if o.id ~= q.id and o.of ~= q.id and o.side == q.side then
        local od = drivers[o.id]
        if o.lane == lane or (od and od.lane == lane and clock - od.changed < 6) then
          local ds = o.s - q.s
          if ds >= 0 then
            local g = ds - o.half - q.half
            if g < ahead then ahead, av = g, o.v end
          else
            local g = -ds - o.half - (trailers[q.id] and 20 or q.half)
            if g < behind then behind, bv = g, o.v end
          end
        end
      end
    end
    return ahead, av, behind, bv
  end
  for _, q in ipairs(all) do
    if mine[q.id] then
      local d = driver(q.id)
      local w = wish(d, q.limit)
      local h = q.veh:getDirectionVector()
      if not d.speed or math.abs(w - d.speed) > 0.3 or clock - d.sent > 5 then
        d.speed, d.sent = w, clock
        q.veh:queueLuaCommand(string.format('ai.setSpeedMode("limit") ai.setSpeed(%.2f)', w))
      end
      if d.arriving and clock - d.changed > 1.5 then                    -- in the new lane: plan again from here, or the car swings back
        local off = math.abs(q.lat - (d.lane - (q.n + 1) / 2) * LANE)
        if off < 0.6 or clock - d.changed > 4 then
          d.arriving = nil
          q.veh:queueLuaCommand(string.format('ai.reset() ai.setSpeedMode("limit") ai.setSpeed(%.2f)', w))
        end
      end
      if not d.arriving and clock - d.changed > 6 and q.v > 12 and h.x * q.ux + h.y * q.uy > 0.98 and q.lane >= 1 and q.lane <= q.n then
        local to
        local ahead, av = look(q, q.lane)
        if ahead < 25 + 1.3 * q.v and av < w - 1.5 and av > 5 and q.lane < lanesAhead(q, 400) then
          local a2, av2, b2, bv2 = look(q, q.lane + 1)
          if (a2 > 45 or (a2 > 20 and av2 > av + 2)) and av2 > av - (a2 > 120 and 99 or 0) or a2 == math.huge then
            if b2 > 15 + math.max(0, bv2 - q.v) * 6 then to = 1 end
          end
        elseif q.lane > 1 then
          local a2, av2, b2, bv2 = look(q, q.lane - 1)
          if (a2 > 90 or (a2 > 30 and av2 > w - 1)) and b2 > 18 + math.max(0, bv2 - q.v) * 6 then to = -1 end
        end
        if to then
          d.changed, d.lane, d.arriving = clock, q.lane + to, true
          M.passes = (M.passes or 0) + (to > 0 and 1 or 0)
          M.returns = (M.returns or 0) + (to < 0 and 1 or 0)
          q.veh:queueLuaCommand(string.format('ai.laneChange(nil, %.0f, %.2f)', math.max(80, q.v * 3.5), to * LANE))   -- shorter: the car brakes for the bend
        end
      end
    end
  end
end

-- Cars start with the speed of the road, not from standing in front of everyone. The trailer gets the same push.
-- A truck loses speed again while its gearbox sorts itself out, so it is pushed a few times.
local CARPUSH, TRUCKPUSH = { 0.7 }, { 1, 2.2, 3.5, 5, 7, 10, 13, 17, 22 }   -- from the second on only for a truck that crawls: at speed a push can throw the trailer into the truck

local function clearAhead(id, p, d, far)
  for _, w in ipairs(getAllVehicles()) do
    if w:getID() ~= id and w:getActive() and not (trailers[id] and trailers[id].id == w:getID()) then
      local o = w:getPosition()
      local x, y = o.x - p.x, o.y - p.y
      local f = x * d.x + y * d.y
      if f > 0 and f < far and math.abs(x * d.y - y * d.x) < 3 then return false end
    end
  end
  return true
end

local function push(v, d, speed, dt)    -- the speed to reach, not the speed to add
  v:queueLuaCommand(string.format('thrusters.applyVelocity(vec3(%f, %f, %f), %.2f)', d.x * speed, d.y * speed, d.z * speed, dt))
end

-- A pushed truck is still in first gear: when the clutch closes, the engine is turned far too fast and breaks. Puts the gear to the speed.
local GEAR = [[local b, e = powertrain.getDevice('gearbox'), powertrain.getDevice('mainEngine')
if b and e and b.type == 'manualGearbox' and not e.isBroken and (b.gearIndex or 0) >= 1 and b.gearRatios and e.maxAV then
  local o, g = math.abs(b.outputAV1 or 0), b.gearIndex
  if o * math.abs(b.gearRatios[g]) > e.maxAV * 0.85 then
    while g < b.maxGearIndex and o * math.abs(b.gearRatios[g]) > e.maxAV * 0.65 do g = g + 1 end
    b:setGearIndex(g)
  end
end]]

local function shiftUp(dt)
  for id, g in pairs(gears) do
    g.next = g.next - dt
    if g.next <= 0 then
      g.next = 0.1
      local v = object(id)
      if v then v:queueLuaCommand(GEAR) end
      if not v or clock > g.till then gears[id] = nil end
    end
  end
end

local function kick(id, late)
  local v = object(id)
  if not v or not v:getActive() or not lanes then return end
  local t = trailers[id]
  if t and not t.attached then return end
  local hurt = map.objects and map.objects[id]
  if hurt and (hurt.damage or 0) > 5000 then return end
  local p, d, now = v:getPosition(), v:getDirectionVector(), v:getVelocity():length()
  local i1, t1, d1 = nearest('nb', p.x, p.y)
  local i2, t2, d2 = nearest('sb', p.x, p.y)
  local side = d1 <= d2 and 'nb' or 'sb'
  local i, a = d1 <= d2 and i1 or i2, d1 <= d2 and t1 or t2
  local q = along(side, i, a, 0)
  if not q or q.dx * d.x + q.dy * d.y < 0.99 then return end            -- only when it points along the road
  local target = math.min(wish(driver(id), lanes[side][i][5]) * 0.93, t and 25 or 28)
  if late and now > 16 then return end
  if now > target - 3 or not clearAhead(id, p, d, 45) then return end
  M.pushes = (M.pushes or 0) + 1
  push(v, d, target, t and 0.6 or 0.4)
  if HEAVY[v:getJBeamFilename()] then gears[id] = { next = 0.05, till = clock + 10 } end
  local o = t and object(t.id)
  if o then push(o, d, target, 0.6) end
end

-- ---------------------------------------------------------------- every frame

function M.moved(f)                    -- from m1_stream: the map has a new centre, all cars have been moved along
  if not on then return end
  load(f)
  M.recent = nil
  if busy() and dirty then apply() end
end

local watch, beat, last, still = 0, 0, {}, {}
local function update(dt)
  clock = clock + dt
  local f = m1_stream and m1_stream.info().frame
  if not f then return end
  if f ~= frame then load(f) end
  local veh = getPlayerVehicle(0)
  if not veh then return end
  if dirty and (ready or clock > 4) and (busy() or veh:getVelocity():length() < 3) then apply() end
  shiftUp(dt)
  for id, k in pairs(kicks) do
    local plan = trailers[id] and TRUCKPUSH or CARPUSH
    if not plan[k.n] then kicks[id] = nil
    elseif clock > k.from + plan[k.n] then k.n = k.n + 1; kick(id, k.n > 2) end
  end
  if M.orphans then
    for _, id in ipairs(M.orphans) do local o = object(id); if o then o:delete() end end
    M.orphans = nil
  end
  if state() == 'on' and queue[1] and clock > queue[1].at then
    local q = table.remove(queue, 1)
    if hitch(q.id) == 'later' then q.at, q.n = clock + 2, (q.n or 0) + 1; if q.n < 10 then queue[#queue + 1] = q end end
  end
  for id, c in pairs(checks) do
    if clock > c.at then
      checks[id] = nil
      local t = trailers[id]
      if t and c.go then pair(id); send(id)                             -- truck and trailer go to a free place together
      elseif t and not t.attached then
        t.fails = t.fails + 1
        if t.fails >= 3 then log('W', 'm1_traffic', 'trailer does not couple, removed'); forget(id, true)
        else pair(id); checks[id] = { at = clock + 5 }; send(id) end
      end
    end
  end
  local data = gameplay_traffic and gameplay_traffic.getTrafficData() or {}
  for id, t in pairs(trailers) do                                       -- the game fades a truck in and out, but not its trailer
    local d, o = data[id], object(t.id)
    local a = d and (d.state == 'fadeOut' or d.state == 'fadeIn') and tonumber(d.alpha) or 1
    if o and a ~= t.alpha then t.alpha = a; o:setMeshAlpha(a, '') end
  end
  watch = watch + dt
  if watch < 0.25 then return end
  watch = 0
  beat = beat + 1
  if beat % 2 == 0 and state() == 'on' and lanes and not dirty then steer() end
  local active = busy()
  if active ~= M.active then M.active = active; m1_stream.wide(active) end
  if state() ~= 'on' then return end
  local p, d = veh:getPosition(), veh:getDirectionVector()
  for _, id in ipairs(gameplay_traffic.getTrafficList()) do             -- the game would take away cars 260 m ahead: too near on a motorway
    local v, t = object(id), data[id]
    if v and t and t.respawn and t.respawn.activeRadius and t.respawn.activeRadius < 320 then
      local q = v:getPosition()
      if (q.x - p.x) * d.x + (q.y - p.y) * d.y > 0 then t.respawn.activeRadius = 320 end
    end
  end
  for _, id in ipairs(gameplay_traffic.getTrafficList()) do             -- a car that stands for 15 s with a free road ahead is stuck: a queue needs only its first one moved
    local v = object(id)
    if v and v:getActive() and v:getVelocity():length() < 1.5 then
      still[id] = (still[id] or 0) + 0.25
      if still[id] > 15 then
        local q, h = v:getPosition(), v:getDirectionVector()
        local free = math.sqrt((q.x - p.x) ^ 2 + (q.y - p.y) ^ 2) > 45   -- beside the player it may be part of a crash they want to look at
        free = free and clearAhead(id, q, h, 30)
        if free then still[id] = nil; M.stuck = (M.stuck or 0) + 1; last[id] = clock; send(id); break end
        still[id] = 12
      end
    else still[id] = nil end
  end
  for _, id in ipairs(gameplay_traffic.getTrafficList()) do             -- one car at a time: those left behind or fallen off the solid ground
    local v = object(id)
    if v and v:getActive() and clock - (last[id] or -99) > 4 then
      local q = v:getPosition()
      if math.sqrt((q.x - p.x) ^ 2 + (q.y - p.y) ^ 2) > LOST or q.z < 8 then
        last[id] = clock
        M.back = (M.back or 0) + 1
        send(id)
        break
      end
    end
  end
end

function M.onUpdate(dtReal)
  if not on then return end
  local ok, err = xpcall(update, debug and debug.traceback or tostring, dtReal)
  if not ok then
    M.error, M.errors = tostring(err), (M.errors or 0) + 1
    log('E', 'm1_traffic', M.error)
    if M.errors > 5 then on = false; unwrap() end                       -- never an error in every frame
  end
end

function M.info()
  local n, c = 0, 0
  for _, t in pairs(trailers) do n = n + 1; if t.attached then c = c + 1 end end
  return { on = on, frame = frame, dirty = dirty, state = state(), resets = M.resets, cost = M.cost, trailers = n, attached = c, places = calls, back = M.back, stuck = M.stuck, pushes = M.pushes, passes = M.passes, returns = M.returns, error = M.error }
end

function M.start()
  clock, lanes, frame, dirty, ready = 0, nil, nil, true, false
  trailers, queue, checks, kicks, calls, last, still = {}, {}, {}, {}, {}, {}, {}
  drivers, spots, gears = {}, {}, {}
  M.error, M.errors, M.active, M.recent, M.orphans = nil, nil, nil, nil, nil
  math.randomseed(os.time())
  seen = math.random(0, 20)
  on = true
  for _, e in ipairs({ 'gameplay_traffic', 'gameplay_traffic_trafficUtils', 'core_multiSpawn', 'core_trailerRespawn', 'gameplay_walk' }) do
    if not rawget(_G, e) then extensions.load(e) end
  end
  safe('install', install)
end

function M.stop()
  on = false
  unwrap()
  trailers, queue, checks, kicks, lanes, frame = {}, {}, {}, {}, nil, nil
end

M.onExtensionUnloaded = M.stop

return M
