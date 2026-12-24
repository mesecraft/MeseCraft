#!/usr/bin/env python3
"""Synthesize the cave sounds of mesecraft_soundscapes.

Original sounds for MeseCraft (AGPLv3, like the rest of the game). They replace
files that had no author or license on record. Nothing is sampled: every sound
is built here from sine waves and filtered noise, then given a cave's echo.
Each sound seeds its own random generator, so re-running the script gives the
same files.

SOUNDS below lists every file and how it is made. A file lasts as long as the
length given there plus its echo. When you change one, update the matching
`length` in mods/mesecraft_soundscapes/init.lua.

Needs numpy and ffmpeg with libvorbis.

Usage: python3 cave_sounds.py mods/mesecraft_soundscapes/sounds
"""

import os
import subprocess
import sys
import tempfile
import wave
import zlib

import numpy as np

RATE = 22050  # mono; ambience plays from no particular direction


# ---------------------------------------------------------------------------
# Building blocks
# ---------------------------------------------------------------------------


def seconds(duration):
    return np.arange(int(duration * RATE)) / RATE


def fade(x, attack, release):
    """Fade a sound in and out so it never starts or stops with a click."""
    n = len(x)
    a, r = min(n, int(attack * RATE)), min(n, int(release * RATE))
    out = x.copy()
    out[:a] *= np.linspace(0, 1, a) ** 2
    out[n - r:] *= np.linspace(1, 0, r) ** 2
    return out


def band(x, low, high):
    """Keep the frequencies between low and high Hz, with soft edges."""
    spectrum = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / RATE)
    gain = 1 / (1 + (f / high) ** 6)
    if low > 0:
        gain *= 1 - 1 / (1 + (f / low) ** 6)
    return np.fft.irfft(spectrum * gain, len(x))


def wander(rng, n, rate_hz, low=0.0, high=1.0):
    """A slowly changing random curve between low and high, for swells and drifts."""
    points = max(4, int(n / RATE * rate_hz) + 3)
    curve = np.interp(np.linspace(0, points - 1, n), np.arange(points), rng.random(points))
    curve = 0.5 - 0.5 * np.cos(np.pi * curve)  # ease in and out of each turn
    return low + (high - low) * curve


def echo(x, rng, decay=2.5, wet=0.6):
    """Cave reverb: smear the sound with a burst of noise that dies away."""
    tail = rng.standard_normal(len(seconds(decay))) * np.exp(-seconds(decay) * 6.9 / decay)
    tail = band(tail, 80, 3500)
    n = len(x) + len(tail)
    wet_part = np.fft.irfft(np.fft.rfft(x, n) * np.fft.rfft(tail, n), n)
    wet_part *= np.abs(x).max() / (np.abs(wet_part).max() + 1e-9)
    out = np.zeros(n)
    out[:len(x)] = x * (1 - wet)
    return out + wet_part * wet


# ---------------------------------------------------------------------------
# Voices: each returns `duration` seconds of raw sound
# ---------------------------------------------------------------------------


def drone(rng, duration, pitch):
    """A deep hum: a few slightly mistuned tones that swell against each other."""
    t = seconds(duration)
    out = np.zeros(len(t))
    for ratio in (1.0, 1.498, 2.01, 2.99):
        f = pitch * ratio * (1 + 0.004 * rng.standard_normal())
        drift = 1 + 0.006 * (wander(rng, len(t), 0.3) - 0.5)
        phase = 2 * np.pi * np.cumsum(f * drift) / RATE
        out += np.sin(phase + rng.random() * 6.28) * wander(rng, len(t), 0.25, 0.2, 1.0) / ratio
    return out


def wind(rng, duration, low, high):
    """Air moving through a tunnel: hissing noise that rises and falls."""
    n = len(seconds(duration))
    return band(rng.standard_normal(n), low, high) * wander(rng, n, 0.5, 0.05, 1.0) ** 2


def howl(rng, duration, pitch, span):
    """A hollow whistle whose pitch wanders, like wind across an opening."""
    n = len(seconds(duration))
    f = pitch * 2 ** (span * (wander(rng, n, 0.4) - 0.5))
    breath = 40 * band(rng.standard_normal(n), 0, 30)        # makes the tone airy
    phase = 2 * np.pi * np.cumsum(f + breath * f * 0.02) / RATE
    return np.sin(phase) * wander(rng, n, 0.6, 0.0, 1.0) ** 2


