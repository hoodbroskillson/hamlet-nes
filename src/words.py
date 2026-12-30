import re
from pathlib import Path

s = (
    Path("source.txt")
    .read_text(encoding="utf-8-sig")
    .split("SCENE. Elsinore.")[1]
    .split("*** END")[0]
)
p = [" ".join(a.split()) for a in re.split(r"\n\s*\n", s.strip())]
