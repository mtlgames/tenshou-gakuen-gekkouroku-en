"""The staff roll in English: the movie is white text scrolling up over black, so the frames are drawn anew, not filled in.

    python -X utf8 tools/gfx_staffroll.py                 work/gfx/movies/staffroll.pss (and its .sha1, see below)
    python -X utf8 tools/gfx_staffroll.py still FRAME...  work/gfx/movies/staffroll.png: Japanese | English

tools/movies.py has no scrolling step, so this writes staffroll.sha1 with movies' own stamp of the recipe
{"script": "gfx_staffroll"} and movies.py then takes the file as up to date. tools/build.py calls fresh() first; a change to this
file alone needs a run by hand.
"""
import json
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

import gfx
import movies
import pss

W, H, SIZE = movies.W, movies.H, movies.SIZE
SPEED = 0.7907                    # pixels a frame
CAST_X, TEXT_X = 478, 324
PICTURE = (60, 388, 66, 302)      # y0, y1, x0, x1 of the picture at the left
BIG_END, GONE = 280, 14470        # before / from these frames there is no picture: all of the frame is drawn anew
END_Y, END_SPEED, END_AT = 207, 0.593, 14998      # the closing lines: where they stop, how fast and when
TOHO = (11880, 322, 208, 150, 24)  # frame, x, y, w, h of the TOHO CINEMAS mark, which stays

