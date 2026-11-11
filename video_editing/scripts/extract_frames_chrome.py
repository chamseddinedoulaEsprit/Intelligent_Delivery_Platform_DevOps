"""Read-only frame + audio analysis of the source video with headless Chrome (no FFmpeg needed).

- One 640 px JPEG per second into video_editing/frames/ (t0000.jpg, t0001.jpg, ...)
- Per-second audio RMS level (Web Audio decode of the original file) into work/audio_levels.json
Usage: python extract_frames_chrome.py
"""
import base64
import json
import subprocess
import tempfile
import time
import urllib.request
from pathlib import Path

import websocket  # websocket-client

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / 'validation final' / 'demo.mp4'
FRAMES = ROOT / 'video_editing' / 'frames'
WORK = ROOT / 'video_editing' / 'work'
CHROME = r'C:\Program Files\Google\Chrome\Application\chrome.exe'
PORT = 9351
STEP = 1.0
WIDTH = 640

PAGE = """<!doctype html><meta charset=utf-8><body style="margin:0;background:#000">
<video id=v muted preload=auto src="%s"></video><canvas id=c></canvas>
<script>
const v = document.getElementById('v'), c = document.getElementById('c');
window.ready = new Promise(r => v.addEventListener('loadedmetadata', () => r({d: v.duration, w: v.videoWidth, h: v.videoHeight})));
window.grab = (t, w) => new Promise(r => {
  v.addEventListener('seeked', () => {
    c.width = w; c.height = Math.round(w * v.videoHeight / v.videoWidth);
    c.getContext('2d').drawImage(v, 0, 0, c.width, c.height);
    r(c.toDataURL('image/jpeg', 0.82));
  }, {once: true});
  v.currentTime = t;
});
window.audioLevels = async () => {
  const buf = await (await fetch(v.src)).arrayBuffer();
  const ctx = new OfflineAudioContext(1, 48000, 48000);
  const audio = await ctx.decodeAudioData(buf);
  const ch = audio.getChannelData(0), sr = audio.sampleRate, out = [];
  for (let s = 0; s < Math.floor(audio.duration); s++) {
    let sum = 0, peak = 0;
    for (let i = s * sr; i < (s + 1) * sr; i++) { const x = ch[i] || 0; sum += x * x; if (Math.abs(x) > peak) peak = Math.abs(x); }
    out.push([s, Math.sqrt(sum / sr), peak]);
  }
  return {duration: audio.duration, channels: audio.numberOfChannels, levels: out};
};
</script>"""


class CDP:
    def __init__(self, url):
        self.ws = websocket.create_connection(url, timeout=120)
        self.n = 0

    def call(self, method, **params):
        self.n += 1
        self.ws.send(json.dumps({'id': self.n, 'method': method, 'params': params}))
        while True:
            msg = json.loads(self.ws.recv())
            if msg.get('id') == self.n:
                if 'error' in msg:
                    raise RuntimeError(msg['error'])
                return msg.get('result', {})

    def eval(self, expr):
        res = self.call('Runtime.evaluate', expression=expr, awaitPromise=True, returnByValue=True)
        if 'exceptionDetails' in res:
            raise RuntimeError(res['exceptionDetails'])
        return res['result'].get('value')


def main():
    FRAMES.mkdir(parents=True, exist_ok=True)
    page = WORK / 'probe_page.html'
    page.write_text(PAGE % SOURCE.as_uri(), encoding='utf-8')
    chrome = subprocess.Popen([CHROME, '--headless=new', f'--remote-debugging-port={PORT}', '--remote-allow-origins=*',
                               '--allow-file-access-from-files', '--autoplay-policy=no-user-gesture-required',
                               f'--user-data-dir={tempfile.mkdtemp()}', 'about:blank'],
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(50):
            try:
                target = next(x for x in json.load(urllib.request.urlopen(f'http://127.0.0.1:{PORT}/json/list')) if x['type'] == 'page')
                break
            except Exception:
                time.sleep(0.2)
        cdp = CDP(target['webSocketDebuggerUrl'])
        cdp.call('Page.enable')
        cdp.call('Page.navigate', url=page.as_uri())
        time.sleep(1.0)
        meta = cdp.eval('window.ready')
        print('metadata:', meta)
        duration = meta['d']
        t, count, started = 0.0, 0, time.time()
        while t < duration:
            data = cdp.eval(f'window.grab({t:.3f}, {WIDTH})')
            (FRAMES / f't{int(t):04d}.jpg').write_bytes(base64.b64decode(data.split(',', 1)[1]))
            count += 1
            if count % 60 == 0:
                print(f'  {count} frames ({time.time() - started:.0f} s)', flush=True)
            t += STEP
        print('frames:', count)
        audio = cdp.eval('window.audioLevels()')
        (WORK / 'audio_levels.json').write_text(json.dumps(audio), encoding='utf-8')
        loud = [l for l in audio['levels'] if l[1] > 0.01]
        print('audio:', audio['duration'], 's,', audio['channels'], 'ch; seconds above -40 dBFS RMS:', len(loud),
              '; max peak:', round(max(l[2] for l in audio['levels']), 4))
    finally:
        chrome.terminate()


if __name__ == '__main__':
    main()
