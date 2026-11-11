"""Read-only MP4 inspection without FFprobe: tracks, codecs, resolution, duration, frame rate, audio presence.
Usage: python mp4_probe.py <file.mp4> [out.json]"""
import json
import struct
import sys
from pathlib import Path

CONTAINERS = {b'moov', b'trak', b'mdia', b'minf', b'stbl', b'edts', b'dinf'}


def boxes(data, start, end):
    pos = start
    while pos + 8 <= end:
        size, kind = struct.unpack('>I4s', data[pos:pos + 8])
        header = 8
        if size == 1:
            size = struct.unpack('>Q', data[pos + 8:pos + 16])[0]
            header = 16
        elif size == 0:
            size = end - pos
        yield kind, pos + header, pos + size
        pos += size


def find(data, start, end, path):
    for kind, body, stop in boxes(data, start, end):
        if kind == path[0]:
            if len(path) == 1:
                return body, stop
            return find(data, body, stop, path[1:])
    return None


def read_moov(path):
    """Return only the moov box bytes (it may be at the end of a large file)."""
    with open(path, 'rb') as f:
        size_total = Path(path).stat().st_size
        pos = 0
        while pos < size_total:
            f.seek(pos)
            head = f.read(16)
            size, kind = struct.unpack('>I4s', head[:8])
            if size == 1:
                size = struct.unpack('>Q', head[8:16])[0]
            elif size == 0:
                size = size_total - pos
            if kind == b'moov':
                f.seek(pos)
                return f.read(size)
            pos += size
    raise ValueError('no moov box')


def probe(path):
    moov = read_moov(path)
    out = {'file': str(path), 'size_bytes': Path(path).stat().st_size, 'tracks': []}
    mvhd = find(moov, 8, len(moov), [b'mvhd'])
    if mvhd:
        b, _ = mvhd
        version = moov[b]
        if version == 1:
            timescale, duration = struct.unpack('>IQ', moov[b + 20:b + 32])
        else:
            timescale, duration = struct.unpack('>II', moov[b + 12:b + 20])
        out['duration_s'] = round(duration / timescale, 3)
    for kind, body, stop in boxes(moov, 8, len(moov)):
        if kind != b'trak':
            continue
        track = {}
        hdlr = find(moov, body, stop, [b'mdia', b'hdlr'])
        if hdlr:
            track['type'] = {b'vide': 'video', b'soun': 'audio'}.get(moov[hdlr[0] + 8:hdlr[0] + 12], moov[hdlr[0] + 8:hdlr[0] + 12].decode(errors='replace'))
        mdhd = find(moov, body, stop, [b'mdia', b'mdhd'])
        if mdhd:
            b = mdhd[0]
            if moov[b] == 1:
                ts, dur = struct.unpack('>IQ', moov[b + 20:b + 32])
            else:
                ts, dur = struct.unpack('>II', moov[b + 12:b + 20])
            track['timescale'] = ts
            track['duration_s'] = round(dur / ts, 3)
        stsd = find(moov, body, stop, [b'mdia', b'minf', b'stbl', b'stsd'])
        if stsd:
            b = stsd[0]
            entry = b + 8
            track['codec'] = moov[entry + 4:entry + 8].decode(errors='replace')
            if track.get('type') == 'video':
                track['width'], track['height'] = struct.unpack('>HH', moov[entry + 32:entry + 36])
            if track.get('type') == 'audio':
                channels, bits = struct.unpack('>HH', moov[entry + 24:entry + 28])
                rate = struct.unpack('>I', moov[entry + 32:entry + 36])[0] >> 16
                track.update(channels=channels, sample_rate=rate)
        stts = find(moov, body, stop, [b'mdia', b'minf', b'stbl', b'stts'])
        if stts:
            b = stts[0]
            count = struct.unpack('>I', moov[b + 4:b + 8])[0]
            samples = 0
            deltas = set()
            for i in range(count):
                n, d = struct.unpack('>II', moov[b + 8 + i * 8:b + 16 + i * 8])
                samples += n
                deltas.add(d)
            track['samples'] = samples
            if track.get('type') == 'video' and track.get('duration_s'):
                track['avg_fps'] = round(samples / track['duration_s'], 3)
                track['constant_frame_rate'] = len(deltas) == 1
        stss = find(moov, body, stop, [b'mdia', b'minf', b'stbl', b'stss'])
        if stss and track.get('type') == 'video':
            track['keyframes'] = struct.unpack('>I', moov[stss[0] + 4:stss[0] + 8])[0]
        out['tracks'].append(track)
    return out


if __name__ == '__main__':
    result = probe(sys.argv[1])
    text = json.dumps(result, indent=2)
    print(text)
    if len(sys.argv) > 2:
        Path(sys.argv[2]).write_text(text, encoding='utf-8')
