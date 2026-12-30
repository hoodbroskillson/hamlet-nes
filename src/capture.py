"""The RatNES 2C02 palette provided with the local replay project."""

import numpy as np

pal = np.loadtxt("data/palette.txt", dtype=np.uint8)
assert pal.shape == (64, 3)
