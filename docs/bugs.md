# Playtest findings (phase 9, seven agent playtesters on the build of f95e7e4; sessions in work/play/sessions)

## Fixed

- [x] ch10 0003 - text - place banner: "In the Tower of Windd". The engine copied a place name into 20 bytes with the banner's x right behind; every name of 20 bytes or more (all the condensed ones) broke. Now `place` in `asm/text.asm`, 95 bytes
- [x] shop 0003 - text - Buy quantity popup: the number printed over "Quantity" (`gfx/shop.json`)
- [x] ch09 0002 - wording - British "you lot" (26 lines) now American
- [x] free 0004 - wording - "god's tree" / "sacred tree" for one sword
- [x] battle 0018 - wording - "45 gen" in lower case
- [x] help 0007 - wording - raised period on the Advantage chart (`gfx/help.json`)

## Ruled

- [x] ch01-ch12 - map - unselected labels small and squeezed, apostrophe faint in "Headmistress's Office". waived: the game shrinks its own unselected labels; full size under the cursor
- [x] ch05, ch09, ch12, ch15 - dialogue - a line breaks early around the hero's name. waived: the break leaves room for the widest name a player can enter (D11)
- [x] extras 0001 - "Michifumi Tatewaki" condensed. waived: full names over abbreviations (D4)
- [x] battle 0010 - "None/Mid/One:" heads skill descriptions. waived: the original's element/range/targets header

## Redrawn pictures, Japanese beside English (codex, phase 9)

`tools/gfx_sheets.py` round, never judged before. Its verdicts stay in `work/qa/gfx/verdicts`; the manifest is retired:
the gate is the in-game tour of every redrawn picture (phase 8, re-run after these fixes).

- [x] 3292 - a small 防 left in the battle help shot: now "Def"
- [x] 1797 - kana on the far stalls. waived: a few pixels of illegible background sign, kept by `docs/re/graphics.md`
- [x] 2190-2205 - introduction cards: smearing behind redrawn names, long names narrower than the rest. waived: cosmetic; look at them by hand
- [x] 0194-0201, 0287, 1724, 2208-2216, 2219, 2695, 2685, 3228, 3288, 3299, 0696, 1714, 1967 - scars where Japanese was erased (flat or smeared patches, lost orbit lines on two titles, green patches behind the help logo). waived: cosmetic; passed the in-game review; art polish for a later version
- [x] 1720, 2852-2892, 3293-3297 - labels touching orb rims, icons or highlight frames. waived: cosmetic, readable in game
- [x] the rest ("unreadable at sheet scale", cut by the sheet's edge, 2723's grey bars) - waived: artefacts of the review sheet, or a thumbnail too small for text

## Not reached by any playtester

Shop Sell and Trade, help topic pages, extras Album, SE list, rankings and detail pages, a finished battle, "Can't be viewed yet", "Trigger Condition", "End training and return to the surface?". Every line and menu picture was drawn by the game in phase 8's tour.
