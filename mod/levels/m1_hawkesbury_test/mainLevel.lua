-- M1 Hawkesbury River test level: automatic road check, frame rate log and an optional piece loading test.
-- Results are written to m1_test_report.json in the BeamNG user folder.
-- Console (GE-Lua): mainLevel.streamTest(true) starts the loading test, mainLevel.streamTest(false) ends it.
local M = {}

local DATA = '/levels/m1_hawkesbury_test/m1_test.json'
local REPORT = '/m1_test_report.json'
local LOAD_IN, LOAD_OUT = 1400, 1700   -- metres: pieces appear and disappear at these distances
local SOLID = 700                      -- metres: collision is rebuilt before a new piece gets this close

local data, report
local clock, aligned, checked = 0, false, false
local run                              -- frame times of the current drive
local stream = nil

local function say(text, seconds) ui_message(text, seconds or 8, 'm1test') end

local function save()
  if report then jsonWriteFile(REPORT, report, true) end
end

local function reset()
  data = jsonReadFile(DATA)
  report = { level = 'm1_hawkesbury_test', game = beamng_version or 'unknown', drives = {} }
  clock, aligned, checked, run, stream = 0, false, false, nil, nil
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
      piecesLoaded = run.loaded, worstLoadMs = run.loadMs, collisionRebuilds = run.rebuilds, worstRebuildMs = run.rebuildMs,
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
    return
  end
  if M.settle then
    M.settle = M.settle - dt
    if M.settle > 0 then return end
    M.settle = nil
  end
  if v > 8 and not run then
    run = { frames = {}, time = 0, top = 0, still = 0, loaded = 0, loadMs = 0, rebuilds = 0, rebuildMs = 0, streaming = stream ~= nil }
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
  run.top = math.max(run.top, v)
end

-- Piece loading test: keeps only the pieces near the car and makes the others again as it approaches.
local function make(p)
  local o = createObject('TSStatic')
  if not o then return end
  o:setField('shapeName', 0, p.shape)
  o:setField('collisionType', 0, p.coll)
  o:setField('decalType', 0, 'None')
  o:setPosition(vec3(p.pos[1], p.pos[2], p.pos[3]))
  o.canSave = false
  o:registerObject(p.name)
  local group = scenetree.findObject(p.group)
  if group then group:addObject(o) end
end

local function rebuild()
  local t = hptimer()
  be:reloadCollision()
  local ms = t:stop()
  stream.waiting = {}
  if run then run.rebuilds = run.rebuilds + 1; run.rebuildMs = math.max(run.rebuildMs, ms) end
end

local function streamStep(pos)
  local best, bestD, urgent
  for i, p in ipairs(data.pieces) do
    local d = math.sqrt((p.pos[1] - pos.x) ^ 2 + (p.pos[2] - pos.y) ^ 2)
    if stream.here[i] then
      if d > LOAD_OUT and not stream.gone then
        local o = scenetree.findObject(p.name)
        if o then o:delete() end
        stream.here[i], stream.waiting[i], stream.gone = nil, nil, true
      elseif stream.waiting[i] and d < SOLID then
        urgent = true
      end
    elseif d < LOAD_IN and (not best or d < bestD) then
      best, bestD = i, d
    end
  end
  stream.gone = nil                    -- at most one piece removed and one made in a frame
  if best then
    local t = hptimer()
    make(data.pieces[best])
    local ms = t:stop()
    stream.here[best], stream.waiting[best] = true, true
    if run then run.loaded = run.loaded + 1; run.loadMs = math.max(run.loadMs, ms) end
  elseif urgent then
    rebuild()
  end
end

function M.streamTest(on)
  if not data then return end
  finishRun()
  if on == false then
    if stream then
      for i, p in ipairs(data.pieces) do
        if not stream.here[i] then make(p) end
      end
      be:reloadCollision()
    end
    stream = nil
    say('M1 test: piece loading test off')
  else
    stream = stream or { here = {}, waiting = {} }
    for i in ipairs(data.pieces) do stream.here[i] = true end
    say('M1 test: piece loading test on. Drive at 110 km/h, then stop to save the result')
  end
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
  clock = clock + dtReal
  if not aligned and clock > 1 then aligned = true; align(veh) end
  if not checked and clock > 5 then checked = true; roadCheck() end
  if clock < 7 then return end
  if stream then streamStep(veh:getPosition()) end
  recordFrame(veh, dtReal)
end

return M
