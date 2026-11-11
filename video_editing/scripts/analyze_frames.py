"""Activity analysis + contact sheets from the 1-per-second frames (read-only on the source).

Outputs (video_editing/work/):
- activity.json            per-second change score, scene cuts, static (waiting) stretches
- contact_sheet.jpg        overview: one thumbnail every 10 s, with timestamps
- contact_sheet_NN.jpg     detail: one thumbnail every 3 s, 2 minutes per sheet
"""
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
FRAMES = ROOT / 'video_editing' / 'frames'
WORK = ROOT / 'video_editing' / 'work'
FONT = None
for candidate in ('C:/Windows/Fonts/segoeuib.ttf', 'C:/Windows/Fonts/arialbd.ttf'):
    if Path(candidate).exists():
        FONT = candidate
        break


def ts(sec):
    return f'{sec // 60:02d}:{sec % 60:02d}'


def load_small(path):
    return np.asarray(Image.open(path).convert('L').resize((160, 79)), dtype=np.float32)


def sheet(seconds, path, cols, thumb_w, title):
    thumbs = [(s, Image.open(FRAMES / f't{s:04d}.jpg')) for s in seconds if (FRAMES / f't{s:04d}.jpg').exists()]
    if not thumbs:
        return
    thumb_h = round(thumb_w * thumbs[0][1].height / thumbs[0][1].width)
    label_h, pad, head = 30, 10, 60
    rows = (len(thumbs) + cols - 1) // cols
    img = Image.new('RGB', (cols * (thumb_w + pad) + pad, head + rows * (thumb_h + label_h + pad) + pad), (8, 17, 31))
    d = ImageDraw.Draw(img)
    big = ImageFont.truetype(FONT, 30) if FONT else ImageFont.load_default()
    small = ImageFont.truetype(FONT, 20) if FONT else ImageFont.load_default()
    d.text((pad, 14), title, fill=(248, 250, 252), font=big)
    for i, (s, im) in enumerate(thumbs):
        x = pad + (i % cols) * (thumb_w + pad)
        y = head + (i // cols) * (thumb_h + label_h + pad)
        img.paste(im.resize((thumb_w, thumb_h)), (x, y))
        d.text((x + 4, y + thumb_h + 3), ts(s), fill=(6, 182, 212), font=small)
    img.save(path, quality=88)


def main():
    files = sorted(FRAMES.glob('t*.jpg'))
    n = len(files)
    frames = [load_small(f) for f in files]
    diff = [0.0] + [float(np.mean(np.abs(frames[i] - frames[i - 1]))) for i in range(1, n)]
    cuts = [i for i in range(1, n) if diff[i] > 18]           # large visual change = new screen
    static, start = [], None
    for i in range(1, n):
        if diff[i] < 0.6:
            start = i - 1 if start is None else start
        else:
            if start is not None and i - start >= 6:
                static.append([start, i - 1])
            start = None
    if start is not None and n - start >= 6:
        static.append([start, n - 1])
    WORK.joinpath('activity.json').write_text(json.dumps({
        'seconds': n, 'change_per_second': [round(x, 2) for x in diff], 'scene_cuts': cuts,
        'static_stretches_ge_6s': static}, indent=1), encoding='utf-8')
    print(f'{n} frames · {len(cuts)} large cuts · {len(static)} static stretches (≥ 6 s), '
          f'{sum(b - a + 1 for a, b in static)} s static in total')
    sheet(range(0, n, 10), WORK / 'contact_sheet.jpg', 8, 300, f'IDP demo.mp4 · overview (every 10 s) · {ts(n)}')
    for k, start_s in enumerate(range(0, n, 120), 1):
        sheet(range(start_s, min(start_s + 120, n), 3), WORK / f'contact_sheet_{k:02d}.jpg', 8, 300,
              f'Detail {ts(start_s)} – {ts(min(start_s + 120, n))} (every 3 s)')
    print('contact sheets written')


if __name__ == '__main__':
    main()
