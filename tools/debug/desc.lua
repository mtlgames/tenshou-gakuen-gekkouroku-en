-- Any text in place of the skill and item descriptions, its label in the condensed letters as the build stores it:
--   emu.py ISO --out DIR --state-in BT.p2s --script tools/debug/desc.lua --var "LABEL='Manual Tamagami:'" --var "BODY=' Restores[n]ally HP'"
--     --route-str as run "skill" of tools/debug/boxes.sh (BT.p2s: its state bt, same ISO)
local CALL = 0x1562B0  -- asm/text.asm: jal split_text (a0 = the description)
local out = {}
for c in LABEL:gmatch(".") do
  local trail = c:byte() - 0x20 + 0x40
  out[#out + 1] = string.char(0x85, trail + (trail > 0x7E and 1 or 0))
end
local text = table.concat(out) .. BODY:gsub("%[n%]", "\n") .. "\0"
local hooked = false
L.on_frame(function()
  if hooked then return end
  hooked = true
  local split_text = (pcsx2.read32(CALL) & 0x3ffffff) << 2
  L.log(string.format("split_text %x", split_text))
  L.on_exec(split_text, function()
    local at = pcsx2.get_reg("a0") & 0xffffffff
    if at ~= 0 then pcsx2.write_bytes(at, text) end
  end)
end)
