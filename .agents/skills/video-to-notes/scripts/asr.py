"""Recognize mono 16 kHz PCM in bounded chunks, keeping video-relative times."""
import argparse
import json
import os
import wave
from pathlib import Path

import numpy as np
from faster_whisper import WhisperModel


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('audio', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--language', help='ISO language code (default: detect)')
    parser.add_argument('--model', default='small')
    parser.add_argument('--prompt-file', type=Path, help='UTF-8 topic and vocabulary for each chunk')
    args = parser.parse_args()
    prompt = (args.prompt_file.read_text(encoding='utf-8-sig').strip() or None) if args.prompt_file else None
    model = WhisperModel(args.model, device='cpu', compute_type='int8', cpu_threads=4,
                         local_files_only=os.getenv('HF_HUB_OFFLINE') == '1')
    segments, cuts = [], []
    with wave.open(str(args.audio), 'rb') as wav:
        rate = wav.getframerate()
        if (wav.getnchannels(), wav.getsampwidth(), rate) != (1, 2, 16000):
            parser.error('expected mono PCM16 at 16000 Hz')
        while wav.tell() < wav.getnframes():
            origin = wav.tell()
            samples = np.frombuffer(wav.readframes(360 * rate), dtype='<i2')
            if wav.tell() < wav.getnframes():
                # Prefer a quiet 100 ms window in the last 30 s over cutting a word.
                tail = samples[-30 * rate:].reshape(-1, rate // 10).astype('float32')
                length = len(samples) - tail.size + int(np.argmin((tail * tail).mean(axis=1))) * (rate // 10) + rate // 20
                samples = samples[:length]
                wav.setpos(origin + length)
                cuts.append(wav.tell() / rate)
            offset = origin / rate
            rows, _ = model.transcribe(samples.astype('float32') / 32768, language=args.language,
                                       initial_prompt=prompt, word_timestamps=True, vad_filter=True)
            for row in rows:
                start = max(offset + row.start, segments[-1]['end'] if segments else 0)
                end = min(offset + row.end, wav.tell() / rate)
                if end > start and row.text.strip():
                    segments.append(dict(start=round(start, 3), end=round(end, 3), text=row.text.strip()))
        data = dict(duration_s=wav.getnframes() / rate, cuts_s=cuts, segments=segments)
        if prompt:
            data['initial_prompt'] = prompt
    payload = json.dumps(data, ensure_ascii=False, indent=2)
    if str(args.output) == '-':
        print(payload)
        return
    temp = args.output.with_suffix('.tmp')
    temp.write_text(payload + '\n')
    temp.replace(args.output)


if __name__ == '__main__':
    main()
