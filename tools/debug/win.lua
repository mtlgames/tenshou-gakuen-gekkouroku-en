-- For playtests: the presses "l2+r2" win the battle on the player's next turn (battle.lua's MODE=11), results included.
--   play.py SESSION --rom ISO --state S.p2s --script tools/debug/win.lua ; then: play.py SESSION "l2+r2" --wait 600
-- The tutorial battle (s0104) has no results: play it to its end.
local set_input, win, won = pcsx2.set_input, false, false
pcsx2.set_input = function(spec)
  if spec == "l2+r2" or spec == "r2+l2" then win = true end
  return set_input(spec)
end

L.on_exec(0x113f48, function()  -- the battle's main loop reads its mode from the queue at 0x1E9B050
  if not win then return end
  win, won = false, true
  pcsx2.write32(pcsx2.read32(0x1e9b058) + 8, 11)
end)
L.on_exec(0x114188, function()  -- "no results" flag
  if won then pcsx2.write32((pcsx2.get_reg("gp") & 0xffffffff) - 0x6280, 0) end
end)
