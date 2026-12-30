import json
import math
import re
import textwrap
import unicodedata
from dataclasses import asdict, dataclass
from pathlib import Path

import numpy as np

from play import FPS, script

titles = [
    "Midnight watch",
    "A wedding in black",
    "Farewell to Laertes",
    "The apparition",
    "Remember me",
    "A visit to Ophelia",
    "The players arrive",
    "To be or not to be",
    "The Mousetrap",
    "A king at prayer",
    "Behind the arras",
    "Bad news",
    "Hide the body",
    "A supper of worms",
    "The Norwegian army",
    "Flowers for remembrance",
    "Letters from sea",
    "The poisoned blade",
    "Alas, poor Yorick",
    "The duel",
]


@dataclass
class Cue:
    start: int
    hold: int
    act: int
    scene: int
    num: int
    who: str
    line: str
    mode: str
    rows: list
    other: str
    tag: int


def clean(x):
    return re.sub(
        " +",
        " ",
        re.sub(
            "[^A-Z0-9 !.*-]",
            "",
            unicodedata.normalize(
                "NFKD", x.upper().replace("—", " - ").replace("Æ", "AE").replace("?", "?")
            ),
        ),
    ).strip()


def wrap(x):
    return textwrap.wrap(clean(x), 29, break_on_hyphens=False)


def parts(x):
    if len(wrap(x)) <= 3:
        return [x]
    k = min(
        (
            z.start()
            for z in re.finditer(" ", x)
            if max(len(wrap(x[: z.start()])), len(wrap(x[z.end() :]))) <= 3
        ),
        key=lambda k: abs(k - len(x) * 0.49) - 13 * (x[k - 1] in ".?!,:;"),
    )
    return [x[:k], x[k + 1 :]]


def take(j):
    return np.fromfile(f"cast/{j}.pcm", "<i2").astype("f") / 32768


