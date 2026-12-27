-- A loaded game with everything at its fullest (tools/debug/stress.sh): 99 of every item, the most money, the longest names.
-- The game block in memory is slot 1's block of the save file (docs/re/debug.md, "Save data").
local BLOCK = 0x1ED10AC
local function fill()
  pcsx2.write_bytes(BLOCK + 0x585, ("\99"):rep(299))       -- items 1-299
  pcsx2.write32(BLOCK + 0x6C0, 9999999)
  pcsx2.write_bytes(BLOCK + 0x18, (FAMILY or "WWWWWWW") .. "\0")
  pcsx2.write_bytes(BLOCK + 0x20, (GIVEN or "MMMMMMM") .. "\0")
  pcsx2.write_bytes(BLOCK + 0x28, (NICK or "WWWWWWWWWWW") .. "\0")
end
L.on_frame(function(n) if n == 3 or n % 60 == 0 then fill() end end)
