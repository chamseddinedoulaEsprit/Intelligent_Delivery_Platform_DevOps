"""Original instrumental background music for the IDP demo, synthesised from scratch (no samples, no third-party
material, no voice): calm technological pads, soft arpeggio, light pulse, accents synchronised with the video cuts.

Reads work/timeline.json (block start times) and writes assets/music_idp_ambient.wav (48 kHz, 16-bit stereo).
Usage: python music_gen.py
"""
import json
import wave
from pathlib import Path

import numpy as np

VE = Path(__file__).resolve().parents[1]
SR = 48000
BPM = 84
BEAT = 60 / BPM
BAR = 4 * BEAT
rng = np.random.default_rng(7)

timeline = json.loads((VE / 'work' / 'timeline.json').read_text(encoding='utf-8'))
DUR = timeline['duration_s'] + 0.5
cuts = [b['start'] for b in timeline['blocks'][1:]]                 # transition moments
blocks = {b['name']: b for b in timeline['blocks']}
N = int(DUR * SR)
t = np.arange(N) / SR
L = np.zeros(N)
R = np.zeros(N)


def midi(n):
    return 440.0 * 2 ** ((n - 69) / 12)


def onepole_lp(x, cutoff):
    a = np.exp(-2 * np.pi * cutoff / SR)
    y = np.empty_like(x)
    acc = 0.0
    for i in range(len(x)):                      # simple and stable; arrays are short per note
        acc = (1 - a) * x[i] + a * acc
        y[i] = acc
    return y


def saw(freq, n):
    ph = (np.arange(n) * freq / SR) % 1.0
    return 2 * ph - 1


def add(sig, start, pan=0.0, gain=1.0):
    i0 = int(start * SR)
    if i0 >= N:
        return
    sig = sig[:N - i0] * gain
    L[i0:i0 + len(sig)] += sig * np.sqrt(0.5 * (1 - pan))
    R[i0:i0 + len(sig)] += sig * np.sqrt(0.5 * (1 + pan))


# chord progression (MIDI notes): Am9, Fmaj7, Cmaj7, G6 — 2 bars each
CHORDS = [[57, 60, 64, 67, 71], [53, 57, 60, 64, 69], [48, 55, 59, 64, 67], [55, 59, 62, 64, 67]]
ROOTS = [45, 41, 48, 43]
CHORD_LEN = 2 * BAR

# ---- pads: detuned saws, low-passed, slow attack/release, crossfading chords
n_chords = int(DUR / CHORD_LEN) + 1
for k in range(n_chords):
    start = k * CHORD_LEN
    length = CHORD_LEN + 2.0
    n = int(length * SR)
    env = np.minimum(1, np.arange(n) / (1.6 * SR)) * np.minimum(1, (n - np.arange(n)) / (2.0 * SR))
    chord = CHORDS[k % 4]
    for j, note in enumerate(chord):
        f = midi(note)
        voice = sum(saw(f * 2 ** (c / 1200), n) for c in (-7, 0, 6)) / 3
        voice = onepole_lp(voice, 900 + 250 * j)
        add(voice * env, start, pan=(-0.5 + j / (len(chord) - 1)), gain=0.045)

# ---- sub bass on chord roots (from the end of the intro)
bass_start = blocks['overview']['start']
for k in range(n_chords):
    start = k * CHORD_LEN
    if start + CHORD_LEN < bass_start or start > blocks['outro']['start'] + 3:
        continue
    for b in range(2):
        s = start + b * BAR
        n = int(BAR * SR)
        env = np.minimum(1, np.arange(n) / (0.05 * SR)) * np.exp(-np.arange(n) / (1.6 * SR))
        add(np.sin(2 * np.pi * midi(ROOTS[k % 4]) * np.arange(n) / SR) * env, s, gain=0.16)

