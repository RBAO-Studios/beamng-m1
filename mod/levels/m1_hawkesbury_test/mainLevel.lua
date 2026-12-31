-- M1 Hawkesbury River test level: automatic road check, frame rate log and an optional piece loading test.
-- Results are written to m1_test_report.json in the BeamNG user folder.
-- Console (GE-Lua): mainLevel.streamTest(true) starts the loading test, mainLevel.streamTest(false) ends it.
local M = {}

local DATA = '/levels/m1_hawkesbury_test/m1_test.json'
local REPORT = '/m1_test_report.json'
-- Piece loading. Distances in metres to the centre of a piece: made, removed, and must be solid by.
-- The visible ground is never solid here, because big solid pieces freeze the game. The same ground in small
-- pieces (M1_side) is solid instead.
local RANGE = {
  M1_road     = { make = 2000, drop = 2300, solid = 650 },
  M1_barriers = { make = 2000, drop = 2300, solid = 650 },
  M1_signs    = { make = 2000, drop = 2300, solid = 650 },
  M1_ground   = { make = 2000, drop = 2300 },
  M1_side     = { make = 800, drop = 1000, solid = 400 },
}

local data, report
local clock, aligned, checked = 0, false, false
local run                              -- frame times of the current drive
local stream = nil
local arrived                          -- defined with the piece loading below
local timer                            -- real time between frames: dtReal hides long freezes

local function say(text, seconds) ui_message(text, seconds or 8, 'm1test') end

local function save()
  if report then jsonWriteFile(REPORT, report, true) end
end

local function reset()
  data = jsonReadFile(DATA)
  report = { level = 'm1_hawkesbury_test', game = beamng_version or 'unknown', drives = {} }
  clock, aligned, checked, run, stream, timer = 0, false, false, nil, nil, nil
  M.last, M.settle = nil, nil
end

-- The car should face along the road at every spawn point.
local function align(veh)
  local p = veh:getPosition()
  for _, s in ipairs(data.spawns) do
    local at, dir = vec3(s.pos[1], s.pos[2], s.pos[3]), vec3(s.dir[1], s.dir[2], s.dir[3])
    if p:distance(at) < 15 then
      local dot = veh:getDirectionVector():dot(dir)
      report.spawn = { name = s.name, facing = dot }
      if dot < 0.9 then
        spawn.safeTeleport(veh, at, quatFromDir(dir, vec3(0, 0, 1)))
        report.spawn.turned = true
      end
      return
    end
  end
end