# (column of the measuring sheet, y in it, text or (name, name in the second column))
# y of a line on the whole roll: 368 + 3000 * sheet + 1000 * column + y
ROLL = """
0 0 315 ■Director
0 0 343 Takahiro Habu
0 0 456 ■Screenplay
0 0 484 Yoshitaka Murayama
0 0 597 ■Character Design
0 0 625 Minako Iwasaki
0 0 738 ■Music
0 0 766 Motoi Sakuraba
0 0 879 ■Original Story
0 0 907 Banshu Azuma
0 0 991 ■Main Program
0 1 19 Etsuma Oda
0 1 47 Takeo Yamaguchi
0 1 132 ■Graphic Directors
0 1 160 Hiroyuki Suzuki
0 1 188 Tetsuya Kadono
0 1 273 ■Adventure
0 1 293 >Planning Director
0 1 321 Kiyono Yoshioka
0 1 405 ■Battle
0 1 425 >Planning Director
0 1 453 Tomokazu Yamada
0 1 537 ■Tamagami Design
0 1 565 Hajime Kusajima
0 1 650 ■Monster Design
0 1 678 Ryou Nakatomi
0 1 763 ■Production Manager
0 1 791 Go Suzuki
0 1 876 ■Cast
0 1 905 Yakumo Kusanagi|Takahiro Sakurai
0 1 933 Yuki Nanase|Mai Nakahara
0 1 961 Ryou Yuuzaki|Kenichi Suzumura
0 1 989 Michifumi Tatewaki|Takahiro Sakurai
0 2 17 Rio Amakusa|Kana Ueda
0 2 46 Kousei Kenmochi|Souichirou Hoshi
0 2 74 Misao Maisaka|Miyuki Sawashiro
0 2 102 Hikaru Miyamagi|Yukako Yoshikawa
0 2 130 Yuu / Yuu Himemiya|Rie Kugimiya
0 2 158 Kyouka Nanguu|Yumi Shimura
0 2 186 Kiichi Nishina|Hiro Shimono
0 2 214 Kikyou Mimatani|Asami Imai
0 2 271 Takashi Kyouragi|Kousuke Toriumi
0 2 299 Makoto Wakabayashi|Yuuji Ueda
0 2 327 Shougo Takatori|Yoshinori Fujita
0 2 384 Ootakemaru|Hikaru Midorikawa
0 2 412 Rashou|Kenichi Mochizuki
0 2 440 Byakumen|Chiwa Saitou
0 2 468 Kureha|Miho Yamada
0 2 525 Makisaburou Date|Yuuji Kishi
0 2 553 Kana Mizumori|Masako Jou
0 2 581 Mikio Ijichi|Youji Ueda
0 2 609 Youko Kinoshita|Kanoko Hatamiya
0 2 637 Rika Mikado|Kaori Nonaka
0 2 694 Nagi Hikawa|Hikaru Midorikawa
0 2 722 Iori Himemiya|Kumi Sakuma
0 2 750 Rin Houshou|Yuu Asakawa
0 2 778 Kou Mikami|Masaya Onosaka
0 2 835 Yuina Shinokami|Ai Matayoshi
0 2 863 Kazuki Ichinose|Tomoko Kawakami
0 2 891 Misaki Nasuno|Atsuko Enomoto
0 2 919 Kanae Houzouin|Takashi Nagasako
0 2 947 Kotone Sanada|Chiwa Saitou
1 0 4 Hayato Iwami|Kenichi Mochizuki
1 0 32 Natsuko Yamabuki|Asami Imai
1 0 60 Katsuhiko Ootsu|Hironori Miyata
1 0 117 Kujou Messenger|Makoto Ueki
1 0 145 Village Headman|Tooru Ueki
1 0 173 Australian Boy / Al
1 0 201 |Maki Itou
1 0 257 Bogey the Dandy|?
1 0 285 Miss Linda|?
1 0 342 Ibuki|Tooru Ueki
1 0 370 Asuka Inami|Kousuke Toriumi
1 0 398 Ayahito Kujou|Nobuyuki Hiyama
1 0 482 ■Program
1 0 511 Yuta Fukushima
1 0 539 Yuuki Akiyama
1 0 623 ■Sub-Scenario
1 0 651 Koroku Inumura
1 0 736 ■Scenario Support
1 0 764 Blue Moon Studio
1 0 792 Takayuki Toyama
1 0 877 ■Script
1 0 905 Bunshouya Ltd.
1 0 933 Tatsurou Tokube
1 0 961 Kazuhiro Kugu
1 1 46 ■Planning Support
1 1 74 Takashi Takahashi
1 1 102 Shuuka Hara
1 1 187 ■Sound Effects
1 1 215 Hajime Onigawara
1 1 299 ■Opening Movie
1 1 328 monomaniacs, inc.
1 1 356 Masaki Yazawa
1 1 384 Kenichirou Tomiyasu
1 1 469 ■Arcadia Project
1 1 488 >Graphic Staff
1 1 516 Kouichi Nakano
1 1 544 Takahiko Tai
1 1 572 Yousuke Uchino
1 1 600 Takao Yonechika
1 1 628 Naoto Sekiguchi
1 1 656 Yurie Takabayashi
1 1 684 Satoshi Yoshida
1 1 712 Masato Hayashi
1 1 797 ■Background CG
1 1 825 I-Move Inc.
1 1 853 Takashi Kurahashi
1 1 881 Kura Ii
1 1 909 Emiko Kaneyama
1 1 937 Kentarou Akiyama
1 1 965 Satoshi Miura
1 2 23 Head Works Inc.
1 2 51 Kouki Nagayoshi
1 2 107 Mutsu Planning Ltd.
1 2 164 E-CHO ANIMATION
1 2 248 ■Character CG
1 2 276 Kazuhito Ichiki
1 2 304 Kiyomi Oka
1 2 332 Naoko Kasuga
1 2 360 Yuuki Ooyama
1 2 388 Natsuru Misono
1 2 445 Mutsu Planning Ltd.
1 2 473 Kei Saotome
1 2 530 Feathered Inc.
1 2 558 Yoritoo
1 2 586 Tobira
1 2 614 Nao
1 2 642 Yuharu
1 2 699 Flying Shine Ltd.
1 2 784 ■Event CG
1 2 812 Media JuGGLer
1 2 868 ExeCreate Ltd.
1 2 924 Flying Shine Ltd.
1 2 980 M Create Ltd.
2 0 37 Feathered Inc.
2 0 65 Yoritoo
2 0 93 Tobira
2 0 121 Nao
2 0 149 Yuharu
2 0 235 ■Battle CG
2 0 263 Mitsuru Fukuoka
2 0 291 Takashi Ogawa
2 0 319 Akihiro Isobe
2 0 347 T.M TOSHI
2 0 404 Tiny Art Ltd.
2 0 432 Yasuhiro Kanou
2 0 460 Hirokazu Tamai
2 0 488 Mihoko Hanazawa
2 0 516 Shuuko Ashida
2 0 544 Akira Takayama
2 0 572 Keiji Iura
2 0 657 ■Character Design Support
2 0 685 Momomo
2 0 770 ■Development Cooperation
2 0 798 Mutsu Planning Ltd.
2 0 826 Mutsuo Horibe
2 0 882 I-Move Inc.
2 0 910 Yasushi Sasaki
2 0 967 Bunshouya Ltd.
2 0 995 Masayuki Ishikawa
2 1 80 ■Voice Recording Director
2 1 108 Satoshi Nagoshi
2 1 193 ■Voice Audio Production
2 1 221 Tsuyoshi Umisawa
2 1 306 ■Casting Director
2 1 334 Real Suzuki
2 1 418 ■Voice Production Desk
2 1 446 Rie Kaneda
2 1 531 ■Recording Studio
2 1 559 STUDIO TAKE ONE
2 1 643 ■Voice Talent
2 1 660 >Management
2 1 687 Arts Vision Inc.
2 1 715 I'm Enterprise Inc.
2 1 743 Aoni Production Inc.
2 1 771 Atelier Peach
2 1 800 81 Produce Inc.
2 1 828 Osawa Office Inc.
2 1 856 Production Baobab Inc.
2 1 884 Mausu Promotion Inc.
2 1 912 (in Japanese syllabary order)
2 1 997 ■Debugging
2 2 26 Pole To Win Co., Ltd.
2 2 54 Yoshio Ooba
2 2 82 Mitsuru Kikuchi
2 2 111 Kai Kusaka
2 2 139 Shinichi Kurosawa
2 2 167 Yuka Sasaki
2 2 195 Naoya Sawada
2 2 223 Yasuyuki Souma
2 2 251 Mari Suzuki
2 2 280 Makoto Takahashi
2 2 308 Hiroshi Nomura
2 2 336 Rio Hashikawa
2 2 364 Yukinobu Hamawaki
2 2 392 Chika Honma
2 2 420 Keisuke Maeda
2 2 448 Chie Miyashita
2 2 476 Fumihiro Yamaguchi
2 2 561 ■Website
2 2 589 Opera House Inc.
2 2 617 Ryuuji Kaneko
2 2 645 Yasufumi Watanabe
2 2 673 Satomi Kashiwabara
2 2 701 Masahiro Yoshizane
2 2 730 Haruna Maki
2 2 758 Shiho Makino
2 2 815 Futabadou Ltd.
2 2 843 Mika Saiki
2 2 927 ■Package Design
2 2 955 Saito Design Office
2 2 983 Mitsunobu Kurosawa
3 0 68 ■Title Logo
3 0 96 Hougetsu Yajima
3 0 181 ■Cooperation
3 0 209 Roppongi Hills
3 0 265 Happinet Corporation
3 0 350 ■Special Thanks
3 0 378 Sony Computer
3 0 400 Entertainment Inc.
3 0 428 Tooru Mizukami
3 0 456 Hiroko Wada
3 0 484 Yukiko Iizuka
3 0 512 Miwa Inoue
3 0 540 Software Quality Assurance Dept.
3 0 591 Masayoshi Kinouchi (Team Poligon)
3 0 619 Megumi Tsuruoka
3 0 647 Mizuho Iwata
3 0 675 Natsuko Gouda
3 0 703 Haruya Ishiwata
3 0 731 Toshihiko Kin
3 0 759 Kei Sekine (BPM)
3 0 788 Toshiya Oosawa
3 0 816 Tomohiro Akita
3 0 844 Fuichirou Kondou
3 0 872 Shinya Sasahara
3 0 900 Haruyasu Akagi
3 0 956 Masayuki Sano
3 0 984 Shunichi Akimoto
3 1 13 Brosh Donald Mitsuru
3 1 41 Yuuki Yasuda
3 1 69 Kentarou Inoue
3 1 97 Kentarou Uchibe
3 1 125 Kazuyoshi Shigezumi
3 1 154 Yasunori Minomata
3 1 182 Makiko Yamamoto
3 1 210 Maki Kazuno
3 1 238 Asmik Ace ALL STAFF
3 1 314 ■Dialect Coach
3 1 342 Reiko Hakui
3 1 426 ■Marketing Manager
3 1 454 Yoshinobu Satou
3 1 539 ■Product Coordinator
3 1 567 Atsuhito Isoda
3 1 651 ■Marketing Staff
3 1 679 Fumie Takeuchi
3 1 708 Tetsushi Tsubomi
3 1 736 Nami Sekiya
3 1 820 ■Producer
3 1 848 Shunsuke Wada
3 1 961 ■Executive Producers
3 1 989 Tamotsu Shiina
3 2 17 Masao Toshima
3 2 102 ■Development
3 2 130 Arcadia Project Ltd.
"""
CLOSING = [(0, "■Production and Copyright"), (28, "Asmik Ace Entertainment, Inc.")]
FONT = ImageFont.truetype(gfx.FONTS / "PT_Serif-Web-Bold.ttf", 16)


