-- Map of the whole M1/A1 route, whichever section is loaded. Drawn from /art/m1/route.json.
local M = {}
local im = ui_imgui
local route, open, wanted
local here = {}                         -- section, centre
local view = { x = 0, y = 0, scale = 0, follow = false }
local col = {}
local SHOW = { places = im.BoolPtr(true), stops = im.BoolPtr(true) }

local function rgba(r, g, b, a) return im.GetColorU322(im.ImVec4(r, g, b, a or 1)) end

local function load()
  route = jsonReadFile('/art/m1/route.json')
  if not route then return end
  local x0, y0, x1, y1 = math.huge, math.huge, -math.huge, -math.huge
  for _, s in ipairs(route.sections) do
    for _, p in ipairs(s.line) do
      x0, x1, y0, y1 = math.min(x0, p[1]), math.max(x1, p[1]), math.min(y0, p[2]), math.max(y1, p[2])
    end
  end
  route.box = { x0, y0, x1, y1 }
end

local function whole(w, h)
  local b = route.box
  view.x, view.y = (b[1] + b[3]) / 2, (b[2] + b[4]) / 2
  view.scale = math.min(w / (b[3] - b[1]), h / (b[4] - b[2])) * 0.92
  view.follow = false
end

local function car()
  local veh = getPlayerVehicle and getPlayerVehicle(0)
  if not veh or not here.c then return end
  local p, d = veh:getPosition(), veh:getDirectionVector()
  return p.x + here.c[1], p.y + here.c[2], d.x, d.y
end

-- Kilometres from Wahroonga of the point on the route closest to a position.
local function along(x, y)
  local best, km = math.huge, 0
  for _, s in ipairs(route.sections) do
    local l = s.line
    for i = 1, #l - 1 do
      local ax, ay, bx, by = l[i][1], l[i][2], l[i + 1][1], l[i + 1][2]
      local vx, vy = bx - ax, by - ay
      local t = math.max(0, math.min(1, ((x - ax) * vx + (y - ay) * vy) / math.max(1, vx * vx + vy * vy)))
      local dx, dy = ax + vx * t - x, ay + vy * t - y
      local d = dx * dx + dy * dy
      if d < best then best, km = d, l[i][3] + (l[i + 1][3] - l[i][3]) * t end
    end
  end
  return km / 1000
end

local function go(p)
  local s = route.sections[p.section]
  local target = { level = s.level, spawn = p.name,
    pos = { p.pos[1] - s.c[1], p.pos[2] - s.c[2], p.pos[3] }, dir = p.dir }
  if p.section == here.section and not M.unbroken then
    local veh = getPlayerVehicle(0)
    if veh then spawn.safeTeleport(veh, vec3(target.pos[1], target.pos[2], target.pos[3]), quatFromDir(vec3(target.dir[1], target.dir[2], target.dir[3]), vec3(0, 0, 1))) end
    view.follow = true
  elseif M.onOtherSection then
    M.onOtherSection(target)               -- the unbroken map places the car itself: it stands higher and loads the road there first
    view.follow = true
  end
end

