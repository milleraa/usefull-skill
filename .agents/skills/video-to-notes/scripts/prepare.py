"""Inspect a local video and create aligned audio and source metadata in a new directory."""
import argparse
import json
import subprocess
from pathlib import Path

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('video', type=Path)
parser.add_argument('output', type=Path)
args = parser.parse_args()
video = args.video.resolve(strict=True)
info = json.loads(subprocess.check_output(['ffprobe', '-v', 'error', '-show_format',
                                          '-show_streams', '-of', 'json', str(video)]))
streams = info['streams']
v = next((s for s in streams if s['codec_type'] == 'video' and not s['disposition']['attached_pic']), None)
a = next((s for s in streams if s['codec_type'] == 'audio'), None)
if not a or not v:
    parser.error('expected both an audio track and a video track')
args.output.mkdir(parents=True, exist_ok=False)
subprocess.run(['ffmpeg', '-v', 'error', '-nostdin', '-i', str(video), '-map', f"0:{a['index']}",
                '-af', 'aresample=16000:async=1:first_pts=0', '-ac', '1', '-c:a', 'pcm_s16le',
                str(args.output / 'audio.wav')], check=True)
stat = video.stat()
meta = dict(video=str(video), video_stream=v['index'], duration=float(info['format']['duration']),
            size=stat.st_size, mtime_ns=stat.st_mtime_ns)
(args.output / 'source.json').write_text(json.dumps(meta, ensure_ascii=False, indent=2) + '\n')
