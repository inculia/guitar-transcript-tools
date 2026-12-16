"""Inspect a guitar stem without guessing parts, fret numbers, or meter automatically.
Write only numeric/text CSV evidence, never an audio clip.
"""

from __future__ import annotations

import argparse
import csv
import math
import re
from pathlib import Path

import numpy as np
from scipy import signal
from scipy.io import wavfile
from scipy.ndimage import gaussian_filter1d

NAMES = "C C# D D# E F F# G G# A A# B".split()
TUNINGS = {
    "6-standard": (40, 45, 50, 55, 59, 64),
    "7-standard": (35, 40, 45, 50, 55, 59, 64),
    "6-lowered-G": (40, 45, 50, 54, 59, 64),
    "7-drop-A": (33, 40, 45, 50, 55, 59, 64),
}


def midi(label):
    match = re.fullmatch(r"([A-Ga-g])([#b]?)(-?\d+)", label)
    if not match:
        raise ValueError(f"Use scientific pitch, e.g. B2 or C#4: {label}")
    name, alter, octave = match.groups()
    result = (
        (int(octave) + 1) * 12
        + NAMES.index(name.upper())
        + {"b": -1, "": 0, "#": 1}[alter]
    )
    if not 0 <= result <= 127:
        raise ValueError(f"Pitch out of MIDI range: {label}")
    return result


