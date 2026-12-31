-- Hand-over between the M1 sections: driving to the end of the road loads the next section with the same vehicle.
-- mainLevel.lua: extensions.load('m1_handover'); m1_handover.setLevel(data)    (data = m1_test.json)
-- The route map uses m1_handover.go(target).
local M = {}
local NOTE = '/temp/m1_handover.json'  -- read once by the next section, then deleted
local TELL, GO = 700, 150              -- metres before the end of the road: message, loading
local TOP = 40                         -- m/s, the most a car is given on arrival
local data                             -- m1_test.json of the loaded section
local s                                -- state in this section
local timer                            -- real time between frames

local function say(text, seconds) ui_message(text, seconds or 10, 'm1handover') end

local function installed(name)
  for _, l in ipairs(core_levels.getList()) do
    if l.levelName == name then return true end
  end
  return false
end

-- target = { level, spawn, title, pos = {x,y,z} or nil, dir = {x,y,z} or nil }, speed in m/s or nil
function M.go(target, speed)
  if not installed(target.level) then
    say('This section is not installed: ' .. (target.title or target.level), 12)
    return false
  end
  local veh, vehicle = getPlayerVehicle(0), nil
  if veh then
    local shine, plate = veh:getMetallicPaintData(), core_vehicles.getVehicleLicenseText(veh)
    vehicle = { veh.JBeam, {
      config = veh.partConfig,
      licenseText = plate ~= '' and plate or nil,
      paint = createVehiclePaint(veh.color, shine[1]),
      paint2 = createVehiclePaint(veh.colorPalette0, shine[2]),
      paint3 = createVehiclePaint(veh.colorPalette1, shine[3]),
    } }
  end
  jsonWriteFile(NOTE, { level = target.level, pos = target.pos, dir = target.dir, speed = speed or 0, time = os.time() }, true)
  if s then s.gone = true end
  freeroam_freeroam.startFreeroamByName(target.level, target.spawn, nil, vehicle)
  return true
end

-- The engine is started behind the loading screen; brake, gear and speed follow one second after it has gone.
local START = 'electrics.setIgnitionLevel(2) electrics.setIgnitionLevel(3)'
-- Arcade gearboxes pick a gear with the first throttle. Realistic automatics have to be put into D.
local ROLL = [[
input.event("parkingbrake", 0, FILTER_DIRECT)
local c, g = controller.mainController, powertrain.getDevice("gearbox")
if c and c.shiftToGearIndex and g and electrics.values.gearboxMode == "realistic" then
  local auto = g.type == "automaticGearbox" or g.type == "cvtGearbox" or g.type == "dctGearbox"
  c.shiftToGearIndex(auto and 2 or 0)
end
]]

-- Runs in every frame until it returns true.
local function arrive(veh, dt)
  if not s.note then
    local note = jsonReadFile(NOTE)
    if not note then return true end
    FS:removeFile(NOTE)
    if note.level ~= data.level or os.time() - (note.time or 0) > 300 then return true end
    s.note, s.wait = note, 0
    if note.pos and note.dir then
      local p, d = note.pos, note.dir
      spawn.safeTeleport(veh, vec3(p[1], p[2], p[3]), quatFromDir(vec3(d[1], d[2], d[3]), vec3(0, 0, 1)))
    end
    if note.speed < 3 then return true end
    veh:queueLuaCommand(START)
  end
  if core_gamestate.loading() then s.wait = 0 return false end
  s.wait = s.wait + dt
  if s.wait > 1 and not s.rolling then s.rolling = true; veh:queueLuaCommand(ROLL) end
  if s.wait < 1.3 then return false end
  local speed, dir = math.min(s.note.speed, TOP), veh:getDirectionVector()
  veh:applyClusterVelocityScaleAdd(veh:getRefNodeId(), 1, dir.x * speed, dir.y * speed, dir.z * speed)
  return true
end

local function watchEnd(veh, dt)
  local pos, vel = veh:getPosition(), veh:getVelocity()
  local v = vel:length()
  if s.last and pos:distance(s.last) > 30 + v * dt * 2 then s.driven, s.told = 0, false end  -- placed, not driven
  if s.last and v > 3 then s.driven = s.driven + math.min(v * dt, 20) end
  s.last = vec3(pos.x, pos.y, pos.z)
  if s.driven < 300 or v < 8 then return end
  for _, e in ipairs(s.ends) do
    local left = pos:distance(e.stop)
    if left < TELL and vel:dot(e.dir) > 0.7 * v and (e.stop - pos):dot(e.dir) > -40 then
      if not s.told then
        s.told = true
        say('Next section: ' .. (e.to.title or e.to.level) .. '. Keep steering when it appears.')
      end
      if left < GO then
        s.gone = true                  -- one try in each section, so it can never repeat itself
        M.go(e.to, v)
        return
      end
    end
  end
end

function M.setLevel(d)
  data, s, timer = d, nil, nil
  if not data then return end
  s = { driven = 0, clock = 0, ends = {} }
  for side, to in pairs({ nb = data.nextLevel, sb = data.prevLevel }) do
    local p = data.path and data.path[side]
    if p and #p > 1 then
      local a, b = p[#p - 1], p[#p]
      local stop = vec3(b[1], b[2], b[3])
      s.ends[#s.ends + 1] = { stop = stop, dir = (stop - vec3(a[1], a[2], a[3])):normalized(), to = to }
    end
  end
end

function M.onUpdate(dtReal)
  if not s or s.gone then return end
  local veh = getPlayerVehicle(0)
  if not veh then return end
  timer = timer or hptimer()
  local dt = timer:stopAndReset() / 1000
  s.clock = s.clock + dtReal
  if not s.arrived then
    if s.clock > 1.5 then s.arrived = arrive(veh, dt) end   -- mainLevel.lua turns the car in the first second
    return
  end
  watchEnd(veh, dt)
end

function M.onClientEndMission() M.setLevel(nil) end

return M
