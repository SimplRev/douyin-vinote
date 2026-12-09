"""Install the pinned upstream and an isolated Python 3.12 environment."""

import argparse
from pathlib import Path
import shutil
import subprocess
import tempfile

from runtime import home, interpreter, UPSTREAM, REV, PACKAGES


def run(args, **kwargs):
    return subprocess.run([str(x) for x in args], check=True, **kwargs)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--index-url", help="可选的 Python 包索引")
    parser.add_argument(
        "--model-dir", type=Path, help="验证已下载的 faster-whisper 模型"
    )
    opts = parser.parse_args()
    base = home()
    base.mkdir(parents=True, exist_ok=True)
    upstream = base / "ViNote"
    if not upstream.exists():
        with tempfile.TemporaryDirectory(dir=base, prefix="install-") as staging:
            repo = Path(staging) / "repo"
            run(["git", "init", "-q", repo])
            run(["git", "-C", repo, "remote", "add", "origin", UPSTREAM])
            run(["git", "-C", repo, "fetch", "--depth", "1", "origin", REV])
            run(["git", "-C", repo, "checkout", "-q", "--detach", "FETCH_HEAD"])
            repo.rename(upstream)
    revision = subprocess.check_output(
        ["git", "-C", upstream, "rev-parse", "HEAD"], text=True
    ).strip()
    dirty = subprocess.check_output(
        ["git", "-C", upstream, "status", "--porcelain", "--untracked-files=no"],
        text=True,
    )
    if revision != REV or dirty:
        raise SystemExit(
            "已有 ViNote 与固定版本不一致或被编辑，请保留现场并选择独立的 DOUYIN_VINOTE_HOME"
        )
    if not shutil.which("uv"):
        raise SystemExit("请安装 uv，再重新运行本命令")
    py = interpreter()
    if not py.exists():
        run(["uv", "venv", "--python", "3.12", py.parent.parent])
    run([py, "-c", "import sys; assert sys.version_info[:2] == (3, 12)"])
    index = ["--index-url", opts.index_url] if opts.index_url else []
    run(["uv", "pip", "install", "--python", py, *index, *PACKAGES])
    run(
        [
            py,
            "-c",
            "import PIL, faster_whisper, websockets, httpx; from backend.services.audio_transcriber import AudioTranscriber",
        ],
        cwd=upstream,
    )
    if opts.model_dir:
        run(
            [
                py,
                "-c",
                "from faster_whisper import WhisperModel; import sys; WhisperModel(sys.argv[1], device='cpu',compute_type='int8',local_files_only=True)",
                opts.model_dir.resolve(),
            ]
        )
    print("独立运行环境已就绪", py)


if __name__ == "__main__":
    main()
