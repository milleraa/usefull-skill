"""Check the transcript timeline and the chain from notes to observed frames."""
import argparse
import json
import re
import shutil
from pathlib import Path
from quotes import quote_errors

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('run', type=Path)
parser.add_argument('--publish', action='store_true', help='copy referenced frames from .tmp into the result')
args = parser.parse_args()
work = args.run / '.tmp'
if not work.is_dir():
    if args.publish:
        parser.error('missing .tmp working directory')
    work = args.run  # Older flat result directory.


def load(name):
    return json.loads((work / name).read_text())


transcript = load('transcript.json')
last_end = 0
segments = transcript['segments']
for segment in segments:
    if not last_end <= segment['start'] < segment['end'] <= transcript['duration_s'] + 0.001:
        parser.error(f"invalid transcript segment: {segment}")
    last_end = segment['end']

frames = {}
intervals = load('frames.json')
errors = list(quote_errors(intervals, segments))
if errors:
    parser.error('\n'.join(errors))
for interval in intervals:
    for frame in interval['frames']:
        frames[frame['path']] = frame['time']

observations = load('observations.json')
for row in observations:
    if row['path'] not in frames or frames[row['path']] != row['time'] or not (work / row['path']).is_file():
        parser.error(f"unverified frame: {row}")

notes = (args.run / 'конспект.md').read_text().strip()
references = set(re.findall(r'\]\((frames/[^)]+)\)', notes))
observed = {row['path'] for row in observations}
if not notes or references - observed or (observed and not references):
    parser.error('empty notes or missing frame evidence')
if work != args.run:
    folder = args.run / 'frames'
    for ref in references:
        if Path(ref).parent != Path('frames') or Path(ref).suffix != '.jpg':
            parser.error(f'invalid frame path: {ref}')
        if args.publish:
            folder.mkdir(exist_ok=True)
            shutil.copy2(work / ref, args.run / ref)
        if not (args.run / ref).is_file():
            parser.error(f'missing published frame: {ref}')
    for extra in folder.glob('*.jpg'):
        ref = extra.relative_to(args.run).as_posix()
        if ref not in references:
            if args.publish and (work / ref).is_file() and extra.read_bytes() == (work / ref).read_bytes():
                extra.unlink()  # A previous selection still retained in the working set.
            else:
                parser.error(f'unreferenced published frame: {ref}')
print(f'OK: {len(segments)} segments, {len(observations)} observations, {len(references)} referenced frames')