def label(note):
    return NAMES[note % 12] + str(note // 12 - 1)


def db(value):
    return 20 * np.log10(np.maximum(np.abs(value), 1e-10))


def frames(path, start, end):
    try:
        sr, data = wavfile.read(str(path), mmap=True)
    except ValueError:
        sr, data = wavfile.read(str(path))
    if data.ndim == 1:
        data = data[:, None]
    if data.shape[1] not in (1, 2):
        raise ValueError("Expected a mono or stereo WAV")
    if sr < 8000:
        raise ValueError("Use a sample rate of 8000 Hz or higher")
    end = min(len(data) / sr, end if end is not None else start + 30)
    if start < 0 or end - start < 0.1:
        raise ValueError("Check --start and --end. Select at least 0.1 s.")
    raw = data[round(sr * start) : round(sr * end)]
    x = raw.astype("float32")
    if np.issubdtype(raw.dtype, np.integer):
        scale = float(2 ** (raw.dtype.itemsize * 8 - 1))
        if np.issubdtype(raw.dtype, np.unsignedinteger):
            x -= scale
        x /= scale
    if not np.isfinite(x).all():
        raise ValueError("Invalid sample values")
    return sr, x, end


def attacks(sr, x):
    # Maximise sensitivity to the pick without cancelling anti-phase notes.
    size = round(sr * 0.027)
    hop = round(sr * 0.0025)
    f, t, z = signal.stft(x.T, sr, nperseg=size, noverlap=size - hop)
    a = np.linalg.norm(z[:, (f >= 500) & (f <= 12000), :], axis=0)
    a = np.log1p(5000 * a)
    lag = round(0.014 * sr / hop)
    flux = np.maximum(0, a[:, lag:] - a[:, :-lag]).mean(axis=0)
    flux = gaussian_filter1d(flux, 0.004 * sr / hop)
    rel = t[lag:] - lag * hop / sr / 2
    thresh = max(0.003, 0.055 * np.max(flux))
    peaks = signal.find_peaks(
        flux, prominence=thresh, distance=round(0.039 * sr / hop)
    )[0]
    pulse = flux - flux.mean()
    r = signal.correlate(pulse, pulse)[len(pulse) - 1 :]
    r /= max(1.0e-12, r[0])
    ip = signal.find_peaks(r, prominence=0.015)[0]
    ip = sorted(
        (i for i in ip if 0.07 <= i * hop / sr <= min(2.5, len(x) / sr * 0.65)),
        key=lambda i: -r[i],
    )
    return [(round(float(rel[i]), 5), round(float(flux[i]), 5)) for i in peaks], [
        (round(i * hop / sr, 6), round(60 * sr / (i * hop), 2), round(float(r[i]), 5))
        for i in ip[:18]
    ]


def spectrum(sr, chunk):
    win = np.hanning(len(chunk))
    nfft = max(16384, 1 << (2 * len(chunk) - 1).bit_length())
    z = 2 * np.fft.rfft(chunk * win[:, None], n=nfft, axis=0) / max(win.sum(), 1.0e-12)
    mag = np.linalg.norm(z, axis=1) / math.sqrt(z.shape[1])
    return np.fft.rfftfreq(nfft, 1 / sr), z, db(mag)


def peak(freq, z, mag, k, a4):
    # Parabolic interpolation improves a lone peak estimate, but cannot separate
    # two close notes beyond the resolution of the selected time window.
    y0, y1, y2 = mag[k - 1 : k + 2]
    den = y0 + y2 - 2 * y1
    frac = 0.5 * (y0 - y2) / den if abs(den) > 1.0e-8 else 0.0
    hz = freq[k] + freq[1] * np.clip(frac, -0.5, 0.5)
    pitch = 69 + 12 * np.log2(hz / a4)
    closest = int(round(pitch))
    row = [
        round(float(hz), 2),
        label(closest),
        round(float(pitch - closest) * 100, 1),
        round(float(y1), 1),
    ]
    if z.shape[1] == 2:
        l, r = z[k]
        row += [
            round(float(db(l) - db(r)), 1),
            round(float(np.angle(r * np.conj(l), deg=True)), 1),
        ]
    else:
        row += ["", ""]
    return row


def write(path, cols, rows):
    with path.open("w", encoding="utf-8-sig", newline="") as fp:
        out = csv.writer(fp)
        out.writerow(cols.split())
        out.writerows(rows)


def inspect(args):
    sr, x, end = frames(args.file, args.start, args.end)
    notes = [midi(n) for n in args.notes]
    tunings = TUNINGS.copy()
    if args.tuning:
        tunings["custom"] = tuple(midi(n) for n in args.tuning.split(","))
    out = args.output
    out.mkdir(exist_ok=True, parents=True)
    # Build a *listening* grid. A periodicity peak alone cannot determine the meter.
    attacks0, periods = attacks(sr, x)
    interval = 60 / args.bpm / args.split if args.bpm else args.hop
    attacks0 = [
        (
            round(args.start + t, 5),
            power,
            round(1000 * (t - round(t / interval) * interval), 1) if args.bpm else "",
        )
        for t, power in attacks0
    ]
    write(out / "attacks.csv", "time_s flux nearest_grid_offset_ms", attacks0)
    write(out / "periods.csv", "lag_s pulses_per_minute correlation", periods)
    headers = "hz nearest_note cents level_dbfs L_minus_R_db R_minus_L_deg"
    grid = []
    harm = []
    for i, gridtime in enumerate(np.arange(args.start, end - 1.0e-6, interval)):
        center = gridtime + interval * 0.46
        if center >= end:
            break
        time = round((center - args.start) * sr)
        half = round(sr * args.window_ms / 2000)
        chunk = x[max(0, time - half) : time + half]
        if len(chunk) < max(64, sr * 0.015):
            continue
        freq, z, mg = spectrum(sr, chunk)
        pk = signal.find_peaks(mg, prominence=3, height=args.floor)[0]
        primary = [k for k in pk if args.low <= freq[k] < args.high]
        beatpos = ["", "", ""]
        if args.bpm:
            beatpos = [
                1 + i // (args.beats * args.split),
                1 + (i // args.split) % args.beats,
                1 + i % args.split,
            ]
        prefix = [round(float(gridtime), 5), round(float(center), 5), *beatpos]
        for k in sorted(primary, key=lambda k: -mg[k])[: args.top]:
            grid.append([*prefix, *peak(freq, z, mg, k, args.a4)])
        for note in notes:
            fundamental = args.a4 * 2 ** ((note - 69) / 12)
            for number in range(1, args.harmonics + 1):
                target = fundamental * number
                if target >= sr / 2:
                    break
                tol = max(0.57 * sr / len(chunk), target * 0.012)
                options = [k for k in pk if abs(freq[k] - target) <= tol]
                match = (
                    peak(freq, z, mg, max(options, key=lambda k: mg[k]), args.a4)
                    if options
                    else [""] * 6
                )
                harm.append(
                    [
                        *prefix,
                        label(note),
                        number,
                        round(target, 2),
                        round(tol, 2),
                        *match,
                    ]
                )
    timing = "grid_s center_s bar beat subdivision "
    write(out / "peaks.csv", timing + headers, grid)
    write(
        out / "harmonics.csv",
        timing + "test_note harmonic expected_hz tolerance_hz " + headers,
        harm,
    )
    rows = []
    for key, opens in tunings.items():
        for note in notes:
            for i, base in enumerate(reversed(opens), 1):
                if 0 <= note - base <= args.frets:
                    rows.append([key, label(note), i, note - base, label(base)])
    write(out / "positions.csv", "tuning note string fret open_pitch", rows)
    print(
        f"{sr} Hz, {x.shape[1]} ch, {args.start:.3f}–{end:.3f} s. {len(attacks0)} attack candidates, {len(grid)} observed peaks in {out}"
    )
    print(
        "Strong lags (seconds):",
        ", ".join(f"{t:.4f}" for t, _, _ in periods[:5]) or "none",
    )


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("file", type=Path)
    ap.add_argument(
        "-o",
        "--output",
        type=Path,
        required=True,
        help="Private output directory. Its five CSV files will be replaced.",
    )
    ap.add_argument("--start", type=float, default=0.0)
    ap.add_argument(
        "--end", type=float, help="Default: 30 seconds from start, clipped at EOF"
    )
    ap.add_argument("--bpm", type=float, help="Quarter-note BPM for a proposed grid")
    ap.add_argument("--beats", type=int, default=4, help="Quarter notes per measure")
    ap.add_argument(
        "--split",
        type=int,
        default=2,
        help="Grid cells per quarter note, e.g. 6 for 16th triplets",
    )
    ap.add_argument("--window-ms", type=float, default=130)
    ap.add_argument(
        "--hop", type=float, default=0.1, help="Step in seconds when no BPM is supplied"
    )
    ap.add_argument("--a4", type=float, default=440)
    ap.add_argument("--low", type=float, default=35)
    ap.add_argument("--high", type=float, default=1400)
    ap.add_argument("--floor", type=float, default=-60)
    ap.add_argument("--top", type=int, default=12)
    ap.add_argument(
        "--notes", nargs="+", default=[], help="Test scientific pitches, e.g. B2 C#4"
    )
    ap.add_argument("--harmonics", type=int, default=6)
    ap.add_argument("--frets", type=int, default=24)
    ap.add_argument(
        "--tuning",
        help="Additional pitches low to high, comma separated, e.g. D2,A2,D3,G3,B3,E4",
    )
    args = ap.parse_args()
    if (args.bpm is not None and not 1 <= args.bpm <= 600) or not (
        1 <= args.split <= 24 and 1 <= args.beats <= 32
    ):
        ap.error("Check tempo, beats and subdivisions")
    if not (
        15 <= args.window_ms <= 2000
        and 0.003 <= args.hop <= 5
        and args.top >= 1
        and args.a4 > 0
        and 0 < args.low < args.high
    ):
        ap.error("Check window / hop / frequency options")
    try:
        inspect(args)
    except (ValueError, OSError) as err:
        ap.error(str(err))


if __name__ == "__main__":
    main()
