"""Transcribe prepared PCM audio via OpenRouter, or check key presence offline."""
import argparse
import hashlib
import io
import json
import os
import tempfile
import wave
from pathlib import Path

MODEL = 'openai/whisper-large-v3'
URL = 'https://openrouter.ai/api/v1/audio/transcriptions'


def save_json(path, data):
    with tempfile.NamedTemporaryFile('w', dir=path.parent, encoding='utf-8', delete=False) as tmp:
        json.dump(data, tmp, ensure_ascii=False, indent=2)
    Path(tmp.name).replace(path)


def transcribe(audio, key, language, prompt, cache=None):
    import requests

    fields = {'model': MODEL, 'response_format': 'verbose_json',
              'timestamp_granularities[]': 'segment', 'language': language, 'prompt': prompt}
    segments, cuts = [], []
    if cache is not None:
        cache.mkdir(exist_ok=True)
    params = json.dumps(fields, sort_keys=True).encode()
    with wave.open(str(audio)) as wav:
        rate = wav.getframerate()
        if (wav.getnchannels(), wav.getsampwidth(), rate) != (1, 2, 16000):
            raise ValueError('expected prepared mono PCM16 at 16000 Hz')
        duration = wav.getnframes() / rate
        while wav.tell() < wav.getnframes():
            offset = wav.tell() / rate
            if offset:
                cuts.append(offset)
            buf = io.BytesIO()
            with wave.open(buf, 'wb') as chunk:
                chunk.setparams(wav.getparams())
                chunk.writeframes(wav.readframes(360 * rate))
            digest = hashlib.sha256(params)
            digest.update(buf.getbuffer())
            checkpoint = cache / f'{int(offset)}-{digest.hexdigest()}.json' if cache is not None else None
            cached = checkpoint is not None and checkpoint.exists()
            if cached:
                payload = json.loads(checkpoint.read_text(encoding='utf-8'))
            else:
                try:
                    response = requests.post(URL, headers={'Authorization': 'Bearer ' + key},
                                             data=fields, files={'file': ('audio.wav', buf.getvalue(), 'audio/wav')},
                                             allow_redirects=False, timeout=(15, 300))
                except requests.RequestException:
                    raise SystemExit(f'Network error at {offset:g}s; rerun the same command to resume.') from None
                if response.status_code != 200:
                    raise SystemExit(f'OpenRouter HTTP {response.status_code} at {offset:g}s; no automatic retry.')
                payload = response.json()
            rows = payload.get('segments')
            if not isinstance(rows, list) or (not rows and payload.get('text', '').strip()):
                raise ValueError(f'missing timestamped segments at {offset:g}s')
            for row in rows:
                start = round(max(offset + float(row['start']), segments[-1]['end'] if segments else offset), 3)
                end = round(min(offset + float(row['end']), wav.tell() / rate), 3)
                text = row['text'].strip()
                if text and end <= start:
                    raise ValueError(f'invalid segment at {offset:g}s')
                if text:
                    segments.append(dict(start=start, end=end, text=text))
            if checkpoint is not None and not cached:
                save_json(checkpoint, {'segments': rows})
    result = dict(duration_s=duration, cuts_s=cuts, segments=segments, model=MODEL, backend='openrouter')
    if prompt:
        result['initial_prompt'] = prompt
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check-key', action='store_true')
    parser.add_argument('audio', type=Path, nargs='?')
    parser.add_argument('output', type=Path, nargs='?')
    parser.add_argument('--language')
    parser.add_argument('--prompt-file', type=Path)
    args = parser.parse_args()
    key = os.environ.get('OPENROUTER_API_KEY', '').strip()
    if not key:
        raise SystemExit('OPENROUTER_API_KEY: missing')
    if args.check_key:
        print('OPENROUTER_API_KEY: present (not validated)')
        return
    if not args.audio or not args.output:
        parser.error('audio and output are required')
    prompt = args.prompt_file.read_text(encoding='utf-8-sig').strip() if args.prompt_file else None
    result = transcribe(args.audio, key, args.language, prompt, args.output.parent / 'asr-chunks')
    save_json(args.output, result)


if __name__ == '__main__':
    main()
