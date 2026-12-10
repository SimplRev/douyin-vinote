"""Locations and versions shared by the bootstrap and the light entrypoint."""

from pathlib import Path
import os
import sys

UPSTREAM = "https://github.com/zrt-ai-lab/ViNote.git"
REV = "dd912aa4b1233f4bf10351a4e303919f49d2d076"
PACKAGES = [
    "Pillow==12.1.1",
    "httpx[socks]==0.28.1",
    "websockets==15.0.1",
    "psutil==7.2.2",
    "python-dotenv==1.2.3",
    "openai==2.6.1",
    "faster-whisper==1.2.0",
    "ctranslate2==4.6.0",
    # The Windows wheel imports pkg_resources at startup.
    "setuptools==80.9.0; sys_platform == 'win32'",
    "requests==2.34.2",
    "huggingface-hub==0.36.2",
    "tokenizers==0.22.1",
    "av==16.0.1",
    "numpy==2.2.6",
    "onnxruntime==1.23.2",
]


def home():
    default = (
        Path(os.environ.get("LOCALAPPDATA", Path.home())) / "douyin-vinote"
        if os.name == "nt"
        else Path.home() / ".local/share/douyin-vinote"
    )
    return Path(os.getenv("DOUYIN_VINOTE_HOME", default)).expanduser().resolve()


def interpreter():
    return home() / "venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


def attach():
    root = home() / "ViNote"
    if not (root / "backend/services/douyin_web.py").is_file():
        raise ValueError("ViNote 运行环境缺失，请执行 scripts/setup_runtime.py")
    sys.path.insert(0, str(root))
