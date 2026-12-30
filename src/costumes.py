"""Original geometric stage masks. Optional custom masks live outside the checkout."""

import json
from pathlib import Path

import numpy as np


def make_masks(shape):
    path = Path("costumes.json")
    if path.exists():
        masks = json.loads(path.read_text(encoding="utf8"))
        result = []
        for name, height in [("queen", 18), ("king", 18), ("toad", 18), ("guard", 16)]:
            rows = masks[name]
            if len(rows) != height or any(
                len(row) > 16 or not set(row) <= set(".0123") for row in rows
            ):
                raise ValueError("Invalid mask: " + name)
            result.append(shape(*rows))
        return tuple(result)

    # Profiles face right. Keep eyes and lips aligned with the acting cues.
    def court():
        a = np.zeros((18, 16), "u1")
        a[5:13, 4:12] = 2
        a[7:9, 9] = 0
        a[9:11, 11:14] = 2
        a[12:15, 5:9] = 2
        a[14:, 3:12] = 3
        a[14:16, 5:10] = 1
        a[16:, 1:14] = 3
        a[3:7, 3:12] = 1
        a[2:4, 4:11] = 1
        a[5:12, 2:5] = 1
        return a

    queen = court()
    queen[7, 9] = 2
    queen[5:14, 1:4] = 1
    queen[0:4:2, 5:10:2] = 2
    queen[1:3, 6:9] = 1
    queen[10:12, 4] = 3
    king = court()
    king[0:4, 3:12:4] = 1
    king[2:4, 3:12] = 1
    king[10:14, 4:7] = 3
    king[12:15, 6:12] = 3
    king[6, 8:11] = 3
    clerk = court()
    clerk[:14] = 0
    clerk[4:14, 4:13] = 2
    clerk[6:13, 2:5] = 1
    clerk[10:12, 7:12:4] = 0
    clerk[3:8, 3:13] = 3
    clerk[6:8, 1:15] = 1
    clerk[1:4, 5:11] = 3
    clerk[1:6, 11:13] = 1
    guard = np.zeros((16, 16), "u1")
    guard[5:14, 3:13] = 3
    guard[1:5, 6:10] = 1
    guard[3:7, 4:12] = 1
    guard[5:7, 2:14] = 1
    guard[8:10, 5:12] = 2
    guard[8:10, 7:11:2] = 0
    guard[14:, 1:15] = 1
    return queen, king, clerk, guard
