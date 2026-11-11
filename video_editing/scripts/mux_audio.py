"""Mux the music track with the rendered video (the original audio is never used).

Two-pass EBU R128 loudness normalisation: -18 LUFS integrated, true peak <= -1.5 dBTP.
The music stays a separate file (assets/), so a narration track can be added later.
Usage: python mux_audio.py preview|final
"""
import json
import re
import subprocess
import sys

from build_video import ASSETS, FFMPEG, OUT

MUSIC = ASSETS / 'music_idp_ambient.wav'
TARGET = 'I=-18:TP=-1.5:LRA=11'


def measure():
    res = subprocess.run([FFMPEG, '-hide_banner', '-i', str(MUSIC), '-af', f'loudnorm={TARGET}:print_format=json', '-f', 'null', '-'],
                         capture_output=True, text=True)
    return json.loads(re.search(r'\{[^{}]*"input_i"[^{}]*\}', res.stderr, re.S).group(0))


def main(mode):
    video = OUT / ('IDP_Preview_video.mp4' if mode == 'preview' else 'IDP_Final_video.mp4')
    out = OUT / ('IDP_Preview.mp4' if mode == 'preview' else 'IDP_Final_Demo.mp4')
    m = measure()
    af = (f"loudnorm={TARGET}:measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}"
          f":measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true,aresample=48000")
    cmd = [FFMPEG, '-y', '-v', 'error', '-i', str(video), '-i', str(MUSIC), '-map', '0:v:0', '-map', '1:a:0',
           '-c:v', 'copy', '-af', af, '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-ac', '2', '-shortest',
           '-movflags', '+faststart', str(out)]
    subprocess.run(cmd, check=True)
    print(f'music measured: {m["input_i"]} LUFS, TP {m["input_tp"]} dBTP -> {out.name}')


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else 'preview')
