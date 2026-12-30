import re

from words import p

FPS = 39375000 / 655171
cast = dict(
    HAMLET=226,
    HORATIO=232,
    KING=243,
    QUEEN=236,
    OPHELIA=225,
    LAERTES=254,
    POLONIUS=245,
    GHOST=251,
    BARNARDO=227,
    FRANCISCO=241,
    MARCELLUS=246,
    OSRIC=272,
    ROSENCRANTZ=256,
    GUILDENSTERN=259,
    REYNALDO=260,
    FORTINBRAS=270,
    VOLTEMAND=234,
    CAPTAIN=274,
    PRIEST=285,
    LUCIANUS=287,
    PROLOGUE=228,
    GENTLEMAN=302,
    LORD=304,
    MESSENGER=311,
    SERVANT=229,
    DANES=316,
    ALL=326,
    BOTH=345,
)
cast.update(
    {
        "FIRST CLOWN": 237,
        "SECOND CLOWN": 252,
        "PLAYER KING": 278,
        "PLAYER QUEEN": 230,
        "FIRST PLAYER": 263,
        "FIRST SAILOR": 292,
        "FIRST AMBASSADOR": 334,
    }
)


def pieces(txt):
    while len(txt) > 129:
        m = max(
            re.finditer(" ", txt[:130]),
            key=lambda z: (
                z.start()
                - abs(z.start() - 100) * 0.5
                + 55 * (txt[z.start() - 1] in ".?!")
                + 30 * (txt[z.start() - 1] in ",;:—")
            ),
        )
        yield txt[: m.start()]
        txt = txt[m.end() :]
    if txt:
        yield txt


def parse():
    act = sc = 0
    for i, a in enumerate(p):
        if a.startswith("ACT "):
            act += 1
            sc = 0
            continue
        if a.startswith("SCENE "):
            sc += 1
            who = None
            yield (act, sc, i, "scene", a)
            continue
        if a.startswith(("Enter ", "Re-enter ")) or i in (611, 640, 641, 774):
            yield (act, sc, i, "stage", a.strip("_"))
            continue
        if i == 39:
            a = a.replace("BARNARDO ", "BARNARDO. ")
        m = re.match(r"^([A-Z][A-Z ]*(?:and [A-Z ]+)?|All|Both|Danes)\. ", a)
        if m:
            who = m[1].upper()
            a = a[m.end() :]
        for part in re.split(r"(\[.*?\])", a):
            x = part.replace("_", "").strip()
            if not x:
                continue
            if x.startswith("["):
                yield (act, sc, i, "stage", x[1:-1].strip())
                continue
            assert who, (i, x)
            for piece in pieces(x):
                yield (act, sc, i, who, piece)


script = list(parse())
speeches = [(j, q) for j, q in enumerate(script) if q[3] not in ("stage", "scene")]


def speaker(who, ids):
    pid = cast.get(who.split(" AND ")[0], 234)
    return ids[f"p{pid}"]
