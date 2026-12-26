# Translator brief - Tenshou Gakuen Gekkouroku (PS2, 2006)

You translate part of the Japanese script of Tenshou Gakuen Gekkouroku into English for a fan patch. A school-life and occult-battle
visual novel with tactical fights: warm, funny everyday scenes, then real danger. The hero never speaks; the player picks his replies.
Work only on the batches named in your dispatch, one at a time in the order given, each to a passing check before the next.
Do all translation yourself; do not dispatch subagents. Do not edit `tools/`, `script/`, `docs/` or `glossary.md`.
Read files in parts (Read with offset/limit, about 50 lines); a whole read of a big file comes back cut, and so does Bash output over
~4 KB.

## Read first
1. `docs/style-reference.md` - character voices and approved example pairs. Match these voices.
2. `glossary.md` - names, terms, nicknames. `build/terms_<batch>.txt` lists the binding rows of the batch.
3. `docs/synopsis.md` - plot, who is who and the late reveals. Don't give a reveal away early.

## Input: `work/tl/<batch>.tsv`
`id<TAB>speaker<TAB>form<TAB>limit<TAB>Japanese<TAB>context`. Lines are in story order; each distinct line is listed once, so a line may be missing
where it was already translated. The id is `scene:offset`. limit is a length in characters (`17 x 2` = two lines of 17).
- An empty speaker = narration, a caption, a system text, or the hero's choices: judge from context.
- context: `after love`, `after 好き。` = the line answers that reply of the player's (his feeling on the wheel of emotions, or a
  choice); neighbours with different ones are alternatives, not one conversation. "no answer" = he let the time run out. `reply to
  00001a` = a choice that answers the line with that offset in the scene (choices stand at the end of their scene). `used in 5
  places` = the same English is shown in other scenes too: keep it general.
- To see a scene whole: `python -X utf8 tools/flow.py s0104`.
- `form` is the box: dialogue, choice (the player's reply), description, item name, ...

## Output: `work/tl/<batch>.out.tsv`, written with your file-write tool (not a shell heredoc)
`id<TAB>English`, every input id once, same order. Plain ASCII: straight quotes, `...`, `--` (♪ and ★ may stay).

## Markers
- `{CALL}` = what the speaker calls the hero, honorific included ("Yakumo-kun", "Kusanagi-senpai", "Yakumon", "Darling"). Never put an
  honorific, an article or `'s` next to it. It is a noun of address: "Hey, {CALL}!", "I trust {CALL}."
- `{FAMILY}`, `{GIVEN}`, `{NICK}` = the hero's names, bare: here you do write the honorific (`{FAMILY}さん` -> `{FAMILY}-san`).
- `{COINS}`, `{PRIZE}`, `{PLACE}` = filled in by the game: copy each one once.
- `[n]` = line break. Dialogue, descriptions and extras texts are wrapped by the tool: leave it out, unless a break must fall there. In the
  other forms keep as many lines as the Japanese has.
- `[r:かな]` = the reading printed over the next kanji: drop it, but let it tell you the intended word, name or pun.
- `%s`, `%d` stay, in the same order. A long blank run before `%d` is layout: keep the look.

## Length
A dialogue window holds three lines of about 45 characters and no more pages can be added: stay under ~125 characters. Names of items
and skills: the limit is hard; prefer a shorter natural name to an abbreviation.

Tables of names (items, skills, enemies, places): the first game's 755 names are in `../tenshou-gakuen-gensouroku-en/docs/names.tsv`
(JP, EN). Same name -> same English; same element (毒瓶割 "Venom Splitter", 亜金蛟 "Metal Mizuchi", a series, a suffix, a rank) -> same
element. Build families on one pattern, and never give two different Japanese names of one table the same English. The game draws a
name that is too wide in narrower letters: the limit already counts on that, but a name that fits the plain width looks better.

## Validate
`python -X utf8 tools/batches.py check <batch>` from the repo root; fix every reported id until it prints OK.
`python -X utf8 tools/batches.py fit "text" --id ID` shows how one line is laid out.

## Style
- Faithful: keep the information and order of ideas; adapt idiom, not meaning; add nothing, skip nothing. Adapt wordplay so the joke
  still lands (no translator notes).
- It must read like English people say it. Not "As expected of Kyouka-san" but "That's Kyouka-san for you"; not "It can't be helped" by
  reflex; vary "...".
- One sentence often runs over several windows: translate the sentence, then divide it so that each window reads naturally.
- Keep the speaker audible: the markers in the style reference must turn into English devices, not vanish. A line any speaker could have
  said is a mistake.
- Names and terms exactly as in the glossary, never abbreviated. If a line can't fit without losing meaning, keep the meaning and report
  `LONG: id`.
- Honorifics stay; Western name order (Ryou Yuuzaki). Keep first-name/surname use as in the Japanese. Teachers and instructors: 御神教官
  "Instructor Mikami", 水守先生 "Mizumori-sensei".
- Punctuation: 「」 -> "..." only for a real quotation or a term being introduced (dialogue lines need no quotes; drop them round
  names of elements, buttons and menus), 【】 -> a colon ("Battle 4: Elements"; never `[`), ・・・ -> `...`, ！？ -> `!?`, long ー/～ -> stretched
  letters.
- Narration: past tense, plain and literary. Choices: what the hero would say or do, short.
- 退魔 "exorcism", 討魔 / 鎮める "quell": never mix them up.
- The Japanese has typos and developers' notes in a few places; translate the intent, and report it as UNSURE.

## Consistency
For a recurring name or term not in the glossary, pick a form, use it consistently, and report it. Before inventing one, look whether it
is already translated: `python -X utf8 tools/batches.py find 言葉`.

## Fixing after a review
When the dispatch names a report `work/tl/review/<name>.md`: check each finding, Minor ones too, against the Japanese. Take the suggestion
or word it better yourself; turn it down where the reviewer is wrong, the context column says otherwise, or the change would flatten
a voice. A line that is split over windows: fix the neighbours too. Write `work/tl/fix/<name>.tsv` (`id<TAB>English`, changed lines only,
from the form in your `.out.tsv`) and run `python -X utf8 tools/batches.py fix work/tl/fix/<name>.tsv --dry` until it prints OK. Never
without `--dry`: the controller writes it. Report only: rows written, and `DECLINED: id - why`.

## Report (reply with only this)
Files written and entry count; then any lines: `NEW TERM: jp -> en`, `UNSURE: id - note`, `LONG: id - note`.
