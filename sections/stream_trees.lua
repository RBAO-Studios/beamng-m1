-- The forest part of the unbroken road: plants come and go in squares, read from small binary files.
local T = {}
local ffi = require('ffi')
local DIR, KEEP = '/levels/m1_unbroken/trees/', {}
local index, forest, data, kinds
local PER = 120                         -- plants a frame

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
  set.trees[k] = { raw = text, p = text and ffi.cast('const float*', text), n = text and math.floor(#text / 24) or 0, done = 0, items = {}, dx = dx, dy = dy, on = true }
end

local function plant(c, j)
  local p = c.p + j * 6
  local kind = kinds[p[0]]
  if not kind then return end
  local h = p[4] / 2
  local m = QuatF(0, 0, math.sin(h), math.cos(h)):getMatrix()
  m:setPosition(vec3(p[1] + c.dx, p[2] + c.dy, p[3]))
  local it = data:createNewItem(kind, m, p[5])
  data:addItem(it)
  c.items[#c.items + 1] = it
end

local function work(c, left)           -- returns what is left of the budget
  if c.on then
    while left > 0 and c.done < c.n do plant(c, c.done); c.done = c.done + 1; left = left - 1 end
  else
    while left > 0 and #c.items > 0 do data:removeItem(table.remove(c.items)); left = left - 1 end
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
  local left = PER
  for k, c in pairs(set.trees) do
    if left <= 0 then break end
    if c.on and c.done < c.n or not c.on then
      left = work(c, left)
      if not c.on and #c.items == 0 then set.trees[k] = nil end
    end
  end
end

function T.waiting(set) for _, c in pairs(set.trees or {}) do if c.on and c.done < c.n then return true end end return false end

function T.clear(set)
  for _, c in pairs(set.trees or {}) do c.on = false; if data then work(c, 1e9) end end
  set.trees = {}
end

return T
