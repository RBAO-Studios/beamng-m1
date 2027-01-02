-- M1 without loading screens: starts the streaming, logs frame rates, freezes and holes under the car.
-- Results are written to m1_test_report.json in the BeamNG user folder.
local M = {}

local DATA = '/levels/m1_unbroken/index.json'
local REPORT = '/m1_test_report.json'
local data, report
local clock, aligned, checked = 0, false, false
local run                              -- frame times of the current drive
local timer                            -- real time between frames: dtReal hides long freezes

local function say(text, seconds) ui_message(text, seconds or 8, 'm1test') end

local function save()
  if report then jsonWriteFile(REPORT, report, true) end
end

local function reset()
  data = jsonReadFile(DATA)
  report = { level = 'm1_unbroken', game = beamng_version or 'unknown', drives = {}, holes = {}, freezes = {} }
  clock, aligned, checked, run, timer = 0, false, false, nil, nil
  M.last, M.settle, M.kept, M.path = nil, nil, 0, nil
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
      worstFrameMs = run.frames[n] * 1000, topSpeedKmh = run.top * 3.6,
      framesOver50Ms = run.over50, stream = m1_stream and m1_stream.info(),
    }
    report.drives[#report.drives + 1] = result
    save()
    say(string.format('M1 test: %.0f fps average, %.0f fps in the slowest 1%%, worst frame %.0f ms', result.averageFps, result.slowest1PercentFps, result.worstFrameMs), 15)
  end
  run = nil
end

local function recordFrame(veh, dt)
  local v = veh:getVelocity():length()
  if m1_stream and m1_stream.quiet and run then v = M.speed or 30 end
  M.speed = v
  local pos = veh:getPosition()
  local moved = m1_stream and m1_stream.shifts ~= M.shifts      -- the car was moved to the next map centre: still the same drive
  if moved then M.shifts = m1_stream.shifts end
  local jumped = M.last and not moved and pos:distance(M.last) > 30 + math.min(v, 150) * dt * 2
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
    run = { frames = {}, time = 0, top = 0, still = 0, over50 = 0 }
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
  if dt > 0.1 and #report.freezes < 300 then
    report.freezes[#report.freezes + 1] = { ms = math.floor(dt * 1000), second = math.floor(run.time), frame = m1_stream.info().frame, x = math.floor(pos.x), y = math.floor(pos.y), shift = moved }
  end
  run.top = math.max(run.top, v)
end

-- Solid road under and ahead of the car, twice a second.
local function under(veh)
  local pos, v = veh:getPosition(), veh:getVelocity()
  for _, t in ipairs({ 0, 1.5 }) do
    if v:length() > 5 and #report.holes < 200 then
      if castRayStatic(vec3(pos.x + v.x * t, pos.y + v.y * t, pos.z + 6), vec3(0, 0, -1), 60) > 59 then
        report.holes[#report.holes + 1] = { ahead = t, frame = m1_stream.info().frame, x = math.floor(pos.x), y = math.floor(pos.y) }
      end
    end
  end
end

-- For tests: the next metres of road as positions in the frame the car is in now. side: 'nb' or 'sb'
function M.ahead(side, metres)
  local veh = getPlayerVehicle(0)
  local p, c = veh:getPosition(), data.sections[m1_stream.info().frame].c
  local list, best, bd = data.paths[side], 1, math.huge
  for i, q in ipairs(list) do
    local d = (q[1] - c[1] - p.x) ^ 2 + (q[2] - c[2] - p.y) ^ 2
    if d < bd then best, bd = i, d end
  end
  local out = {}
  for i = best + 1, math.min(#list, best + math.floor(metres / 20)) do out[#out + 1] = { list[i][1] - c[1], list[i][2] - c[2], list[i][3] } end
  return out
end

-- The game can still have this file loaded when another level starts: then it must do nothing there.
local function elsewhere(path)
  if type(path) ~= 'string' or path == '' then path = getMissionFilename and getMissionFilename() or '' end
  return path ~= '' and not path:lower():find('/m1_unbroken/', 1, true)
end

local function begin()
  extensions.load('m1_streamTrees', 'm1_stream', 'm1_map')
  m1_stream.trees = m1_streamTrees
  m1_streamTrees.start(data)
  m1_stream.error = nil
  m1_stream.start(data)
  extensions.load('m1_traffic')
  if m1_traffic then m1_traffic.start() end
  if m1_map then
    m1_map.unbroken = true
    m1_map.onOtherSection = function(target)
      for n, s in ipairs(data.sections) do
        if '/levels/' .. target.level == s.level then
          m1_stream.place(n, vec3(target.pos[1], target.pos[2], target.pos[3] + (data.lift or 0)), vec3(target.dir[1], target.dir[2], target.dir[3]))
          return
        end
      end
      say('That place is not part of this drive yet.')
    end
  end
end

local function leave(gone)
  if m1_traffic then pcall(m1_traffic.stop) end
  if m1_stream then pcall(m1_stream.stop, gone) end
  if m1_map then m1_map.onOtherSection = nil; m1_map.unbroken = nil end
  data, report, run = nil, nil, nil
end

function M.onClientStartMission(path)
  if elsewhere(path) then leave(true); return end
  reset()
  if not data then return end
  local ok, err = pcall(begin)           -- an error here would leave the game on its loading screen for good
  if not ok then log('E', 'm1_unbroken', 'start: ' .. tostring(err)); leave() end
end

function M.onClientEndMission()
  pcall(finishRun)
  leave()
  -- When a level is started directly from another one (tools, world editor), the game forgets to unload this file, and the
  -- next level would get it in place of its own. Not in the middle of the hook: the other files still have to hear it.
  pcall(function()
    extensions.setCompletedCallback('onClientEndMission', function() if rawget(_G, 'mainLevel') == M then extensions.unload('mainLevel') end end)
  end)
end

function M.onExtensionUnloaded() leave(elsewhere()) end

local tick = 0
local function update(dtReal)
  if not data then return end
  local veh = getPlayerVehicle(0)
  if not veh or m1_stream.error or not m1_stream.info().frame then return end
  timer = timer or hptimer()
  local dt = timer:stopAndReset() / 1000
  clock = clock + dtReal
  if clock < 5 then return end
  recordFrame(veh, dt)
  tick = tick + dtReal
  if tick > 0.5 and not m1_stream.quiet then tick = 0; under(veh) end
end

local broken = false
function M.onUpdate(dtReal)            -- an error switches the measuring off, it must not come back every frame
  if broken then return end
  local ok, err = pcall(update, dtReal)
  if not ok then broken = true; log('E', 'm1_unbroken', tostring(err)) end
end

return M