local function canvas(w, h)
  local o = im.GetCursorScreenPos()
  im.InvisibleButton('m1mapcanvas', im.ImVec2(w, h))
  local hover, io = im.IsItemHovered(), im.GetIO()
  if view.scale == 0 then whole(w, h) end
  local cx, cy, dx, dy = car()
  if view.follow and cx then view.x, view.y = cx, cy end
  local mx, my = io.MousePos.x - o.x - w / 2, io.MousePos.y - o.y - h / 2
  if hover and io.MouseWheel ~= 0 then
    local z = math.max(0.0005, math.min(0.4, view.scale * (1.25 ^ io.MouseWheel)))
    if not view.follow then
      view.x, view.y = view.x + mx / view.scale - mx / z, view.y - my / view.scale + my / z
    end
    view.scale = z
  end
  if im.IsItemActive() and im.IsMouseDragging(0) then
    view.follow = false
    view.x, view.y = view.x - io.MouseDelta.x / view.scale, view.y + io.MouseDelta.y / view.scale
  end
  local dl, k = im.GetWindowDrawList(), view.scale
  local function at(x, y) return o.x + w / 2 + (x - view.x) * k, o.y + h / 2 - (y - view.y) * k end
  local function inside(x, y, m) return x > o.x - m and x < o.x + w + m and y > o.y - m and y < o.y + h + m end
  im.PushClipRect(o, im.ImVec2(o.x + w, o.y + h), true)
  im.ImDrawList_AddRectFilled(dl, o, im.ImVec2(o.x + w, o.y + h), col.ground)
  for i, s in ipairs(route.sections) do
    local c = i == here.section and col.now or i % 2 == 0 and col.road2 or col.road
    local px, py = at(s.line[1][1], s.line[1][2])
    for j = 2, #s.line do
      local x, y = at(s.line[j][1], s.line[j][2])
      if j == #s.line or math.abs(x - px) + math.abs(y - py) > 3 then   -- small steps cannot be seen
        if inside(x, y, 60) or inside(px, py, 60) or inside((x + px) / 2, (y + py) / 2, 60) then
          im.ImDrawList_AddLine(dl, im.ImVec2(px, py), im.ImVec2(x, y), c, k > 0.02 and 5 or 3)
        end
        px, py = x, y
      end
    end
  end
  local used, tip = {}, nil
  local function label(x, y, text, c)
    for _, u in ipairs(used) do
      if math.abs(u[2] - y) < 15 and x < u[1] + u[3] and u[1] < x + #text * 7 then return end
    end
    used[#used + 1] = { x, y, #text * 7 }
    im.ImDrawList_AddText1(dl, im.ImVec2(x + 8, y - 8), c, text)
  end
  if cx then used[1] = { at(cx, cy) } ; used[1][3] = 14 end
  if SHOW.stops[0] then
    for _, p in ipairs(route.stops) do
      local x, y = at(p.pos[1], p.pos[2])
      if p.section > 0 and inside(x, y, 0) then
        im.ImDrawList_AddCircleFilled(dl, im.ImVec2(x, y), k > 0.004 and 4 or 2, p.kind == 'service' and col.fuel or col.rest)
        if hover and math.abs(mx + o.x + w / 2 - x) < 7 and math.abs(my + o.y + h / 2 - y) < 7 then
          tip = string.format('%s\n%s, %s, km %.0f', p.name, p.kind == 'service' and 'Service centre' or 'Rest area', p.side, p.km)
        end
        if k > 0.004 then label(x, y, p.name, col.dim) end
      end
    end
  end
  if SHOW.places[0] then
    for _, p in ipairs(route.places) do
      local x, y = at(p.pos[1], p.pos[2])
      if inside(x, y, 0) then
        im.ImDrawList_AddCircleFilled(dl, im.ImVec2(x, y), k > 0.004 and 3 or 1.5, col.text)
        label(x, y, (p.title:gsub(', northbound$', ''):gsub(', southbound$', ''):gsub('^Northbound start, ', ''):gsub('^Southbound start, ', '')), col.text)
      end
    end
  end
  if cx then                             -- the car
    local x, y = at(cx, cy)
    local n = math.max(0.001, math.sqrt(dx * dx + dy * dy)); dx, dy = dx / n * 10, -dy / n * 10
    im.ImDrawList_AddTriangleFilled(dl, im.ImVec2(x + dx, y + dy), im.ImVec2(x - dx * .7 - dy * .7, y - dy * .7 + dx * .7), im.ImVec2(x - dx * .7 + dy * .7, y - dy * .7 - dx * .7), col.car)
  end
  im.PopClipRect()
  if tip then im.SetTooltip(tip) end
end

local function window()
  im.SetNextWindowSize(im.ImVec2(960, 720), im.Cond_FirstUseEver)
  if im.Begin('M1 / A1 route map', open) then
    local cx, cy = car()
    if cx then
      M.tick = (M.tick or 0) + 1
      if not M.km or M.tick % 30 == 0 then M.km = along(cx, cy) end
      local last = route.sections[#route.sections]
      im.Text(string.format('%.1f km from Wahroonga, %.1f km to the northern end', M.km, last.to / 1000 - M.km))
    else
      im.Text('No car')
    end
    if im.Button('Whole route') then view.scale = 0 end
    im.SameLine(); if im.Button('My car') then view.follow = true; view.scale = math.max(view.scale, 0.03) end
    im.SameLine(); im.Checkbox('Places', SHOW.places)
    im.SameLine(); im.Checkbox('Rest areas and service centres', SHOW.stops)
    local a = im.GetContentRegionAvail()
    local w, h = math.max(150, a.x - 440), math.max(150, a.y)
    canvas(w, h)
    im.SameLine()
    im.BeginChild1('m1places', im.ImVec2(430, h), true)
    for i, s in ipairs(route.sections) do
      if im.CollapsingHeader1(string.format('%d. %s%s', i, s.title, i == here.section and '  (here)' or '')) then
        for n, p in ipairs(route.places) do
          if p.section == i and im.Selectable1(p.title .. '##' .. n) then wanted = p end
        end
      end
    end
    im.EndChild()
  end
  im.End()
  if wanted then
    if wanted.section == here.section or M.unbroken then go(wanted); wanted = nil else
      im.SetNextWindowSize(im.ImVec2(380, 0), im.Cond_Always)
      if im.Begin('Go to another section') then
        im.TextWrapped(string.format('%s is in section %d, %s. The game has to load it.', wanted.title, wanted.section, route.sections[wanted.section].title))
        if im.Button('Load and go') then go(wanted); wanted = nil end
        im.SameLine(); if im.Button('Stay here') then wanted = nil end
      end
      im.End()
    end
  end
end

-- section: number of the loaded section, or nil when no M1 section is loaded
function M.setSection(section)
  if not route then load() end
  here = {}
  if route and section and route.sections[section] then here = { section = section, c = route.sections[section].c } end
end

function M.toggle() if open then open[0] = not open[0] end end

function M.draw()
  if not route or not here.section then return end
  if not col.text then
    col = { ground = rgba(.12, .17, .14), road = rgba(.62, .66, .7), road2 = rgba(.45, .52, .6), now = rgba(.25, .8, .45), text = rgba(.95, .95, .95),
      dim = rgba(.7, .75, .8), fuel = rgba(1, .72, .2), rest = rgba(.35, .65, 1), car = rgba(1, .25, .2) }
    open = im.BoolPtr(false)
  end
  if open[0] then window() else
    im.SetNextWindowPos(im.ImVec2(12, 120), im.Cond_FirstUseEver)
    if im.Begin('M1##m1mapbutton', nil, im.flags(im.WindowFlags_NoTitleBar, im.WindowFlags_AlwaysAutoResize, im.WindowFlags_NoCollapse)) then
      if im.Button('M1 route map') then open[0] = true end
    end
    im.End()
  end
end

M.onUpdate = M.draw
function M.onClientEndMission() M.setSection(nil) end

return M
