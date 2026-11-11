"""IDP product demo — non-destructive compositor.

Reads excerpts of `validation final/demo.mp4` through FFmpeg (read-only), composes every 1920x1080 frame in Python
(branded background, UI window, eased camera moves, animated titles, highlight frames, transitions) and pipes the frames
to FFmpeg for H.264 encoding. Audio (music) is muxed in a separate step (see mux_audio.py).

Usage:
  python build_video.py plan                 -> writes work/timeline.json (block start times) only
  python build_video.py preview              -> output/IDP_Preview_video.mp4 (1280x720, fast)
  python build_video.py final                -> output/IDP_Final_video.mp4  (1920x1080, high quality)
"""
import json
import math
import shutil
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / 'validation final' / 'demo.mp4'
VE = ROOT / 'video_editing'
WORK, OUT, ASSETS = VE / 'work', VE / 'output', VE / 'assets'
FFMPEG = shutil.which('ffmpeg') or str(next((Path.home() / 'AppData/Local/Microsoft/WinGet/Packages').glob('Gyan.FFmpeg*/*/bin/ffmpeg.exe')))

W, H, FPS = 1920, 1080, 30
SW, SH = 1918, 946                                   # source size
WIN_X, WIN_Y, WIN_W, WIN_H = 97, 168, 1726, 851      # UI window in the 1080p canvas (0.9 x source)
NAVY, DEEP, BLUE, CYAN, WHITE, GRAY = (8, 17, 31), (16, 35, 63), (37, 99, 235), (6, 182, 212), (248, 250, 252), (203, 213, 225)
FONT_DIR = Path('C:/Windows/Fonts')
F_SEMI, F_REG, F_BOLD, F_LIGHT = (str(FONT_DIR / f) for f in ('seguisb.ttf', 'segoeui.ttf', 'segoeuib.ttf', 'segoeuil.ttf'))


def font(path, size):
    return ImageFont.truetype(path, size)


def ease(x):
    x = min(max(x, 0.0), 1.0)
    return x * x * (3 - 2 * x)                       # smoothstep


def ease_out(x):
    x = min(max(x, 0.0), 1.0)
    return 1 - (1 - x) ** 3


def mmss(s):
    m, sec = s.split(':')
    return int(m) * 60 + float(sec)


# ------------------------------------------------------------------ timeline definition
@dataclass
class Clip:
    src: str                       # 'mm:ss' start in the source
    dur: float                     # seconds taken from the source
    speed: float = 1.0             # < 1 = slowed down (only used on still pages)
    keys: list = field(default_factory=list)     # [(t_rel 0..1, cx, cy, zoom)] in source pixels
    highlight: tuple = None        # (x0, y0, x1, y1, t_in_rel) source rectangle + appear time (0..1)
    chip: str = None               # small label shown top-right (montage)
    freeze: bool = False           # hold a single frame


@dataclass
class Block:
    name: str
    title: str = None
    eyebrow: str = None
    caption: str = None
    clips: list = field(default_factory=list)
    generated: str = None          # 'intro' | 'outro'
    gen_dur: float = 0.0
    trans_in: float = 0.5          # crossfade with the previous block (s)
    trans_kind: str = 'fade'       # 'fade' | 'zoom'


