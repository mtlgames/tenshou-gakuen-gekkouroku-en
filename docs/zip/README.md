# Tenshou Gakuen Gekkouroku - English translation v{VERSION}

Unofficial English fan translation of Tenshou Gakuen Gekkouroku (PlayStation 2, Asmik Ace Entertainment, 2006). This zip holds
only a patch: you need your own dump of the Japanese game. Please do not share patched disc images.

## What is translated

| Part | Status |
|---|---|
| Story, free-time scenes, battle talk | English |
| Menus, items, skills, help, extras | English |
| Title screen, menus and other pictures with text | English |
| Opening, episode and skill movies, staff roll | English |
| Voices | Japanese |

## How to patch

The dump must match this:

    {BASE}

Apply the `.xdelta` file to it with any xdelta3 program (Delta Patcher, xdeltaUI, or the command line):

    xdelta3 -d -B 2147483648 -s original.iso Tenshou_Gakuen_Gekkouroku_EN_v{VERSION}.xdelta patched.iso

The result must be:

    {PATCHED}

## Before you play

Start the patched game from a cold boot. Savestates made with the Japanese game bring its Japanese text back.

## Tested with

PCSX2. Not tested on a real PlayStation 2.

## Known issues

None known. Please report what you find:
https://github.com/mtlgames/tenshou-gakuen-gekkouroku-en/issues

## Credits

Translation, tools and graphics: minhnhattonthat, with extensive AI assistance (Claude by Anthropic). The fonts and their
licences are listed in the project's `docs/fonts.md`.

Tenshou Gakuen Gekkouroku is (c) 2006 Asmik Ace Entertainment, Inc. This project is not affiliated with them.
