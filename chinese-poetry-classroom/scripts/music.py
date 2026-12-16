"""Original synthetic pentatonic strings, water, leaves, birds and bells."""
import wave
import numpy as np
from score import RATE as R


def mix(events, clips, dest, seed):
    rng = np.random.default_rng(2104 + seed)
    T = events[-1]["stop"]
    N = round(T * R)
    bed = np.zeros((N, 2), dtype=np.float32)
    effect = np.zeros_like(bed)
    vox = np.zeros(N, dtype=np.float32)
    for v in events:
        if v["source"]:
            i = round(v["t"] * R)
            x = clips[v["source"]]
            vox[i : i + len(x)] = x

    def put(bank, when, sound, amp, pan=0):
        l = max(0, round(when * R))
        r = min(l + len(sound), N)
        if r <= l:
            return
        y = sound[: r - l]
        bank[l:r, 0] += amp * y * np.sqrt(1 - pan)
        bank[l:r, 1] += amp * y * np.sqrt(1 + pan)

    def band(y, low, hi):
        n = 1 << (len(y) - 1).bit_length()
        f = np.fft.rfftfreq(n, 1 / R)
        a = (f**3) / np.sqrt((f**6 + low**6) * (1 + (f / hi) ** 6))
        return np.fft.irfft(np.fft.rfft(y, n) * a, n)[: len(y)]

    def convo(y, h):
        m = 262144
        b = m - len(h) + 1
        out = np.zeros(len(y) + m)
        h0 = np.fft.rfft(h, m)
        for j in range(0, len(y), b):
            out[j : j + m] += np.fft.irfft(h0 * np.fft.rfft(y[j : j + b], m), m)
        return out[: len(y)]

    def phase(n):
        return np.arange(round(n * R)) / R

    def decay(t, rise, fall):
        return (1 - np.exp(-t / rise)) * np.exp(-t / fall)

    def unit(y):
        return y / np.max(np.abs(y))

    # The plucked strings use the same warm timbre as the first classroom episode.
    def pluck(midi, when, v, pan, bend=0):
        f = 440 * 2 ** ((midi - 69) / 12)
        t = phase(5.5)
        y = np.zeros(len(t))
        amp = [1, 0.49, 0.39, 0.22, 0.084, 0.055, 0.074, 0.037, 0.015, 0.028]
        for j, a in enumerate(amp, 1):
            p = (
                t
                + 0.00068 * (1 - np.exp(-t / 0.068))
                + bend * np.minimum(0.25, np.maximum(0, t - 0.61)) * 0.029
            )
            fi = f * j * (1.0 + 0.000093 * j**2)
            th = 2 * np.pi * fi * p
            y += (
                a
                * (np.sin(th + 0.1 * j) + 0.18 * np.sin(th * 1.0015 + 0.6))
                * decay(t, 0.004, 1.77 / j**0.7)
            )
        y += band(rng.standard_normal(len(t)), 850, 4400) * decay(t, 0.001, 0.016) * 0.142
        y = unit(y) * np.clip((5.5 - t) / 0.8, 0, 1)
        put(bed, when, y, v, pan)

    def pillow(midi, when, duration, vol):
        f = 440 * 2 ** ((midi - 69) / 12)
        t = phase(duration)
        a = np.sin(np.pi * t / duration) ** 1.85
        for j, det in enumerate([-0.0022, 0.00175]):
            w = 2 * np.pi * f * (1 + det) * t
            y = (np.sin(w) + 0.15 * np.sin(2 * w + 0.29) + 0.06 * np.sin(3 * w + 1.6)) * a
            put(bed, when, y, vol, (-1) ** j * 0.81)

    def rustle(when, d, lo, hi, volume, pan):
        t = phase(d)
        y = band(rng.standard_normal(len(t)), lo, hi)
        u = np.sin(t * np.pi / d) ** 1.56
        put(effect, when, y / np.std(y) * u, volume, pan)

    def drop(when, f, amp, pan):
        t = phase(0.6)
        s = np.sin(2 * np.pi * f * t * (1.03 + 0.38 * t))
        put(
            effect,
            when,
            s * decay(t, 0.002, 0.056)
            + 0.33 * np.sin(2 * np.pi * f * 1.862 * t) * decay(t, 0.002, 0.032),
            amp,
            pan,
        )

    def bird(when, amp):
        for i, (delay, pitch) in enumerate([(0, 1608), (0.239, 2030), (0.61, 1765), (0.79, 1791)]):
            t = phase(0.281)
            s = np.sin(2 * np.pi * pitch * (t + 0.25 * t * t) + 14 * np.sin(t * 20))
            put(
                effect,
                when + delay,
                s * np.sin(t * np.pi / 0.281) ** 2,
                amp * [1, 0.77, 0.89, 0.65][i],
                -0.64 + 0.26 * i,
            )

    # Lapping water against timber, swallows and the two breaths of spring.
    def river(st, d, amp):
        for side in [-0.56, 0.59]:
            x = phase(d)
            for lo, hi, level in [(76, 655, 0.83), (410, 2150, 0.40), (1560, 5510, 0.21)]:
                sound = band(rng.standard_normal(len(x)), lo, hi)
                vol = (
                    0.58
                    + 0.40 * np.sin(x * 2.55 + side + 0.55 * np.sin(x * 1.26))
                    + 0.15 * np.cos(4.5 * x + side)
                ) ** 2
                shape = np.minimum(1, np.minimum(x / 0.7, (d - x) / 1.58))
                put(effect, st, sound / np.std(sound) * (0.26 + vol) * shape, amp * level, side)
        for j in range(round(d * 5)):
            t = rng.uniform(0.5, d - 0.45)
            drop(st + t, rng.uniform(235, 690), rng.uniform(0.23, 0.95) * amp, rng.uniform(-0.73, 0.77))

    for i, e in enumerate(events):
        start = e["start"]
        length = e["stop"] - start
        row = e["scene"]
        fx = row.get("effect", "none")
        if fx == "river" and length > 1:
            river(start, length, 0.0052)
        if fx == "wind":
            rustle(start, length, 220, 2830, 0.005, 0.38)
        if fx == "birds" and e["index"] in (0, None):
            bird(start + 0.16, 0.012)
        if fx == "bell" and e["index"] in (0, None):
            t = phase(7)
            bell = sum(
                np.sin(2 * np.pi * f * t) * decay(t, 0.009, tail) * amp
                for f, amp, tail in [
                    (262, 1, 2.2),
                    (263.1, 0.43, 2.4),
                    (520, 0.28, 1.8),
                    (731, 0.21, 1.7),
                    (1111, 0.14, 1.3),
                ]
            )
            put(effect, start + 0.13, bell, 0.035, 0.56)
        if row.get("reveal"):
            for j, note in enumerate([62, 64, 66, 69, 71, 74]):
                pluck(note, e["t"] + row.get("delay", 0) + 0.146 * j, 0.038 - j * 0.002, 0.6 - 0.22 * j)
    phrases = [
        (50, 57, 62, 66, 69, 66, 64),
        (47, 54, 59, 62, 66, 69, 71),
        (43, 50, 55, 59, 62, 64, 62),
        (45, 52, 57, 59, 64, 62, 57),
    ]
    for n, st in enumerate(np.arange(0.8, T - 4.5, 8.5)):
        notes = phrases[(n + seed) % 4]
        pillow(notes[0] - 12, st - 0.68, 10.61, 0.0035)
        pillow(notes[1], st - 0.51, 8.81, 0.003)
        for j, dt in enumerate([0, 0.22, 1.09, 2.53, 4.16, 6.62]):
            when = st + dt
            if when < T - 4.1:
                pluck(
                    notes[j],
                    when,
                    0.029 * (1 if j % 3 == 0 else 0.74),
                    rng.uniform(-0.54, 0.54),
                    0.48 if j == 2 else 0,
                )
    for j, note in enumerate([50, 57, 62]):
        pluck(note, T - 4.1 + j * 0.22, 0.035, 0.25 - 0.2 * j)
    for j in range(2):
        t = phase(2.4)
        ir = band(rng.standard_normal(len(t)), 120, 5500) * decay(t, 0.033, 0.58)
        ir /= np.sqrt(np.sum(ir**2))
        bed[:, j] += 0.38 * convo(bed[:, j], ir)
        effect[:, j] += 0.24 * convo(effect[:, j], ir)
    master = bed + effect + vox[:, None]
    master[: R // 3] *= np.linspace(0, 1, R // 3)[:, None]
    # Keep narration intact even if the last hold is brief.
    fade = round(min(2.0, max(0.02, events[-1]["stop"] - events[-1]["end"])) * R)
    master[-fade:] *= np.linspace(1, 0, fade)[:, None]
    pcm = np.int16(0.952 * np.tanh(1.41 * master) * 32767)
    with wave.open(str(dest), "wb") as stream:
        stream.setparams((2, 2, R, 0, "NONE", "NONE"))
        stream.writeframes(pcm.tobytes())
