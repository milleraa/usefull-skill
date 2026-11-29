"""Sample a frame plan. Paths and times in frames.json point back to the source."""
import argparse
import hashlib
import io
import json
import subprocess
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageStat
from quotes import quote_errors


def contact_sheets(run, manifest):
    folder = run / 'sheets'
    folder.mkdir(exist_ok=True)
    index = {}
    for group, item in enumerate(manifest, 1):
        frames = item['frames']
        if not frames:
            continue
        cols = min(4, len(frames))
        sheet = Image.new('RGB', (320 * cols, 204 * ((len(frames) + cols - 1) // cols)))
        draw = ImageDraw.Draw(sheet)
        for i, frame in enumerate(frames):
            key = f'{group:02}.{i + 1:02}'
            index[key] = frame
            x, y = i % cols * 320, i // cols * 204
            with Image.open(run / frame['path']) as image:
                image.thumbnail((320, 180))
                sheet.paste(image, (x, y))
            draw.text((x + 4, y + 182), f"{key}   {frame['time']:.3f}s", fill='white')
        sheet.save(folder / f'episode-{group:02}.jpg')
    (folder / 'index.json').write_text(json.dumps(index, indent=2) + '\n')

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('run', type=Path)
parser.add_argument('--sheets-only', action='store_true', help='build contact sheets from existing frames.json without FFmpeg')
args = parser.parse_args()
run = args.run
if args.sheets_only:
    contact_sheets(run, json.loads((run / 'frames.json').read_text()))
    raise SystemExit(0)
source = json.loads((run / 'source.json').read_text())
video = Path(source['video'])
stat = video.stat()
if (stat.st_size, stat.st_mtime_ns) != (source['size'], source['mtime_ns']):
    parser.error('source changed since transcription')
plan = json.loads((run / 'frame-plan.json').read_text())
segments = json.loads((run / 'transcript.json').read_text())['segments']
errors = list(quote_errors(plan, segments))
if errors:
    parser.error('\n'.join(errors))
folder = run / 'frames'
folder.mkdir(exist_ok=True)
manifest = []
for item in plan:
    start, end = item['start'], item['end']
    if not (0 <= start < end <= source['duration'] and item['question'] and item['quote']):
        parser.error(f'invalid interval or missing question/quote: {item}')
    kept, previews = [], []
    # Prefer interior frames when an illustration remains static across the interval.
    times = [(start + end) / 2, start, end, start - 1, end + 1]
    focus = item.get('focus')
    if focus is not None:
        lo, hi = focus
        if not 0 <= lo < hi <= source['duration']:
            parser.error(f'invalid focus window: {focus}')
        # Bound the work; allow a narrower second pass for rapid transitions.
        steps = min(16, max(1, int((hi - lo) * 2)))
        times.extend(lo + (hi - lo) * i / steps for i in range(steps + 1))
    for t in dict.fromkeys(times):
        t = round(max(0, min(t, source['duration'] - 0.1)), 3)
        data = subprocess.check_output(['ffmpeg', '-v', 'error', '-nostdin', '-ss', str(t),
                                        '-threads', '2', '-i', str(video), '-map', f"0:{source['video_stream']}",
                                        '-frames:v', '1', '-vf', 'scale=min(1920\\,iw):-2',
                                        '-q:v', '2', '-f', 'image2pipe', '-vcodec', 'mjpeg', '-'])
        if not data:  # Seek past the final video frame in a file with an audio tail.
            continue
        with Image.open(io.BytesIO(data)) as image:
            preview = image.convert('RGB').resize((160, 90))
        # In focus mode even one newly legible cell may be the important change.
        if focus is None and any(max(ImageStat.Stat(ImageChops.difference(preview, prev)).mean) < 1.5 for prev in previews):
            continue
        previews.append(preview)
        name = folder / f'{t:.3f}-{hashlib.sha256(data).hexdigest()[:8]}.jpg'
        name.write_bytes(data)
        kept.append(dict(time=t, path=str(name.relative_to(run))))
    manifest.append(dict(**item, frames=sorted(kept, key=lambda f: f['time'])))
temp = run / 'frames.json.tmp'
temp.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + '\n')
temp.replace(run / 'frames.json')
contact_sheets(run, manifest)
