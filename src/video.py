import bisect
import struct
import zlib
from functools import lru_cache
from pathlib import Path

import numpy as np


class Video:
    def __init__(self, path="expected.video"):
        self.src = open(path, "rb")
        self.pos = []
        self.key = []
        self.start = 0
        self.refresh()

    def refresh(self):
        f = self.src
        f.seek(self.start)
        size = Path(f.name).stat().st_size
        while f.tell() + 8 < size:
            frame, n = struct.unpack("<II", f.read(8))
            if f.tell() + n > size:
                break
            self.key.append(frame)
            self.pos.append((f.tell(), n))
            f.seek(n, 1)
            self.start = f.tell()

    @lru_cache(40)
    def read(self, i):
        p, n = self.pos[i]
        self.src.seek(p)
        return zlib.decompress(self.src.read(n))

    def __getitem__(self, k):
        return self.read(bisect.bisect_right(self.key, k) - 1)

    def array(self, k):
        return np.frombuffer(self[k], "u1").reshape(240, 256)
