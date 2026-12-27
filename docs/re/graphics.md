# Graphics text survey

Static sweep: 3377 unique TIM2 pictures in OUT.BIN (`python -X utf8 tools/tim2.py sheets work/arc work/sweep/tim2`
after `tools/arc.py x work/arc`; `index.tsv` there maps the numbers below to file and offset) and frame sheets of all
85 movies (`work/sweep/movie/`). Read at sheet resolution, no emulator tour yet: phases 6-8 add anything a tour
shows that is not here, and check small signs at full size. All rows are in scope (D5) unless marked.

## Textures

| Pictures | File | Element |
|---|---|---|
| 151, 152 | `btl/direc/end.bin`, `start.bin` | battle end / start banners |
| 171-181, 553-565, 696 | `btl/eff/` | element characters, five-element diagram |
| 194-201, 287 | `btl/eff/` | battle action pop-ups, counterattack |
| 1681, 1682, 1688, 1695, 1701 | `btl/sys/` | pre-battle tabs, system buttons, results, banner, button prompts |
| 1714, 1715, 1720, 1722 | `btl/sys/` | win/lose headers, status pop-ups, stat and element icons |
| 1724-1726, 1729, 1730, 1733, 1735-1737 | `btl/sys/` | logo, `終`, join badge, combo/clash labels, turn banners, squad labels |
| 1760, 1761 | `save/bg_road.tm2`, `bg_seve.tm2` | load / save headers |
| 2045, 2047 | `scr/bg/cyu.tm2`, `end_02.tm2` | warning card, end card |
| 2208-2216 | `scr/bg/k_adv_*.tm2` | adventure help pages (screenshots with text baked in) |
| 2219 | `scr/bg/next_bg.tm2` | title logo |
| 1797, 1834, 1838, 1859, 1928, 1964-1967, 1976 | `scr/bg/abg*.tm2` | readable scenery signs, museum floor map (1976) |
| 2188-2205 | `scr/bg/eye_*.tm2` | intro cards: names already romaji, small Japanese logo |
| 2662-2699, 2723, 2811 | `scr/gekkou/` | title logo, extras menu buttons, script synopsis and staff pages |
| 2843 | `scr/img/eyecatch.tm2` | logo |
| 2851-2896 | `scr/img/pack_res.pck` | emotion orbs (single kanji) |
| 2903-2918 | `scr/img/` | shop buttons, labels, prompts |
| 2965-2969 | `scr/img/input/` | name / birthday / blood type entry screens |
| 2999-3008 | `scr/map/etc/` | map menu buttons |
| 3017-3093 | `scr/map/m00-m02/` | map location labels |
| 3228, 3260-3282 | `scr/mini/`, `scr/obj/` | logo, time-skip cards, `終劇`, art with titles |
| 3283-3299 | `scr/obj/hon*`, `k_slg_*` | script pages (full vertical text), banner, battle help pages |
| 3301-3345 | `scr/obj/name_*.tm2` | character name cards with furigana |
| 3353-3373 | `scr/opt/` | option labels, values, buttons |
| 3375, 3376 | `title/menu.tm2`, `slot.tm2` | title menu, card slot buttons |

Probably never shown (confirm, else skip): 1313, 1315 (artist notes inside sprite sheets), 2971, 2977, 2981
(`scr/img/test/`).

Kept as art (guess, revisit in phase 6): tiny name tags on gym shirts (2319, 2418), emblem kanji (2456, 2697),
illegible background signs, lanterns and shop banners (1788, 1809, 1839-1885, 1934-1955, 2048-2053), trigram circle
(1194), magic circles (not Japanese).

## Video (`MOVIE.BIN`, MPEG-2 PSS)

| Movies | Japanese burned in |
|---|---|
| `opening.pss` | title logo with furigana, a few decorative kanji in orbs (credits are English) |
| `staffroll.pss` | scrolling staff and cast credits (English per D3), logo |
| `syomove.pss`, `waowari_01-18`, `watitle_01-18` | episode title cards (`第N話` + title), logo |
| `sojin01-15, 17, 19, 20, 22, 23, 26-30` | combination attack names (subtitle, name, kana reading) |
| `tamagami01-15` | summoned-spirit name cards: a big title and its reading, lying on art that drifts behind them. Redrawn with a `plate` recipe (`gfx/movies/tamagami.json`), which rebuilds the art under the lettering; `tamagami08` says "Indra" in the original already |
| `bumper`, `class`, `dome-off`, `dome-on`, `sports`, `sojin16` | none |

Text shown only between sampled frames (1-4 s apart) would be missed.
Movies are re-encoded and remuxed with their sound by `tools/movies.py` (recipes in `gfx/movies/`). To check one, look at the
frames of the encoded file (`work/gfx/movies/`) as the title comes in, stands and fades.

Also unchecked: `*.bt2` battle backgrounds that hold no TIM2 (the sweep only decodes TIM2), `tensho.ct`.
