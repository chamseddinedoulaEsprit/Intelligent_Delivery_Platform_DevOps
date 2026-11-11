"""work/subtitles.srt from the timeline: section titles, captions and failure chips (for muted autoplay / accessibility)."""
from build_video import CLIP_FADE, TIMELINE, WORK, plan


def stamp(s):
    ms = int(round(s * 1000))
    return f'{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}'


rows, total = plan()
cues = []
for b, row in zip(TIMELINE, rows):
    if b.generated == 'intro':
        cues.append((row['start'] + 0.8, row['end'] - 0.8, 'INTELLIGENT DELIVERY PLATFORM\nFrom commit to decision.'))
    elif b.generated == 'outro':
        cues.append((row['start'] + 0.6, row['end'] - 1.6, 'INTELLIGENT DELIVERY PLATFORM\nSmarter pipelines. Better decisions.'))
    elif b.title:
        if any(c.chip for c in b.clips):
            t = row['start']
            for c in b.clips:
                d = c.dur / c.speed
                cues.append((t + 0.1, t + d - CLIP_FADE, f'{b.title}\n{c.chip}'))
                t += d - CLIP_FADE
        else:
            text = b.title + (f'\n{b.caption}' if b.caption else '')
            cues.append((row['start'] + 0.2, row['end'] - 0.45, text))
merged = []
for s, e, txt in cues:                                    # merge consecutive identical cues (same chip)
    if merged and merged[-1][2] == txt and s - merged[-1][1] < 0.6:
        merged[-1] = (merged[-1][0], e, txt)
    else:
        merged.append((s, e, txt))
lines = []
for i, (s, e, txt) in enumerate(merged, 1):
    lines += [str(i), f'{stamp(max(s, 0))} --> {stamp(e)}', txt, '']
(WORK / 'subtitles.srt').write_text('\n'.join(lines), encoding='utf-8')
print(f'{len(merged)} cues, video {total:.2f} s')