# ---- soft arpeggio (8th notes), stereo ping-pong, filter opening over time
arp_start, arp_end = blocks['overview']['start'], blocks['outro']['start'] + 1.0
pattern = [0, 2, 4, 3, 1, 3, 2, 4]
step = BEAT / 2
s = arp_start
i = 0
while s < arp_end:
    k = int(s // CHORD_LEN) % 4
    note = CHORDS[k][pattern[i % 8]] + 12
    n = int(0.9 * SR)
    x = np.arange(n) / SR
    tone = (np.sin(2 * np.pi * midi(note) * x) + 0.3 * np.sin(4 * np.pi * midi(note) * x)) * np.exp(-x / 0.22)
    tone *= np.minimum(1, x / 0.004)
    bright = 0.6 + 0.4 * min(1, (s - arp_start) / 30)
    add(tone, s, pan=0.35 if i % 2 else -0.35, gain=0.05 * bright)
    add(tone, s + step * 1.5, pan=-0.6 if i % 2 else 0.6, gain=0.018 * bright)      # echo
    s += step
    i += 1

# ---- light pulse: soft kick on beats 1 and 3, quiet shaker on off-beats (middle part only)
pulse_start, pulse_end = blocks['realci']['start'], blocks['back']['start']
breakdown = (blocks['agent']['start'] + 0.5, blocks['agent']['end'] - 1.0)            # calmer under the agent scene
b = pulse_start
while b < pulse_end:
    calm = breakdown[0] <= b <= breakdown[1]
    beat_idx = int(round((b - pulse_start) / BEAT))
    if beat_idx % 2 == 0 and not calm:
        n = int(0.35 * SR)
        x = np.arange(n) / SR
        f = 48 + 40 * np.exp(-x / 0.04)
        add(np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-x / 0.12), b, gain=0.30)
    n = int(0.06 * SR)
    noise = rng.standard_normal(n)
    noise = noise - onepole_lp(noise, 5000)                                       # high-passed
    add(noise * np.exp(-np.arange(n) / (0.015 * SR)), b + BEAT / 2, pan=0.2, gain=0.010 if calm else 0.016)
    b += BEAT

# ---- transition accents: rising filtered-noise swell that lands on each cut + soft low hit
for c in cuts:
    n = int(1.0 * SR)
    noise = rng.standard_normal(n)
    noise = onepole_lp(noise, 2500)
    swell = noise * (np.linspace(0, 1, n) ** 3)
    add(swell, c - 1.0, pan=0.0, gain=0.035)
    n2 = int(1.2 * SR)
    x = np.arange(n2) / SR
    add(np.sin(2 * np.pi * 55 * x) * np.exp(-x / 0.45), c, gain=0.10)

# ---- final chord swell on the closing card
o = blocks['outro']['start']
n = int((DUR - o) * SR)
x = np.arange(n) / SR
env = np.minimum(1, x / 2.5)
for j, note in enumerate(CHORDS[0] + [76]):
    add(np.sin(2 * np.pi * midi(note) * x) * env * 0.5 + 0.5 * onepole_lp(saw(midi(note), n), 700) * env, o, pan=-0.6 + 0.2 * j, gain=0.03)

# ---- reverb: convolution with a synthetic decaying-noise impulse response (FFT)
ir_n = int(2.6 * SR)
ir = rng.standard_normal((2, ir_n)) * np.exp(-np.arange(ir_n) / (0.7 * SR))
ir[:, :int(0.012 * SR)] = 0
ir /= np.abs(ir).sum(axis=1, keepdims=True) / 6
size = 1 << int(np.ceil(np.log2(N + ir_n)))
wetL = np.fft.irfft(np.fft.rfft(L, size) * np.fft.rfft(ir[0], size), size)[:N]
wetR = np.fft.irfft(np.fft.rfft(R, size) * np.fft.rfft(ir[1], size), size)[:N]
mixL, mixR = 0.78 * L + 0.32 * wetL, 0.78 * R + 0.32 * wetR

# ---- fades, gentle limiting, peak normalisation to -3 dBFS
fade_in = np.minimum(1, t / 2.0)
fade_out = np.clip((DUR - 3.0 - t) / -3.0, 0, 1)
fade_out = 1 - fade_out
master = np.stack([mixL, mixR]) * fade_in * fade_out
master = np.tanh(master * 1.2) / 1.2                                     # soft saturation, no hard clipping
master *= 10 ** (-3 / 20) / np.max(np.abs(master))
pcm = (master.T * 32767).astype('<i2')
out = VE / 'assets' / 'music_idp_ambient.wav'
out.parent.mkdir(parents=True, exist_ok=True)
with wave.open(str(out), 'wb') as w:
    w.setnchannels(2)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes(pcm.tobytes())
print(f'{out.name}: {DUR:.2f} s, peak -3 dBFS, {len(cuts)} transition accents')
