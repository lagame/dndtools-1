"""Prepare local Sound WAVs for the preview; originals are never overwritten.

Requires numpy. Pass the already generated fire and sonic WAVs, in that order.
"""
import hashlib
import json
from pathlib import Path
import sys
import wave

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'dndtools/static/audio/forge'


def main():
    if len(sys.argv) != 3:
        raise SystemExit('Usage: python scripts/build_forge_sound_loops.py FIRE.wav SONIC.wav')
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for effect, source in zip(('fire', 'sonic'), map(Path, sys.argv[1:])):
        with wave.open(str(source), 'rb') as w:
            assert w.getframerate() == 48000 and w.getsampwidth() == 2
            samples = np.frombuffer(w.readframes(w.getnframes()), dtype='<i2').reshape(-1, w.getnchannels()).mean(axis=1) / 32768
        # Windowed-sinc low-pass before 2:1 decimation; retain detail below 10 kHz.
        x = np.arange(127) - 63
        kernel = np.sinc(2 * .21 * x) * np.hamming(127); kernel /= kernel.sum()
        samples = np.convolve(samples, kernel, mode='same')[::2]
        rate = 24000; overlap = int(rate * .35)
        fade = .5 - .5 * np.cos(np.linspace(0, np.pi, overlap))
        joined = samples[-overlap:] * (1 - fade) + samples[:overlap] * fade
        samples = np.concatenate((joined, samples[overlap:-overlap]))
        samples -= samples.mean()
        # Softly contain isolated loud cracks instead of turning the whole
        # flame down to accommodate a single transient. Preserve the originals.
        low, high = 0., 64.
        for _ in range(32):
            gain = (low + high) / 2
            shaped = .78 * np.tanh(samples * gain / .78)
            if np.sqrt(np.mean(shaped**2)) < .13: low = gain
            else: high = gain
        samples = .78 * np.tanh(samples * high / .78)
        pcm = np.round(samples * 32767).astype('<i2')
        target = OUT / (effect + '-v1.wav')
        with wave.open(str(target), 'wb') as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate); w.writeframes(pcm.tobytes())
        rows.append({'effect': effect, 'source_sha256': hashlib.sha256(source.read_bytes()).hexdigest(),
                     'asset': target.name, 'sha256': hashlib.sha256(target.read_bytes()).hexdigest(),
                     'seconds': len(samples) / rate, 'bytes': target.stat().st_size,
                     'rms': float(np.sqrt(np.mean(samples**2))), 'peak': float(np.max(np.abs(samples))),
                     'join_difference': float(abs(samples[0] - samples[-1]))})
    manifest = OUT / 'provenance.json'
    previous = json.loads(manifest.read_text(encoding='utf-8')) if manifest.exists() else {'assets': []}
    rebuilt = {row['asset'] for row in rows}
    retained = [row for row in previous['assets'] if row['asset'] not in rebuilt]
    for row in rows:
        row['source'] = 'Sound, original nonmusical sound effect'
        row['processing'] = 'Mono 24 kHz PCM16, anti-alias filter, 350 ms cosine loop crossfade, DC removal, soft peak containment and RMS normalization'
        if any(other['effect'] == row['effect'] for other in retained):
            row['status'] = 'Retired; retained for earlier cached clients and local comparison'
    manifest.write_text(json.dumps({'source': previous.get('source', 'Sound, original nonmusical sound effects'),
        'assets': rows + retained}, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    print(json.dumps(rows))


if __name__ == '__main__':
    main()
