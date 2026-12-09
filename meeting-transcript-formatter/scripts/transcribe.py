#!/usr/bin/env python3
"""Whisper で音声ファイルを文字起こしする（速さより精度を優先）。

環境を見て使う実装を自動で選ぶ。
  - Apple Silicon の Mac        : mlx-whisper（GPU/Metal）
  - NVIDIA GPU がある            : faster-whisper（CUDA, float16）
  - それ以外（CPU のみ）          : faster-whisper（CPU, int8）
モデルの既定は large-v3（最も精度が高い。turbo は速いが精度が少し落ちるので使わない）。

使い方:
  python3 transcribe.py 録音.m4a
  python3 transcribe.py 録音.m4a --terms ../references/terms.md --timestamps
出力: 音声と同じ場所に <名前>.whisper.txt（--out で変更可）
"""
import argparse
import platform
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path


def has_nvidia_gpu() -> bool:
    if not shutil.which("nvidia-smi"):
        return False
    return subprocess.run(["nvidia-smi"], capture_output=True).returncode == 0


def is_apple_silicon_hw() -> bool:
    """Python が Intel 版（Rosetta）で動いていても、Mac 本体が Apple Silicon なら True。"""
    if sys.platform != "darwin":
        return False
    r = subprocess.run(["sysctl", "-n", "hw.optional.arm64"], capture_output=True, text=True)
    return r.stdout.strip() == "1"


def pick_backend() -> str:
    if is_apple_silicon_hw():
        if platform.machine() != "arm64":
            sys.exit(
                "この Mac は Apple Silicon ですが、Python が Intel 版（Rosetta）で動いています。\n"
                "mlx-whisper は arm64 版の Python でしか動きません。例:\n"
                "  uv venv -p cpython-3.12-macos-aarch64-none ~/whisper-env\n"
                "  uv pip install -p ~/whisper-env mlx-whisper\n"
                "  ~/whisper-env/bin/python transcribe.py 録音.m4a\n"
                "（遅くてもよければ --backend faster-cpu で CPU 版も使える）"
            )
        return "mlx"
    if has_nvidia_gpu():
        return "faster-cuda"
    return "faster-cpu"


def prompt_from_terms(path: Path) -> str:
    """terms.md の表の1列目（正しい表記）を並べて、Whisper の初期プロンプトにする。"""
    words = []
    for line in path.read_text(encoding="utf-8").splitlines():
        m = re.match(r"^\|\s*([^|]+?)\s*\|", line)
        if not m:
            continue
        w = m.group(1)
        if w in ("正しい表記",) or set(w) <= set("-: "):
            continue
        words.append(w)
    return "研究室の進捗ミーティング。" + "、".join(words) + "。" if words else ""


def fmt_ts(sec: float) -> str:
    sec = int(sec)
    return f"{sec // 3600:02d}:{sec % 3600 // 60:02d}:{sec % 60:02d}"


def run_mlx(audio, model, language, prompt):
    import mlx_whisper  # pip install mlx-whisper（ffmpeg が必要）

    repo = model if "/" in model else f"mlx-community/whisper-{model}-mlx"
    result = mlx_whisper.transcribe(
        str(audio),
        path_or_hf_repo=repo,
        language=language,
        initial_prompt=prompt or None,
        verbose=False,
    )
    return [(s["start"], s["end"], s["text"].strip()) for s in result["segments"]]


def run_faster(audio, model, language, prompt, device):
    from faster_whisper import WhisperModel  # pip install faster-whisper（ffmpeg 不要）

    compute = "float16" if device == "cuda" else "int8"
    m = WhisperModel(model, device=device, compute_type=compute)
    segments, _ = m.transcribe(
        str(audio),
        language=language,
        beam_size=5,
        initial_prompt=prompt or None,
        vad_filter=True,
    )
    return [(s.start, s.end, s.text.strip()) for s in segments]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("audio", type=Path)
    ap.add_argument("--model", default="large-v3", help="既定 large-v3（精度優先）")
    ap.add_argument("--language", default="ja")
    ap.add_argument("--backend", choices=["auto", "mlx", "faster-cuda", "faster-cpu"], default="auto")
    ap.add_argument("--terms", type=Path, help="terms.md。専門用語を初期プロンプトに入れて誤変換を減らす")
    ap.add_argument("--timestamps", action="store_true", help="各行の頭に [時:分:秒] を付ける")
    ap.add_argument("--out", type=Path)
    a = ap.parse_args()

    if not a.audio.exists():
        sys.exit(f"音声ファイルがありません: {a.audio}")
    backend = pick_backend() if a.backend == "auto" else a.backend
    prompt = prompt_from_terms(a.terms) if a.terms else ""
    print(f"backend={backend} model={a.model} language={a.language}", file=sys.stderr)

    t0 = time.time()
    if backend == "mlx":
        segs = run_mlx(a.audio, a.model, a.language, prompt)
    else:
        segs = run_faster(a.audio, a.model, a.language, prompt, "cuda" if backend == "faster-cuda" else "cpu")

    lines = [f"[{fmt_ts(s)}] {t}" if a.timestamps else t for s, _, t in segs if t]
    out = a.out or a.audio.with_suffix(".whisper.txt")
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    dur = segs[-1][1] if segs else 0
    print(f"書き出し: {out}（{len(lines)}行、音声 約{fmt_ts(dur)}、処理 {time.time() - t0:.0f}秒）", file=sys.stderr)


if __name__ == "__main__":
    main()
