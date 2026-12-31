-- The forest part of the unbroken road: plants come and go in squares, read from small text files.
local T = {}
local DIR, KEEP = '/levels/m1_unbroken/trees/', {}
local index, forest, data, kinds
T.PER = 40                              -- plants a frame

function T.start(i)
  index = i
  forest = scenetree.findObject('theForest')
  data = forest and forest:getData()
  kinds = {}
  for n, name in ipairs(i.plants) do kinds[n] = scenetree.findObject(name) end
end

local function open(set, k)
  local c = index.cells[k]
  local text = readFile(DIR .. c.f)
  local dx = index.sections[c.s].c[1] - index.sections[set.frame].c[1]
  local dy = index.sections[c.s].c[2] - index.sections[set.frame].c[2]
  local p, n = {}, 0
  for v in (text or ''):gmatch('[^ ]+') do n = n + 1; p[n] = tonumber(v) end   -- six numbers a plant: kind, x, y, z in cm, turn and size in thousandths
  set.trees[k] = { p = p, n = math.floor(n / 6), done = 0, dx = dx, dy = dy, on = true }
end

-- How squares go again (T.MODE):
--  'own'   every square is a Forest object of its own and goes as a whole (no single plant is ever taken out)
--  'fresh' the plants of a square are looked up in the forest again just before they are taken out
--  'keep'  nothing goes while driving, only when the car is put somewhere else
T.MODE = 'own'
local count = 0

local function plant(c, j)
  local p, i = c.p, j * 6
  local kind = kinds[p[i + 1]]
  if not kind then return end
  local h = p[i + 5] / 2000
  local m = QuatF(0, 0, math.sin(h), math.cos(h)):getMatrix()
  m:setPosition(vec3(p[i + 2] / 100 + c.dx, p[i + 3] / 100 + c.dy, p[i + 4] / 100))
  if not c.data then
    if T.MODE == 'own' then
      count = count + 1
      local f = createObject('Forest')
      f.canSave = false
      f:registerObject('m1trees_' .. count)
      c.forest, c.data = f, f:getData()
    else
      c.data = data
    end
    c.x0, c.x1, c.y0, c.y1 = 1e9, -1e9, 1e9, -1e9
  end
  local x, y = p[i + 2] / 100 + c.dx, p[i + 3] / 100 + c.dy
  c.x0, c.x1, c.y0, c.y1 = math.min(c.x0, x), math.max(c.x1, x), math.min(c.y0, y), math.max(c.y1, y)
  c.data:addItem(c.data:createNewItem(kind, m, p[i + 6] / 1000))
  c.size = (c.size or 0) + 1
end

local function work(c, left)           -- returns what is left of the budget
  if c.on then
    while left > 0 and c.done < c.n do plant(c, c.done); c.done = c.done + 1; left = left - 1 end
  elseif c.forest then
    c.forest:delete()
    c.forest, c.data, c.size, left = nil, nil, 0, left - 40
  elseif T.MODE == 'keep' and left < 1e8 then
    return left
  elseif (c.size or 0) > 0 then
    -- one plant at a time, each looked up anew: a list goes out of date as soon as one plant is gone
    while left > 0 do
      local found
      for _, it in ipairs(c.data:getItemsCircle(vec3((c.x0 + c.x1) / 2, (c.y0 + c.y1) / 2, 0), 180)) do
        local q = it:getPosition()
        if q.x >= c.x0 - .01 and q.x <= c.x1 + .01 and q.y >= c.y0 - .01 and q.y <= c.y1 + .01 then found = it; break end
      end
      if not found then c.size = 0; break end
      c.data:removeItem(found)
      left = left - 1
    end
  end
  return left
end

local function look(set, x, y, make, off)
  for s = math.max(1, set.frame - 1), math.min(#index.sections, set.frame + 1) do
    local sec = index.sections[s]
    if sec.cells then
      local dx, dy = sec.c[1] - index.sections[set.frame].c[1], sec.c[2] - index.sections[set.frame].c[2]
      for k = sec.cells[1], sec.cells[2] do
        local c = index.cells[k]
        local d = math.sqrt((c.x + dx - x) ^ 2 + (c.y + dy - y) ^ 2) - 180
        local have = set.trees[k]
        if not have and d < make then open(set, k) elseif have and d > off then have.on = false elseif have and d < make then have.on = true end
      end
    end
  end
end

function T.fill(set, x, y)
  if not data then return end
  set.trees = set.trees or {}
  look(set, x, y, 1700, 2100)
  for _, c in pairs(set.trees) do work(c, 1e9) end
end

function T.step(set, x, y, clock)
  if not data then return end
  set.trees = set.trees or {}
  if (clock + set.frame * 17) % 45 == 0 then look(set, x, y, 1700, 2100) end
  local left = T.PER
  for k, c in pairs(set.trees) do
    if left <= 0 then break end
    if c.on and c.done < c.n or not c.on then
      left = work(c, left)
      if not c.on and (c.size or 0) == 0 then set.trees[k] = nil end
    end
  end
end

function T.waiting(set) for _, c in pairs(set.trees or {}) do if c.on and c.done < c.n then return true end end return false end

function T.clear(set)
  for _, c in pairs(set.trees or {}) do c.on = false; if data then work(c, 1e9) end end
  set.trees = {}
end

return T
