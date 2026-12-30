"""Render captions, chapter markers and the authenticated full capture."""

import subprocess as sp
import sys
import textwrap
from pathlib import Path

from art import F, chaps, cues, names
from encode import base, total
from play import FPS

filtering = "highpass=f=45,lowpass=f=9300,volume=10.5dB,alimiter=limit=0.94:latency=1"


def stamp(k):
    n = round(1000 * k / FPS)
    return f"{n // 3600000:02}:{n // 60000 % 60:02}:{n // 1000 % 60:02},{n % 1000:03}"


def files():
    chapters = (
        [(0, "World 1-2 / Power on"), (base, "Hamlet, Prince of Denmark")]
        + [(base + k, x) for k, x in chaps]
        + [(base + F, "Back to Super Mario Bros.")]
    )
    # Extra seek points inside long scenes
    for num, find, title in [
        (227, "Something is rotten", "Something is rotten"),
        (407, "Words, words", "Words, words, words"),
        (557, "To be,", "To be, or not to be"),
        (641, "THE KING AND QUEEN", "The dumb show"),
        (798, "Makes a pass", "A rat behind the arras"),
        (1088, "There is a willow", "The willow"),
        (1179, "Alas, poor", "Yorick"),
        (1328, "They play", "The first hit"),
        (1386, "Which have solicited", "The rest is silence"),
    ]:
        q = next(q for q in cues if q.num == num and find in q.line)
        chapters.append((base + q.start, title))
    chapters.sort()
    out = [
        ";FFMETADATA1",
        "title=Hamlet / Super Mario Bros. / All five acts",
        "artist=William Shakespeare",
    ]
    clock = []
    for j, (k, s) in enumerate(chapters):
        end = chapters[j + 1][0] if j + 1 < len(chapters) else total
        out += [
            "[CHAPTER]",
            "TIMEBASE=1/1000",
            f"START={round(1000 * k / FPS)}",
            f"END={round(1000 * end / FPS)}",
            "title=" + s,
        ]
        clock.append(stamp(k)[:8] + "  " + s)
    Path("chapters.ffmeta").write_text("\n".join(out) + "\n", encoding="utf8")
    Path("Chapters.txt").write_text("\n".join(clock) + "\n", encoding="utf8")
    subs = []
    for q in cues:
        if q.who:
            who = names.get(q.who, q.who).title()
            s = who + " — " + q.line
        elif q.mode in ("stage", "duel", "mime"):
            s = "[" + q.line + "]"
        elif q.mode == "scene":
            s = f"Act {q.act}, Scene {q.scene}  •  " + q.line
        else:
            continue
        sub = "\n".join(textwrap.wrap(s, 46, break_long_words=False, break_on_hyphens=False))
        subs.append(
            f"{len(subs) + 1}\n{stamp(base + q.start)} --> {stamp(base + q.start + q.hold)}\n{sub}\n\n"
        )
    Path("Hamlet.srt").write_text("".join(subs), encoding="utf8")


def mux():
    n = int(Path("master/done.txt").read_text())
    assert Path("Checks.txt").exists()
    audio = "concat:" + "|".join(f"master/{j:02}.pcm" for j in range(n + 1))
    sp.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-nostdin",
            "-y",
            "-i",
            "silent.mp4",
            "-f",
            "s16le",
            "-ar",
            "48000",
            "-ac",
            "1",
            "-i",
            audio,
            "-i",
            "Hamlet.srt",
            "-f",
            "ffmetadata",
            "-i",
            "chapters.ffmeta",
            "-map",
            "0:v",
            "-map",
            "1:a",
            "-map",
            "2:s",
            "-map_metadata",
            "3",
            "-map_chapters",
            "3",
            "-metadata:s:s:0",
            "language=eng",
            "-metadata:s:s:0",
            "title=Dialogue and stage cues",
            "-disposition:s:0",
            "0",
            "-c:v",
            "copy",
            "-af",
            filtering,
            "-c:a",
            "aac",
            "-b:a",
            "144k",
            "-c:s",
            "mov_text",
            "-movie_timescale",
            "1000",
            "-movflags",
            "+faststart",
            "Hamlet-Full.mp4",
        ],
        check=True,
    )


if __name__ == "__main__":
    files()
    if "mux" in sys.argv:
        mux()
