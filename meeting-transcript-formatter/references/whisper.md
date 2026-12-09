# Whisper での文字起こし（音声ファイルが来たとき）

方針: **速さより精度**。モデルは `large-v3` を使う（`large-v3-turbo` や `medium` 以下は速いが誤変換が増える。
試しに `tiny` で動かしたら「打牌」が「頂い」、「牌譜」が「配布」になった）。

## 1. 環境を見て、使う実装を決める

`scripts/transcribe.py` が自動で選ぶ。手で確かめるときの目安:

| 環境 | 調べ方 | 実装 |
|---|---|---|
| Apple Silicon の Mac | `sysctl -n hw.optional.arm64` が `1` | mlx-whisper（Metal で速い） |
| NVIDIA GPU のある Linux / Windows | `nvidia-smi` が動く | faster-whisper（CUDA, float16） |
| それ以外（CPU だけ） | 上のどちらでもない | faster-whisper（CPU, int8。遅いが精度は同じ） |

## 2. 入っていなければ入れる

先に、もう入っているか確かめる（入っていれば入れ直さない）:

    python3 -c "import mlx_whisper"      # Mac
    python3 -c "import faster_whisper"   # それ以外

### Apple Silicon の Mac
mlx-whisper は **arm64 版の Python** でしか動かない。`python3 -c "import platform; print(platform.machine())"` が
`x86_64` なら Intel 版（Rosetta）なので、arm64 版で専用の環境を作る（uv が無ければ `brew install uv`）:

    uv venv -p cpython-3.12-macos-aarch64-none ~/whisper-env
    uv pip install -p ~/whisper-env mlx-whisper

ffmpeg も要る（`which ffmpeg` で無ければ `brew install ffmpeg`）。

### NVIDIA GPU / CPU だけ
    python3 -m venv ~/whisper-env
    ~/whisper-env/bin/pip install faster-whisper "av<16"

- `av<16` を付ける理由: 2026-12 時点で、faster-whisper 1.2.1 と最新の PyAV（19.x）の組み合わせは
  `open() got an unexpected keyword argument 'metadata_errors'` で落ちる。15.x なら動いた。
- GPU で動かすには CUDA 12 用の cuBLAS と cuDNN 9 が要る。無ければ
  `~/whisper-env/bin/pip install nvidia-cublas-cu12 "nvidia-cudnn-cu12==9.*"`。
- ffmpeg は要らない（PyAV が音声を読む）。

### モデル
初回の実行時に Hugging Face から自動でダウンロードされる。`large-v3` は約3GB。
ダウンロード前に空き容量を確認する（`df -h ~`）。2回目からはキャッシュ（`~/.cache/huggingface/`）を使う。

## 3. 文字起こしする

    ~/whisper-env/bin/python scripts/transcribe.py 録音.m4a --terms references/terms.md

- `--terms`: 用語辞書の「正しい表記」を Whisper の初期プロンプトに入れる。専門用語の誤変換が減る
  （試験では「センテンスバート」→「Sentence-BERT」、「天鳳」が正しく出た）。
- `--timestamps`: 各行に [時:分:秒] を付ける。後で録音を聞き直す場所を探すのに便利。
- 出力は `録音.whisper.txt`。m4a / mp3 / wav / mp4 などそのまま渡せる。
- 時間の目安: large-v3 は、Apple Silicon や GPU なら1時間の録音で数分〜十数分。CPU だけだと録音の長さ以上かかることがある。
  長くかかるときはバックグラウンドで動かし、終わってから次に進む。

## 4. 結果を確かめてから整形に渡す
- 同じ文が何度も繰り返される、無音部分に「ご視聴ありがとうございました」などが出る、は Whisper の幻覚。
  整形のときに削除せず【聞き取り不能（※Whisperの繰り返し）】として残し、要確認に数える。
- 出力が極端に短い（録音の長さに対して数行しかない）ときは、言語指定・音声の中身を疑って、整形に進まず報告する。

## 動かせないとき
claude.ai の Web 版など、パッケージやモデルをダウンロードできない環境では、無理に別の方法で文字起こししない。
「この環境では Whisper を動かせない」と伝え、上の手順2〜3のコマンドを示して、
利用者に自分の PC で `録音.whisper.txt` を作って貼ってもらう。
