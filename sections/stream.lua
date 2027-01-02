-- One unbroken road: keeps the pieces around the car, and moves the car to the next map centre without a loading screen.
-- Every section has its own frame (map centre). Near a line where two sections meet, the same pieces exist in both frames;
-- on the line the car is moved by the constant distance between the centres, so nothing it can see changes.
local M = {}
local DIR = '/levels/m1_unbroken/'
local FAR = 2000                        -- step of the coarse search grid
local MAKE = { ground = 9000, far = 17000, road = 7000, barrier = 3500, sign = 3000, site = 2500, town = 3500, solid = 1100, trees = 4500, strip = 4500 }
M.STRIP = 480                           -- picture trees beside the road are hidden nearer than this: the real ones stand there
local SPARE = 700                       -- a piece goes this much later than it comes
local SOLID, SOLIDOFF = 420, 700        -- metres to the edge of a piece: solid from here, not solid again from there
local WIDE, WIDEOFF = 700, 950          -- the same while there is traffic: cars come from further away than the player's own ground
local JOIN = 7000                       -- the next frame is prepared from this distance before the line
local PAST = 150                        -- the car changes frame this far behind the line, so it does not flip on the line itself
local TREES, TREESOFF = 1700, 2100
local BUDGET = 0.0035                   -- seconds a frame for making pieces

local index, sets, frame, clock, timer
local queue = {}
M.stats = {}
M.trees = nil                           -- the forest part, see below

local function stat(name, v) local s = M.stats[name] or { n = 0, sum = 0, max = 0 }; M.stats[name] = s; s.n = s.n + 1; s.sum = s.sum + v; s.max = math.max(s.max, v) end

