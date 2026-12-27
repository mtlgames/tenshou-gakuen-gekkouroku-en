"""The form translators read and write, and the layout that turns it into script/ text (used by tools/batches.py).

    {CALL}                      what the speaker calls the hero: a name of his with the speaker's suffix
    {FAMILY} {GIVEN} {NICK}     the hero's names
    {COINS} {PRIZE} {PLACE}     coins won, prize, chosen place
    [r:kana]                    reading over the next word: for the reader of the Japanese only
    [n]                         line break; the groups in WRAPPED are wrapped by layout(), so only where one must fall
"""
import re

import boxes_px
import width_gate

NAMES = {"[c:600000]": "{FAMILY}", "[c:600100]": "{GIVEN}", "[c:600200]": "{NICK}", "[c:600300]": "{COINS}",
         "[c:600400]": "{PRIZE}", "[c:600500]": "{PLACE}"}
RAW = {v: k for k, v in NAMES.items()}
CALL = re.compile(r"\[c:61[0-9a-f]{4}\]")
SLIPS = width_gate.SLIPS
WRAPPED = {"dialogue", "description", "extras text", "profile"}

# Voice codes of the script: who speaks.
SPEAKERS = {
    "yuz": "Ryou", "yuk": "Yuki", "rio": "Rio", "haz": "Michifumi", "hik": "Hikaru", "yu2": "Yuu", "miz": "Mizumori",
    "mis": "Misao", "him": "Himemiya", "kos": "Kousei", "dat": "Date", "rag": "Kyouragi", "kyk": "Kyouka", "mik": "Mikami",
    "kky": "Kikyou", "wak": "Wakabayashi", "mkd": "Mikado", "nis": "Nishina", "son": "fortune teller / interpreter", "rin": "Rin",
    "non": "many voices", "yui": "Yuina", "idi": "Ijichi", "kin": "Kinoshita", "nas": "Misaki", "tak": "Takatori",
    "kaz": "Kazuki", "hoz": "Houzouin", "ras": "Rashou", "kot": "Kotone", "hkm": "Byakumen", "otk": "Ootakemaru",
    "kju": "Ayahito", "krh": "Kureha", "you": "Youichi (film)", "sys": "system message", "bog": "Bogey", "oot": "Ootsu",
    "hiw": "Hikawa", "lin": "Linda", "man": "man", "ssy": "envoy", "age": "agent", "urn": "fortune teller", "kan": "Kaniko (film)",
    "kas": "Kanizaburou (film)", "nat": "Yamabuki", "ibu": "Ibuki", "ten": "tenma", "iwa": "Iwami", "boy": "boy",
    "sel": "hero (choice or thought)", "han": "bystander", "gho": "ghost", "siz": "groan", "wom": "woman", "aru": "Al (dog)",
    "pol": "policeman", "gir": "girl", "jos": "schoolgirl", "tei": "waiter", "sei": "student", "nus": "nurse", "ina": "Inami",
    "gak": "student", "tam": "tamagami", "all": "everyone", "mad": "ticket clerk", "voi": "voice"}


def readable(text, group):
    """script/ text (Japanese, or its laid-out English) in the translators' form."""
    for raw, mark in (SLIPS | NAMES).items():
        text = text.replace(raw, mark)
    text = CALL.sub("{CALL}", text).replace("[+]", "")
    text = re.sub(r"\(rubi@([^@]*)@\d+\)|\[r:\d+:([^\]]*)\]", lambda m: f"[r:{m[1] or m[2]}]", text)
    text = text.removesuffix("[n]")
    if group not in WRAPPED:
        return text
    return re.sub(r"(?<=[!-Z^-~])\[n\](?=[!-Z^-~])", " ", text) if text.isascii() else text


