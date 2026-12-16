# Guitar Transcript Tools

**ギターの耳コピを根拠に基づいて進めるためのAIエージェント向けスキルと解析CLIです。**

[English](README.md) · [スキル](.agents/skills/guitar-transcription/SKILL.md) · [解析ガイド](.agents/skills/guitar-transcription/references/analysis.md)

ギターステムのピッチ、アタック、周期、倍音、左右の音量差・位相差を調べ、調弦ごとの弦とフレット候補を出力します。音楽的な判断や運指の検討を補助するもので、自動で完成したTAB譜を出すソフトではありません。

## 導入

Python 3.10以上、NumPy、SciPyが必要です。音声変換や試聴にはFFmpegも利用できます（任意）。

```sh
git clone https://github.com/inculia/guitar-transcript-tools.git
cd guitar-transcript-tools
python -m pip install -r requirements.txt
```

必要に応じて、Pythonの仮想環境を作成・有効化してから依存関係を入れてください。

モノラルまたはステレオのWAV（8 kHz以上）を指定して解析します。

```sh
python .agents/skills/guitar-transcription/scripts/analyze.py guitar.wav --start 0 --end 30 -o work/rough
```

MP3などはあらかじめ手元でWAVへ変換してください。

```sh
ffmpeg -i input.mp3 guitar.wav
```

### 音源なしで試す

著作物や実演音源を使わず、合成したE2・G3の信号で動作を確認できます。

```sh
python examples/generate_demo.py -o work/demo.wav
python .agents/skills/guitar-transcription/scripts/analyze.py work/demo.wav --bpm 120 --beats 4 --split 2 --notes E2 G3 -o work/demo-analysis
```

### 出力

| CSV | 内容 |
| --- | --- |
| `attacks.csv` | アタック候補とグリッドからのずれ |
| `periods.csv` | 周期・テンポの候補 |
| `peaks.csv` | 周波数・推定音名・音量・左右差・位相差 |
| `harmonics.csv` | 指定音の倍音候補 |
| `positions.csv` | 指定音の調弦別の弦・フレット候補 |

出力先にある同名の5ファイルは上書きします。倍音とフレットの候補は `--notes` で対象音を指定します。

テンポと調弦を仮定した検証もできます。

```sh
python .agents/skills/guitar-transcription/scripts/analyze.py guitar.wav --start 0 --end 10 --bpm 120 --beats 4 --split 4 --notes E2 G3 B3 --tuning D2,A2,D3,G3,B3,E4 -o work/detail
```

数値は説明用です。対象音源ごとに適切なテンポやグリッドを選んでください。追加オプションは `--help` で確認できます。

## AIエージェントから利用

対応するエージェントで本リポジトリを開くか、`.agents/skills/guitar-transcription/` をスキルの配置先にコピーします。認識方法はエージェントごとに異なります。直接 SKILL.md を指定する方法でも利用できます。

依頼例：

> $guitar-transcription を使って、添付したギターの音源から最初のリフを採譜してください。音源基準の秒数、パート分け、調弦、運指、確信度を示し、試聴できる場合は再現音と原音を照合してください。

## テスト

```sh
python .agents/skills/guitar-transcription/scripts/test_analyze.py
```

テストは合成信号だけを使い、音高・モノラル・無音・ステレオ位相・運指候補を確認します。

## 制限事項とプライバシー

本ツールは音源分離、完成TAB譜の生成、録音本数や拍子の確定を自動で行うものではありません。解析結果は候補です。耳での確認と演奏上の判断が必要です。

解析CLI自体は音源を外部送信せず、数値・テキストのCSVだけを出力します。AIサービスに音源をアップロードする場合は、そのサービス側の取扱いを確認してください。公開リポジトリに原音、生成音、楽譜や個別楽曲の解析結果を入れないようにしてください。

## ライセンス

[MIT](LICENSE)
