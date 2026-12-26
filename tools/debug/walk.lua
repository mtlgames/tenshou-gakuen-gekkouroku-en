-- Shows every string of one script in the game's own box, one after the other (tools/debug/walk.py drives it).
--   --var "PATHNAME='out/scr/dat/s0104.dat'" --var "ITEMS=[[C:/.../items.txt]]" with --state-in <a titlemenu state of the ISO>
-- An item: "number jump stop kind shot": run from offset jump to offset stop, where a dialogue waits for a button (kind w)
-- or the command is over (kind c; then a wait command elsewhere in the script holds the screen). shot 1: a picture.
-- Logs "TEXT <number in hex>" when the string has been drawn. HOLD: the offset of a wait command.
local PLAY, PATH, STEP = 0x1330e8, 0x1ccfe8, 0x133848  -- as in warp.lua

local items = {}
for line in io.lines(ITEMS) do
  local n, jump, stop, kind, shot = line:match("^(%x+) (%x+) (%x+) (%a) (%d)")
  items[#items + 1] = { n = n, jump = tonumber(jump, 16), stop = tonumber(stop, 16), kind = kind, shot = shot == "1" }
end
local hold = tonumber(HOLD, 16)

local function str(a) return (pcsx2.read_bytes(a, 64):match("^[^%z]*")) end

local loaded, base, k, waiting, since, moved = false, nil, 0, false, 0, 0

L.on_exec(PLAY, function()
  if loaded or str(PATH) ~= "out/scr/dat/s0101.dat" then return end
  loaded = true
  L.log("scene at frame " .. L.frame)
  pcsx2.write_bytes(PATH, PATHNAME .. "\0")
end)

L.on_exec(STEP, function()
  if not loaded or (pcsx2.get_reg("s1") & 0xffffffff) ~= 0 then return end
  pcsx2.write32((pcsx2.get_reg("gp") & 0xffffffff) - 0x7D1C, 0)  -- frames a character takes
  local stream = pcsx2.read32(pcsx2.get_reg("s2") & 0xffffffff) & 0xffffffff
  local p = pcsx2.read32(stream + 0x20) & 0xffffffff
  if p == 0 then return end
  if not base then
    if pcsx2.read_bytes(p - 8, 4) == "OBJ\0" then base = p - 8 end
    return
  end
  local off = p - base
  local function next_item()
    k, waiting, moved = k + 1, false, L.frame
    if k > #items then L.log("WALKED " .. #items); L.stop(); return end
    pcsx2.write32(stream + 0x20, base + items[k].jump)
  end
  if k == 0 then  -- the script sets up its own box and background until its first message
    if pcsx2.read8(p) == 1 or L.frame > 3000 then next_item() end
    return
  end
  if k > #items then return end
  local it = items[k]
  if waiting then
    next_item()
  elseif off >= it.stop or off < it.jump then
    L.log("TEXT " .. it.n)
    if TIMES then L.log("took " .. L.frame - moved) end
    waiting, since = true, L.frame
    if it.kind == "c" then pcsx2.write32(stream + 0x20, base + hold) end
  end
end)

L.on_frame(function(n)
  if not base then return end
  local it = items[k]
  if not it then return end
  if waiting then
    local age = n - since
    if it.shot and age == 20 then L.shot("t" .. it.n .. ".png") end
    local from = it.shot and 22 or 3
    if age >= from and (age - from) % 14 == 0 then L.press("circle", 5); L.press("-", 4) end
    if age > 400 then L.log("STUCK " .. it.n); L.stop() end
  elseif k > 0 then  -- a choice, a long text or an effect wants a button
    local age = n - moved
    if it.shot and age == 60 and it.kind == "c" then L.shot("t" .. it.n .. ".png") end
    if age >= (it.shot and 65 or 25) and age % 15 == 0 then L.press("circle", 5); L.press("-", 4) end
    if age > 600 then L.log("STUCK " .. it.n); L.stop() end
  end
end)

L.press("circle", 8)  -- New Game
L.press("-", 8)
