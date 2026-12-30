"""Check the published measurements without downloading any performance assets."""

import argparse
import csv
import hashlib
import json
import re
from pathlib import Path

EVIDENCE = Path(__file__).resolve().parent / "evidence"
POLL_PERIOD = 336
PER_PERIOD = 87785
FIRST = 6743
LEAD = 3519
WORDS_SHA = "df3d3c85d8f49668c5199e65a8e9894729eccfd3b268ee3c0f34947c75313b77"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def rows(folder, file):
    with (folder / file).open(encoding="utf8", newline="") as stream:
        return list(csv.DictReader(stream))


def bounds(folder, start, frames):
    offsets = [int(r["count"]) for r in rows(folder, "latches.csv")]
    require(len(offsets) == POLL_PERIOD and offsets[0] == 0, "Bad latch period")
    require(
        all(260 <= b - a <= 262 for a, b in zip(offsets, offsets[1:] + [PER_PERIOD])),
        "Bad latch delta",
    )

    def index(frame):
        periods, rem = divmod(frame, POLL_PERIOD)
        return FIRST + periods * PER_PERIOD + offsets[rem]

    return index(start), index(start + frames)


def verify(folder=EVIDENCE):
    cues = rows(folder, "cues.csv")
    frames = words = 0
    scenes = set()
    takes = set()
    for q in cues:
        n = int(q["frames"])
        require(int(q["start"]) == frames and n > 0, "Gap or overlap in the stage timeline")
        frames += n
        words += int(q["words"])
        if q["kind"] == "scene":
            scenes.add((q["act"], q["scene"]))
        if q["take"]:
            takes.add(int(q["take"]))
    require(
        (frames, words, len(takes), len(scenes)) == (576557, 29440, 2050, 20),
        "Stage counts disagree",
    )
    require(len({a for a, b in scenes}) == 5, "Missing act")
    (shot,) = [q for q in cues if q["paragraph"] == "407"]
    require(
        (shot["role"], shot["take"], shot["act"], shot["scene"]) == ("HAMLET", "692", "2", "2")
        and int(shot["words"]) == 3
        and int(shot["frames"]) == 128,
        "Unexpected attribution or timing for paragraph 407",
    )
    a, b = bounds(folder, int(shot["start"]), int(shot["frames"]))
    require((a, b) == (45569509, 45602951), "Unexpected cue offset")
    trace = rows(folder, "trace.csv")
    sections = {int(r["section"]) for r in trace}
    require(sections == set(range(25)), "Missing capture section")
    last = -1
    for section in sorted(sections):
        part = [r for r in trace if int(r["section"]) == section]
        for col in ("frame", "cycle", "latches", "samples"):
            seq = [int(r[col]) for r in part]
            require(
                all(a <= b for a, b in zip(seq, seq[1:])),
                f"{col} went backwards in section {section}",
            )
        preroll = 1008 if section >= 2 else 0
        require(int(part[0]["frame"]) + preroll == last + 1, "Non-contiguous capture sections")
        last = int(part[-1]["frame"])
    end = trace[-1]
    latches = int(end["latches"])
    dac = int(end["samples"])
    require(
        (last + 1, int(end["cycle"]), latches, dac) == (581421, 17315005736, 150646311, 204406642),
        "Unexpected terminal counters",
    )
    require(last + 1 == frames + LEAD + 1345, "Frame accounting failed")
    require(dac + 2 * 84 * frames + 2 * 12202 == 2 * latches, "Byte accounting failed")
    require(min(int(r["min_gap"]) for r in trace) == 60, "Unexpected minimum gap")
    overlaps = json.loads((folder / "overlaps.json").read_text())
    for j in range(1, 24):
        tail = overlaps[f"{j:02}.tail"]
        require(
            re.fullmatch("[a-f0-9]{64}", tail) and tail == overlaps[f"{j + 1:02}.join"],
            f"Mismatch at join {j}",
        )
    return {
        "frames": frames,
        "words": words,
        "latches": latches,
        "samples": dac,
        "begin": 2 * a,
        "end": 2 * b,
    }


def count_opposites(data):
    require(len(data) % 2 == 0, "A controller pair needs two bytes")
    return sum(
        1
        for x, y in zip(data[::2], data[1::2])
        if any((s & m) == m for s in (x, y) for m in (48, 192))
    )


def check_file(file, stats, folder=EVIDENCE):
    names = {"pads": "Hamlet.pads", "r08": "Hamlet.r08", "mp4": file.name, "bin": "dac.bin"}
    name = names.get(file.suffix[1:].lower(), file.name)
    checks = (folder / "checks.txt").read_text()
    expected = {l[66:]: l[:64] for l in checks.splitlines() if re.match("[a-f0-9]{64}  ", l)}
    require(name in expected, "No published hash for that file")
    with file.open("rb") as f:
        require(
            hashlib.file_digest(f, "sha256").hexdigest() == expected[name],
            f"{name} differs from the measured version",
        )
    if name == "Hamlet.pads":
        require(file.stat().st_size == stats["latches"] * 2, "Wrong file length")
        with file.open("rb") as f:
            f.seek(stats["begin"])
            shot = f.read(stats["end"] - stats["begin"])
        require(hashlib.sha256(shot).hexdigest() == WORDS_SHA, "Shot hash mismatch")
        require(count_opposites(shot) == 6128, "Unexpected opposite directions")
        print("Take 692 matches. Opposite directions on 6,128 paired polls.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "file",
        nargs="?",
        type=Path,
        help="Optional original recording or other file named in checks.txt",
    )
    args = parser.parse_args()
    try:
        stats = verify()
        print("Metadata OK. 20 scenes, 2,050 takes, 23 matching overlap digest pairs.")
        print(
            "{words:,} words / {frames:,} stage frames / {latches:,} paired latches / {samples:,} DAC writes".format(
                **stats
            )
        )
        print(
            "Paragraph 407 (take 692) spans 33,442 polls in Hamlet.pads[{begin}:{end}]".format(
                **stats
            )
        )
        if args.file:
            check_file(args.file, stats)
            print("File SHA-256 matches the original run.")
        else:
            print("Metadata only. No private files were read and no emulation was run.")
    except (OSError, ValueError, KeyError) as e:
        parser.exit(1, f"Audit failed: {e}\n")
