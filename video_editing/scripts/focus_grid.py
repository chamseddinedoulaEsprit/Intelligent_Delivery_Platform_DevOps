"""Frames of the selected clips with a coordinate grid (source pixels), to choose zoom focal points."""
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
ROOT = Path(__file__).resolve().parents[2]
FR, WORK = ROOT / 'video_editing' / 'frames', ROOT / 'video_editing' / 'work'
times = [int(x) for x in sys.argv[1].split(',')]
out = WORK / sys.argv[2]
font = ImageFont.truetype('C:/Windows/Fonts/segoeuib.ttf', 16); big = ImageFont.truetype('C:/Windows/Fonts/segoeuib.ttf', 24)
W, H, S = 640, 316, 640 / 1918          # extracted frames are 640 px wide; grid labels in source pixels
cols = 2
sheet = Image.new('RGB', (cols * (W + 10) + 10, ((len(times) + cols - 1) // cols) * (H + 40) + 10), (8, 17, 31))
d = ImageDraw.Draw(sheet)
for i, t in enumerate(times):
    im = Image.open(FR / f't{t:04d}.jpg').convert('RGB').resize((W, H)); g = ImageDraw.Draw(im)
    for sx in range(0, 1918, 200):
        g.line([(sx * S, 0), (sx * S, H)], fill=(255, 220, 0), width=1); g.text((sx * S + 2, 2), str(sx), fill=(255, 220, 0), font=font)
    for sy in range(0, 946, 200):
        g.line([(0, sy * S), (W, sy * S)], fill=(255, 220, 0), width=1); g.text((2, sy * S + 2), str(sy), fill=(255, 220, 0), font=font)
    x, y = 10 + (i % cols) * (W + 10), 10 + (i // cols) * (H + 40)
    sheet.paste(im, (x, y + 34)); d.text((x, y), f'{t // 60:02d}:{t % 60:02d}', fill=(6, 182, 212), font=big)
sheet.save(out, quality=88); print(out.name)
