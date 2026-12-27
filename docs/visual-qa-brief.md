# Visual-QA reviewer brief - Tenshou Gakuen Gekkouroku (PS2)

You review contact sheets from a translated build's QA tour and give each one a verdict. Read-only on everything
except your one verdict file: no edits to the repo, no git, no subagents.

## Inputs (in your dispatch)
- A chunk file: one `id<TAB>path` line per sheet. Read every sheet in it; none may be skipped.
- Your verdict file: `work/qa/verdicts/<chunk>.tsv`.
- Optional: the original ROM's sheets (`work/qa/tour_jp/`, same ids) and `glossary.md`.

## How to look
- Read each sheet whole first. If you can't read a line letter by letter, the sheet is too small: `issue`
  "unreadable at sheet scale", so it gets re-shot, rather than a guess at the text. Where text is small, zoom into it with
  `python -X utf8 $SKILL/scripts/sheet.py SHEET.png --crop x,y,w,h --zoom 3 --out <scratch>/<your chunk>/crop.png` and read that. Keep every file you write in
  your chunk's own folder: parallel reviewers overwrote each other's helper scripts in a shared one.
- When something looks wrong, open the same id from `tour_jp/` (`sheet.py EN.png --compare JP.png`). If the
  original shows the same thing, it is the game's own behaviour: `ok`, with a note.
- Zoom into every Yes/No prompt, selection box, menu row and speech bubble: a few pixels of misalignment don't show
  at sheet scale. To measure one: `python -X utf8 $SKILL/scripts/inkbox.py SHOT.png x,y,w,h`.

## Judge
An `issue` is any of:
- Japanese still visible;
- text overflowing a box, clipped by a frame, or running off screen;
- text off-centre where the original centres it: an option in its selection box or cursor brackets, a label, a bubble;
- garbage tiles, wrong or missing glyphs, a strike or stray pixels across letters;
- broken line breaks: a word split mid-line, a page ending mid-sentence, a one-word last line;
- an empty box where text belongs;
- layout a player reported after release, every one passed by sheet reviewers: a cursor or icon covering a letter;
  two choices joined on one line or under one cursor; a page whose first row is blank; text left over from the
  previous entry or screen (a name plate or line end not erased); a credits or list line cut at a page edge;
  Japanese pixels left beside English;
- a list whose entries open a detail view (mail, quest, item or card description, log page) with no opened entry
  on the sheet: the tour never showed that box, so nobody has checked it (`issue`: "detail view not toured");
- a name that differs from `glossary.md`.

A defect that repeats across lines or sheets is an `issue` on every sheet it shows on. "Looks systematic", "minor"
or "nit" is never a reason for `ok`: a systematic defect is the most important kind to report.

Standing non-bugs, `ok` (the controller adds the game's own below):
- text still typing out, a box mid-fade or mid-scroll, a cursor caught mid-blink;
- a map or scene still loading after a warp;
- anything identical in the original's sheet.
- "line" sheets show single lines out of their scene, one after the other, over whatever background was there, with no portrait or
  name, or the last speaker's; battle talk and system lines are drawn in the story's box there: judge the text only;
- "choices" sheets show menus of choices the same way, some with only part of their options (the tool splits long ones), a few a
  moment before or after the menu: judge the options that show (spelling, centring, fit), an empty screen is `ok`, and
  so is "debag001" (s1508): the original has it, behind a menu that no play gets past;
- the hero's name, or what a character calls him, alone on the last line (after a comma, or because the player's name may be long);
- a page of the story or of the help that ends in the middle of a sentence where the next page goes on (the original's voice lines are cut so);
- "pictures" sheets show each redrawn picture by itself at the top left of a black screen, cut to its size (enlarged when small): a
  sheet of buttons, labels or icons as the game stores it, so parts lie close together. The original has the same picture in the
  same cell; judge spelling, clipping, leftovers of the Japanese, and lettering that doesn't sit where the original's does;
- "movies" sheets show six moments of a movie, the same frames as the original's: a title still coming in or fading is fine;
- "menus" sheets: the original's shot of the same moment may be a step ahead or behind, or on another line of the talk;
  "st_" sheets are stress cases (names WWWWWWW MMMMMMM, 99 of everything): cut or colliding text there counts, odd names don't;
- the short stat labels, which the original has as one kanji in the same 24-pixel cell: Gen, Trn, Atk, Sns, Def, Spd, Lck, Mov, Pow,
  Psn, Slp, Cnf, Par; Lv and HP as in the original;
- the condensed label "Manual Tamagami:" / "Automatic Tamagami:" before a skill description, and condensed long names;
- the descriptions of the characters and terms: a box of two or three lines shows the long text piece by piece, as in the original,
  so a piece may end in the middle of a sentence;
- the commands of the name entry (ABC, Next, OK) start at the left edge of a cursor of one width, as in the original;
- the numbered callouts of the help screens lie over the edges of the boxes they point at, as in the original;
- the small dark thumbnails of the help overviews repeat the other help pages; letters too small to read there are so in the original;
- on the chapter cards ("intro") a stroke of the handwritten name crosses the school's name below, as in the original;
- WWWWWWW and MMMMMMM are wider than any real name: over the edge of a name plate they are fine, and so
  is their last letter touching the label beside it (Lck, Level); covering a label or a number is not;
- scribbles drawn as part of a background (the ramen shop's wall menu, the small signs of the toll gate) that spell nothing, and
  the blurred Roman line under the toll gate's sign, which the original has;
- the ramen shop's name in two halves, one on each side of the curtain's slit, as in the original;
- the element beside Lv and the small logo under the moon on the "bt" and "eye" sheets: they are enlarged on "menus/close_00", judge
  them there; the caption covers the logo's second line, as in the original (the whole logo: p3282);
- time cards ("A Few Days / Later..."): centred titles two or three words wide, so one word on the last line is fine;
- the gauge or list behind an "Episode n" button: its page is on another sheet of the same tour ("album");
- the tour's hero is Yakumo Kusanagi, "Yakumon"; nearly empty lists, zeros and "???" of a new save;
- publisher logos, "MISSION START", HP, Lv and other Latin letters the original has;
- letters a little condensed where a long name had to fit its box.

## Verdicts
Write your verdict file once you have read every sheet, one line per id in the chunk:
`id<TAB>ok|issue<TAB>what and where` (for an issue: which tile, which text, what is wrong).
Then return a short summary: counts, and the issues one per line.
