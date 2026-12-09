"""Fetch a pinned multilingual Whisper base model; check bytes against upstream."""

import argparse
import hashlib
import os
from pathlib import Path
from urllib.request import Request, urlopen
from tempfile import NamedTemporaryFile
from runtime import home

REVISION = "ebe41f70d5b6dfa9166e2c581c45c9c0cfc57b66"
# LFS SHA-256 for model.bin; Git blob IDs for the three regular files.
FILES = {
    "model.bin": (
        145217532,
        "d01c3014881c9c6f3133c182f3d2887eb6ca1c789a7538c5c007196857a0a6a9",
    ),
    "config.json": (2309, "867cf1a0fece1394e01d55e287ba2f09a577c046"),
    "tokenizer.json": (2203239, "7818adb6de9fa3064d3ff81226fdd675be1f6344"),
    "vocabulary.txt": (459861, "c9074644d9d1205686f16d411564729461324b75"),
}


def valid(path, size, expected):
    if not path.is_file() or path.stat().st_size != size:
        return False
    h = (
        hashlib.sha256()
        if len(expected) == 64
        else hashlib.sha1(f"blob {size}\0".encode())
    )
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1048576), b""):
            h.update(chunk)
    return h.hexdigest() == expected


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--mirror", choices=["huggingface", "modelscope"], default="huggingface"
    )
    args = parser.parse_args()
    folder = home() / "models/whisper-base"
    folder.mkdir(parents=True, exist_ok=True)
    for name, (size, digest) in FILES.items():
        path = folder / name
        if valid(path, size, digest):
            continue
        if path.exists():
            raise SystemExit(f"已有模型文件的指纹不符，请先移走：{path}")
        url = (
            f"https://huggingface.co/Systran/faster-whisper-base/resolve/{REVISION}/{name}"
            if args.mirror == "huggingface"
            else f"https://modelscope.cn/models/pengzhendong/faster-whisper-base/resolve/master/{name}"
        )
        print("获取", name, flush=True)
        with NamedTemporaryFile(dir=folder, delete=False) as f:
            part = Path(f.name)
        try:
            with (
                urlopen(
                    Request(url, headers={"User-Agent": "douyin-vinote/1"}), timeout=90
                ) as stream,
                part.open("wb") as dest,
            ):
                for chunk in iter(lambda: stream.read(1048576), b""):
                    dest.write(chunk)
            if not valid(part, size, digest):
                raise ValueError(f"模型文件校验失败：{name}")
            os.replace(part, path)
        finally:
            part.unlink(missing_ok=True)
    print(folder)


if __name__ == "__main__":
    main()