def rumble(rng, duration):
    """Rock shifting far away: very low noise that swells once and fades."""
    n = len(seconds(duration))
    swell = np.sin(np.linspace(0, np.pi, n)) ** 2
    return band(rng.standard_normal(n), 25, 90) * swell * wander(rng, n, 2, 0.5, 1.0)


def groan(rng, duration, start, end):
    """A long creak that slides in pitch, rough like strained timber or stone."""
    t = seconds(duration)
    f = start * (end / start) ** (t / duration)
    phase = 2 * np.pi * np.cumsum(f) / RATE
    tone = sum(np.sin(phase * k) / k for k in (1, 2, 3, 5, 7))
    rough = 0.6 + 0.4 * np.sign(np.sin(2 * np.pi * np.cumsum(f * 0.24) / RATE))
    return band(tone * rough, start * 0.5, 1800) * np.sin(np.linspace(0, np.pi, len(t))) ** 1.5


def knocks(rng, duration, count, pitch):
    """Dull thuds at uneven intervals, as if something were moving in the dark."""
    out = np.zeros(len(seconds(duration)))
    hit_t = seconds(0.5)
    for when in np.sort(rng.random(count)) * (duration - 0.6):
        f = pitch * (0.8 + 0.4 * rng.random())
        hit = np.sin(2 * np.pi * f * hit_t * np.exp(-hit_t * 3)) * np.exp(-hit_t * 14)
        i = int(when * RATE)
        out[i:i + len(hit)] += hit * (0.4 + 0.6 * rng.random())
    return out


def whisper(rng, duration):
    """Breathy noise in short uneven bursts. It suggests voices but says nothing."""
    n = len(seconds(duration))
    syllables = np.clip(wander(rng, n, 5, -0.6, 1.0), 0, 1) ** 2
    return band(rng.standard_normal(n), 1200, 4200) * syllables * wander(rng, n, 0.4, 0.2, 1.0)


def chime(rng, duration, pitch):
    """Thin high tones that drift slightly out of tune with each other."""
    t = seconds(duration)
    out = np.zeros(len(t))
    for ratio in (1.0, 1.19, 1.5, 2.24):
        vibrato = 1 + 0.004 * np.sin(2 * np.pi * (3 + 2 * rng.random()) * t + rng.random() * 6.28)
        phase = 2 * np.pi * np.cumsum(pitch * ratio * vibrato) / RATE
        out += np.sin(phase) * wander(rng, len(t), 0.3, 0.0, 1.0) ** 3 / ratio
    return out


def pebbles(rng, duration, count, low, high, settle):
    """Many tiny clicks, dense at first and thinning out: grit and stones falling."""
    n = len(seconds(duration))
    out = np.zeros(n)
    for _ in range(count):
        when = rng.exponential(settle)
        size = int(RATE * (0.004 + 0.02 * rng.random()))
        i = int(when * RATE)
        if i + size >= n:
            continue
        click = rng.standard_normal(size) * np.exp(-np.arange(size) / (size / 4))
        out[i:i + size] += click * rng.random() ** 2
    return band(out, low, high)


def breath(rng, duration):
    """Breaking the surface: a splash, then a sharp breath in."""
    n = len(seconds(duration))
    t = seconds(duration)
    splash = band(rng.standard_normal(n), 200, 2500) * np.exp(-t * 14)
    rise = np.clip((t - 0.15) / 0.75, 0, 1)                   # the breath's pitch rises
    low = band(rng.standard_normal(n), 500, 1500) * (1 - rise)
    high = band(rng.standard_normal(n), 1500, 3800) * rise
    shape = np.clip((t - 0.15) / 0.12, 0, 1) * np.clip((duration - t) / 0.25, 0, 1)
    return splash * 0.9 + (low + high) * shape * 1.6


# ---------------------------------------------------------------------------
# The sounds. name -> (length in seconds before the echo, function building it
# from a random generator)
# ---------------------------------------------------------------------------


def mix(*parts):
    n = max(len(p) for p in parts)
    out = np.zeros(n)
    for p in parts:
        out[:len(p)] += p / (np.abs(p).max() + 1e-9)
    return out


