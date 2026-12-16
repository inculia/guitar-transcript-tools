"""Run from anywhere with Python, NumPy and SciPy. Uses no external recording."""

import csv
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import numpy as np
from scipy.io import wavfile
from analyze import label, midi


class TestGuitarAnalysis(unittest.TestCase):
    def inspect_wav(self, signal):
        with tempfile.TemporaryDirectory() as folder:
            f = Path(folder)
            wavfile.write(f / "test.wav", 16000, signal.astype(np.float32))
            subprocess.run(
                [
                    sys.executable,
                    str(Path(__file__).with_name("analyze.py")),
                    str(f / "test.wav"),
                    "-o",
                    str(f),
                    "--bpm",
                    "120",
                    "--beats",
                    "3",
                    "--window-ms",
                    "220",
                    "--notes",
                    "B2",
                    "A1",
                    "--tuning",
                    "D2,A2,D3,G3,B3,E4",
                ],
                check=True,
                capture_output=True,
            )
            output = {}
            for file in f.glob("*.csv"):
                with file.open(encoding="utf-8-sig") as inf:
                    output[file.stem] = list(csv.DictReader(inf))
            return output

    def test_pitch(self):
        self.assertEqual(midi("B1"), 35)
        self.assertEqual(midi("B2") - midi("E2"), 7)
        self.assertEqual(midi("B2") - midi("B1"), 12)
        self.assertEqual(midi("Db4"), midi("C#4"))
        for i in range(128):
            self.assertEqual(midi(label(i)), i)

    def test_stereo(self):
        t = np.arange(32000) / 16000
        a = 0.5 * np.sin(2 * np.pi * 55 * t)
        b = 0.18 * np.sin(2 * np.pi * 123.47 * t)
        rows = self.inspect_wav(np.column_stack([a + b, -a]))
        self.assertEqual(
            set(rows), {"peaks", "attacks", "periods", "harmonics", "positions"}
        )
        pos = [
            (r["tuning"], r["note"], int(r["string"]), int(r["fret"]))
            for r in rows["positions"]
        ]
        self.assertIn(("7-drop-A", "A1", 7, 0), pos)
        self.assertIn(("7-standard", "B2", 7, 12), pos)
        self.assertIn(("6-standard", "B2", 6, 7), pos)
        self.assertIn(("custom", "B2", 6, 9), pos)
        self.assertFalse(
            any(t == "7-standard" and note == "A1" for t, note, _, _ in pos)
        )
        low = next(
            r
            for r in rows["harmonics"]
            if r["test_note"] == "A1" and r["harmonic"] == "1"
        )
        self.assertAlmostEqual(float(low["hz"]), 55, delta=0.1)
        self.assertAlmostEqual(abs(float(low["R_minus_L_deg"])), 180, delta=1)
        self.assertTrue(
            any(
                r["nearest_note"] == "B2" and float(r["L_minus_R_db"]) > 15
                for r in rows["peaks"]
            )
        )
        self.assertTrue(
            any(
                r["bar"] == "2" and r["beat"] == "1" and r["subdivision"] == "1"
                for r in rows["peaks"]
            )
        )

    def test_mono_and_silence(self):
        t = np.arange(16000) / 16000
        mono = self.inspect_wav(0.3 * np.sin(2 * np.pi * 440 * t))
        self.assertEqual(mono["peaks"][0]["nearest_note"], "A4")
        self.assertEqual(mono["peaks"][0]["L_minus_R_db"], "")
        silence = self.inspect_wav(np.zeros_like(t))
        for k in ["peaks", "periods", "attacks"]:
            self.assertEqual(silence[k], [])


if __name__ == "__main__":
    unittest.main()