C, X = 959, 473                    # source centre
TIMELINE = [
    Block('intro', generated='intro', gen_dur=7.5, trans_in=0.0),
    Block('overview', eyebrow='PLATFORM OVERVIEW', title='Every pipeline at a glance',
          caption='4 business objectives · pipeline health · recent runs', trans_in=0.8, trans_kind='zoom',
          clips=[Clip('00:42.5', 9.0, keys=[(0, C, X, 1.0), (1, 760, 520, 1.28)])]),
    Block('realci', eyebrow='REAL CI DATA', title='Real failures from GitHub Actions',
          caption='Real runs · real commits · read-only import',
          clips=[Clip('01:12', 4.0, keys=[(0, 1100, 620, 1.12), (1, 1080, 680, 1.32)]),
                 Clip('02:00', 4.0, keys=[(0, 830, 260, 1.25), (1, 900, 230, 1.5)]),
                 Clip('02:44', 3.2, keys=[(0, 1050, 560, 1.25), (1, 1100, 575, 1.45)])]),
    Block('agent', eyebrow='AI AGENT', title='The AI agent explains the failure',
          caption='Advisory only — no action is executed',
          clips=[Clip('03:11', 7.0, speed=0.6, keys=[(0, C, 330, 1.0), (0.3, 960, 250, 1.42), (0.5, 960, 250, 1.42),
                                                     (0.72, 960, 475, 1.45), (1, 960, 475, 1.5)],
                      highlight=(470, 452, 1450, 560, 0.7))]),
    Block('critical', eyebrow='DELIVERY INSIGHTS', title='Critical path — computed, not guessed',
          clips=[Clip('03:20', 2.9, speed=0.5, keys=[(0, 760, 410, 1.38), (1, 1150, 410, 1.38)])]),
    Block('objectives', eyebrow='COVERAGE', title='16 analyses · 4 business objectives',
          clips=[Clip('08:30', 5.0, freeze=True, keys=[(0, 975, 380, 1.25), (1, 975, 370, 1.6)])]),
    Block('evidence', eyebrow='EXPLAINABLE RESULTS', title='Every result comes with its evidence',
          clips=[Clip('03:41', 4.0, keys=[(0, 900, 440, 1.2), (1, 880, 430, 1.38)]),
                 Clip('04:09', 5.0, keys=[(0, 960, 560, 1.25), (1, 960, 600, 1.42)])]),
    Block('montage', eyebrow='ONE METHOD', title='Every kind of failure, explained',
          clips=[Clip('06:39', 2.2, chip='Syntax error', keys=[(0, 830, 420, 1.35), (1, 860, 420, 1.55)]),
                 Clip('07:00', 4.0, chip='Syntax error', keys=[(0, 960, 330, 1.25), (1, 960, 445, 1.5)],
                      highlight=(470, 430, 1450, 522, 0.45)),
                 Clip('07:11', 3.0, chip='Syntax error', keys=[(0, 760, 590, 1.4), (1, 640, 600, 1.75)]),
                 Clip('07:35', 5.0, chip='Unknown dependency version', keys=[(0, 960, 470, 1.2), (1, 960, 560, 1.42)],
                      highlight=(470, 462, 1450, 625, 0.4)),
                 Clip('09:54', 4.0, chip='Failing test', keys=[(0, 960, 420, 1.2), (1, 960, 500, 1.45)],
                      highlight=(470, 548, 1450, 664, 0.45))]),
    Block('trace', eyebrow='TRACEABILITY', title='Traceable evidence',
          caption='Provenance and source excerpt for every input',
          clips=[Clip('09:50', 2.8, speed=0.6, keys=[(0, 950, 420, 1.12), (1, 950, 470, 1.35)])]),
    Block('back', clips=[Clip('11:21', 6.0, keys=[(0, 900, 470, 1.18), (1, C, X, 1.0)])], trans_in=0.6),
    Block('outro', generated='outro', gen_dur=10.0, trans_in=1.0),
]
CLIP_FADE = 0.3                    # crossfade between clips of the same block


def block_duration(b):
    if b.generated:
        return b.gen_dur
    total = sum(c.dur / c.speed for c in b.clips)
    return total - CLIP_FADE * (len(b.clips) - 1)


def plan():
    t, rows = 0.0, []
    for i, b in enumerate(TIMELINE):
        start = t - (b.trans_in if i else 0)
        d = block_duration(b)
        rows.append({'name': b.name, 'start': round(start, 3), 'end': round(start + d, 3), 'title': b.title,
                     'eyebrow': b.eyebrow, 'caption': b.caption,
                     'clips': [{'src': c.src, 'dur': c.dur, 'speed': c.speed, 'chip': c.chip, 'freeze': c.freeze} for c in b.clips]})
        t = start + d
    return rows, round(t, 3)


# ------------------------------------------------------------------ static art
def gradient_bg():
    y = np.linspace(0, 1, H)[:, None]
    x = np.linspace(0, 1, W)[None, :]
    k = np.clip(0.55 * y + 0.45 * x, 0, 1)[..., None]
    img = (np.array(NAVY) * (1 - k) + np.array(DEEP) * k).astype(np.float32)

    def glow(cx, cy, r, color, a):
        d = np.sqrt(((np.arange(W)[None, :] - cx) / r) ** 2 + ((np.arange(H)[:, None] - cy) / r) ** 2)
        return (np.exp(-d * d)[..., None] * np.array(color) * a)
    img += glow(260, 140, 700, BLUE, 0.22) + glow(1700, 980, 650, CYAN, 0.13)
    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))


BG = None
WINDOW_MASK = None
FRAME_LAYER = None


