import json
import re
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import onnxruntime as ort
from piper.voice import PiperConfig, PiperVoice, SynthesisConfig

from play import speaker, speeches

opt = ort.SessionOptions()
opt.intra_op_num_threads = 1
opt.inter_op_num_threads = 1
opt.enable_cpu_mem_arena = False
ids = json.loads(Path("speech/vctk.onnx.json").read_text(encoding="utf8"))["speaker_id_map"]
model = PiperVoice(
    ort.InferenceSession("speech/vctk.onnx", sess_options=opt, providers=["CPUExecutionProvider"]),
    PiperConfig.from_dict(json.loads(Path("speech/vctk.onnx.json").read_text(encoding="utf8"))),
)
Path("cast").mkdir(exist_ok=True)


def read(item):
    j, (a, b, i, w, x) = item
    dest = Path(f"cast/{j}.pcm")
    if dest.exists():
        return dest.stat().st_size / 44100
    line = (
        x.replace("’", "'")
        .replace("‘", "")
        .replace("—", ", ")
        .replace("HAMLET", "Hamlet")
        .replace("æ", "ae")
    )
    line = re.sub(r"([a-z]{3,})'d\b", lambda m: m[1] + ("d" if m[1].endswith("e") else "ed"), line)
    line = re.sub(r"\b[Tt]h'(?=[a-zA-Z])", "the ", line)
    line = (
        line.replace("o'er", "ore")
        .replace("e'er", "air")
        .replace("O'er", "Ore")
        .replace("ne'er", "never")
    )
    line = line.replace("Laertes", "Lay ertes")
    line = re.sub(r"[,;: ]+$", ".", line)
    scale = {
        "GHOST": 1.11,
        "POLONIUS": 0.96,
        "OSRIC": 0.92,
        "QUEEN": 1.02,
        "KING": 1.01,
        "HAMLET": 0.99,
        "OPHELIA": 1.03,
    }.get(w, 0.98)
    if len(x) < 24 or i in (1383, 1382) or "To be, or" in x:
        scale *= 1.11
    cfg = SynthesisConfig(
        speaker_id=speaker(w, ids), length_scale=scale, noise_scale=0.39, noise_w_scale=0.43
    )
    arr = []
    for c in model.synthesize(line, cfg):
        y = c.audio_float_array
        ind = np.flatnonzero(abs(y) > 0.012)
        if not len(ind):
            continue
        y = y[max(0, ind[0] - 820) : ind[-1] + 1500]
        if arr:
            arr.append(np.zeros(3100, "f"))
        arr.append(y)
    assert arr, (j, x)
    y = np.concatenate(arr)
    y = (np.clip(y, -1, 1) * 32000).astype("<i2")
    y.tofile(dest.with_suffix(".tmp"))
    dest.with_suffix(".tmp").replace(dest)
    return len(y) / 22050


t = time.time()
length = 0
with ThreadPoolExecutor(max_workers=8) as pool:
    for k, s in enumerate(pool.map(read, speeches)):
        length += s
        if k % 25 == 0 or k == len(speeches) - 1:
            print(k, round(length, 1), round(time.time() - t, 1), flush=True)
