# Debug tool: `tools/debug/` (verified by `tools/debug/regen.py` on `tools/debug/scenes.tsv`)

## Warp: `warp.lua`

Cold boot, New Game with a fresh card, then the first script (`s0101.dat`) is swapped for another in the path buffer.

| Scene form | What it does |
|---|---|
| `title`, `titlemenu` | menus before New Game |
| `sc_<script>` | runs `out/scr/dat/<script>.dat` |
| `str_<script>_<hex>` | string viewer: the script runs to its first message (so box and background are set up), then jumps to file offset `<hex>`. Offsets are as `tools/scr.py` prints them; start at the command that shows the text |
| `config`, `shop_buy`, `battle` | a scene plus button presses (`NAMED` in warp.lua) |

```
python -X utf8 tools/skill.py emu.py "rom/<dump>" --out work/qa/warp --script tools/debug/warp.lua --var "SCENE='str_s0101_d8a'" --frames 5000 --sheet --timeout 1500
python -X utf8 tools/debug/regen.py [ISO]     # every scene plus the stress save; states and proof shots in work/states
```

`--var "AFTER='600 circle*3/150'"` adds presses once the scene is loaded. Offsets move in a rebuilt script:
`tools/debug/offset.py [--marker] s0505_168` gives the scene for the current text (a wrong start is a black screen or a line with its beginning missing). `--var FROM_MENU=1 --state-in S`
starts from a `titlemenu` state of the same ISO, with no boot.

`extras` opens 月光録モード (title menu, hidden until the game is cleared) with everything unlocked. With nothing
unlocked the game itself divides by zero at 0x149EA8 (scrollbar of an empty list) and stays black; seen-flags at
0x1ED0DC8, chapters +0x78. Battle results and message banners: `tools/debug/battle.lua` on a battle savestate.

### Where each kind of text shows (marker build; scenes from a `titlemenu` state)

`bash tools/debug/boxes.sh` plays all of these and leaves the shots `docs/boxes.tsv` names in `work/qa/boxes/`.
For QA of a build (`tools/tour.py` says how the parts fit together, and makes the sheets):

- `bash tools/debug/boxes.sh ISO OUTDIR`: the same screens of that ISO; then `bash tools/debug/stress.sh ISO OUTDIR`: shop, gear,
  names and saves with 99 of everything, 999999 yen and the widest names (`stress.lua` writes them into the save block).
- `tools/tour.py pics ISO OUTDIR`: every redrawn picture and movie (`pics.lua` overwrites the first script with commands
  that load and show them). The staff roll alone takes 30366 frames.
- `tools/debug/walk.py ISO`: every script line once, in the game's box (`walk.lua`); a script that didn't change keeps its run.
  `--out work/qa/choices --kind choice --every 1`: every menu of choices, with a picture. Never run two walks into one `--out`.
- Script commands the walker leans on: `59 w w` waits w frames (`52` does not: it fades the music), `2e01` opens the text
  window, `15` waits for a button but ends the script when no message came before it, `1100`/`1101` add an option (the story's
  menus have 5 at most, 8 hang the game; 38 bytes each, the rest is cut), the next other command opens the menu.
- `desc.lua` (any skill description), `names.lua` (any enemy's name): one text in its own box.

| Scene, presses after it | Shows |
|---|---|
| `str_` of s0505 0x170, `600 circle*16/100` | briefing of b0502, battle title and conditions, battle; then `battle.lua` with `MODE=11`: results, `MODE=12`: game over |
| `str_` of s0104, `300 circle*16/100 ...` | tutorial battle: menus, items, skills; then `battle.lua`: banners |
| `sc_freebattle`, `200 circle 200 circle 200` | chapter caption, floor choice, squad screens (menu: circle; info, gear, skills) |
| `sc_eye_01`, `600 circle 200 circle 200 up circle 300` | chapter-end menu, save and load |
| name entry `6b`, `300 circle 100` | name entry; square types, start confirms |
| `sc_mini_gg`, `sc_shop_s01` | prize draw, shop |
| `str_` of mini_gg 0x117 with `boxes.lua` `KIND=5`; `str_` of s0101a 0x17e | chosen map place, name with form of address in dialogue |
| `extras` | album, people, terms, music, sound, puzzle and prize lists |

The game's own leftovers help: `jump_story.dat` is a developer scene-select menu (chapter, then scene), `script_test*`,
`h_adv_*` / `h_slg_*` (help pages, reached through `sc_help`; alone they end black).

## Script commands that open a mode (see `text.md` for the format)

| Command | Example | Mode |
|---|---|---|
| `18 "bNNNN"` | `str_s0104_28c1` | battle |
| `6b` | `str_s0102_a50` | name entry (family, given, nickname) |
| `6901 n "sNNNNx.dat" ...` | `s0113.dat` 0x526 | registers a map location; the map screen itself: `sc_map_test` |
| `80 "x.pss"` | `str_s1809_202a` | movie (staff roll) |
| `62 "x.dat"`, `1e "x.dat"` | | load another script |
| `78 1 "終了"`, `84 0 n` | `s0119.dat` 0xaca | chapter end card |

`eye_01.dat` opens the chapter-end save menu (セーブ / ロード / 続き / 終了); `shop_s01.dat` the shop.

## RAM and code

| Address | What |
|---|---|
| 0x1CCFE8 | path of the script about to load (32 bytes), filled by 0x133088(path) |
| 0x1330E8 | the loader reads that path |
| 0x133848 | script dispatcher loop: s2 = context, s1 = byte index in the opcode; `[context] + 0x20` = read pointer, `+0x2c` = end |
| 0x13EBB0 | read one script byte |
| 0x140378 | read a command's arguments (format string) |
| 0x1EC1858 | money (u32) in a loaded game |

## Save data

`tools/debug/save.py IN.ps2 OUT.ps2 [--money N] [--family/--given/--nick NAME]` (slot 1);
`tools/debug/mc.py CARD [DIR]` lists or extracts card files. File `BISLPM-66566/BISLPM-66566`, 130284 bytes, **no
checksum** (an edited save loads). Slot list: names at 0x11, money at 0x40. Slot 1 block at 0xC00: title +0, family
+0x18, given +0x20, nickname +0x28, money +0x6C0, resume script path +0x6C8.

Boot with a card that holds game data plays the opening movie (circle skips it) and preselects 続きから.

`name_input.dat` and its siblings are developer stubs that fall back to the title; use the `6b` command.
