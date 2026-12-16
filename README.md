# Guitar Transcript Tools

**Evidence-based guitar transcription for AI agents and musicians.**

An agent skill and a lightweight Python CLI that help you transcribe guitar stems, compare tunings and find playable fret positions. The analyzer turns an audio clip into inspectable CSV evidence instead of claiming to produce a finished tab automatically.

[日本語](README.ja.md) · [Agent skill](.agents/skills/guitar-transcription/SKILL.md) · [Analysis guide (Japanese)](.agents/skills/guitar-transcription/references/analysis.md)

## What it does

- Finds attack candidates and rhythmic periodicity to help establish a tempo and grid.
- Estimates spectral peaks, scientific pitch names, cents, levels, stereo balance and phase.
- Checks candidate fundamentals and harmonics to help distinguish notes from overtones.
- Lists string/fret positions for standard 6- and 7-string guitars, alternate tunings and custom tunings.
- Provides an agent workflow for listening, separating musical parts conceptually, checking fingerings and validating a transcription.

The analyzer runs locally. It does **not** upload audio, bundle a recording, separate a full mix into stems, automatically determine the exact notes or generate a finished Guitar Pro/PDF tab. Use the results alongside listening and musical judgment.

## Quick start

Requires Python 3.10+ and NumPy/SciPy. FFmpeg is optional for converting audio and slow playback.

```sh
git clone https://github.com/inculia/guitar-transcript-tools.git
cd guitar-transcript-tools
python -m pip install -r requirements.txt
```

For isolation, create and activate a Python virtual environment before installing dependencies.

Analyze a mono or stereo WAV (at least 8 kHz):

```sh
python .agents/skills/guitar-transcription/scripts/analyze.py guitar.wav --start 0 --end 30 -o work/rough
```

If the recording is in another format, convert it locally first, for example:

```sh
ffmpeg -i input.mp3 guitar.wav
```

### Try without a recording

Generate an original, synthetic test signal and analyze it; no song or sample is required:

```sh
python examples/generate_demo.py -o work/demo.wav
python .agents/skills/guitar-transcription/scripts/analyze.py work/demo.wav --bpm 120 --beats 4 --split 2 --notes E2 G3 -o work/demo-analysis
```

The demo contains alternating E2 and G3 tone bursts, not a guitar performance. The script creates it on your computer and has no external inputs.

## Output

| CSV | Contents |
| --- | --- |
| `attacks.csv` | Attack times, flux and distance from the proposed grid |
| `periods.csv` | Candidate periods and pulse rates |
| `peaks.csv` | Frequency, nearest pitch, cents, level, stereo balance and phase |
| `harmonics.csv` | Matches for the harmonics of pitches specified with `--notes` |
| `positions.csv` | Possible string/fret positions for the specified pitches and tunings |

All five CSVs are written to the output directory; existing CSVs with those names are replaced. Results for harmonic and fret-position checks are populated when you specify pitches with `--notes`.

To test a proposed grid and add a custom tuning (low string to high string):

```sh
python .agents/skills/guitar-transcription/scripts/analyze.py guitar.wav --start 0 --end 10 --bpm 120 --beats 4 --split 4 --notes E2 G3 B3 --tuning D2,A2,D3,G3,B3,E4 -o work/detail
```

120 BPM and 4/4 are illustrative assumptions. Choose a grid that fits your own recording, and use `--help` for the other options. Phase, pitch and tempo candidates are evidence, not definitive assignments to individual instruments.

## Use with an AI coding agent

In a compatible agent environment, open this repository or copy the entire `.agents/skills/guitar-transcription/` directory into the agent's skill location. The exact discovery mechanism depends on the agent; you can also point it directly to the SKILL.md file.

Example prompt:

> Use the guitar-transcription skill to transcribe the first riff from my attached guitar stem. Record source timestamps, separate the musical parts where possible, compare standard 6-string and alternative tunings, document uncertainty, and validate against the source when audio listening is available.

The bundled skill and detailed analysis guide are currently written in Japanese. The CLI, this README and its command examples are available in English.

## Tests

```sh
python .agents/skills/guitar-transcription/scripts/test_analyze.py
```

Tests use synthetic signals only, including mono, silence, stereo phase cancellation and fingering candidates.

## Privacy and sharing

Only analyze recordings you're authorized to use. The analyzer itself writes numeric/text evidence and never creates an audio excerpt or makes a network request. If you use it through an AI service, its handling of uploaded audio depends on that service. Keep original audio, generated WAVs, score data and private analysis output out of public commits.

## License

[MIT](LICENSE)
