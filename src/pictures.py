import struct
import time
import zlib

import numpy as np

from art import F, cues, sample
from theatre import frame


def diff(old, goal, page):
    z = []
    for x in np.flatnonzero(np.any(old != goal, axis=0)).tolist():
        y = 0
        while y < 32:
            if old[y, x] == goal[y, x]:
                y += 1
                continue
            z.append((min(y, 27), x))
            y += 5
    return z


def compile_frames():
    n, o = frame(cues[0], 0)
    pages = [n, n]
    shown = first = 0
    packets = np.empty((F, 84), "u1")
    order = [(y, x) for x in range(32) for y in (0, 5, 10, 15, 20, 25, 27)]
    rb = [0, 0]
    t = time.time()
    previous = None
    with open("cuts.txt", "w") as logfile, open("expected.video", "wb") as v:
        for qi, q in enumerate(cues):
            assert first == q.start
            cut = q.start + q.hold
            new, neo = frame(cues[min(qi + 1, len(cues) - 1)], 0)
            while first < cut:
                page = 1 - shown
                last = min(cut, first + 6)
                while last < cut:
                    if cut - last <= 38 and len(diff(pages[shown], new, shown)) > 6 * (cut - last):
                        last = cut
                        break
                    goal, face = frame(q, last - q.start)
                    writes = diff(pages[page], goal, page)
                    if len(writes) <= 6 * (last - first):
                        break
                    last += max(1, (len(writes) + 5) // 6 - (last - first))
                if last >= cut:
                    last = cut
                    goal, face = new, neo
                    writes = diff(pages[page], goal, page)
                count = len(writes)
                assert count <= 6 * (last - first), (qi, q, first, last, count)
                print(first, last, count, qi, file=logfile)
                here = pages[shown]
                if previous is None or not np.array_equal(here, previous[0]) or o != previous[1]:
                    buf = zlib.compress(sample(here, o).tobytes(), 1)
                    v.write(struct.pack("<II", 3519 + first, len(buf)) + buf)
                    previous = here, o
                # Spend spare transfers refreshing the hidden page, rotating over every strip.
                fill = 6 * (last - first) - count
                ptr = rb[page]
                writes.extend((order * 4)[ptr : ptr + fill])
                rb[page] = (ptr + fill) % 224
                y, x = np.array(writes, dtype=int).T
                addr = 8192 + page * 1024 + y * 32 + x
                z = np.empty((len(x), 7), "u1")
                z[:, 0] = addr >> 8
                z[:, 1] = addr & 255
                z[:, 2:] = goal[y[:, None] + np.arange(5), x[:, None]]
                packets[first:last, :42] = z.reshape(-1, 42)
                packets[first:last, 42:] = np.frombuffer(o, "u1")
                packets[first:last, -1] = 20 + shown
                packets[last - 1, 42:] = np.frombuffer(face, "u1")
                packets[last - 1, -1] = 20 + page
                pages[page] = goal
                shown = page
                o = face
                first = last
            if qi % 250 == 0:
                print(qi, first, round(time.time() - t, 1), flush=True)
    packets.tofile("frames.bin")


if __name__ == "__main__":
    compile_frames()