def arrange():
    cues = []
    now = 0
    sceneid = 0
    speech = []
    effects = []
    chaps = []

    def add(n, w, x, mode, other="", tag=0, rows=None):
        nonlocal now
        cues.append(Cue(now, n, a, b, i, w, x, mode, wrap(x) if rows is None else rows, other, tag))
        now += n

    a = b = 1
    i = 0
    add(246, "", "HAMLET", "title")
    for j, (a, b, i, w, x) in enumerate(script):
        if w == "scene":
            chaps.append([now, f"{a}.{b}  " + titles[sceneid]])
            sceneid += 1
            add(143, "", titles[sceneid - 1], "scene", tag=sceneid)
            continue
        if w == "stage":
            if i == 641:
                for z, caption in enumerate(
                    [
                        "THE KING AND QUEEN",
                        "SHE SWEARS HER LOVE",
                        "THE KING FALLS ASLEEP",
                        "SHE LEAVES HIM",
                        "A THIEF TAKES THE CROWN",
                        "POISON IN THE EAR",
                        "THE QUEEN RETURNS",
                        "SHE MOURNS THE KING",
                        "THE BODY IS CARRIED AWAY",
                        "THE THIEF OFFERS GIFTS",
                        "SHE ACCEPTS HIS LOVE",
                    ]
                ):
                    add(112, "", caption, "mime", tag=z)
                continue
            if x.startswith(
                (
                    "Reads",
                    "To ",
                    "Sings",
                    "Aside",
                    "Within",
                    "Beneath",
                    "Behind",
                    "Cries",
                    "Pointing",
                    "Points",
                    "Writing",
                )
            ):
                continue
            if x.startswith(("Exit.", "Exeunt.")) and i not in (251, 580, 974, 1024):
                continue
            if i == 1357:
                for z, s in enumerate(
                    ["LAERTES WOUNDS HAMLET", "THEY EXCHANGE RAPIERS", "HAMLET WOUNDS LAERTES"]
                ):
                    add(99, "", s, "duel", tag=z)
                continue
            if i in (
                1328,
                1338,
                1354,
                1373,
                798,
                684,
                1131,
                1138,
                1400,
                198,
                1335,
                978,
                985,
                1383,
                59,
            ):
                effects.append([now, i])
            if i in (1328, 1338, 1354, 1373):
                add(133, "", x, "duel", tag=3)
                continue
            if x.startswith(("Enter", "Re-enter")) and len(x) > 63:
                x = {
                    74: "Enter the royal court.",
                    345: "Enter the King, Queen and courtiers.",
                    534: "Enter the royal family and courtiers.",
                    846: "Enter the King, Queen and courtiers.",
                    1189: "The funeral of Ophelia.",
                    1308: "Enter the court and Laertes.",
                    1390: "Enter Fortinbras and the ambassadors.",
                }.get(i, x)
            if i == 611:
                x = "The court enters to watch the play."
            if i == 1400:
                x = "They bear off the bodies. Cannon fire."
            if i == 1209:
                x = "The attendants part them."
            add(
                154
                if i in (34, 57, 204, 818, 1387, 1400, 800, 1377, 1179, 1201, 798, 843, 684, 1189)
                else max(72, min(142, round(len(x) * 2.65))),
                "",
                x,
                "stage",
            )
            continue
        nxt = next((v for v in script[j + 1 : j + 12] if v[3] != "stage" and v[3] != w), None)
        other = nxt[3] if nxt and nxt[3] != "scene" and abs(nxt[2] - i) < 5 else ""
        if other == "" and j and script[j - 1][3] not in (w, "stage", "scene"):
            other = script[j - 1][3]
        if i in (96, 155, 530, 557, 755, 769, 917, 942, 1088, 1179, 1386):
            other = ""
        y = take(j)
        secs = len(y) / 22050
        delay = 6
        rest = 17 if j + 1 == len(script) or script[j + 1][2] != i else (9 if x[-1] in ".!?" else 3)
        hold = max(46, delay + round(secs * FPS) + rest)
        speech.append([now + delay, j, w])
        chunks = parts(x)
        if len(chunks) == 2:
            hold = max(82, hold)
            mid = int(len(y) * len(chunks[0]) / len(x)) // 220
            e = np.mean(y[: len(y) // 220 * 220].reshape(-1, 220) ** 2, axis=1)
            idx = np.arange(max(0, mid - 35), min(len(e), mid + 36))
            split = min(
                hold - 40,
                max(
                    40,
                    delay
                    + round(
                        (idx[np.argmin(e[idx] + 0.00000007 * (idx - mid) ** 2)]) * 220 / 22050 * FPS
                    ),
                ),
            )
        for z, line in enumerate(chunks):
            size = hold if len(chunks) == 1 else (split if not z else hold - split)
            mode = "pair" if other and (j % 4 == 1 or size < 102) else "solo"
            if i in (1179, 557, 1386, 227, 1388, 1088):
                mode = "solo"
            add(size, w, line, mode, other, j)
    chaps.append([now, "Curtain call"])
    for z, line in enumerate(
        [
            "THE REST IS SILENCE",
            "WILLIAM SHAKESPEARE",
            "MARIO AS HAMLET",
            "LUIGI AS HORATIO",
            "ALL FIVE ACTS",
            "THANK YOU FOR PLAYING",
        ]
    ):
        add(146, "", line, "credits", tag=z)
    F = 3005 + 336 * math.ceil((now + 70 - 3005) / 336)
    add(F - now, "", "", "black")
    assert all(len(q.rows) <= 3 for q in cues), [(q.num, q.line) for q in cues if len(q.rows) > 3]
    Path("show.json").write_text(
        json.dumps([[asdict(q) for q in cues], speech, effects, chaps], ensure_ascii=False),
        encoding="utf-8",
    )
    print(F, F / FPS, len(cues), len(speech), flush=True)


def load():
    li, s, e, c = json.loads(Path("show.json").read_text(encoding="utf8"))
    cues = [Cue(**q) for q in li]
    return cues, s, e, c, cues[-1].start + cues[-1].hold


if __name__ == "__main__":
    arrange()
