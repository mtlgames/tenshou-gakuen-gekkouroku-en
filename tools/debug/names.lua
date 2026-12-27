-- The enemy of the tutorial battle under another enemy's name, to see that name in the battle's own box:
--   emu.py ISO --out DIR --state-in BT.p2s --script tools/debug/names.lua --var NAME=59 --frames 310 --shot-every 308
-- BT.p2s: state bt of tools/debug/boxes.sh, same ISO. NAME: a record of syschr.dat (59-61 are the three Mizuchi).
local TABLE = 0x5b1d00  -- syschr.dat in memory: 100 records of 88 bytes, name offset first
L.on_frame(function()
  local off = pcsx2.read32(TABLE + NAME * 88) & 0xffff
  for i = 0, 99 do
    local at = TABLE + i * 88
    pcsx2.write32(at, (pcsx2.read32(at) & 0xffff0000) | off)
  end
end)
for key in ("cross cross left left left left left up up"):gmatch("%a+") do L.press("-", 25); L.press(key, 3) end  -- cursor to the enemy
L.press("-", 60)
