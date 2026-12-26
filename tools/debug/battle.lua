-- Battle screens that take a long fight to reach, from a savestate of a battle on the player's turn (docs/re/debug.md).
--   emu.py ISO --out DIR --state-in BATTLE.p2s --script tools/debug/battle.lua --var MODE=11 --frames 1900
-- --var MODE=11: the battle is won, circle pages through the results. Not in the tutorial (s0104): it has none.
-- without it: the message banner shows each kind of record in turn, 30 frames each
local function gp() return pcsx2.get_reg("gp") & 0xffffffff end

if MODE then
  local set = false
  L.on_exec(0x113f48, function()  -- the battle's main loop reads its mode from the queue at 0x1E9B050
    if set or pcsx2.frame() < 10 then return end
    set = true
    pcsx2.write32(pcsx2.read32(0x1e9b058) + 8, MODE)
  end)
  L.on_exec(0x114188, function() pcsx2.write32(gp() - 0x6280, 0) end)  -- "no results" flag
  for _ = 1, 60 do L.press("-", 150); L.press("circle", 6) end
else
  -- kind, unit, value (item, skill, or stat with the top bit for "back to normal"), stat's direction
  local records = { { 0, 0, 0, 0 }, { 0, 0, 5, 0 }, { 0, 0, 0x80000000, 1 }, { 0, 0, 0x80000001, 0 }, { 1, 0, 2, 0 }, { 2, 0, 5, 0 },
    { 3, 0, 5, 0 }, { 4, 0, 5, 0 }, { 5, 0, 5, 0 }, { 6, 0, 0, 0 }, { 7, 0, 5, 0 } }
  L.on_frame(function(n)
    for i, v in ipairs(records[math.min(#records, 1 + n // 30)]) do pcsx2.write32(0x1ea2400 + 4 * (i - 1), v) end
    pcsx2.write32(0x1ea2410, 0)
  end)
  L.on_exec(0x12fac0, function()  -- the banner's fade: held fully shown
    pcsx2.write32(gp() - 0x7a48, 10); pcsx2.write32(gp() - 0x7a44, 25); pcsx2.write32(gp() - 0x7a40, 0)
  end)
  L.press("-", 30 * #records + 30)
end