-- The picture trees shine a little, which fills the hard shadows they throw on each other. It has to follow the sun:
-- height of the sun in degrees and brightness, as matched by eye in the game. Each change costs one frame of 0.16 s, so in big steps only.
local GLOW = { { -12, 1 }, { -7.7, 10 }, { -3.5, 30 }, { 1, 800 }, { 3, 6000 }, { 6, 20000 } }
local glow = { m1_treecards = 20000, m1_treecards_g = 20000, m1_cane = 20000, m1_canetop = 20000 }
local function daylight()
  local sky = scenetree.findObject('sunsky')
  local e = sky and tonumber(sky:getField('elevation', 0))
  if not e then return end
  if e > 90 then e = 180 - e end
  local want = e <= GLOW[1][1] and GLOW[1][2] or GLOW[#GLOW][2]
  for i = 1, #GLOW - 1 do
    local p, q = GLOW[i], GLOW[i + 1]
    if e > p[1] and e < q[1] then want = math.exp(math.log(p[2]) + (math.log(q[2]) - math.log(p[2])) * (e - p[1]) / (q[1] - p[1])) end
  end
  for name, now in pairs(glow) do          -- one material at a time, each costs a moment
    local r = want / now
    if r <= 0.4 or r >= 2.5 or (want == 20000 and now < 20000) then
      local m = scenetree.findObject(name)
      if not m then return end
      m:setField('emissiveIntensityNits', 0, string.format('%.0f', want))
      m:flush()
      m:reload()
      glow[name] = want
      return
    end
  end
end

-- Offset to add to a position in frame a to get it in frame b.
local function between(a, b)
  local p, q = index.sections[a].c, index.sections[b].c
  return p[1] - q[1], p[2] - q[2]
end

local function make(set, i)
  local p = index.pieces[i]
  local dx, dy = between(p.s, set.frame)
  local o = createObject('TSStatic')
  if not o then return end
  o:setField('shapeName', 0, p.f)
  o:setField('collisionType', 0, 'None')
  o:setField('decalType', 0, 'None')
  o:setPosition(vec3(p.x + dx, p.y + dy, index.lift or 0))   -- lift: the game has its own solid floor at height 0, roads below the sea need room
  o.canSave = false
  o:registerObject('m1s_' .. set.frame .. '_' .. i)
  if set.group then set.group:addObject(o) end
  set.here[i] = o:getID()
  set.count = set.count + 1
end

local function drop(set, i)
  local o = scenetree.findObjectById(set.here[i])
  if o then o:delete() end
  if set.solid[i] then set.solid[i] = nil end
  set.here[i], set.hid[i] = nil, nil
  set.count = set.count - 1
end

local function edge(p, x, y)            -- distance to the square of a piece
  local dx, dy = math.max(0, math.abs(x - p.x) - p.r), math.max(0, math.abs(y - p.y) - p.r)
  return math.sqrt(dx * dx + dy * dy)
end

local function newSet(f)
  local g = createObject('SimGroup')
  g:registerObject('m1stream_' .. f .. '_' .. math.floor(os.clock() * 1000))
  g.canSave = false
  return { frame = f, here = {}, solid = {}, hid = {}, count = 0, group = g, wanted = {}, scan = 0 }
end

-- Looks through the pieces of the sections that can be near, and lists what is missing and what may go.
local function scan(set, x, y)
  local list, n = {}, 0
  for s = math.max(1, set.frame - 1), math.min(#index.sections, set.frame + 1) do
    local dx, dy = between(s, set.frame)
    for i = index.sections[s].first, index.sections[s].last do
      local p = index.pieces[i]
      local d = edge(p, x - dx, y - dy)
      local reach = MAKE[p.k]
      if set.here[i] then
        if d > reach + SPARE then drop(set, i)
        elseif p.k == 'strip' then
          local m = math.sqrt((x - dx - p.x) ^ 2 + (y - dy - p.y) ^ 2)
          local hide = m < M.STRIP + (set.hid[i] and 40 or 0)
          if hide ~= (set.hid[i] or false) then
            set.hid[i] = hide or nil
            local o = scenetree.findObjectById(set.here[i])
            if o then o.hidden = hide end
          end
        end
      elseif d < reach then
        n = n + 1
        list[n] = { i, d - (p.c and SOLID + 300 or 0) }
      end
    end
  end
  table.sort(list, function(a, b) return a[2] > b[2] end)   -- nearest last, taken from the end
  set.wanted = list
end

local function solidify(set, x, y, all)
  local change, urgent = {}, false
  for i in pairs(set.here) do
    local p = index.pieces[i]
    if p.c then
      local dx, dy = between(p.s, set.frame)
      local d = edge(p, x - dx, y - dy)
      if not set.solid[i] and d < SOLID then change[#change + 1] = { i, true }; if d < SOLID - 130 or all then urgent = true end
      elseif set.solid[i] and d > SOLIDOFF then change[#change + 1] = { i, false } end
    end
  end
  if not urgent then return false end
  for _, c in ipairs(change) do
    local o = scenetree.findObjectById(set.here[c[1]])
    if o then o:setField('collisionType', 0, c[2] and index.pieces[c[1]].c or 'None') end
    set.solid[c[1]] = c[2] or nil
  end
  return true
end

local function rebuild()
  local t = hptimer()
  be:reloadCollision()
  stat('rebuildCall', t:stop())
  M.built = clock
end

-- Solid ground further out, for traffic. Done at once when it is switched on.
local usual, usualOff = SOLID, SOLIDOFF
function M.wide(on)
  local want = on and WIDE or usual
  if SOLID == want then return end
  SOLID, SOLIDOFF = want, on and WIDEOFF or usualOff
  local veh, set = getPlayerVehicle(0), sets and frame and sets[frame]
  if not on or not set or not veh then return end
  local p = veh:getPosition()
  if solidify(set, p.x, p.y, true) then rebuild() end
end

-- Everything around a place at once: at the start, and when the car is put somewhere else.
local function fill(set, x, y)
  scan(set, x, y)
  for k = #set.wanted, 1, -1 do make(set, set.wanted[k][1]) end
  scan(set, x, y)                       -- hides the picture trees beside the car
  set.wanted = {}
  if M.trees then M.trees.fill(set, x, y) end
  solidify(set, x, y, true)
end

local function clear(set)
  for i in pairs(set.here) do drop(set, i) end
  if M.trees then M.trees.clear(set) end
  if set.group then set.group:delete() end
end

-- Signed distance past the line between section a and a + 1, for a position in frame f. Positive: north of it.
local function past(a, f, x, y)
  local s = index.seams[a]
  if not s then return nil end
  local c = index.sections[f].c
  return (x + c[1] - s.p[1]) * s.d[1] + (y + c[2] - s.p[2]) * s.d[2]
end

local function shift(veh, to)
  local dx, dy = between(frame, to)
  local t = hptimer()
  M.moveCar(veh, dx, dy)
  stat('shift', t:stop())
  frame = to
  M.last = nil
  if m1_map then m1_map.setSection(index.sections[to].number) end
  if m1_traffic then m1_traffic.moved(to) end
  M.shifts = (M.shifts or 0) + 1
  M.quiet = 3                          -- the game reports a wild speed for a frame after the move
end

-- Moves every car by the same distance, with speed, wheels, gears and damage as they are, and the outside camera with it.
-- (setPositionNoPhysicsReset would stop the car.)
local CAMERA = { 'camLastTargetPos', 'camLastTargetPos2', 'camLastPos', 'camLastPos2', 'camLastPosPerp', 'preResetPos' }
function M.moveCar(veh, dx, dy)
  local o = vec3(dx, dy, 0)
  for _, v in ipairs(getAllVehicles()) do
    local p = v:getPosition()
    v:setClusterPosRelRot(v:getRefNodeId(), p.x + dx, p.y + dy, p.z, 0, 0, 0, 1)
    local c = core_camera.getCameraDataById(v:getID())
    c = c and c.orbit
    if c then for _, k in ipairs(CAMERA) do if c[k] then c[k]:setAdd(o) end end end
  end
end

-- The game puts a car back by numbers that belong to the frame it was in then. Finds the frame in which such a place is on the road.
local homes = {}
function M.whichFrame(pos)
  for i = #homes, 1, -1 do
    local h = homes[i]
    if math.abs(h.x - pos.x) < 6 and math.abs(h.y - pos.y) < 6 and math.abs(h.z - pos.z) < 4 then return h.f, vec3(pos.x, pos.y, pos.z) end
  end
  local order = { frame }
  for f = 1, #index.sections do if f ~= frame then order[#order + 1] = f end end
  table.sort(order, function(a, b) return math.abs(a - frame) < math.abs(b - frame) end)
  for _, f in ipairs(order) do
    local c = index.sections[f].c
    for _, side in ipairs({ 'nb', 'sb' }) do
      for _, p in ipairs(index.paths[side]) do
        if math.abs(p[1] - c[1] - pos.x) < 300 and math.abs(p[2] - c[2] - pos.y) < 300 and math.abs(p[3] - pos.z) < 60 then return f, vec3(pos.x, pos.y, pos.z) end
      end
    end
  end
end

function M.place(f, pos, dir)           -- puts the car at a place in any section
  local veh = getPlayerVehicle(0)
  if not veh or not index then return end
  for k, set in pairs(sets) do if k ~= f then clear(set); sets[k] = nil end end
  if not sets[f] then sets[f] = newSet(f) end
  frame = f
  if m1_map then m1_map.setSection(index.sections[f].number) end
  fill(sets[f], pos.x, pos.y)
  rebuild()
  spawn.safeTeleport(veh, pos, quatFromDir(dir, vec3(0, 0, 1)))
  if m1_traffic then m1_traffic.moved(f) end
  homes[#homes + 1] = { f = f, x = pos.x, y = pos.y, z = pos.z }
  if #homes > 20 then table.remove(homes, 1) end
  M.last = nil
  M.hold = { pos = pos, dir = dir, wait = 0.6 }
end

function M.start(i)
  index = i
  sets, frame, clock, timer, M.stats, M.shifts, M.last, M.hold, M.quiet = {}, nil, 0, nil, {}, 0, nil, nil, nil
  glow = { m1_treecards = 20000, m1_treecards_g = 20000, m1_cane = 20000, m1_canetop = 20000 }
  homes = {}
end

function M.stop(gone)                    -- gone: the level has been taken away already, its objects must not be touched
  if sets and index and not gone then pcall(function() for _, s in pairs(sets) do clear(s) end end) end
  if M.trees and M.trees.stop then M.trees.stop() end
  index, sets, frame = nil, nil, nil
end

function M.info()
  local r = { frame = frame, shifts = M.shifts, stats = M.stats }
  for k, s in pairs(sets or {}) do local n = 0; for _ in pairs(s.solid) do n = n + 1 end; r['set' .. k] = { pieces = s.count, solid = n, waiting = #s.wanted } end
  return r
end

local function update(dtReal)
  if not index then return end
  local veh = getPlayerVehicle(0)
  if not veh then return end
  local pos = veh:getPosition()
  if not frame then                      -- first moment: the start point says which section this is
    local best, bd = nil, 60
    for _, s in ipairs(index.spawns) do
      local d = math.sqrt((s.pos[1] - pos.x) ^ 2 + (s.pos[2] - pos.y) ^ 2)
      if d < bd then best, bd = s, d end
    end
    best = best or index.spawns[1]
    M.place(best.s, vec3(best.pos[1], best.pos[2], best.pos[3]), vec3(best.dir[1], best.dir[2], best.dir[3]))
    return
  end
  if M.hold then
    M.hold.wait = M.hold.wait - dtReal
    if M.hold.wait < 0 then
      if M.hold.pos.z - pos.z > 0.7 then spawn.safeTeleport(veh, M.hold.pos, quatFromDir(M.hold.dir, vec3(0, 0, 1))) end
      M.hold = nil
    end
    return
  end
  if M.quiet then M.quiet = M.quiet > 1 and M.quiet - 1 or nil; return end
  local v = math.min(veh:getVelocity():length(), 150)     -- in the frame of a reset the game reports a wild speed
  if M.last and pos:distance(M.last) > 60 + v * dtReal * 3 then   -- put somewhere else: reset, recover, teleport
    M.last = nil
    local f, at = M.whichFrame(pos)
    local d = veh:getDirectionVector()
    if f and f ~= frame then
      M.place(f, at, d)                -- the game remembers places from before the last join
    else
      fill(sets[frame], pos.x, pos.y); rebuild()
      M.hold = { pos = vec3(pos.x, pos.y, pos.z + 0.2), dir = d, wait = 0.6 }
    end
    return
  end
  M.last = vec3(pos.x, pos.y, pos.z)
  -- change of frame
  local north, south = past(frame, frame, pos.x, pos.y), past(frame - 1, frame, pos.x, pos.y)
  local other = north and north > -JOIN and frame + 1 or south and south < JOIN and frame - 1 or nil
  local on = other and (other > frame and north or -south)
  if other and on > PAST and sets[other] and #sets[other].wanted == 0 and next(sets[other].solid) then shift(veh, other); return end
  if other and not sets[other] then sets[other] = newSet(other) end
  for k, s in pairs(sets) do
    if k ~= frame and k ~= other then clear(s); sets[k] = nil end
  end
  -- making and dropping pieces, a little in every frame
  clock = clock + 1
  local t = hptimer()
  for k, set in pairs(sets) do
    local dx, dy = between(frame, k)
    local x, y = pos.x + dx, pos.y + dy
    if (clock + k * 31) % 60 == 0 then scan(set, x, y) end
    while #set.wanted > 0 and t:stop() / 1000 < BUDGET do
      local w = table.remove(set.wanted)
      if not set.here[w[1]] then local q = hptimer(); make(set, w[1]); stat('make_' .. index.pieces[w[1]].k, q:stop()) end
    end
    if M.trees and clock - (M.built or -99) > 45 then M.trees.step(set, x, y, clock) end   -- leave the forest alone while the game is still building the solid world
  end
  if clock % 97 == 0 then daylight() end
  if clock % 10 == 0 then
    local need = false
    for k, set in pairs(sets) do
      local dx, dy = between(frame, k)
      if (k == frame or on > -900) and solidify(set, pos.x + dx, pos.y + dy) then need = true end   -- the next frame only close to the line: solid ground costs time
    end
    if need then rebuild() end
  end
end

-- An error stops the streaming with a message; it must not come back every frame and hold the game.
function M.onUpdate(dtReal)
  if not index then return end
  local ok, err = xpcall(update, debug and debug.traceback or tostring, dtReal)
  if not ok then
    M.error = tostring(err)
    log('E', 'm1_stream', M.error)
    if ui_message then ui_message('M1 unbroken has stopped loading the road because of an error. Go to the menu and choose another level.', 30, 'm1stream') end
    index = nil
  end
end

return M
