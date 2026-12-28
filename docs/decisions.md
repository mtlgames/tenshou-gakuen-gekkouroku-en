# Decisions

The user's rulings on scope, style and trade-offs, newest last. Read before asking the user anything; if a later
decision replaces one, mark the old one "replaced by D<n>" instead of deleting it. Binding term spellings live in
`glossary.md`; this file holds the why.

D1-D9 are the owner's standing answers, given in the harness prompt on 2026-12-26.

| # | Date | Question | Options offered | Decision and reason |
|---|---|---|---|---|
| D1 | 2026-12-26 | Honorifics and name order | keep (-san), drop; JP or Western order | Keep honorifics; Western order (given name first) |
| D2 | 2026-12-26 | Romanization source for names | official, earlier patch, Hepburn | Official English names where they exist, else an earlier fan patch, else Hepburn without macrons |
| D3 | 2026-12-26 | Credits | stay Japanese, translate | English |
| D4 | 2026-12-26 | Abbreviations | engine work first (default), abbreviate | Skill default: engine work first |
| D5 | 2026-12-26 | Graphics text left in Japanese | none (default), list | Translate all (titles, menus, banners, cards); keep the original Japanese logo only if it has no official English version |
| D6 | 2026-12-26 | Specs and plans | need approval, pre-approved | Pre-approved, every checkpoint; commit and push to main at each phase end. Never `gh release create`, never change repo visibility: the run ends at a built, verified release zip |
| D7 | 2026-12-26 | Existing saves or savestates | - | None: build the debug tool |
| D8 | 2026-12-26 | Review agent | agent[:model[:effort]] | `codex`, run with the skill's `review_agent.py` / `vqa.py` |
| D9 | 2026-12-26 | Shared material | - | Sequel to Tenshou Gakuen Gensouroku: share that project's glossary and context (`../tenshou-gakuen-gensouroku-en/`). A name or term in both games gets one spelling |
| D10 | 2026-12-27 | Font and message window (default taken by the agent, unattended run) | the game's own 12 px half-width letters, proportional font | Proportional: PT Serif Bold 20 px with the game's outline, digits 12 px so number columns stay aligned. Three lines of dialogue of 456 px instead of two (the room was for readings). Proved in game (`docs/re/font.md`) |
| D11 | 2026-12-27 | Hero's default name and name entry (default taken by the agent) | - | Family Kusanagi, given Yakumo, nickname Yakumon (the intro card already says "Yakumo Kusanagi"). Entry is Latin only: 8, 8 and 12 letters |
| D12 | 2026-12-27 | A name of the first game that is shortened or loose ("Maple Bell (M)", "5 Combo S", "MVP", "Wind Smoke") (default taken by the agent) | the first game's spelling (D9), a full name (D4) | The first game's spelling: D9 is about the same thing in both games, D4 about new wording. The names are bound in `glossary.md`, "Names shared with the first game". Same Japanese, other thing, so not shared: 轟 (a character, Todoroki; there a skill), 森 (a forest; there Mori), かばう (a reply), 少年 as a form of address |
| D13 | 2026-12-28 | Release patch carries 239 MB (`patchaudit.py` limit 16 MB): 227 MB re-encoded movie pictures, 13 MB redrawn graphics in OUT.BIN (agent's call, unattended, as the prequel's D24) | subtitle at runtime, leave movies Japanese, carry the re-encoded video | Carry it (`MAX_CARRY_MB` 250): only GOPs of movies with drawn text are new (D5). These frames hold the game's own footage under the English text: the owner should weigh that before publishing |
| D14 | 2026-12-28 | Publish v1.0 | - | The owner asked to publish: repo public, release v1.0 with the patch as built (D13), then clean the disk. Ends D6's "never publish" for this release only |
