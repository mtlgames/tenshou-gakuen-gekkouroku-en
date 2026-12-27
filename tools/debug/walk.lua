-- Shows every string of one script in the game's own box, one after the other (tools/debug/walk.py drives it).
--   --var "PATHNAME='out/scr/dat/s0104.dat'" --var "ITEMS=[[C:/.../items.txt]]" with --state-in <a titlemenu state of the ISO>
-- An item: "number jump stop kind shot": run from offset jump to offset stop, where a dialogue waits for a button (kind w)
-- or the command is over (kind c; then a wait command elsewhere in the script holds the screen); kind m is an option of a
-- choice: the script runs on until the menu is open, one picture for all its options. shot 1: a picture.
-- Logs "TEXT <number in hex>" when the string has been drawn. HOLD: the offset of a wait command. EARLY=1: don't wait for the
-- script's first message (some start with a movie or another script and never come to one).
local PLAY, PATH, STEP = 0x1330e8, 0x1ccfe8, 0x133848  -- as in warp.lua

local items = {}
for line in io.lines(ITEMS) do
  local n, jump, stop, kind, shot = line:match("^(%x+) (%x+) (%x+) (%a) (%d)")
  items[#items + 1] = { n = n, jump = tonumber(jump, 16), stop = tonumber(stop, 16), kind = kind, shot = shot == "1" }
end
local hold = tonumber(HOLD, 16)

local function str(a) return (pcsx2.read_bytes(a, 64):match("^[^%z]*")) end

-- wait 120 frames (the title screen's fade-out), away with all pictures, fade in at once: as in pics.lua;
-- and open the text window (some scripts go on in the window of the one before) with an
-- empty message, as a wait command before the first message ends the script
local FADE_IN = "\x59\0\x78\0\0\0" .. "\x25\x02\x22\x02\x2d\0\x29\x02" .. "\x44\0\0\0\0\0\1\0\0\0" .. "\x2e\1\1\0\0" .. "\x59\0\x14\0\0\0" .. "\1\1\0\n"
local loaded, base, k, waiting, since, moved, light, pic = false, nil, 0, false, 0, 0, nil, nil

L.on_exec(PLAY, function()
  if loaded or str(PATH) ~= "out/scr/dat/s0101.dat" then return end
  loaded = true
  L.log("scene at frame " .. L.frame)
  pcsx2.write_bytes(PATH, PATHNAME .. "\0")
end)

local options = 0  -- in the menu being made; the story's have 5 at most, 8 hang the game (the conditions never let so many through)
local function go(stream, at)
  while true do
    if pcsx2.read_bytes(at, 2) == "\x11\x01" then  -- an option under a condition (5 bytes, then the text): make it one without
      at = at + 5
      pcsx2.write_bytes(at, "\x11\0")
    end
    if pcsx2.read_bytes(at, 2) ~= "\x11\0" then break end
    options = options + 1
    if options <= 5 then break end
    at = at + 6 + pcsx2.read8(at + 2)  -- over it: the next menu begins with it
  end
  pcsx2.write32(stream + 0x20, at)
end

L.on_exec(STEP, function()
  if not loaded or (pcsx2.get_reg("s1") & 0xffffffff) ~= 0 then return end
  pcsx2.write32((pcsx2.get_reg("gp") & 0xffffffff) - 0x7D1C, 0)  -- frames a character takes
  local stream = pcsx2.read32(pcsx2.get_reg("s2") & 0xffffffff) & 0xffffffff
  local p = pcsx2.read32(stream + 0x20) & 0xffffffff
  if p == 0 then return end
  if not base then
    if pcsx2.read_bytes(p - 8, 4) ~= "OBJ\0" then return end
    base = p - 8
  end
  local off = p - base
  local function next_item()
    k, waiting, moved, options = k + 1, false, L.frame, 0
    if k > #items then L.log("WALKED " .. #items); L.stop(); return end
    go(stream, base + items[k].jump)
  end
  if k == 0 then  -- the script sets up its own box and background until its first message
    if light then
      if off < 8 + #FADE_IN then return end  -- the message is last: it has no 0 at its end, which the game would step over
      pcsx2.write_bytes(base + 8, light)
      next_item()
    elseif EARLY or pcsx2.read8(p) == 1 or L.frame > 3000 then  -- a scene may still be black: fade in, in place of the
      light = pcsx2.read_bytes(base + 8, #FADE_IN)              -- script's first bytes (it has to be inside the script)
      pcsx2.write_bytes(base + 8, FADE_IN)
      pcsx2.write32(stream + 0x20, base + 8)
    end
    return
  end
  if k > #items then return end
  local it = items[k]
  if waiting and it.kind == "m" and L.frame - since < 42 then  -- the script goes on to the other options and opens the menu
    local after = items[k + 1]
    if after and after.kind == "m" and off == after.stop then
      L.log("TEXT " .. after.n)
      k = k + 1
    end
    go(stream, p)
  elseif waiting then
    next_item()
  elseif off >= it.stop or off < it.jump then
    L.log("TEXT " .. it.n)
    pic = it.n
    if it.kind == "m" then go(stream, p) end
    if TIMES then L.log("took " .. L.frame - moved) end
    if not it.shot then next_item() return end  -- nobody looks at it: on to the next
    waiting, since = true, L.frame + (k == 1 and 60 or 0)  -- the first line begins late, as the box is still opening
    if it.kind == "c" then pcsx2.write32(stream + 0x20, base + hold) end
  end
end)

L.on_frame(function(n)
  if not base then return end
  local it = items[k]
  if not it then return end
  if waiting then
    local age = n - since
    if it.shot and age == 40 then L.shot("t" .. pic .. ".png") end  -- a choice takes 30 frames to open
    local from = it.shot and 42 or 3
    if age >= from and (age - from) % 14 == 0 then L.press("circle", 5); L.press("-", 4) end
    if age > 400 then L.log("STUCK " .. it.n); L.stop() end
  elseif k > 0 then  -- a choice, a long text or an effect wants a button
    local age = n - moved
    if it.shot and age == 60 and it.kind == "c" then L.shot("t" .. it.n .. ".png") end
    if it.shot and age >= 65 and age % 15 == 0 then L.press("circle", 5); L.press("-", 4) end
    if not it.shot and age % 6 == 3 then L.press("circle", 2); L.press("-", 2) end  -- the whole line at once
    if age > 600 then L.log("STUCK " .. it.n); L.stop() end
  end
end)

L.press("circle", 8)  -- New Game
L.press("-", 8)
