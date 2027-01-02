-- The forest part of the unbroken road. A fixed number of plants is made behind the loading screen, parked far below the map;
-- while driving, plants are only ever MOVED between there and the squares around the car. Adding, removing or deleting forest
-- items while the game runs crashed it (0.41), moving them is what the game itself does (core/dynamicProps).
local T = {}
local DIR = '/levels/m1_unbroken/trees/'
local MAKE, OFF = 550, 800         -- further out stand pictures
local DEEP = -3000
T.PER = 40                              -- plants moved in a frame
T.EVERY = 1                             -- plants are moved only in every so many frames, for tests
T.OPEN = 2                              -- square files read in a frame
T.OFF = false                           -- true: no plants at all, for tests
local index, data, kinds, free, leaving

local function matrix(x, y, z, turn)
  local h = turn / 2
  local m = QuatF(0, 0, math.sin(h), math.cos(h)):getMatrix()
  m:setPosition(vec3(x, y, z))
  return m
end

-- it: { item = , x, y, z, turn, size, kind }
local function move(it, x, y, z, turn, size)
  local old = it.item
  local from = T.KEYNEW and vec3(x, y, z) or old:getPosition()
  local new = data:updateItem(old:getKey(), from, kinds[it.kind], matrix(x, y, z, turn), size, old:getUid())
  if new then it.item = new end
  it.x, it.y, it.turn, it.size = x, y, turn, size
  T.stats.moved = T.stats.moved + 1
end

function T.start(i)
  index, data, kinds, free, leaving = i, nil, {}, {}, {}
  T.stats = { moved = 0, short = 0, made = 0 }
  local forest = scenetree.findObject('theForest')
  if not forest or T.OFF then return end
  data = forest:getData()
  local n, side = 0, 300
  for k, name in ipairs(i.plants) do
    kinds[k], free[k] = scenetree.findObject(name), {}
    if kinds[k] then
      for _ = 1, i.pool[k] do
        local x, y = (n % side - side / 2) * 40, (math.floor(n / side) - side / 2) * 40
        local item = data:createNewItem(kinds[k], matrix(x, y, DEEP, 0), 1)
        item = data:addItem(item) or item
        if type(item) == 'boolean' then log('E', 'm1_trees', 'addItem gives no item'); data = nil; return end
        free[k][#free[k] + 1] = { item = item, kind = k, x = x, y = y, turn = 0, size = 1 }
        n = n + 1
      end
    end
  end
  T.stats.made = n
  -- which place the game wants to find a plant by: the one it is at, or the one it goes to
  local it
  for k = 1, #i.plants do it = it or (free[k] and free[k][#free[k]]) end
  if not it then log('W', 'm1_trees', 'the plants of this road are not in this level'); data = nil; return end
  local x, y = it.x + 1000, it.y + 700
  for try = 1, 2 do
    T.KEYNEW = try == 2
    local ok = pcall(move, it, x, y, DEEP, 1, 1)
    local p = ok and it.item and it.item:getPosition()
    if p and math.abs(p.x - x) < 1 and math.abs(p.y - y) < 1 then T.moves = true; break end
    T.moves = false
  end
  if not T.moves then log('E', 'm1_trees', 'plants cannot be moved, the road stays without them'); data = nil end
end

local function open(set, k)
  local c = index.cells[k]
  local text = readFile(DIR .. c.f)
  local dx = index.sections[c.s].c[1] - index.sections[set.frame].c[1]
  local dy = index.sections[c.s].c[2] - index.sections[set.frame].c[2]
  local p, n = {}, 0
  for v in (text or ''):gmatch('[^ ]+') do n = n + 1; p[n] = tonumber(v) end   -- six numbers a plant: kind, x, y, z in cm, turn and size in thousandths
  set.trees[k] = { p = p, n = math.floor(n / 6), done = 0, items = {}, dx = dx, dy = dy, on = true }
end


local function plant(c, j)
  local p, i = c.p, j * 6
  local list = free[p[i + 1]]
  local it = list and table.remove(list)
  if not it then T.stats.short = T.stats.short + 1; return end
  move(it, p[i + 2] / 100 + c.dx, p[i + 3] / 100 + c.dy, p[i + 4] / 100 + (index.lift or 0), p[i + 5] / 1000, p[i + 6] / 1000)
  c.items[#c.items + 1] = it
end

local function work(c, left)           -- returns what is left of the budget
  if c.on then
    while left > 0 and c.done < c.n do plant(c, c.done); c.done = c.done + 1; left = left - 1 end
  else
    while left > 0 and #c.items > 0 do
      local it = table.remove(c.items)
      move(it, it.x, it.y, DEEP, it.turn, it.size)          -- straight down, out of sight
      table.insert(free[it.kind], it)
      left = left - 1
    end
  end
  return left
end

local function look(set, x, y)
  for s = math.max(1, set.frame - 1), math.min(#index.sections, set.frame + 1) do
    local sec = index.sections[s]
    local dx, dy = sec.c[1] - index.sections[set.frame].c[1], sec.c[2] - index.sections[set.frame].c[2]
    for k = sec.cells[1], sec.cells[2] do
      local c = index.cells[k]
      local d = math.sqrt((c.x + dx - x) ^ 2 + (c.y + dy - y) ^ 2) - 180
      local have = set.trees[k]
      if have then
        if d > OFF then have.on = false; leaving[#leaving + 1] = have; set.trees[k] = nil end
      elseif d < MAKE then set.trees[k] = { items = {}, done = 0, n = 1, on = true, unread = true } end
    end
  end
end

local function leave(left)
  while left > 0 and #leaving > 0 do
    left = work(leaving[#leaving], left)
    if #leaving[#leaving].items == 0 then table.remove(leaving) end
  end
  return left
end

function T.fill(set, x, y)
  if not data then return end
  set.trees = set.trees or {}
  look(set, x, y)
  leave(1e9)
  for k, c in pairs(set.trees) do
    if c.unread then open(set, k); c = set.trees[k] end
    work(c, 1e9)
  end
end

function T.step(set, x, y, clock)
  if not data then return end
  set.trees = set.trees or {}
  if (clock + set.frame * 17) % 45 == 0 then look(set, x, y) end
  if clock % T.EVERY ~= 0 then return end
  local left, read = leave(T.PER), 0
  for k, c in pairs(set.trees) do
    if left <= 0 then break end
    if c.unread and read < T.OPEN then open(set, k); c = set.trees[k]; read = read + 1 end   -- replaces a square that is already in the list
    if not c.unread and c.done < c.n then left = work(c, left) end
  end
end

function T.clear(set)                  -- the plants of a whole set go bit by bit in the next steps
  if not data then return end
  for _, c in pairs(set.trees or {}) do c.on = false; leaving[#leaving + 1] = c end
  set.trees = {}
end

function T.stop() index, data, kinds, free, leaving = nil, nil, nil, nil, nil end   -- the plants go with the level

return T
