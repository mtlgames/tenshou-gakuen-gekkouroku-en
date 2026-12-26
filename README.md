# Tenshou Gakuen Gekkouroku English translation

Unofficial English fan translation of **Tenshou Gakuen Gekkouroku** (転生學園 月光録; PlayStation 2, Asmik Ace Entertainment, 2006): the source text and tools
that build the patch.

**Just want to play?** Download the patch from [Releases](../../releases) and follow its README. This repository holds
no game data you can play; you need your own dump of the Japanese game.

**Found a bug?** [Report it](../../issues/new/choose): untranslated text, typos, overflow, crashes. Attaching a savestate
helps most.

## Translation status

| Part | Status |
|---|---|
| <Dialogue / story> | <Translated> |
| <Menus, items, skills, system messages> | <Translated> |
| <Title screen, logos, graphics with text> | <Translated / Left in Japanese> |
| <Name entry> | <Translated / Japanese kana only> |
| <Songs, voiced lines, credits roll> | <Left in Japanese> |

Known issues: <none known / see [Issues](../../issues)>.

## What's here

| Path | What it is |
|---|---|
| `script/` | Every text block: original Japanese and English. Translation fixes go here. |
| `glossary.md` | Binding names, terms and style rules. |
| `tools/` | Python build chain: extract, insert, lint, release. |
| `tests/` | pytest suite (ROM-dependent tests skip when the ROM is absent). |
| `docs/re/` | Reverse-engineering notes. |
| `docs/decisions.md`, `docs/status.md`, `docs/status.json` | Rulings with their reasons; current progress and open bugs; each phase's check and whether it passed. |
| `docs/fonts.md` | Fonts used and their licences. |
| `AGENTS.md` | Instructions for coding agents (`CLAUDE.md` points to it). |
| `.codex/agents/`, `.opencode/agents/` | Subagent types (translator, reviewer, visual QA, playtester, graphics) for Codex and opencode; Claude Code gets them from the plugin. |

## Build your own patched ROM

Needs Windows, Python 3.12+, your own dump of the Japanese game, and
[mkps2iso 1.1.1](https://github.com/N4gtan/mkps2iso/releases/tag/v1.1.1) unzipped into `tools/mkps2iso/`.

```sh
git clone https://github.com/mtlgames/tenshou-gakuen-gekkouroku-en
cd tenshou-gakuen-gekkouroku-en
# copy your dump to: rom/Tenshou Gakuen Gekkouroku (Japan) (Asmik Tokudane Series).iso
#   (SLPM-66906, 3407872000 bytes, SHA-1 7d7a1e2e77243fe80aab2e54bc08293870d07b92, MD5 825d81bd9576b5a5af48b26cebb22e03;
#   the build refuses any other dump, see rom.sha1)
python -X utf8 tools/build.py                          # -> build/gekkouroku_en.iso
python -X utf8 tools/check.py                          # tests + text lint
```

## Support

If you enjoy this translation, you can support my work on Ko-fi:

[![Support me on Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/minhnhattonthat)

## Licence

Tools and English translation: MIT. The original Japanese text in `script/` is Asmik Ace's and is included only so
the translation can be checked against it. Tenshou Gakuen Gekkouroku is (c) 2006 Asmik Ace Entertainment, Inc.; this project is not affiliated with them.
Do not share patched ROMs.

The translation was made with extensive AI assistance (Claude by Anthropic). Corrections are very welcome.
