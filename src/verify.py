"""Compare the full planned stage to captured and held frames and audit the spoken text."""

import collections
import hashlib
import re
from pathlib import Path

from art import F, cues, speech
from encode import base, raw, total
from play import speeches
from video import Video
from words import p


def digest(file):
    with open(file, "rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def validate_text():
    bytag = collections.defaultdict(list)
    for q in cues:
        if q.who:
            bytag[q.tag].append(q.line)
    assert len(speech) == len(speeches) == len(bytag)
    assert all(" ".join(bytag[j]) == s[-1] for j, s in speeches)
    # Independent reconstruction from the source, including the unpunctuated speech heading.
    source = []
    for i, para in enumerate(p):
        if para.startswith(("SCENE ", "ACT ", "Enter ", "Re-enter ")) or i in {611, 640, 641, 774}:
            continue
        if i == 39:
            para = para[len("BARNARDO ") :]
        para = re.sub(r"^(?:[A-Z][A-Z ]*(?:and [A-Z ]+)?|Both|Danes|All)\. ", "", para)
        source.extend(re.sub(r"\[.*?\]", " ", para).replace("_", "").split())
    got = " ".join(q.line for q in cues if q.who).split()
    assert source == got
    assert len([q for q in cues if q.mode == "scene"]) == 20
    assert all(q.start + q.hold == r.start for q, r in zip(cues, cues[1:]))
    assert all(Path(f"cast/{j}.pcm").stat().st_size > 2205 for j, _ in speeches)
    return len(got)


def cap(n):
    for j in range(n + 1):
        yield from raw(f"master/{j:02}.idx")


def compare(n):
    v = Video("expected.video")
    ix = 0
    before = -1
    num = 0
    last = b""
    for k, buf in cap(n):
        assert before < k < total, (k, before)
        before = k
        if k < base:
            continue
        if k >= base + F:
            break
        # Confirm every expected change through the preceding frame, even if
        # the emulator produced no new image at the expected timestamp.
        while ix < len(v.key) and v.key[ix] < k:
            assert v.read(ix) == last, ("missed frame", v.key[ix], k)
            ix += 1
        if ix < len(v.key) and v.key[ix] == k:
            ix += 1
        assert v[k] == buf, ("image mismatch", k)
        last = buf
        num += 1
    while ix < len(v.key):
        assert v.read(ix) == last
        ix += 1
    return num


def verify():
    n = int(Path("master/done.txt").read_text())
    assert all(
        Path(f"master/{j:02}.tail").read_bytes() == Path(f"master/{j + 1:02}.join").read_bytes()
        for j in range(1, n)
    )
    words = validate_text()
    num = compare(n)
    end = Path(f"master/{n:02}.log").read_text().splitlines()[-1].split()
    frames, cycles, pads, dac = map(int, end[:4])
    assert frames + 1 == total and dac == Path("dac.bin").stat().st_size
    assert pads * 2 == Path("Hamlet.pads").stat().st_size
    rev = bytes(int(f"{i:08b}"[::-1], 2) for i in range(256))
    with open("Hamlet.pads", "rb") as x, open("Hamlet.r08", "rb") as y:
        while b := x.read(1 << 20):
            assert y.read(len(b)) == b.translate(rev)
        assert not y.read(1)
    samples = sum(Path(f"master/{j:02}.pcm").stat().st_size // 2 for j in range(n + 1))
    assert samples == cycles * 48000 * 132 // 236250000, (samples, cycles)
    report = [
        f"{words:,} spoken words in {len(speeches):,} synthesized parts, sequenced against all 20 scenes of Gutenberg 1524.",
        f"RatNES NTSC capture from power-on, {n} performance sections with {n - 1} verified overlaps. Each overlap matches for 32 frames of pixels, PCM, RAM, program counter, cycle, latch and DAC positions.",
        f"{total:,} frames total. All {F:,} stage frames match the planned image including held frames ({num:,} captured keys).",
        f"{cycles:,} CPU cycles on the joined timeline. {samples:,} samples of 48 kHz mono emulator sound.",
        f"{pads:,} controller pairs consumed. Both bit orders checked. {dac:,} direct DAC writes compared in the capture host.",
        "No physical hardware test.",
        *[
            digest(name) + "  " + name
            for name in [
                "source.txt",
                "Hamlet.pads",
                "Hamlet.r08",
                "dac.bin",
                "show.json",
                "expected.video",
            ]
        ],
    ]
    Path("Checks.txt").write_text("\n".join(report) + "\n")
    print(*report, sep="\n")


if __name__ == "__main__":
    verify()
