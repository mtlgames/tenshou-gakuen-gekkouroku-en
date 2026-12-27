-- Shows pictures and movies of the disc one after the other (tools/debug/pics.py drives it): from a titlemenu state the first
-- script is overwritten in memory with commands that load and show them.
--   --var "ITEMS=[[C:/.../items.txt]]"   a line for each: "p scr/bg/next_bg.tm2 NAME" (path under out/, name of the shot) or "m waowari_01.pss NAME"
--   --var EVERY=30                        frames between two shots of a movie
local PLAY, PATH, STEP = 0x1330e8, 0x1ccfe8, 0x133848  -- as in warp.lua
local BG_DIR = { 0x1dacf0, 0x1db058 }                  -- "out/scr/bg/": cut to "out/", so that a name can be any path

local items, program, starts = {}, "", {}
local function str(s) return string.char(#s & 0xff, #s >> 8) .. s .. "\0" end
local function add(s) program = program .. s end
for line in io.lines(ITEMS) do
  local kind, path, name = line:match("^(%a) (%S+) (%S+)")
  items[#items + 1] = { kind = kind, path = path, name = name }
end
local CLEAR = "\x25\x02\x22\x02\x2d\x00\x29\x02"       -- s0119.dat 0xa3e: pictures, characters, objects go
for i, it in ipairs(items) do
  add(CLEAR)
  if it.kind == "p" then                               -- as eye_01.dat 0xbe
    add("\x25\x00" .. str(it.path) .. "\0" .. "\x52\x08\0\x1e\0\1\0")  -- load, wait for it
    add("\x23\x03" .. str(it.path) .. "\0\0\0\0\0")                    -- show at 0, 0
    add("\x44\0\0\0\0\0\1\0\0\0")                                      -- fade in at once
    starts[#program] = i
    add("\x52\0\0\x28\0\1\0")                                          -- 40 frames
  else
    starts[#program] = i
    add("\x50" .. str(it.path) .. "\0")
  end
end
local over = #program
add("\x52\0\0\x28\0\1\0")

local loaded, base, now, since = false, nil, nil, 0

L.on_exec(PLAY, function()
  if loaded then return end
  loaded = true
  L.log("script at frame " .. L.frame)
  for _, at in ipairs(BG_DIR) do pcsx2.write_bytes(at, "out/\0") end
end)

L.on_exec(STEP, function()
  if not loaded or (pcsx2.get_reg("s1") & 0xffffffff) ~= 0 then return end
  local stream = pcsx2.read32(pcsx2.get_reg("s2") & 0xffffffff) & 0xffffffff
  local p = pcsx2.read32(stream + 0x20) & 0xffffffff
  if p == 0 then return end
  if not base then
    if pcsx2.read_bytes(p - 8, 4) ~= "OBJ\0" then return end
    base = p
    pcsx2.write_bytes(base, program)
  end
  local off = p - base
  while off < over and program:byte(off + 1) == 0 do off = off + 1 end  -- zeros between commands are skipped
  if off >= over then
    L.log("SHOWN " .. #items)
    L.stop()
  elseif starts[off] and starts[off] ~= now then
    now, since = starts[off], L.frame
    L.log("PIC " .. items[now].name)
  end
end)

L.on_frame(function(n)
  if not now then return end
  local it, age = items[now], n - since
  if it.kind == "p" then
    if age == 25 then L.shot(it.name .. ".png") end
  elseif age % (EVERY or 30) == 10 then
    L.shot(string.format("%s_%04d.png", it.name, age))
  end
  if age > (it.kind == "p" and 600 or 32000) then L.log("STUCK " .. it.name) L.stop() end
end)

L.press("circle", 8)  -- New Game
L.press("-", 8)
