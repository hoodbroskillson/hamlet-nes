"""Run the theatre compiler with private files in a separate working directory."""

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SRC = ROOT / "src"
ROM_SHA = "0b3d9e1f01ed1668205bab34d6c82b0e281456e137352e4f36a9b2cfa3b66dea"
SOURCE_SHA = "31584c19795779431b5933499a45b9cecb03e8c246b6ea7e245a2b6d65e8e784"


def outside(s):
    path = Path(s).expanduser().resolve()
    if path.is_relative_to(ROOT):
        raise argparse.ArgumentTypeError("Choose a path outside this repository.")
    return path


def check(path, digest, normalize=False):
    data = path.read_bytes()
    if normalize:
        data = data.replace(b"\r\n", b"\n")
    if hashlib.sha256(data).hexdigest() != digest:
        raise SystemExit(
            f"Unexpected file revision: {path.name}. See README.md for supported inputs."
        )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ["rom", "text", "engine", "out"]:
        parser.add_argument("--" + arg, type=outside, required=True)
    parser.add_argument(
        "--voice",
        type=outside,
        required=True,
        help="Path to the VCTK ONNX file with adjacent .onnx.json",
    )
    parser.add_argument(
        "--takes", type=outside, help="Optional directory of cached production takes"
    )
    parser.add_argument("--costumes", type=outside, help="Optional custom stage masks")
    parser.add_argument(
        "--render", action="store_true", help="Build the RatNES host, replay, compare and encode"
    )
    parser.add_argument("--workers", type=int, default=1, choices=range(1, 25))
    args = parser.parse_args()
    if sys.flags.optimize or os.environ.get("PYTHONOPTIMIZE"):
        parser.error("Run without -O. The verification checks require assertions.")
    out = args.out
    if out.exists() and (not out.is_dir() or any(out.iterdir())):
        parser.error("Use a new or empty output directory to avoid mixing builds.")
    check(args.rom, ROM_SHA)
    check(args.text, SOURCE_SHA)
    voice_cfg = Path(str(args.voice) + ".json")
    check(args.voice, "fc3d92d266b1a6c03af2a38215e0eee430ca7fb360f641d7c3dcb17c7670c0f3")
    check(voice_cfg, "8cc5a7678bf893c35cb6fde5d0812fb7e2b63e1eef54db250afd525277471f2d")
    data = args.engine / "data"
    files = json.loads((SRC / "data-hashes.json").read_text())
    for name, digest in files.items():
        check(data / name, digest, True)
    out.mkdir(parents=True, exist_ok=True)
    for name in ("data", "speech", "cast"):
        (out / name).mkdir()
    for name in files:
        shutil.copyfile(data / name, out / "data" / name)
    shutil.copyfile(args.text, out / "source.txt")
    shutil.copyfile(voice_cfg, out / "speech/vctk.onnx.json")
    if args.costumes:
        shutil.copyfile(args.costumes, out / "costumes.json")
    env = dict(os.environ, HAMLET_ROM=str(args.rom), HAMLET_VENDOR=str(args.engine / "vendor"))

    def run(stage, *options):
        print("Running", stage, flush=True)
        subprocess.run(
            [sys.executable, "-B", "-X", "utf8", SRC / (stage + ".py"), *options],
            cwd=out,
            env=env,
            check=True,
        )

    if args.takes:
        for f in args.takes.glob("*.pcm"):
            if f.stem.isdecimal():
                shutil.copyfile(f, out / "cast" / f.name)
    else:
        shutil.copyfile(args.voice, out / "speech/vctk.onnx")
        run("speak")
    for stage in ("timeline", "sound", "pictures", "pack"):
        run(stage)
    if args.render:
        shutil.copyfile(args.engine / "vendor/wav.rs", out / "wav.rs")
        shutil.copyfile(SRC / "master.rs", out / "master.rs")
        run("compile_host")
        subprocess.run(
            [out / "Hamlet-Replay.exe", args.rom, str(args.workers)], cwd=out, env=env, check=True
        )
        run("verify")
        run("encode")
        run("publish", "mux")
    print("Local build:", out)


if __name__ == "__main__":
    main()
