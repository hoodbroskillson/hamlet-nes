"""Encode theatre frames and the cast mix with the project's two-port media format."""

from pathlib import Path

import numpy as np

from art import PALETTE, F, cues
from play import FPS
from theatre import frame

DATA = Path("data")


def fixed(file):
    data = np.frombuffer(
        b"".join(s + b"\n" for s in (DATA / file).read_bytes().splitlines()), "u1"
    ).reshape(-1, 32)
    return np.hstack([np.packbits(data[:, x : x + 8] != 46, axis=1) for x in (14, 23)])


def boundary(file):
    return bytes.fromhex((DATA / file).read_text())


rev = np.packbits(
    np.unpackbits(np.arange(256, dtype="u1")[:, None], axis=1)[:, ::-1], axis=1
).ravel()
setup = fixed("setup.txt")
n, face = frame(cues[0], 0)
oam = bytearray([248, 0, 0, 0] * 64)
oam[:42] = face
setup[325:580, 0] = rev[np.frombuffer(oam[:255][::-1], "u1")]
setup[583, 0] = rev[oam[-1]]
setup[587:2667, 0] = rev[np.frombuffer(n.tobytes() * 2 + PALETTE, "u1")]
cadence = np.array(list((DATA / "cadence.txt").read_text().strip()), dtype=int)
starts = 94 + np.r_[0, np.cumsum(261 + np.resize(cadence, F - 1))]
audio = np.memmap("mix.s16", "<i2", "r")
frames = np.memmap("frames.bin", "u1", "r", shape=(F, 84))
table = np.arange(128) / (22638 + 100 * np.arange(128))
table /= table[-1]
lookup = np.rint(np.interp(np.linspace(0, 1, 65536), table, np.arange(128))).astype("u1")


def chunk(first, last, elapsed):
    b = starts[first] - 64 if first else 0
    e = starts[last] - 64 if last < F else starts[-1] + 181
    ends = starts[first:last] - b
    poll = ends[:, None] + 2 * np.arange(84)
    pos = np.ones(e - b, bool)
    pos[poll + 1] = False
    pos = np.flatnonzero(pos)
    dur = np.full(e - b, 168, "i4")
    dur[ends - 1] = 167
    dur[ends + 166] = 169
    dur[ends + 173] = 167
    dur[ends + 179] = 167
    dur[ends + 180] = 170
    t = np.cumsum(dur[pos]) - dur[pos]
    ticks = np.stack((t + 77, t + 159), axis=1)
    ticks[np.searchsorted(pos, ends[:, None] + np.arange(168, 180)), 0] -= 1
    sec = (ticks + elapsed) * 132 / 236250000
    x = sec * 24000
    idx = x.astype("i8")
    left = audio[idx].astype("f")
    y = (left + (audio[idx + 1] - left) * (x - idx)) / 32768
    target = (
        (0.5 + 0.49 * np.tanh(y * 1.65))
        * np.clip(sec / 0.32, 0, 1)
        * np.clip((F / FPS - sec) / 0.5, 0, 1)
    )
    samples = lookup[(target * 65535).astype("u2")]
    pads = np.zeros((e - b, 2), "u1")
    pads[pos] = (samples ^ 64) << 1
    pads[poll + 1, 0] = pads[poll, 1]
    pads[poll[:, ::-1], 1] = frames[first:last] ^ 192
    for z in (ends - 1, ends + 167, ends + 173, ends + 179):
        pads[z, 0] |= 1
    if last == F:
        pads[-1, 0] |= 1
    return rev[pads], samples, int(dur[pos].sum())


def main():
    elapsed = 0
    with open("Hamlet.pads", "wb") as raw, open("dac.bin", "wb") as dac:
        raw.write(boundary("intro.txt"))
        setup.tofile(raw)
        assert raw.tell() == 6743 * 2
        block = 336 * 5
        for first in range(0, F, block):
            p, s, dt = chunk(first, min(F, first + block), elapsed)
            p.tofile(raw)
            s.tofile(dac)
            elapsed += dt
            if first % (block * 20) == 0:
                print(first, elapsed, flush=True)
        fixed("ending.txt")[:-1].tofile(raw)
        raw.write(boundary("outro.txt"))
        print(F, raw.tell() // 2, dac.tell(), elapsed)
    with open("Hamlet.r08", "wb") as out, open("Hamlet.pads", "rb") as src:
        while b := src.read(1 << 20):
            out.write(b.translate(rev.tobytes()))
    Path("length.txt").write_text(str(F))


if __name__ == "__main__":
    main()