-- Drops a ray on to the road every 25 m in each lane and compares the hit with the design height.
local function roadCheck()
  local n, missing, worst, sum, bad = 0, 0, 0, 0, {}
  for _, c in ipairs(data.checks) do
    local d = castRayStatic(vec3(c[1], c[2], c[3] + 2), vec3(0, 0, -1), 10)
    n = n + 1
    local err = 2 - d                  -- positive: the solid surface is above the design height
    if d >= 9.99 then
      missing = missing + 1
    else
      sum = sum + math.abs(err)
      if math.abs(err) > worst then worst = math.abs(err) end
    end
    if (d >= 9.99 or math.abs(err) > 0.05) and #bad < 40 then
      bad[#bad + 1] = { km = c[4], side = c[5], hole = d >= 9.99, error = err }
    end
  end
  report.road = { points = n, holes = missing, worst = worst, mean = n > missing and sum / (n - missing) or 0, bad = bad }
  save()
  if #bad == 0 then
    say(string.format('M1 test: road check passed, %d points, worst error %.0f mm', n, worst * 1000), 12)
  else
    say(string.format('M1 test: road check found problems, %d holes in %d points. See m1_test_report.json', missing, n), 20)
  end
end

local function finishRun()
  if not run then return end
  if run.time > 20 then
    table.sort(run.frames)
    local n = #run.frames
    local slow, k = 0, math.max(1, math.floor(n * 0.01))
    for i = n - k + 1, n do slow = slow + run.frames[i] end
    local result = {
      seconds = run.time, averageFps = n / run.time, slowest1PercentFps = k / slow,
      worstFrameMs = run.frames[n] * 1000, topSpeedKmh = run.top * 3.6, streaming = run.streaming,
      piecesLoaded = run.loaded, worstLoadMs = run.loadMs, collisionRebuilds = run.rebuilds, worstRebuildMs = run.rebuildMs, framesOver50Ms = run.over50, rescues = run.rescues,
    }
    report.drives[#report.drives + 1] = result
    save()
    say(string.format('M1 test: %.0f fps average, %.0f fps in the slowest 1%%, worst frame %.0f ms', result.averageFps, result.slowest1PercentFps, result.worstFrameMs), 15)
  end
  run = nil
end

local function recordFrame(veh, dt)
  local v = veh:getVelocity():length()
  local pos = veh:getPosition()
  local jumped = M.last and pos:distance(M.last) > 30 + v * dt * 2
  M.last = vec3(pos.x, pos.y, pos.z)
  if jumped or v > 140 then            -- placed or reset, not driven: start the recording again
    run, M.settle = nil, 1
    if stream then arrived(veh, pos) end
    return
  end
  if M.settle then
    M.settle = M.settle - dt
    if M.settle > 0 then return end
    M.settle = nil
  end
  if v > 8 and not run then
    run = { frames = {}, time = 0, top = 0, still = 0, loaded = 0, loadMs = 0, rebuilds = 0, rebuildMs = 0, rescues = 0, over50 = 0, streaming = stream ~= nil }
  end
  if not run then return end
  if v < 1 then
    run.still = run.still + dt
    if run.still > 2 then finishRun() end
    return
  end
  run.still = 0
  run.frames[#run.frames + 1] = dt
  run.time = run.time + dt
  if dt > 0.05 then run.over50 = run.over50 + 1 end
  run.top = math.max(run.top, v)
end

-- Piece loading: keeps only the pieces near the car and makes the others again as it approaches.
local function make(p)
  local o = createObject('TSStatic')
  if not o then return end
  o:setField('shapeName', 0, p.shape)
  o:setField('collisionType', 0, (stream and p.group == 'M1_ground') and 'None' or p.coll)
  o:setField('decalType', 0, 'None')
  o:setPosition(vec3(p.pos[1], p.pos[2], p.pos[3]))
  o.canSave = false
  o:registerObject(p.name)
  local group = scenetree.findObject(p.group) or scenetree.findObject('MissionGroup')
  if group then group:addObject(o) end
end

local function remove(p)
  local o = scenetree.findObject(p.name)
  if o then o:delete() end
end

-- A simple stand-in (M1_low) is shown wherever the full ground piece is not.
local function add(i)
  local p = data.pieces[i]
  make(p)
  stream.here[i] = true
  if RANGE[p.group].solid then stream.waiting[i] = true end
  local low = stream.low[i]
  if low then remove(low) end
end

local function drop(i)
  local p = data.pieces[i]
  local low = stream.low[i]
  if low then make(low) end
  remove(p)
  stream.here[i], stream.waiting[i] = nil, nil
end

local function rebuild()
  local t = hptimer()
  be:reloadCollision()
  local ms = t:stop()
  stream.waiting = {}
  if run then run.rebuilds = run.rebuilds + 1; run.rebuildMs = math.max(run.rebuildMs, ms) end
end

local function away(p, pos) return math.sqrt((p.pos[1] - pos.x) ^ 2 + (p.pos[2] - pos.y) ^ 2) end

-- Everything the car could touch, at once. Used at the start and when the car is placed somewhere else.
local function loadAround(pos)
  for i, p in ipairs(data.pieces) do
    local range = RANGE[p.group]
    if range and range.solid and not stream.here[i] and away(p, pos) < range.solid then add(i) end
  end
  if next(stream.waiting) then rebuild() end
end

local function streamStep(pos)
  local best, bestD, urgent, gone
  for i, p in ipairs(data.pieces) do
    local range = RANGE[p.group]
    if range then
      local d = away(p, pos)
      if stream.here[i] then
        if d > range.drop and not gone then
          drop(i)
          gone = true                  -- at most one piece removed and one made in a frame
        elseif stream.waiting[i] and d < range.solid then
          urgent = true
        end
      elseif d < range.make then
        local rank = range.solid and d - range.solid or d   -- what the car needs soonest comes first
        if not best or rank < bestD then best, bestD = i, rank end
      end
    end
  end
  if best then
    local t = hptimer()
    add(best)
    local ms = t:stop()
    if run then run.loaded = run.loaded + 1; run.loadMs = math.max(run.loadMs, ms) end
  end
  if urgent and (not best or bestD > 0) then rebuild() end
end

-- The car was reset or moved to a new place: make the road there solid, then put the car back where it arrived.
function arrived(veh, pos)
  loadAround(pos)
  stream.hold = { pos = vec3(pos.x, pos.y, pos.z), dir = veh:getDirectionVector(), wait = 0.5 }
  stream.falling = 0
end

local function guard(veh, dt)
  local pos = veh:getPosition()
  local hold = stream.hold
  if hold then
    hold.wait = hold.wait - dt
    if hold.wait <= 0 then
      stream.hold = nil
      if hold.pos.z - pos.z > 0.7 then spawn.safeTeleport(veh, hold.pos, quatFromDir(hold.dir, vec3(0, 0, 1))) end
    end
    return
  end
  -- With nothing to stand on, bring the car back to the last good place. A hidden floor at height 0 does not count.
  local under = castRayStatic(vec3(pos.x, pos.y, pos.z + 1), vec3(0, 0, -1), 300)
  if under < 30 and pos.z + 1 - under > 0.5 then
    stream.falling = 0
    stream.goodAge = (stream.goodAge or 9) + dt
    if stream.goodAge > 1 and under < 3 then
      stream.goodAge = 0
      stream.good = stream.nextGood
      stream.nextGood = { pos = vec3(pos.x, pos.y, pos.z + 0.3), dir = veh:getDirectionVector() }
    end
  else
    stream.falling = (stream.falling or 0) + dt
    if stream.falling > 1 and stream.good then
      stream.falling = 0
      if run then run.rescues = run.rescues + 1 end
      loadAround(stream.good.pos)
      spawn.safeTeleport(veh, stream.good.pos, quatFromDir(stream.good.dir, vec3(0, 0, 1)))
      say('M1 test: the car left the solid ground and was put back')
    end
  end
end

function M.streamTest(on)
  if not data then return end
  finishRun()
  if on == false then
    if stream then
      local old = stream
      stream = nil
      for i, p in ipairs(data.pieces) do
        if p.group == 'M1_side' then
          if old.here[i] then remove(p) end
        elseif p.group == 'M1_ground' then
          if old.here[i] then remove(p) elseif old.low[i] then remove(old.low[i]) end
          make(p)
        elseif RANGE[p.group] and not old.here[i] then
          make(p)
        end
      end
      be:reloadCollision()
    end
    say('M1 test: piece loading off')
  elseif not stream then
    local veh = getPlayerVehicle and getPlayerVehicle(0) or be:getPlayerVehicle(0)
    if not veh then return end
    local pos = veh:getPosition()
    local lows = {}
    stream = { here = {}, waiting = {}, low = {} }
    for _, p in ipairs(data.pieces) do
      if p.group == 'M1_low' then lows[p.name:sub(5)] = p end
    end
    for i, p in ipairs(data.pieces) do
      local range = RANGE[p.group]
      if p.group == 'M1_ground' then   -- made again without collision, or replaced by its stand-in
        stream.low[i] = lows[p.name:sub(8)]
        remove(p)
        if away(p, pos) < range.make then make(p); stream.here[i] = true elseif stream.low[i] then make(stream.low[i]) end
      elseif p.group == 'M1_side' then
        if away(p, pos) < range.make then make(p); stream.here[i] = true end
      elseif range then
        if away(p, pos) < range.drop then stream.here[i] = true else remove(p) end
      end
    end
    rebuild()
    say('M1 test: piece loading on. Drive at 110 km/h, then stop to save the result')
  end
end

-- For checks from the console: how many pieces of each kind are present while loading in pieces.
function M.streamInfo()
  local n = {}
  if stream then
    for i, p in ipairs(data.pieces) do
      if stream.here[i] then n[p.group] = (n[p.group] or 0) + 1 end
    end
  end
  return n
end

function M.onClientStartMission() reset() end

function M.onClientEndMission()
  finishRun()
  data, report, stream = nil, nil, nil
end

function M.onUpdate(dtReal)
  if not data then return end
  local veh = getPlayerVehicle and getPlayerVehicle(0) or be:getPlayerVehicle(0)
  if not veh then return end
  timer = timer or hptimer()
  local dt = timer:stopAndReset() / 1000
  clock = clock + dtReal
  if not aligned and clock > 1 then aligned = true; align(veh) end
  if not checked and clock > 5 then checked = true; roadCheck() end
  if clock < 7 then return end
  recordFrame(veh, dt)
  if stream then
    streamStep(veh:getPosition())
    guard(veh, dt)
  end
end

return M
