"""Generate an original stereo tone-burst WAV for testing, not a performance."""

import argparse
from pathlib import Path

import numpy as np
from scipy.io import wavfile


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("-o", "--output", type=Path, default=Path("work/demo.wav"))
    args = parser.parse_args()
    sample_rate = 16000
    duration = 4.0
    audio = np.zeros((round(duration * sample_rate), 2), dtype=np.float32)
    for i in range(8):
        hz = 440 * 2 ** (((40 if i % 2 == 0 else 55) - 69) / 12)
        t = np.arange(round(0.35 * sample_rate)) / sample_rate
        envelope = np.minimum(t / 0.008, 1.0) * np.exp(-8 * t)
        envelope *= np.clip((0.35 - t) / 0.02, 0, 1)
        tone = 0.35 * envelope * (
            np.sin(2 * np.pi * hz * t) + 0.2 * np.sin(4 * np.pi * hz * t)
        )
        pan = (1.0, 0.35) if i % 2 == 0 else (0.35, 1.0)
        start = round((0.1 + i * 0.5) * sample_rate)
        audio[start : start + len(t)] += tone[:, None] * np.array(pan)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    wavfile.write(args.output, sample_rate, audio)
    print("Generated synthetic E2/G3 tone bursts:", args.output)


if __name__ == "__main__":
    main()
