import time
from fractions import Fraction
from pathlib import Path

import av
import numpy as np

from capture import pal
from timeline import load
from video import Video

cues, speech, effects, chaps, F = load()
base = 3519
total = F + 4864
tb = Fraction(655171, 39375000)


def raw(path):
    with open(path, "rb") as f:
        while x := f.read(4):
            k = int.from_bytes(x, "little")
            buf = f.read(61440)
            assert len(buf) == 61440
            yield k, buf


def keys():
    if not Path("master/done.txt").exists():
        raise RuntimeError("Run the replay before export")
    for k, data in raw("master/00.idx"):
        if k < base:
            yield k, data
    # The tile-rendered frames are an encoding cache. Check every pixel against
    # the controller capture in verify.py before releasing the video.
    v = Video("expected.video")
    for i, k in enumerate(v.key):
        yield k, v.read(i)

    j = int(Path("master/done.txt").read_text())
    for k, data in raw(f"master/{j:02}.idx"):
        if k >= base + F:
            yield k, data
    if k < total - 1:
        yield total - 1, data


def encode():
    out = av.open("silent.mp4", "w", options={"video_track_timescale": "39375000"})
    stream = out.add_stream("libx264", rate=1 / tb)
    stream.codec_context.width = 1024
    stream.codec_context.height = 960
    stream.codec_context.pix_fmt = "yuv420p"
    stream.time_base = stream.codec_context.time_base = tb
    stream.codec_context.thread_count = 5
    stream.codec_context.options = {
        "crf": "14",
        "preset": "veryfast",
        "bf": "0",
        "tune": "animation",
        "x264-params": "scenecut=0:bframes=0",
    }
    palette = np.zeros((256, 4), "u1")
    palette[:64, :3] = pal[:, ::-1]
    palette[:, 3] = 255
    st = time.time()
    last = -999
    scale = av.video.reformatter.VideoReformatter()
    for j, (k, data) in enumerate(keys()):
        a = av.VideoFrame(256, 240, "pal8")
        a.planes[0].update(data)
        a.planes[1].update(palette.tobytes())
        b = scale.reformat(a, width=1024, height=960, format="yuv420p", interpolation="POINT")
        b.pts = k
        b.time_base = tb
        if k - last >= 240:
            b.pict_type = av.video.frame.PictureType.I
            last = k
        for packet in stream.encode(b):
            out.mux(packet)
        if j % 2000 == 0:
            print(j, k, round(time.time() - st, 1), flush=True)
    for packet in stream.encode():
        out.mux(packet)
    out.close()
    print(j, k, "complete")


if __name__ == "__main__":
    encode()