SOUNDS = {
    # Rare, unsettling sounds deep underground.
    "cave_scary_1": (10, lambda r: echo(fade(mix(drone(r, 10, 55), 0.4 * wind(r, 10, 200, 900)), 3, 4), r)),
    "cave_scary_2": (18, lambda r: echo(fade(mix(howl(r, 18, 420, 0.5), 0.5 * wind(r, 18, 150, 700)), 4, 5), r, 3.5)),
    "cave_scary_3": (5, lambda r: echo(fade(groan(r, 5, 140, 70), 0.3, 1.5), r)),
    "cave_scary_4": (9, lambda r: echo(fade(mix(rumble(r, 9), 0.3 * knocks(r, 9, 3, 70)), 2, 3), r)),
    "cave_scary_5": (6, lambda r: echo(fade(whisper(r, 6), 1, 2), r, 3.0, 0.75)),
    "cave_scary_6": (26, lambda r: echo(fade(mix(drone(r, 26, 41), 0.5 * chime(r, 26, 620)), 6, 8), r, 4.0)),
    "cave_scary_7": (11, lambda r: echo(fade(knocks(r, 11, 6, 85), 0.1, 2), r, 3.0, 0.7)),
    "cave_scary_8": (11, lambda r: echo(fade(mix(howl(r, 11, 260, 0.8), 0.3 * rumble(r, 11)), 3, 4), r, 3.0)),
    "cave_scary_9": (6, lambda r: echo(fade(groan(r, 6, 60, 95), 0.5, 2), r, 3.0)),
    "cave_scary_10": (17, lambda r: echo(fade(mix(wind(r, 17, 300, 1600), 0.6 * drone(r, 17, 73)), 4, 5), r)),
    "cave_scary_11": (30, lambda r: echo(fade(mix(drone(r, 30, 49), 0.4 * howl(r, 30, 330, 0.3), 0.3 * wind(r, 30, 120, 500)), 8, 9), r, 4.0)),
    "cave_scary_12": (16, lambda r: echo(fade(mix(chime(r, 16, 480), 0.4 * whisper(r, 16)), 4, 5), r, 4.0, 0.7)),
    "cave_scary_13": (7, lambda r: echo(fade(mix(groan(r, 7, 110, 45), 0.5 * rumble(r, 7)), 0.5, 2), r)),
    "cave_scary_14": (8, lambda r: echo(fade(mix(whisper(r, 8), 0.5 * howl(r, 8, 520, 0.4)), 2, 3), r, 3.5, 0.75)),
    "cave_scary_15": (13, lambda r: echo(fade(mix(rumble(r, 13), 0.5 * drone(r, 13, 37)), 3, 5), r)),
    "cave_scary_16": (20, lambda r: echo(fade(mix(howl(r, 20, 180, 0.6), 0.5 * knocks(r, 20, 4, 60), 0.3 * wind(r, 20, 100, 400)), 5, 6), r, 3.5)),
    # Frequent small sounds: loose stones and dust coming down.
    "cave_crumble_2": (2.0, lambda r: echo(mix(pebbles(r, 2.0, 60, 300, 3200, 0.35), 0.3 * knocks(r, 2.0, 1, 90)), r, 0.8, 0.3)),
    "cave_crumble_10": (1.8, lambda r: echo(pebbles(r, 1.8, 35, 500, 4000, 0.25), r, 0.8, 0.3)),
    "cave_crumble_12": (1.5, lambda r: echo(mix(pebbles(r, 1.5, 90, 200, 2500, 0.2), 0.4 * knocks(r, 1.5, 2, 70)), r, 0.8, 0.3)),
    "cave_dust_fall": (2.0, lambda r: echo(pebbles(r, 2.0, 500, 2500, 9000, 0.5), r, 0.6, 0.2)),
    # Played when a player's head comes back above water.
    "drowning_gasp": (1.1, lambda r: fade(breath(r, 1.1), 0.005, 0.1)),
}


def main(out_dir):
    with tempfile.TemporaryDirectory() as tmp:
        for name, (_, build) in SOUNDS.items():
            # zlib.crc32 gives the same seed on every run, unlike hash().
            sound = build(np.random.default_rng(zlib.crc32(name.encode())))
            sound = sound / np.abs(sound).max() * 0.7
            wav = os.path.join(tmp, name + ".wav")
            with wave.open(wav, "wb") as w:
                w.setnchannels(1)
                w.setsampwidth(2)
                w.setframerate(RATE)
                w.writeframes((sound * 32767).astype("<i2").tobytes())
            subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", wav, "-c:a", "libvorbis",
                            "-q:a", "2", "-map_metadata", "-1", "-fflags", "+bitexact",
                            os.path.join(out_dir, name + ".ogg")], check=True)


if __name__ == "__main__":
    main(sys.argv[1])
