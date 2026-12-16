# Guitar Transcription Toolkit

ギター音源の耳コピに使うAIエージェント向けスキルと、汎用の音響解析CLIです。対象楽曲・録音・採譜結果は同梱していません。

## AIエージェントで利用

展開先の `.agents/skills/guitar-transcription/` をスキルとして利用します。既存プロジェクトへコピーする場合はフォルダ全体をコピーしてください。

依頼例：

> $guitar-transcription を使って、添付したギターの音源から最初のリフを採譜してください。音源基準の秒数、パート分け、調弦、運指、確信度を示し、再現音で照合してください。

- [スキル](.agents/skills/guitar-transcription/SKILL.md)
- [解析ガイド](.agents/skills/guitar-transcription/references/analysis.md)

## CLIの使い方

Python 3.10以上、NumPy、SciPyが必要です。補助的な変換・試聴にはFFmpegを利用できます。

```bash
python -m pip install -r requirements.txt
python .agents/skills/guitar-transcription/scripts/analyze.py guitar.wav --start 0 --end 30 -o work/rough
```

入力はモノラルまたはステレオのWAVファイル（8 kHz以上）です。MP3等は必要に応じて手元でWAVへ変換してください。

```bash
ffmpeg -i input.mp3 guitar.wav
```

任意の音高・テンポ・調弦を仮定した検証もできます。

```bash
python .agents/skills/guitar-transcription/scripts/analyze.py guitar.wav --start 0 --end 10 --bpm 120 --beats 4 --split 4 --notes E2 G3 B3 --tuning D2,A2,D3,G3,B3,E4 -o work/detail
```

テンポ等の数値は説明用の仮定です。対象音源に応じて調整してください。

### 出力

- `attacks.csv` — アタック候補とグリッドからのずれ
- `periods.csv` — 周期・テンポ候補
- `peaks.csv` — 周波数・推定音名・音量・左右差・位相差
- `harmonics.csv` — 指定音の倍音候補
- `positions.csv` — 指定音の調弦別の弦・フレット候補

解析ツールは候補や数値を出力するもので、音符、パート、拍子、運指を自動で確定するものではありません。原音との聴き比べが必要です。楽曲別の譜面生成・練習用音源合成・プレーヤー実装は含めていません。

## テスト

```bash
python .agents/skills/guitar-transcription/scripts/test_analyze.py
```

合成信号を使うため、原音は不要です。

## 出典と変更点

`akio9/guitar-demo` の main ブランチから汎用スキルと解析CLI・テストを抽出。解析ガイド内の楽曲固有の数値を汎用の例に置換し、このREADMEと依存関係リストを追加しました。解析コードとテストは元のままです。