def expand(en, jp):
    """Markers back to commands. More {CALL}s than the Japanese has repeat its last one."""
    calls = CALL.findall(jp) or [code for slip, fixed in SLIPS.items() if slip in jp for code in CALL.findall(fixed)]

    def call(m):
        return m[0] if not calls else calls.pop(0) if len(calls) > 1 else calls[0]
    en = re.sub(r"\{CALL\}", call, en)
    for mark, raw in RAW.items():
        en = en.replace(mark, raw)
    return en


def fill(text, width, group):
    """Text broken at spaces to lines of at most width pixels; no word is alone on the last line if that needs no more lines."""
    def broken(width):
        lines = [""]
        for word in text.split():
            longer = f"{lines[-1]} {word}".lstrip()
            if lines[-1] and width_gate.measure(longer, group) > width:
                lines.append(word)
            else:
                lines[-1] = longer
        return lines
    first = broken(width)
    if len(first) > 1 and " " not in first[-1]:
        for narrower in range(width - 6, width // 2, -6):
            lines = broken(narrower)
            if len(lines) > len(first):
                break
            if " " in lines[-1]:
                return lines
    return first


def layout(en, stem, e):
    """The translator's English as script/ stores it for entry e."""
    box, jp = boxes_px.box(stem, e), e["jp"]
    if box is None or not en:
        return ""
    # The executable joins some of its strings: a space at their ends counts.
    en = expand((en if stem == "exe" else en.strip()).removesuffix("[n]"), jp)
    if box.group in WRAPPED:
        room = len(boxes_px.budgets(e, box))
        head, _, rest = en.partition("[n][n]")
        # Too long as the translator broke it: then only the heading of a paragraph stays apart, then only the box breaks lines.
        for text in (en, f"{head}[n]{rest.replace('[n]', ' ')}" if rest else en, en.replace("[n]", " ")):
            lines = [line for part in text.split("[n]") for line in fill(part, box.width, box.group)]
            if len(lines) <= room:
                break
        en = "[n]".join(lines)
    return en + ("[n]" if jp.endswith("[n]") else "")


FULL = str.maketrans({"…": "...", "！": "!", "？": "?", "、": ",", "。": ".", "　": " ", "～": "~", "―": "--", "・": ".",
                      "「": '"', "」": '"', "『": "'", "』": "'", "（": "(", "）": ")", "－": "-", "ー": "-", "：": ":", "＋": "+"})


def plain(jp):
    """English of a line with no Japanese in it ("・・・！？"), or None."""
    if re.search(r"[ぁ-ヺヽ-ヿ一-鿿々％]", jp):
        return None
    text = re.sub(r"・{2,}", lambda m: "..." if len(m[0]) < 10 else "......", jp).translate(FULL)
    text = "".join(chr(ord(c) - 0xFEE0) if "！" <= c <= "～" else c for c in text).strip()
    return text if text and all(" " <= c <= "~" for c in text) else None


def _selftest():
    e = {"id": "000001", "kind": "dlg", "en": "", "jp": "お、[c:610100]、[r:2:くさなぎ][c:600000]さん[n]ね[n]"}
    r = readable(e["jp"], "dialogue")
    assert r == "お、{CALL}、[r:くさなぎ]{FAMILY}さん[n]ね", r
    done = layout("Oh, {CALL}, this is a rather long line of text that has to wrap. {FAMILY}-san, right?", "scenario/X", e)
    assert not list(width_gate.problems("scenario/X", {**e, "en": done})), done
    assert done.count("[n]") > 1 and layout(readable(done, "dialogue"), "scenario/X", e) == done, done
    alone = layout("You can move and take your action in either order.", "scenario/X", e)
    assert " " in alone.removesuffix("[n]").split("[n]")[-1], alone
    assert layout("See, {CALL}?", "battle/X", {**e, "jp": "わかったか、草凪。[n]"}) == "See, [c:610400]?[n]"
    assert plain("・・・！？") == "...!?" and plain("はい") is None and plain("ＯＫ？") == "OK?"
    print("selftest ok")


if __name__ == "__main__":
    _selftest()
