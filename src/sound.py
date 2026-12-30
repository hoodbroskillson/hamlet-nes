import numpy as np

from play import FPS
from timeline import load, take

cues, speech, effects, chaps, F = load()


def nr(k):
    return round(k * 24000 / FPS)


def mix():
    jaw = np.zeros(F, "u1")
    cursor = 0
    events = sorted([(k, j, w) for k, j, w in speech] + [(k, -i, "FX") for k, i in effects])
    rng = np.random.default_rng(1603)
    with open("mix.s16", "wb") as f:
        for ei, (k, j, w) in enumerate(events):
            start = nr(k)
            end = nr(events[ei + 1][0] if ei + 1 < len(events) else F)
            if j < 0:
                t = np.arange(28000) / 24000
                if -j in (198, 1335, 1400, 978, 985, 1383):
                    y = (
                        0.78
                        * np.convolve(rng.normal(size=len(t)), np.ones(12) / 4, "same")
                        * np.exp(-6 * t)
                    )
                elif -j == 59:
                    y = (
                        0.23
                        * np.sin(2 * np.pi * t * (420 + 150 * np.sin(t * 4)))
                        * np.sin(2.8 * t) ** 2
                    )
                else:
                    y = (
                        0.21
                        * np.exp(-7 * t)
                        * (
                            np.sin(t * 8100)
                            + 0.65 * np.sin(t * 11342)
                            + 0.4 * rng.normal(size=len(t))
                        )
                    )
                y = y[0 : end - start]
            else:
                r = take(j)
                pitch = {
                    "HAMLET": 1.035,
                    "GHOST": 0.87,
                    "KING": 0.944,
                    "POLONIUS": 1.08,
                    "OPHELIA": 1.025,
                    "FIRST CLOWN": 0.96,
                    "ROSENCRANTZ": 1.075,
                }.get(w, 1)
                # Keep each line's allotted length. Trim only silence when a voice effect tails out.
                if pitch < 1:
                    pitch = max(pitch, len(r) * 24000 / (22050 * (end - start - 400)))
                y = np.interp(np.arange(0, len(r), 22050 * pitch / 24000), np.arange(len(r)), r)
                en = np.mean(y[: len(y) // 240 * 240].reshape(-1, 240) ** 2, axis=1)
                y = y * min(4.5, 0.172 / np.sqrt(en[en > en.max() * 0.02].mean()))
                if w == "GHOST" or " AND " in w or w in ("BOTH", "ALL", "DANES"):
                    delay = 3200 if w == "GHOST" else 390
                    z = np.pad(y, (0, delay * 3))
                    for rep in range(1, 4):
                        z[rep * delay : rep * delay + len(y)] += y * (0.43**rep)
                    y = z[: end - start]
                assert len(y) <= end - start, (k, j, len(y), end - start)
                env = np.sqrt(np.mean(y[: len(y) // 400 * 400].reshape(-1, 400) ** 2, axis=1))
                jaw[k : k + len(env)] = np.digitize(
                    np.convolve(env, [0.22, 0.56, 0.22], "same"), [0.028, 0.126]
                )
            n = min(140, len(y) // 2)
            y[:n] *= np.linspace(0, 1, n)
            y[-n:] *= np.linspace(1, 0, n)
            f.write(bytes((start - cursor) * 2))
            (np.tanh(y * 1.3) * 31500).astype("<i2").tofile(f)
            cursor = start + len(y)
        f.write(bytes((nr(F + 6) - cursor) * 2))
    jaw.tofile("jaw.bin")


if __name__ == "__main__":
    mix()
