import os
from functools import lru_cache
from pathlib import Path

import numpy as np

from costumes import make_masks
from timeline import load

cues, speech, effects, chaps, F = load()
jaw = np.fromfile("jaw.bin", "u1")
E, A, B, C = 36, 37, 38, 39
PALETTE = bytes.fromhex(
    "0f 16 37 07  0f 2a 37 09  0f 30 21 01  0f 28 26 06   0f 28 30 21  0f 16 37 07  0f 28 16 30  0f 2a 37 07"
)
raw = Path(os.environ["HAMLET_ROM"]).read_bytes()
data = np.unpackbits(np.frombuffer(raw[-8192:], "u1")).reshape(2, 256, 2, 8, 8)
tiles = data[:, :, 0] + 2 * data[:, :, 1]
pals = np.frombuffer(PALETTE, "u1")


def unpack(n):
    y, x = np.indices((16, 16))
    return (n[30:].reshape(8, 8)[y // 2, x // 2] >> (2 * (x % 2) + 4 * (y % 2))) & 3


def sample(n, o):
    p = unpack(n).repeat(2, 0).repeat(2, 1)[:30]
    img = (tiles[1, n[:30]] + 4 * p[..., None, None]).transpose(0, 2, 1, 3).reshape(240, 256)
    for y, t, f, x in reversed(np.frombuffer(o[:40], "u1").reshape(10, 4).tolist()):
        if y > 230:
            continue
        v = tiles[0, t][:: (-1 if f & 128 else 1), :: (-1 if f & 64 else 1)]
        part = img[y + 1 : y + 9, x : x + 8]
        part[v != 0] = v[v != 0] + 16 + 4 * (f & 3)
    return pals[img]


def giant(*ids):
    return np.vstack([np.hstack(tiles[0, list(ids[j : j + 2])]) for j in range(0, len(ids), 2)])


man = giant(0, 1, 2, 3, 4, 5)


def shape(*rows):
    return np.array([[int(c) for c in row.ljust(16, ".").replace(".", "0")] for row in rows], "u1")


queen, king, toad, guard = make_masks(shape)
skull = shape(
    "....111111",
    "..1111111111",
    ".111111111111",
    "11111111111111",
    "11100011000111",
    "11100011000111",
    ".110001100011",
    "..1111001111",
    "...11111111",
    "...10110101",
)
mini = shape("..1111", ".111111", "11011011", "11011011", ".111111", "..1011")
cup = shape("1111111", "1222221", ".12221", "..111", "...1", "...1", ".11111")
font = {
    "H": ["1001", "1001", "1111", "1001", "1001"],
    "A": ["0110", "1001", "1111", "1001", "1001"],
    "M": ["10001", "11011", "10101", "10001", "10001"],
    "L": ["100", "100", "100", "100", "111"],
    "E": ["1111", "1000", "1110", "1000", "1111"],
    "T": ["11111", "00100", "00100", "00100", "00100"],
}


def title(n):
    x = 1
    for ch in "HAMLET":
        for k, r in enumerate(font[ch]):
            for j, v in enumerate(r):
                if v == "1":
                    n[5 + k, x + j] = A
        x += len(r) + 1


punct = {" ": 36, ".": 175, "-": 40, "!": 43, "*": 41}


def label(n, y, s, x=None):
    if x is None:
        x = (32 - len(s)) // 2
    assert x >= 0 and x + len(s) <= 32, s
    n[y, x : x + len(s)] = [punct[c] if c in punct else int(c, 36) for c in s]


names = {
    "KING": "CLAUDIUS",
    "QUEEN": "GERTRUDE",
    "FIRST CLOWN": "GRAVEDIGGER",
    "SECOND CLOWN": "SECOND CLOWN",
    "FIRST AMBASSADOR": "AMBASSADOR",
    "ROSENCRANTZ AND GUILDENSTERN": "THE COURTIERS",
    "MARCELLUS AND BARNARDO": "THE GUARDS",
    "HORATIO AND MARCELLUS": "THE FRIENDS",
    "CORNELIUS AND VOLTEMAND": "THE ENVOYS",
    "OSRIC AND LORDS": "THE COURT",
}


@lru_cache(None)
def costume(w):
    w = w.split(" AND ")[0]
    if w in ("KING", "PLAYER KING"):
        return king, 3 if w == "KING" else 1, 9, 11
    if w in ("OPHELIA", "QUEEN", "PLAYER QUEEN"):
        h = queen.copy()
        if w == "OPHELIA":
            h[:3] = 0
            h[3:5, 4:8] = 2
            h[4, 5] = 1
        return h, 3 if w != "PLAYER QUEEN" else 0, 8, 11
    if w in (
        "POLONIUS",
        "OSRIC",
        "FIRST PLAYER",
        "PROLOGUE",
        "REYNALDO",
        "GENTLEMAN",
        "SERVANT",
        "SECOND CLOWN",
        "FIRST AMBASSADOR",
        "PRIEST",
    ):
        return (
            toad,
            {"POLONIUS": 0, "OSRIC": 1, "PRIEST": 2, "FIRST PLAYER": 3, "SECOND CLOWN": 3}.get(
                w, 2
            ),
            10,
            12,
        )
    if w in (
        "HAMLET",
        "HORATIO",
        "GHOST",
        "LAERTES",
        "FORTINBRAS",
        "FIRST CLOWN",
        "LUCIANUS",
        "PLAYER",
    ):
        h = man[:19].copy()
        h[12:, 12:] = 0
        h[4:6, 8:10] = 2
        h[4:6, 9] = 3
        if w == "GHOST":
            h[4:12] = skull[2:10]
            h[12:] = np.where(h[12:] > 0, 3, 0)
        if w in ("LAERTES", "FORTINBRAS"):
            h[:4] = 0
            h[1:4, 4:11] = 3
            h[0:4, 4] = 1
            h[1:3, 2:4] = 1
        return (
            h,
            {
                "HAMLET": 0,
                "HORATIO": 1,
                "GHOST": 2,
                "LAERTES": 3,
                "FORTINBRAS": 2,
                "FIRST CLOWN": 1,
            }.get(w, 0),
            4,
            10,
        )
    return (
        guard,
        {
            "BARNARDO": 0,
            "FRANCISCO": 1,
            "MARCELLUS": 3,
            "GUILDENSTERN": 1,
            "ROSENCRANTZ": 0,
            "CAPTAIN": 1,
        }.get(w, 2),
        8,
        11,
    )


@lru_cache(None)
def face(w, blink, mouth, pose, flip):
    base, p, eye, lip = costume(w)
    h = base.copy()
    if base is guard:
        if blink:
            h[8:10, 5:11] = 3
            h[9, 5:11] = 0
        if mouth:
            h[11 : 11 + mouth, 6:11] = 0
    elif base is toad:
        if blink:
            h[10:12, 7:12] = 2
            h[11, 7:12] = 0
        if mouth:
            h[12 : 12 + mouth, 8:11] = 0
    elif base is king:
        if blink:
            h[7:9, 9] = 2
        if mouth:
            h[11 : 11 + mouth, 6:13] = 0
    elif w in ("QUEEN", "OPHELIA", "PLAYER QUEEN"):
        if blink:
            h[8, 9] = 2
            h[9, 8:11] = 0
        if mouth:
            h[11 : 11 + mouth, 9:12] = 0
    elif w != "GHOST":
        if blink:
            h[4:6, 9] = 2
            h[5, 8:10] = 3
        if mouth:
            h[10 : 10 + mouth, 9:12] = 0
    if pose and base is not guard:
        for j in range(6):
            y = min(len(h) - 2, 15 - round(j * pose / 5))
            h[y : y + 2, 10 + j] = 3 if j < 3 else 2
        if pose >= 4:
            h[8:11, 15] = 2
    if flip:
        h = h[:, ::-1]
    y, x = np.nonzero(h)
    return y, x, h[y, x] + E, p


def stamp(n, a, h, x, y, p):
    iy, ix = np.nonzero(h)
    xx = ix + x
    yy = iy + y
    ok = (xx >= 0) & (xx < 32) & (yy >= 0) & (yy < 22)
    xx = xx[ok]
    yy = yy[ok]
    n[yy, xx] = h[iy[ok], ix[ok]] + E
    a[yy // 2, xx // 2] = p


def actor(n, a, w, x, y, k, talk=0, flip=False, pose=0):
    blink = (k + sum(map(ord, w))) % 203 < 11
    iy, ix, h, p = face(w, blink, talk, pose, flip)
    yy = iy + y
    xx = ix + x
    ok = (xx >= 0) & (xx < 32) & (yy >= 0) & (yy < 22)
    yy = yy[ok]
    xx = xx[ok]
    # Keep the outline clear against masonry or another actor.
    n[yy, np.maximum(0, xx - 1)] = E
    n[yy, np.minimum(31, xx + 1)] = E
    n[yy, xx] = h[ok]
    a[yy // 2, xx // 2] = p


@lru_cache(None)
def room(a, b, style):
    n = np.full((32, 32), E, "u1")
    c = np.full((16, 16), 2, "u1")
    night = (a, b) in [(1, 1), (1, 4), (1, 5), (4, 4), (5, 1)]
    if night:
        n[18:20] = 0x47
        n[20:22] = 0x45
        for x in range(0, 32, 4):
            n[17, x : x + 2] = 0x47
        if a == 5:
            for x in (2, 10, 20, 28):
                n[14:18, x : x + 2] = 0x47
                n[15, x - 1 : x + 3] = 0x47
            n[18:21, 11:21] = E
    else:
        for x in (0, 28):
            n[:22, x : x + 4] = C
            n[:20, x + 1 : x + 3] = 0x64
            n[:4, x : x + 4] = 0x47
            n[18:22, x : x + 4] = 0x47
        n[0:2] = 0x45
        n[20:22] = 0x47
        if (a, b) in [(1, 3), (2, 1), (3, 4), (3, 2), (5, 2)]:
            c[:10, :2] = 3
            c[:10, -2:] = 3
            c[0] = 3
            for x in range(4, 28):
                n[2 : 3 + abs(4 - x % 8) // 2, x] = C
            c[1:2] = 3
        if style == 1:
            n[4:17, 10:22] = C
            n[5:16, 11:21] = E
            n[4:16, 15:17] = C
            n[9, 10:22] = C
    return n, c
