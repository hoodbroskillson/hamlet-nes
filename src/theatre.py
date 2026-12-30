import math

import numpy as np

from art import (
    A,
    B,
    C,
    E,
    actor,
    costume,
    cup,
    giant,
    guard,
    jaw,
    label,
    mini,
    names,
    room,
    skull,
    stamp,
    title,
    toad,
)
from timeline import clean


def puppet(n, a, w, x, y, flip=False, dead=False):
    h, p, _, _ = costume(w)
    if w in ("HAMLET", "HORATIO", "FIRST CLOWN", "LAERTES", "FORTINBRAS"):
        h = giant(0x32, 0x33, 0x34, 0x35)[::2, ::2].copy()
        if w == "LAERTES":
            h[:2, 1:5] = 3
    else:
        h = h[::2, ::2]
    if dead:
        h = np.rot90(h)
    stamp(n, a, h[:, ::-1] if flip else h, x, y, p)


def action(q, n, a, k, u):
    i = q.num
    z = q.tag

    def player(w, x, y=12, flip=False, dead=False):
        puppet(n, a, w, x, y, flip, dead)

    def blade(x, y, side):
        for j in range(6):
            xx = x + side * j
            if 0 <= xx < 32:
                n[y - j // 2, xx] = A
                a[(y - j // 2) // 2, xx // 2] = 2
        n[y - 1 : y + 2, x] = A

    if q.mode == "duel":
        hit = math.sin(u * math.pi) ** 4
        x = 2 + int(7 * hit)
        y = 22 - int(6 * hit)
        player("HAMLET", x, 11 - int(3 * hit))
        player("KING" if i == 1373 else "LAERTES", y, 11, True)
        blade(x + 7, 15 - int(hit * 3), 1)
        if i != 1373:
            blade(y, 15, -1)
        if hit > 0.58:
            for dx, dy in ((-3, -2), (0, -3), (2, 1), (2, -2), (-2, 1)):
                n[11 + dy, 16 + dx] = 41
        return
    if q.mode == "mime":
        if z < 8:
            player("PLAYER KING", 6 + round(26 * u) * (z == 8), 12, False, z >= 2)
        if z == 8:
            player("PLAYER KING", round(6 - 21 * u), 12, False, True)
        if z < 4 or z >= 6:
            player(
                "PLAYER QUEEN", 20 + (round(u * 14) if z == 3 else 0), 12 + int(z in (1, 7)), True
            )
        if z in (4, 5, 8, 9, 10):
            player("LUCIANUS", 14 if z < 9 else 6, 10, True)
        if z == 5:
            stamp(n, a, cup, 10, 2, 3)
            n[9 + int(5 * u), 12] = B
        if z in (9, 10):
            stamp(n, a, giant(0x76, 0x77, 0x78, 0x79)[::2, ::2], 12 + int(z == 10) * 3, 7, 3)
        if z in (0, 1, 10):
            label(n, 6, "* * *")
        return
    if i in (34, 57, 204, 206, 219, 232, 818, 45, 65, 251, 832):
        player("BARNARDO" if i < 70 else "HAMLET", 3)
        x = round(22 + 12 * (u if i in (45, 65, 251, 832) else max(0, 1 - u * 2)))
        actor(
            n,
            a,
            "GHOST",
            x - 6,
            2 + round(math.sin(k / 15)),
            k,
            1,
            True,
            6 if i in (206, 219) else 0,
        )
    elif i in (782, 797, 798, 800, 803, 843):
        x = round(11 * u) - 6 if i == 798 else (4 - round(u * 19) if i == 843 else 3)
        player("HAMLET", x)
        player("POLONIUS", x + 10 if i == 843 else 18, 12, True, i >= 800)
        if i <= 800:
            n[2:20, 17:28] = C
            a[1:10, 8:14] = 3
            for h in range(17, 28, 3):
                n[3:20, h] = 0x64
            if i >= 797:
                blade(x + 7, 16, 1)
            if i == 800:
                label(n, 9, "-1000", 19)
    elif i in (1131, 1138, 1179, 1184):
        player("FIRST CLOWN" if i < 1179 else "HAMLET", 3)
        stamp(n, a, mini, round(10 + 12 * u), round(12 - 10 * math.sin(u * math.pi)), 2)
    elif i in (1201, 1202, 1203, 1209):
        player("LAERTES", 14, 14, True)
        if i > 1201:
            player("HAMLET", round(4 + 6 * u), round(13 - 9 * math.sin(math.pi * u)))
    elif i in (1360, 1368, 1370, 1377, 1379, 1387, 1399, 1400, 1189, 684, 770, 774, 625):
        role = {
            1360: "QUEEN",
            1368: "QUEEN",
            1370: "LAERTES",
            1377: "KING",
            1379: "LAERTES",
            1189: "OPHELIA",
            684: "PLAYER KING",
            770: "KING",
            774: "KING",
        }.get(i, "HAMLET")
        dx = round(34 * u) - 9 if i in (1189, 1400) else 0
        player(
            role,
            11 + dx,
            12,
            False,
            i not in (770, 774) and (i in (1189, 1400, 1399, 625, 684) or u > 0.24),
        )
        if i in (1399, 1400, 1189, 1387):
            player("HORATIO", 2 + dx)
            player("FORTINBRAS" if i != 1189 else "LAERTES", 21 + dx, 12, True)
        if i in (684, 1360, 1368, 1377):
            stamp(n, a, cup, 14, 2, 3)
        if i == 625:
            player("OPHELIA", 21, 10, True)
        if i in (1387, 1377, 1379, 1368):
            label(n, 7, "GAME OVER")
    elif i in (1011, 1200, 953):
        actor(n, a, "OPHELIA" if i != 1200 else "QUEEN", 8, 4, k, 0, False, 5)
        for j, x in enumerate(range(1, 31, 4)):
            n[(j * 3 + k // 6) % 21, x] = 41
    elif i in (198, 476, 978, 985, 1335, 1383, 1389, 59, 640):
        label(n, 10, "*  *  *" if (k // 7) % 2 else "*   *   *")
        for x in range(4, 30, 6):
            n[(x + 3 * k // 10) % 17 + 2, x] = 41
    else:
        actors = []
        for name in (
            "Hamlet",
            "Horatio",
            "Francisco",
            "Barnardo",
            "Ophelia",
            "Laertes",
            "Polonius",
            "King",
            "Queen",
            "Rosencrantz",
            "Guildenstern",
            "Fortinbras",
            "Marcellus",
            "Osric",
            "Reynaldo",
            "Captain",
            "Gentleman",
            "Lord",
            "Players",
        ):
            if name in q.line:
                actors.append(name.upper().rstrip("S") if name == "Players" else name.upper())
        if i == 1097:
            actors = ["FIRST CLOWN", "SECOND CLOWN"]
        if i in (74, 611, 345, 534, 846, 1308):
            actors = ["KING", "QUEEN", "LAERTES" if i == 1308 else "POLONIUS"]
        if not actors:
            actors = ["HAMLET" if q.act != 4 else "HORATIO"]
        actors = actors[:3]
        leaving = q.line.startswith(("Exit", "Exeunt"))
        for j, w in enumerate(actors):
            x = 12 + (j - (len(actors) - 1) * 0.5) * 10
            dx = round((u if leaving else max(0, 1 - 1.6 * u)) * 19) * (1 if j else -1)
            player(w, round(x) + dx, 11 - int(bool(dx) and k // 6 % 2), bool(j) ^ leaving)


def frame(q, t):
    k = q.start + t
    u = t / q.hold
    m = q.mode
    w = q.who
    n, a = room(q.act, q.scene, int(m in ("solo", "pair")))
    n = n.copy()
    a = a.copy()
    spr = bytearray([248, 0, 0, 0] * 2)

    def item(x, y, ids, attr):
        for j, v in enumerate(ids):
            spr.extend([y - 1 + j // 2 * 8, v, attr, x + j % 2 * 8])

    def eyes(v, x, y, flip=False):
        if (k + sum(map(ord, v))) % 203 < 11 or v == "GHOST":
            return
        base, p, eye, _ = costume(v)
        for col in [7, 11] if base is toad else ([7, 9] if base is guard else [9]):
            xx = x + (15 - col if flip else col)
            if 0 <= xx <= 30:
                item(xx * 8, (y + eye) * 8, [0x74], 0)

    def stars():
        for j, (x, y) in enumerate(
            ((2, 4), (6, 8), (13, 3), (18, 6), (26, 4), (29, 10), (22, 13), (4, 13), (11, 10))
        ):
            if n[y, x] == E:
                n[y, x] = 41 if (k // 12 + j) % 5 == 0 else 175

    if m in ("title", "credits", "scene", "black"):
        a[:] = 2
        n[:] = E
        if m != "black":
            stars()
            for x in (0, 30):
                n[:30, x : x + 2] = 0x64
                a[:, x // 2] = 3
            n[0:2] = 0x45
            n[28:30] = 0x45
            a[0] = 3
            a[14] = 3
            if m == "title":
                n[3:11] = E
                a[2:5] = 3
                title(n)
                label(n, 11, "PRINCE OF DENMARK")
                actor(n, a, "HAMLET", 2, 12, k, 0, False, 2)
                stamp(n, a, mini, 19, 14 + round(math.sin(k / 22)), 2)
                item(88, 128, [0x74], 0)
                label(n, 24, "WILLIAM SHAKESPEARE")
                label(n, 26, "*   ALL FIVE ACTS   *")
                a[13] = 3
            elif m == "credits":
                label(n, 6, "*   HAMLET   *")
                label(n, 24, q.line)
                a[3] = 3
                if q.tag == 0:
                    stamp(n, a, skull, 9, 10, 2)
                else:
                    actor(
                        n,
                        a,
                        "HORATIO" if q.tag == 3 else "HAMLET",
                        8,
                        8,
                        k,
                        0,
                        False,
                        6 if k // 26 % 2 else 2,
                    )
                    item(175, 74, [0x76, 0x77, 0x78, 0x79], 2)
            elif m == "scene":
                label(n, 6, "WORLD  " + str(q.act) + "-" + str(q.scene))
                a[3] = 3
                label(n, 10, "ACT " + str(q.act) + "    SCENE " + str(q.scene))
                label(n, 14, clean(q.line))
                a[7] = 3
                item(
                    round(43 + 140 * u),
                    151 - abs(round(11 * math.sin(u * math.pi * 4))),
                    [50, 51, 52, 53],
                    1,
                )
                n[21, 4:28] = 0x45
                label(n, 25, f"{q.tag:02}  OF  20")
    else:
        stars()
        if m in ("mime", "duel", "stage"):
            action(q, n, a, k, u)
        elif m == "pair":
            side = w not in ("HAMLET", "BARNARDO", "QUEEN", "ROSENCRANTZ", "OPHELIA", "FIRST CLOWN")
            for j, v in enumerate((q.other, w) if side else (w, q.other)):
                active = j == side
                actor(
                    n,
                    a,
                    v,
                    16 if j else 0,
                    4 + int(not active),
                    k,
                    jaw[k] if active else 0,
                    j,
                    2 if active and jaw[k] and k // 37 % 2 else 0,
                )
                eyes(v, 16 if j else 0, 4 + int(not active), j)
                if active:
                    item(177 if j else 58, 17, [0x74], 0)
        elif q.num == 1088 and "willow" not in q.line and q.tag % 3:
            n[15:22] = C
            n[15:21:2] = 0x45
            puppet(n, a, "OPHELIA", int(3 + u * 18), 12 + round(math.sin(k / 14)), False, True)
            for j in range(2, 30, 4):
                n[10 + (j + k // 12) % 6, j] = 41
        else:
            left = (
                w in ("HAMLET", "OPHELIA", "BARNARDO", "ROSENCRANTZ", "FIRST CLOWN", "LAERTES")
                or w == "GHOST"
            )
            special = q.num == 1179 or "skull" in q.line.lower()
            x = (1 if left else 15) if special or q.tag % 3 else 8
            y = 4 if w != "GHOST" else 3 + round(math.sin(k / 20))
            pose = [0, 2, 5, 0, 6, 2][(k // 58 + q.tag) % 6] if jaw[k] or k // 33 % 2 else 0
            if special:
                pose = 3
            if q.num == 557 and q.line.startswith("To be"):
                pose = 0
                x = 1
            if q.num == 1386:
                pose = 0
                y += round(3 * u)
            actor(n, a, w, x, y, k, jaw[k], not left, pose)
            eyes(w, x, y, not left)
            if special:
                stamp(n, a, skull, 17 if left else 1, 5 + round(math.sin(k / 21)), 2)
            elif q.num == 557 and x == 1:
                item(174, 80 + round(4 * math.sin(k / 13)), [0x76, 0x77, 0x78, 0x79], 2)
                label(n, 15, "1-UP", 20)
                a[7, 10:12] = 3
            elif q.num in range(1340, 1350) and x != 8:
                stamp(n, a, cup, 20 if left else 4, 9, 3)
            elif q.num in range(950, 1025) and w == "OPHELIA":
                for j in range(4):
                    n[3 + (k // 8 + 3 * j) % 17, 20 + j * 3] = 41
            elif x != 8 and q.other and q.other != "scene":
                puppet(n, a, q.other, 21 if left else 3, 12, left)
            elif x != 8:
                xx = 23 if left else 6
                n[7:20, xx : xx + 2] = 0x64
                n[4:7, xx : xx + 2] = [41, 41] if (k // 9) % 3 else [175, 41]
                a[2:4, xx // 2 : xx // 2 + 2] = 3
        n[22:30] = E
        a[11:15] = 2
        n[22, 1:31] = 40
        a[11] = 3
        name = (
            names.get(w, w)
            if w
            else ("THE DUMB SHOW" if m == "mime" else f"ACT {q.act} - SCENE {q.scene}")
        )
        label(n, 22, " " + name + " ")
        for j, s in enumerate(q.rows):
            label(n, 24 + 2 * j + (len(q.rows) == 1), s)
    n[30:] = (a[::2, ::2] | a[::2, 1::2] << 2 | a[1::2, ::2] << 4 | a[1::2, 1::2] << 6).reshape(
        2, 32
    )
    return n, bytes(spr + bytearray([248, 0, 0, 0]) * ((40 - len(spr)) // 4) + bytearray([248, 0]))