def build_static():
    global BG, WINDOW_MASK, FRAME_LAYER
    BG = gradient_bg()
    # soft blue glow under the window
    shadow = Image.new('L', (W, H), 0)
    ImageDraw.Draw(shadow).rounded_rectangle([WIN_X + 10, WIN_Y + 24, WIN_X + WIN_W - 10, WIN_Y + WIN_H + 14], 26, fill=170)
    shadow = shadow.filter(ImageFilter.GaussianBlur(34))
    BG = Image.composite(Image.new('RGB', (W, H), (4, 10, 22)), BG, shadow)
    WINDOW_MASK = Image.new('L', (WIN_W, WIN_H), 0)
    ImageDraw.Draw(WINDOW_MASK).rounded_rectangle([0, 0, WIN_W - 1, WIN_H - 1], 18, fill=255)
    FRAME_LAYER = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(FRAME_LAYER).rounded_rectangle([WIN_X - 1, WIN_Y - 1, WIN_X + WIN_W, WIN_Y + WIN_H], 19,
                                                   outline=(203, 213, 225, 70), width=2)


def text_layer(lines, pad=4):
    """lines: [(text, font, fill, tracking_px)] stacked vertically; returns RGBA image tightly sized."""
    sizes = []
    for text, f, fill, tr in lines:
        w = sum(f.getlength(ch) + tr for ch in text) - tr if tr else f.getlength(text)
        asc, desc = f.getmetrics()
        sizes.append((int(w) + 2 * pad, asc + desc))
    img = Image.new('RGBA', (max(s[0] for s in sizes), sum(s[1] for s in sizes) + pad * 2 * len(lines)), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    y = pad
    for (text, f, fill, tr), (_, h) in zip(lines, sizes):
        x = pad
        if tr:
            for ch in text:
                d.text((x, y), ch, font=f, fill=fill)
                x += f.getlength(ch) + tr
        else:
            d.text((x, y), text, font=f, fill=fill)
        y += h + pad * 2
    return img


def with_alpha(img, a):
    if a >= 0.999:
        return img
    out = img.copy()
    out.putalpha(img.getchannel('A').point(lambda v: int(v * max(a, 0))))
    return out


TITLE_CACHE = {}


def title_layers(block):
    if block.name not in TITLE_CACHE:
        eb = text_layer([(block.eyebrow or '', font(F_BOLD, 24), CYAN + (255,), 4)]) if block.eyebrow else None
        tt = text_layer([(block.title, font(F_SEMI, 52), WHITE + (255,), 0)]) if block.title else None
        cp = text_layer([(block.caption, font(F_REG, 27), GRAY + (255,), 0)]) if block.caption else None
        TITLE_CACHE[block.name] = (eb, tt, cp)
    return TITLE_CACHE[block.name]


def chip_layer(text):
    f = font(F_BOLD, 26)
    tw = int(f.getlength(text.upper()) + 3 * len(text))
    img = Image.new('RGBA', (tw + 64, 52), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([0, 0, tw + 63, 51], 26, fill=(6, 182, 212, 40), outline=CYAN + (255,), width=2)
    d.ellipse([20, 20, 32, 32], fill=CYAN + (255,))
    x = 42
    for ch in text.upper():
        d.text((x, 9), ch, font=f, fill=WHITE + (255,))
        x += f.getlength(ch) + 3
    return img


# ------------------------------------------------------------------ footage
def decode(clip):
    """Frames (RGB uint8 arrays 946x1918) for a clip, read-only from the source."""
    start = mmss(clip.src)
    n_out = int(round(clip.dur / clip.speed * FPS))
    if clip.freeze:
        cmd = [FFMPEG, '-v', 'error', '-ss', f'{start:.3f}', '-i', str(SRC), '-frames:v', '1', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-']
        raw = subprocess.run(cmd, capture_output=True, check=True).stdout
        f = np.frombuffer(raw[:SW * SH * 3], np.uint8).reshape(SH, SW, 3)
        return [f] * n_out
    vf = f'setpts=PTS/{clip.speed},fps={FPS}' if clip.speed != 1 else f'fps={FPS}'
    cmd = [FFMPEG, '-v', 'error', '-ss', f'{start:.3f}', '-i', str(SRC), '-t', f'{clip.dur:.3f}', '-an', '-vf', vf,
           '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-']
    raw = subprocess.run(cmd, capture_output=True, check=True).stdout
    frames = [np.frombuffer(raw[i:i + SW * SH * 3], np.uint8).reshape(SH, SW, 3) for i in range(0, len(raw) - SW * SH * 3 + 1, SW * SH * 3)]
    if not frames:
        raise RuntimeError(f'no frame decoded for {clip.src}')
    while len(frames) < n_out:                       # never show a black frame: hold the last one
        frames.append(frames[-1])
    return frames[:n_out]


def camera(keys, x):
    """Eased interpolation of (cx, cy, zoom) keyframes at relative time x (0..1)."""
    if x <= keys[0][0]:
        return keys[0][1:]
    for (t0, *a), (t1, *b) in zip(keys, keys[1:]):
        if x <= t1:
            k = ease((x - t0) / (t1 - t0) if t1 > t0 else 1)
            return tuple(p + (q - p) * k for p, q in zip(a, b))
    return keys[-1][1:]


def view_box(cx, cy, z):
    cw, ch = SW / z, SH / z
    x0 = min(max(cx - cw / 2, 0), SW - cw)
    y0 = min(max(cy - ch / 2, 0), SH - ch)
    return x0, y0, cw, ch


def render_window(frame, cx, cy, z):
    x0, y0, cw, ch = view_box(cx, cy, z)
    src = Image.fromarray(frame)
    data = (cw / WIN_W, 0, x0, 0, ch / WIN_H, y0)
    return src.transform((WIN_W, WIN_H), Image.AFFINE, data, resample=Image.BICUBIC), (x0, y0, cw, ch)


def highlight_overlay(rect, box, a):
    x0, y0, cw, ch = box
    sx, sy = WIN_W / cw, WIN_H / ch
    r = [WIN_X + (rect[0] - x0) * sx, WIN_Y + (rect[1] - y0) * sy, WIN_X + (rect[2] - x0) * sx, WIN_Y + (rect[3] - y0) * sy]
    grow = 10 * (1 - ease_out(a))
    r = [r[0] - grow, r[1] - grow, r[2] + grow, r[3] + grow]
    layer = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    glow = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(glow).rounded_rectangle(r, 14, outline=CYAN + (int(150 * a),), width=10)
    layer = Image.alpha_composite(layer, glow.filter(ImageFilter.GaussianBlur(9)))
    ImageDraw.Draw(layer).rounded_rectangle(r, 14, outline=CYAN + (int(255 * a),), width=4)
    return layer


def compose_footage(block, frame, cam, t_block, d_block, clip=None, t_clip=None):
    canvas = BG.copy()
    win, box = render_window(frame, *cam)
    canvas.paste(win, (WIN_X, WIN_Y), WINDOW_MASK)
    canvas = canvas.convert('RGBA')
    canvas.alpha_composite(FRAME_LAYER)
    if clip and clip.highlight and t_clip is not None and t_clip >= clip.highlight[4]:
        a = ease_out((t_clip - clip.highlight[4]) / 0.12)
        canvas.alpha_composite(highlight_overlay(clip.highlight[:4], box, a))
    eb, tt, cp = title_layers(block)
    a_in = ease_out((t_block - 0.15) / 0.6)
    a_out = 1 - ease((t_block - (d_block - 0.45)) / 0.4)
    a = max(0.0, min(a_in, a_out))
    rise = int(18 * (1 - ease_out((t_block - 0.15) / 0.7)))
    if eb is not None:
        canvas.alpha_composite(with_alpha(eb, a), (WIN_X - 4, 38 + rise))
        line_w = int(90 * ease_out((t_block - 0.3) / 0.6))
        if line_w > 0:
            ImageDraw.Draw(canvas).rectangle([WIN_X, 151, WIN_X + line_w, 154], fill=CYAN + (int(255 * a),))
    if tt is not None:
        canvas.alpha_composite(with_alpha(tt, a), (WIN_X - 4, 68 + rise))
    if cp is not None:
        canvas.alpha_composite(with_alpha(cp, a), (WIN_X + WIN_W - cp.width + 4, 104 + rise))
    if clip and clip.chip and t_clip is not None:
        ch = chip_layer(clip.chip)
        ca = ease_out(t_clip / 0.15) if t_clip < 0.5 else 1.0
        canvas.alpha_composite(with_alpha(ch, ca), (WIN_X + WIN_W - ch.width, 96))
    return canvas.convert('RGB')


def footage_frames(block):
    """Yield composed frames of a footage block (clips joined with short crossfades)."""
    d_block = block_duration(block)
    produced, t0 = [], 0.0
    prev_tail = []
    for ci, clip in enumerate(block.clips):
        frames = decode(clip)
        n = len(frames)
        out = []
        for i, f in enumerate(frames):
            x = i / max(n - 1, 1)
            t_block = t0 + i / FPS
            out.append(compose_footage(block, f, camera(clip.keys, x), t_block, d_block, clip, x))
        if prev_tail:
            k = len(prev_tail)
            for j in range(k):
                a = ease((j + 1) / (k + 1))
                out[j] = Image.blend(prev_tail[j], out[j], a)
        fade_n = int(CLIP_FADE * FPS) if ci < len(block.clips) - 1 else 0
        if fade_n:
            prev_tail = out[-fade_n:]
            out = out[:-fade_n]
        else:
            prev_tail = []
        for img in out:
            yield img
        t0 += (n - fade_n) / FPS


# ------------------------------------------------------------------ generated cards (intro / outro)
GLOW = None


def animated_bg(t):
    global GLOW
    if GLOW is None:
        GLOW = gradient_bg()
    base = np.asarray(GLOW, dtype=np.float32)
    dx = 60 * math.sin(t * 0.35)
    yy, xx = np.mgrid[0:H:8, 0:W:8]
    d1 = ((xx - (1350 + dx)) / 520) ** 2 + ((yy - (300 + 40 * math.cos(t * 0.3))) / 520) ** 2
    d2 = ((xx - (500 - dx)) / 600) ** 2 + ((yy - (850)) / 600) ** 2
    light = (np.exp(-d1)[..., None] * np.array(CYAN) * 0.10 + np.exp(-d2)[..., None] * np.array(BLUE) * 0.14)
    light = np.asarray(Image.fromarray(np.clip(light * 255 / 255, 0, 255).astype(np.uint8)).resize((W, H), Image.BILINEAR), np.float32)
    return Image.fromarray(np.clip(base + light, 0, 255).astype(np.uint8))


def centered(canvas, layer, cy, a, rise=0):
    canvas.alpha_composite(with_alpha(layer, a), ((W - layer.width) // 2, int(cy - layer.height / 2 + rise)))


def intro_frames(dur):
    eb = text_layer([('AI-ASSISTED CI/CD DIAGNOSIS', font(F_BOLD, 28), CYAN + (255,), 6)])
    words = [text_layer([(w, font(F_SEMI, 96), WHITE + (255,), 2)]) for w in ('INTELLIGENT', 'DELIVERY', 'PLATFORM')]
    sub = text_layer([('From commit to decision.', font(F_LIGHT, 46), GRAY + (255,), 0)])
    gap = 30
    total_w = sum(w.width for w in words) + gap * (len(words) - 1)
    for i in range(int(dur * FPS)):
        t = i / FPS
        c = animated_bg(t).convert('RGBA')
        centered(c, eb, 395, ease_out((t - 0.3) / 0.8), int(12 * (1 - ease_out((t - 0.3) / 0.8))))
        x = (W - total_w) // 2
        for k, wl in enumerate(words):
            tk = t - (0.8 + 0.28 * k)
            a = ease_out(tk / 0.7)
            c.alpha_composite(with_alpha(wl, a), (x, int(470 - wl.height / 2 + 34 * (1 - a))))
            x += wl.width + gap
        lw = int(520 * ease_out((t - 1.9) / 0.9))
        if lw > 0:
            ImageDraw.Draw(c).rectangle([(W - lw) // 2, 556, (W + lw) // 2, 559], fill=CYAN + (255,))
        centered(c, sub, 618, ease_out((t - 2.4) / 0.9), int(14 * (1 - ease_out((t - 2.4) / 0.9))))
        img = c.convert('RGB')
        if t > dur - 1.2:                                # gentle push-in before the zoom transition
            s = 1 + 0.06 * ease((t - (dur - 1.2)) / 1.2)
            img = img.resize((int(W * s), int(H * s)), Image.BICUBIC).crop(
                (int((W * s - W) / 2), int((H * s - H) / 2), int((W * s - W) / 2) + W, int((H * s - H) / 2) + H))
        yield img


def outro_frames(dur):
    title = text_layer([('INTELLIGENT DELIVERY PLATFORM', font(F_SEMI, 84), WHITE + (255,), 3)])
    sub = text_layer([('Smarter pipelines. Better decisions.', font(F_SEMI, 46), CYAN + (255,), 0)])
    motto = text_layer([('Engines compute  ·  LLMs explain  ·  humans decide', font(F_REG, 32), GRAY + (255,), 0)])
    credits = text_layer([('Advanced Data Science Project · 2026   |   Supervisor: Mohamed Aziz KASSEB', font(F_REG, 25), GRAY + (200,), 0)])
    for i in range(int(dur * FPS)):
        t = i / FPS
        c = animated_bg(t + 20).convert('RGBA')
        centered(c, title, 430, ease_out((t - 0.5) / 0.9), int(26 * (1 - ease_out((t - 0.5) / 0.9))))
        lw = int(620 * ease_out((t - 1.2) / 0.9))
        if lw > 0:
            ImageDraw.Draw(c).rectangle([(W - lw) // 2, 494, (W + lw) // 2, 497], fill=CYAN + (255,))
        centered(c, sub, 556, ease_out((t - 1.6) / 0.9), int(16 * (1 - ease_out((t - 1.6) / 0.9))))
        centered(c, motto, 628, ease_out((t - 2.6) / 0.9))
        centered(c, credits, 980, ease_out((t - 3.4) / 1.0))
        img = c.convert('RGB')
        if t > dur - 1.6:                                # fade to black
            img = Image.blend(img, Image.new('RGB', (W, H), (0, 0, 0)), ease((t - (dur - 1.6)) / 1.6))
        yield img


# ------------------------------------------------------------------ assembly
def block_frames(b):
    if b.generated == 'intro':
        return intro_frames(b.gen_dur)
    if b.generated == 'outro':
        return outro_frames(b.gen_dur)
    return footage_frames(b)


def zoom_in_frame(img, s):
    if s <= 1.0001:
        return img
    big = img.resize((int(W * s), int(H * s)), Image.BICUBIC)
    l, t = (big.width - W) // 2, (big.height - H) // 2
    return big.crop((l, t, l + W, t + H))


def render(mode):
    build_static()
    OUT.mkdir(parents=True, exist_ok=True)
    out = OUT / ('IDP_Preview_video.mp4' if mode == 'preview' else 'IDP_Final_video.mp4')
    size = '1280x720' if mode == 'preview' else '1920x1080'
    enc = (['-c:v', 'libx264', '-preset', 'veryfast', '-crf', '23'] if mode == 'preview'
           else ['-c:v', 'libx264', '-preset', 'slow', '-crf', '17', '-profile:v', 'high', '-tune', 'film'])
    cmd = [FFMPEG, '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
           '-vf', f'scale={size.replace("x", ":")}:flags=lanczos', *enc, '-pix_fmt', 'yuv420p', '-r', str(FPS),
           '-movflags', '+faststart', str(out)]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    count = 0
    tail = []                                            # last frames of the previous block, for the transition
    for bi, b in enumerate(TIMELINE):
        n_tr = int(round(b.trans_in * FPS)) if bi else 0
        frames = block_frames(b)
        buf = []
        for j, img in enumerate(frames):
            if j < n_tr and tail:
                a = ease((j + 1) / (n_tr + 1))
                incoming = zoom_in_frame(img, 1 + 0.08 * (1 - a)) if b.trans_kind == 'zoom' else img
                img = Image.blend(tail[j], incoming, a)
            buf.append(img)
            if len(buf) > 60:                            # stream frames, keep only what the next transition needs
                proc.stdin.write(buf.pop(0).tobytes()); count += 1
        nxt = TIMELINE[bi + 1] if bi + 1 < len(TIMELINE) else None
        n_next = int(round(nxt.trans_in * FPS)) if nxt else 0
        keep = buf[len(buf) - n_next:] if n_next else []
        for img in buf[:len(buf) - n_next] if n_next else buf:
            proc.stdin.write(img.tobytes()); count += 1
        tail = keep
        print(f'  block {bi + 1:2d}/{len(TIMELINE)} {b.name:<11} done · {count / FPS:6.1f} s written', flush=True)
    proc.stdin.close()
    proc.wait()
    print(f'{out.name}: {count} frames, {count / FPS:.2f} s')
    return out


if __name__ == '__main__':
    mode = sys.argv[1] if len(sys.argv) > 1 else 'plan'
    rows, total = plan()
    WORK.mkdir(parents=True, exist_ok=True)
    (WORK / 'timeline.json').write_text(json.dumps({'fps': FPS, 'duration_s': total, 'blocks': rows}, indent=1), encoding='utf-8')
    print(f'planned duration: {total:.2f} s')
    if mode in ('preview', 'final'):
        render(mode)
