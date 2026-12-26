-- Hooks for tools/debug/boxes.sh.
-- --var KIND=5: a name the game puts in a line ([c:60..]) is replaced by another kind: 5 chosen map place, 4 prize
-- --var PANEL=32: the squad screen also draws these panels (bits tested from 0x16A4F4 on; 32 = who likes whom)
-- --var "HIDE='gg'" --var "PRESSES='down circle ...'", from a savestate of Extras: no prize counts as won
if KIND then L.on_exec(0x13b1c0, function() pcsx2.set_reg("t6", KIND) end) end
if PANEL then
  L.on_exec(0x16a4f4, function()
    local flags = (pcsx2.get_reg("gp") & 0xffffffff) - 0x6080
    pcsx2.write32(flags, pcsx2.read32(flags) | PANEL)
  end)
end
if HIDE then
  L.on_exec(0x18ecfc, function() pcsx2.set_reg("v0", 0) end)  -- "is this prize won?"
  L.press("-", 30)
  for w in PRESSES:gmatch("%S+") do L.press(w, 8); L.press("-", w == "circle" and 120 or 40) end
end