def line(text, x, width, align="left"):
    """(x, alpha mask 24 rows high) of one line; all lines share a baseline. A leading square is drawn, the font has none."""
    mark, text = text.startswith("■"), text.removeprefix("■")
    lead = 18 if mark else 0
    strip = Image.new("L", (round(FONT.getlength(text)) + 1, 24))
    ImageDraw.Draw(strip).text((0, 17), text, 255, FONT, anchor="ls")
    room = width - lead
    if strip.width > room:
        if room / strip.width < .7:
            raise ValueError(f"{text!r} doesn't fit {width} pixels")
        strip = strip.resize((room, 24), Image.LANCZOS)
    out = Image.new("L", (width, 24))
    out.paste(strip, ((width - strip.width - lead) // 2 + lead if align == "center" else lead, 0))
    if mark:
        left = (width - strip.width - lead) // 2 if align == "center" else 0
        ImageDraw.Draw(out).rectangle((left + 1, 5, left + 14, 18), 255)
    return x, np.asarray(out).astype(np.float32) / 255


def roll():
    """The whole column of text as one alpha mask."""
    canvas = np.zeros((round(SPEED * 15200) + H + 2, W), np.float32)     # room for the last frame
    for row in ROLL.strip().splitlines():
        sheet, column, y, text = row.split(" ", 3)
        at = 368 + 3000 * int(sheet) + 1000 * int(column) + int(y)
        at = round(at * 1.00089 - 0.2) - 12       # the sheets were cut at 0.79 pixels a frame
        x = TEXT_X
        if text.startswith(">"):
            text, x = text[1:], TEXT_X + 16
        first, _, second = text.partition("|")
        width = CAST_X - x - 6 if "|" in text and second else W - 8 - x
        for part, px, room in ((first, x, width), (second, CAST_X, W - 8 - CAST_X)):
            if part:
                px, m = line(part, px, room)
                canvas[at:at + 24, px:px + room] = np.maximum(canvas[at:at + 24, px:px + room], m)
    return canvas


def logo_english():
    o = {**gfx.DEFAULT, "text": "Tenshou Gakuen\nGekkouroku", "box": [104, 128, 432, 190], "font": "KaushanScript-Regular.ttf",
         "size": 72, "narrow": .8}
    mask = np.zeros((H, W), np.float32)
    mask[128:318, 104:536] = np.asarray(gfx.lettering(o))[:, :, 3] / 255
    return mask


def shift(canvas, by):
    """The H rows of canvas from the (fractional) row by."""
    i, f = int(by), by - int(by)
    return canvas[i:i + H] * (1 - f) + canvas[i + 1:i + H + 1] * f


def inside(n):
    return PICTURE if BIG_END <= n < GONE else None


def edit(frame, n, art):
    """The new yuv420p frame number n."""
    old = movies.rgb(frame).astype(np.float32)
    bg = np.median(old[:20, :20], (0, 1))
    color = np.median(old[:, TEXT_X:][art["core"][:, TEXT_X:]], 0)
    new = bg + art["en"][:, :, None] * (color - bg)
    text = shift(art["roll"], SPEED * n).copy()
    mark, mx, my = art["toho"]
    y = my + round(SPEED * (TOHO[0] - n))
    top, bottom = max(0, y), min(H, y + len(mark))
    if n >= 14400:                                # the closing lines, which stop in the middle
        head = max(END_Y, END_Y + END_SPEED * (END_AT - n))
        for dy, (x, m) in art["closing"]:
            a = round(head + dy) - 12
            if a < H:
                k = min(24, H - a)
                text[a:a + k, x:x + m.shape[1]] = np.maximum(text[a:a + k, x:x + m.shape[1]], m[:k])
    new += (255 - new) * text[:, :, None]
    if bottom > top:
        new[top:bottom, mx:mx + mark.shape[1]] = mark[top - y:bottom - y]
    if where := inside(n):
        y0, y1, x0, x1 = where
        # the picture fades in and out over the logo: a still of it, faded over the English one
        if n < 316:
            ref, a = art["shown"], max(0, (n - BIG_END) / (316 - BIG_END))
        elif n >= 14370:
            ref, a = art["last"], max(0, (GONE - n) / (GONE - 14370))
        else:
            ref, a = old, 1
        new[y0:y1, x0:x1] = a * ref[y0:y1, x0:x1] + (1 - a) * new[y0:y1, x0:x1]
    new = np.clip(new + .5, 0, 255).astype(np.uint8)
    was = old.astype(np.uint8)
    changed = cv2.dilate((np.abs(new.astype(int) - was).max(2) > 2).astype(np.uint8), np.ones((3, 3), np.uint8))
    if not changed.any():
        return None
    out, made = np.array(frame).reshape(H * 3 // 2, W), cv2.cvtColor(new, cv2.COLOR_RGB2YUV_I420)
    out[:H][changed > 0] = made[:H][changed > 0]
    small = changed.reshape(H // 2, 2, W // 2, 2).max((1, 3)).reshape(-1)
    for k in range(2):
        plane, fresh = (p[H + k * H // 4:H + (k + 1) * H // 4].reshape(-1) for p in (out, made))
        plane[small > 0] = fresh[small > 0]
    return out.reshape(-1)


def picture(n):
    with tempfile.TemporaryDirectory() as tmp:
        movies.decode("staffroll", Path(tmp) / "f", (n, n))
        return np.fromfile(Path(tmp) / "f", np.uint8)


def artwork():
    big = movies.rgb(picture(200)).astype(np.float32)
    jp = np.clip(big.mean(2) / 253, 0, 1)
    jp[:100] = 0
    jp[340:] = 0
    f, x, y, w, h = TOHO
    mark = movies.rgb(picture(f))[y:y + h, x:x + w].astype(np.float32)
    closing = [(dy, line(t, 100, 440, "center")) for dy, t in CLOSING]
    return {"jp": jp, "core": jp > .9, "en": logo_english(), "roll": roll(), "toho": (mark, x, y), "closing": closing,
            "shown": movies.rgb(picture(316)).astype(np.float32), "last": movies.rgb(picture(14300)).astype(np.float32)}


ART = None


def part(job):
    global ART
    path, lo, hi = job
    ART = ART or artwork()
    raw = np.memmap(path, np.uint8, "r+").reshape(-1, SIZE)
    changed = set()
    for n in range(lo, hi):
        if (new := edit(raw[n], n, ART)) is not None:
            raw[n] = new
            changed.add(n)
    raw.flush()
    return changed


def main():
    out, note = movies.OUT / "staffroll.pss", movies.OUT / "staffroll.sha1"
    recipe = movies.recipes()["staffroll"]
    data = (pss.MOVIES / "staffroll.pss").read_bytes()
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        raw = Path(tmp) / "raw"
        movies.decode("staffroll", raw)
        count = raw.stat().st_size // SIZE
        with ProcessPoolExecutor(6) as pool:
            jobs = [(str(raw), a, min(a + 200, count)) for a in range(0, count, 200)]
            changed = set().union(*pool.map(part, jobs))
        out.write_bytes(pss.replace(data, pss.encode(data, raw, changed)))
    note.write_text(movies.stamp("staffroll", recipe))
    print(f"staffroll: {len(changed)} of {count} frames changed")


def fresh():
    """Makes the staff roll when it isn't up to date; for the build."""
    out, note = movies.OUT / "staffroll.pss", movies.OUT / "staffroll.sha1"
    if not (out.exists() and note.exists() and note.read_text() == movies.stamp("staffroll", movies.recipes()["staffroll"])):
        main()


def still(numbers):
    art, rows = artwork(), []
    for n in numbers:
        f = picture(n)
        new = edit(f, n, art)
        rows.append(np.hstack([movies.rgb(f), movies.rgb(f if new is None else new)]))
    path = movies.OUT / "staffroll.png"
    path.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(np.vstack(rows)).save(path)
    print(path)


if __name__ == "__main__":
    still([int(a) for a in sys.argv[2:]]) if sys.argv[1:2] == ["still"] else main()
