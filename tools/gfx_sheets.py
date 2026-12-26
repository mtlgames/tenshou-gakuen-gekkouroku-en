"""Sheets of the redrawn pictures, Japanese | English, for the visual review: work/qa/gfx/sheets/<group>_<n>.png

    python -X utf8 tools/gfx_sheets.py
Then: tools/skill.py qa_gate.py init work/qa/gfx/manifest.tsv work/qa/gfx/sheets --glob "*.png", todo, vqa.py (docs/re/graphics.md)."""
import shutil
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

import gfx

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "work/qa/gfx/sheets"
WIDTH, HEIGHT = 1300, 1500


def shown(path, zoom):
    """The picture on a checkered grey ground, so that see-through parts show."""
    im = Image.open(path).convert("RGBA")
    ground = Image.new("RGBA", im.size, (90, 90, 100, 255))
    for y in range(0, im.height, 16):
        for x in range(y // 16 % 2 * 16, im.width, 32):
            ground.paste((60, 60, 70, 255), (x, y, x + 16, y + 16))
    ground.alpha_composite(im)
    return ground.convert("RGB").resize((im.width * zoom, im.height * zoom), Image.NEAREST)


def main():
    shutil.rmtree(OUT, ignore_errors=True)
    OUT.mkdir(parents=True)
    font = ImageFont.truetype(str(gfx.FONTS / "BarlowCondensed-Bold.ttf"), 20)
    groups = {}
    for number, row in gfx.rows().items():
        if (gfx.WORK / "en" / f"{number}.png").exists() and not row["keep"]:
            groups.setdefault(row["group"], []).append(number)
    count = 0
    for group, numbers in groups.items():
        sheet, x, y, tall, n = None, 0, 0, 0, 0
        for number in numbers:
            size = Image.open(gfx.WORK / "jp" / f"{number}.png").size
            zoom = max(1, min(3, 620 // size[0], 460 // size[1]))
            a, b = (shown(gfx.WORK / kind / f"{number}.png", zoom) for kind in ("jp", "en"))
            w, h = a.width * 2 + 16, a.height + 30
            if x and x + w > WIDTH:
                x, y, tall = 0, y + tall, 0
            if sheet is None or y + h > HEIGHT:
                if sheet:
                    sheet.save(OUT / f"{group}_{n:02d}.png")
                n, count = n + 1, count + 1
                sheet, x, y, tall = Image.new("RGB", (WIDTH, HEIGHT), (30, 0, 30)), 0, 0, 0
                draw = ImageDraw.Draw(sheet)
            draw.text((x + 4, y + 2), f"{number}  Japanese | English", font=font, fill=(255, 255, 0))
            sheet.paste(a, (x, y + 26))
            sheet.paste(b, (x + a.width + 6, y + 26))
            x, tall = x + w, max(tall, h)
        if sheet:
            sheet.save(OUT / f"{group}_{n:02d}.png")
    print(f"{sum(map(len, groups.values()))} pictures on {count} sheets in {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
