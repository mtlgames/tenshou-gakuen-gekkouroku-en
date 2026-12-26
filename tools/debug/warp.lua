-- Debug warp (PS2): cold boot, New Game, then load the wanted script instead of the first one (docs/re/debug.md).
--   emu.py ISO --out work/qa/warp --script tools/debug/warp.lua --var "SCENE='sc_shop_s1'" --frames 4800 --sheet
-- SCENE:
--   title | titlemenu        menus before New Game
--   sc_<script>              run out/scr/dat/<script>.dat
--   str_<script>_<hex off>   string viewer: run <script> up to its first message, then jump to that file offset (the
--                            offset of the command that shows it, as tools/scr.py lists it)
--   a name in NAMED          config, shop_buy, battle, extras
-- --var "AFTER='300 circle down*3/60'": presses after the scene is loaded. A number waits, a button presses,
--   button*N/GAP presses it N times.
-- --var FROM_MENU=1 with --state-in <state saved by SCENE='titlemenu' on the same ISO>: skips the boot.
-- SCENE_FLAG/SCENE_VAL (scene_states.py): logs SCENE_OK/SCENE_FAIL; OK also needs the warp to have happened.

local PLAY = 0x1330e8    -- the loader is about to read the script named in PATH
local PATH = 0x1ccfe8    -- "out/scr/dat/s0101.dat"; 31 chars fit
local STEP = 0x133848    -- script dispatcher loop, s2 = context; [context] + 0x20 = read pointer

local function str(a) return (pcsx2.read_bytes(a, 64):match("^[^%z]*")) end

local function seq(s)
  local t = {}
  for w in s:gmatch("%S+") do
    local b, n, gap = w:match("^(%a+[%a%d]*)%*(%d+)/(%d+)$")
    if tonumber(w) then t[#t + 1] = { "-", tonumber(w) }
    elseif b then
      for _ = 1, tonumber(n) do t[#t + 1] = { b, 8 }; t[#t + 1] = { "-", tonumber(gap) } end
    else t[#t + 1] = { w, 8 }; t[#t + 1] = { "-", 40 } end
  end
  return t
end
local function press(steps)
  for _, s in ipairs(steps) do L.press(s[1], s[2]) end
end

-- named screens: a base scene plus presses
local NAMED = {
  config = { "titlemenu", "200 down down circle 200" },
  shop_buy = { "sc_shop_s01", "600 down circle 200" },
  battle = { "str_s0104_28c1", "600 circle*20/150" },
  extras = { "titlemenu", "200 down down circle 300" },
}

local spec = tostring(SCENE or "")
local after = AFTER
if spec == "extras" then  -- the title menu hides the entries whose bits are set in s3: 8 is Extras, there once the game is cleared
  L.on_exec(0x182478, function() pcsx2.set_reg("s3", 4) end)
  L.on_exec(0x186408, function()  -- everything in them seen; with nothing unlocked the game divides by zero (0x149ea8)
    for a = 0x1ed0dc8, 0x1ed0e57 do pcsx2.write8(a, 0xff) end
    pcsx2.write8(0x1ed0e40, 18)  -- chapters
  end)
end
if NAMED[spec] then spec, after = NAMED[spec][1], NAMED[spec][2] .. " " .. (AFTER or "") end
local script, offset = spec:match("^str_(.+)_(%x+)$")
script = script or spec:match("^sc_(.+)$")
if spec ~= "" and spec ~= "title" and spec ~= "titlemenu" and not script then error("warp.lua: no scene " .. spec) end

local warped = spec == "" or spec == "title" or spec == "titlemenu"
local loaded = false
local function done(extra)
  warped = true
  L.log("WARP " .. spec .. " frame " .. pcsx2.frame() .. (extra or ""))
end

if script then
  L.on_exec(PLAY, function()
    if loaded or str(PATH) ~= "out/scr/dat/s0101.dat" then return end
    loaded = true
    pcsx2.write_bytes(PATH, "out/scr/dat/" .. script:lower() .. ".dat\0")
  end)
  local base
  -- proof: the dispatcher runs commands out of the loaded script, not just "the file was asked for"
  L.on_exec(STEP, function()
    if warped or not loaded then return end
    local stream = pcsx2.read32(pcsx2.get_reg("s2") & 0xffffffff) & 0xffffffff
    local p = pcsx2.read32(stream + 0x20) & 0xffffffff
    if p == 0 then return end
    if not base then
      if pcsx2.read_bytes(p - 8, 4) ~= "OBJ\0" then return end  -- first command: after magic and size
      base = p - 8
      if not offset then done() end
      return
    end
    -- let the script set up its own box and background, then jump at its first message (opcode 01)
    if (pcsx2.get_reg("s1") & 0xffffffff) ~= 0 or pcsx2.read8(p) ~= 1 then return end
    pcsx2.write32(stream + 0x20, base + tonumber(offset, 16))
    done(string.format(" from %x", p - base))
  end)
end

local last
L.on_frame(function(n)
  if SCENE_FLAG then
    local ok = warped and pcsx2.read8(SCENE_FLAG) == SCENE_VAL
    if ok ~= last then
      L.log((ok and "SCENE_OK " or "SCENE_FAIL ") .. (SCENE or "-") .. " frame " .. n)
      last = ok
    end
  end
end)

if spec == "title" then
  press({ { "-", 1600 } })
elseif spec ~= "" then
  -- title, then no formatted card: slot 1, don't format, start without saving
  -- --var CARD=1 with --sav <formatted card without game data>: create it instead
  if not FROM_MENU then
    press(seq(CARD and "1600 start 260 circle 200 circle 160 up 20 circle 900 circle 360"
      or "1600 start 260 circle 160 circle 160 circle 160 up 20 circle 360"))
  end
  if script then press(seq("circle 700")) end
  press(seq(tostring(after or "")))
end
