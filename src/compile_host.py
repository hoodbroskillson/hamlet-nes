import os
import shutil
import subprocess
from pathlib import Path

rustc = shutil.which("rustc")
if not rustc:
    raise SystemExit("Install rustc and put the native linker on PATH before capture.")
os.environ["RUSTC_BOOTSTRAP"] = "ppu,nes"
out = Path("libs")
out.mkdir(exist_ok=True)


def compile(src, deps, flags):
    cmd = [
        rustc,
        str(src),
        "--edition=2021",
        "-Awarnings",
        "-Copt-level=3",
        "-Ccodegen-units=1",
        "-L",
        str(out),
    ]
    for d in deps.split():
        cmd += ["--extern", f"{d}=libs/lib{d}.rlib"]
    subprocess.run(cmd + flags, check=True)


for name, deps in [
    ("cpu", ""),
    ("apu", ""),
    ("cart", ""),
    ("ppu", "cart"),
    ("nes", "cart cpu ppu apu"),
]:
    file = out / f"lib{name}.rlib"
    if not file.exists():
        compile(
            Path(os.environ["HAMLET_VENDOR"]) / name / "lib.rs",
            deps,
            ["--crate-type=rlib", "--crate-name", name, "-o", str(file)],
        )
if Path("master.rs").exists():
    gnu = "windows-gnu" in subprocess.check_output([rustc, "-vV"], text=True)
    link = ["-Clink-self-contained=yes", "-Clink-arg=-Wl,--stack,33554432"] if gnu else []
    compile("master.rs", "cart nes", ["-Clto=fat", *link, "-o", "Hamlet-Replay.exe"])
