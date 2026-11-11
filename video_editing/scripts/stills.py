"""Layout check: one composed still per footage clip (at 75 % of the clip) + intro/outro key frames."""
import itertools
import build_video as bv
from PIL import Image
bv.build_static()
out = bv.WORK / 'stills'; out.mkdir(exist_ok=True)
for b in bv.TIMELINE:
    if b.generated:
        gen = bv.intro_frames(b.gen_dur) if b.generated == 'intro' else bv.outro_frames(b.gen_dur)
        img = next(itertools.islice(gen, int(4.5 * bv.FPS), None))
        img.save(out / f'{b.name}.jpg', quality=88); continue
    d_block = bv.block_duration(b)
    for ci, c in enumerate(b.clips):
        frames = bv.decode(c)
        i = int(len(frames) * 0.75)
        x = i / max(len(frames) - 1, 1)
        img = bv.compose_footage(b, frames[i], bv.camera(c.keys, x), 2.0, d_block, c, x)
        img.save(out / f'{b.name}_{ci}.jpg', quality=88)
print(sorted(p.name for p in out.glob('*.jpg')))
