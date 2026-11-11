"""Larger review sheets (one 640 px frame every 10 s, 3 per row, 2 minutes per sheet) for scene identification."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
ROOT = Path(__file__).resolve().parents[2]
FR, WORK = ROOT / 'video_editing' / 'frames', ROOT / 'video_editing' / 'work'
font = ImageFont.truetype('C:/Windows/Fonts/segoeuib.ttf', 26)
n = len(list(FR.glob('t*.jpg')))
for k, start in enumerate(range(0, n, 120), 1):
    secs = [s for s in range(start, min(start + 120, n), 10)]
    w, h = 640, 316
    img = Image.new('RGB', (3 * (w + 8) + 8, ((len(secs) + 2) // 3) * (h + 36) + 8), (8, 17, 31))
    d = ImageDraw.Draw(img)
    for i, s in enumerate(secs):
        x, y = 8 + (i % 3) * (w + 8), 8 + (i // 3) * (h + 36)
        img.paste(Image.open(FR / f't{s:04d}.jpg').resize((w, h)), (x, y + 30))
        d.text((x, y), f'{s // 60:02d}:{s % 60:02d}', fill=(6, 182, 212), font=font)
    img.save(WORK / f'review_{k:02d}.jpg', quality=90)
print('ok')
