"""Build a small evidence pack; retain transient times only for editorial checks."""

import json
import math
from collections import defaultdict
from hashlib import sha256
from itertools import groupby
from pathlib import Path
import os
import re
import shutil
import sys
import wave

from common import SKILL, canonical_video_url, read, save
from depth import DEFAULT_BODY_PERCENT, speech_budget
from media import command, ff
from runtime import attach, home


SELECTION_VERSION = 2


def transcribe(source, wav, language="zh"):
    ff(
        [
            "-i",
            source,
            "-map",
            "0:a:0",
            "-vn",
            "-ac",
            "1",
            "-ar",
            "16000",
            "-c:a",
            "pcm_s16le",
            wav,
        ]
    )
    import array

    with wave.open(str(wav), "rb") as stream:
        duration = stream.getnframes() / stream.getframerate()
        while block := stream.readframes(32000):
            if max((abs(v) for v in array.array("h", block)[::8]), default=0) > 30:
                break
        else:
            return {"method": "silent", "duration": duration, "segments": []}
    attach()
    os.environ.update(ASR_PROVIDER="whisper", ASR_DEVICE="cpu", ASR_COMPUTE_TYPE="int8")
    os.environ.setdefault("ASR_MODEL", "base")
    cached = home() / "models/whisper-base"
    if cached.is_dir() and os.environ["ASR_MODEL"] == "base":
        os.environ.setdefault("ASR_MODEL_DIR", str(cached))
    from backend.core.ai_client import get_asr_model
    from backend.services.audio_transcriber import AudioTranscriber

    segments, info = AudioTranscriber()._do_whisper_transcribe(
        get_asr_model(), str(wav), None if language == "auto" else language
    )
    return {
        "method": "vinote-asr",
        "duration": duration,
        "language": info.language,
        "segments": [
            {"start": round(s.start, 2), "end": round(s.end, 2), "text": s.text.strip()}
            for s in segments
            if s.text.strip()
        ],
    }


TIME = re.compile(r"(?:(\d+):)?(\d{1,2}):(\d{2})[.,](\d{1,3})")


def seconds(s):
    h, m, ss, ms = TIME.fullmatch(s).groups()
    return int(h or 0) * 3600 + int(m) * 60 + int(ss) + int(ms.ljust(3, "0")) / 1000


def captions(text):
    rows = []
    for block in re.split(r"\n\s*\n", text.replace("\r", "").strip()):
        lines = block.splitlines()
        for i, line in enumerate(lines):
            if "-->" not in line:
                continue
            times = [m.group(0) for m in TIME.finditer(line)]
            body = re.sub(r"<[^>]+>", "", " ".join(lines[i + 1 :])).strip()
            if len(times) == 2 and body and seconds(times[1]) > seconds(times[0]):
                rows.append(
                    {"start": seconds(times[0]), "end": seconds(times[1]), "text": body}
                )
            break
    return rows


def speech(job, info, sidecar, mode, lang):
    media = job.path / "media.mkv"
    rows, warnings = [], []
    if sidecar:
        rows = captions(Path(sidecar).read_text(encoding="utf-8-sig"))
        if not rows:
            warnings.append("提供的字幕文件没有可用的 VTT/SRT 文本")
    elif info.get("embedded_text"):
        rows = captions((job.path / "embedded.srt").read_text(encoding="utf-8-sig"))
    elif info.get("subtitle_streams"):
        warnings.append("内嵌字幕没有可用文本，转用音轨或画面")
    clipped, end, coverage = [], 0.0, 0.0
    for row in sorted(rows, key=lambda r: r["start"]):
        if not 0 <= row["start"] < info["duration"] + 1:
            continue
        last = min(row["end"], info["duration"])
        coverage += max(0.0, last - max(end, row["start"]))
        end = max(end, last)
        clipped.append(row)
    rows = clipped
    result = {"method": "captions" if rows else "visual-only", "segments": rows}
    need = mode == "always" or (mode == "auto" and coverage < info["duration"] * 0.42)
    if info["audio"] and need:
        model = os.getenv("ASR_MODEL_DIR") or os.getenv("ASR_MODEL", "base")
        signature = sha256(model.encode()).hexdigest()[:12]
        cache = job.path / f"asr-{lang}-{signature}.json"
        try:
            if not cache.exists():
                save(cache, transcribe(media, job.path / "speech.wav", lang))
            result = read(cache)
            if rows:
                result["captions"] = rows
        except Exception as exc:
            if mode == "always":
                raise ValueError(
                    "完整转录失败，请检查 doctor / get_model.py：" + type(exc).__name__
                ) from exc
            warnings.append(
                "本地转录未完成（"
                + type(exc).__name__
                + "），可安装模型后重试，或靠画面整理并明确缺口"
            )
    return result, warnings


def frame_candidates(job, duration, fast=False):
    import numpy as np
    from PIL import Image, ImageChops

    folder = job.path / ("previews-fast" if fast else "previews")
    folder.mkdir(exist_ok=True)
    # Dense sampling for short demos. Long recordings retain coverage with bounded scan size.
    rate = 8 if fast else (4 if duration <= 60 else 1)
    fps = min(rate, (9000 if fast else 2400) / duration)
    frame_count = max(1, math.ceil(duration * fps))
    # Sample starting at t=0. Match indexed previews to the actual output PTS.
    cache = folder / "complete.json"
    if not cache.exists() or read(cache).get("fps") != fps:
        for old in folder.glob("[0-9]*.jpg"):
            old.unlink()
        (folder / "selection.json").unlink(missing_ok=True)
        ff(
            [
                "-i",
                job.path / "media.mkv",
                "-an",
                "-vf",
                f"fps=fps={fps:.9f}:start_time=0:round=up,scale=640:640:force_original_aspect_ratio=decrease",
                "-frames:v",
                str(frame_count),
                "-q:v",
                "4",
                folder / "%06d.jpg",
            ],
            timeout=max(600, duration * 2),
        )
        save(cache, {"fps": fps})
    files = sorted(folder.glob("[0-9]*.jpg"))
    if not files:
        raise ValueError("抽帧没有产生画面")
    selection = folder / "selection.json"
    if selection.is_file():
        previous_selection = read(selection)
        if (
            previous_selection.get("version") == SELECTION_VERSION
            and previous_selection["count"] == len(files)
        ):
            return previous_selection["rows"], len(files)
    candidates, previous = [], None
    for i, path in enumerate(files):
        with Image.open(path) as im:
            gray = im.convert("L").resize((144, 96))
        score = 0.0
        if previous is not None:
            diff = ImageChops.difference(previous, gray)
            # A changed label or checkbox in one tile must survive even when most of the UI is identical.
            tiles = (
                np.asarray(diff).reshape(6, 16, 8, 18).sum(axis=(1, 3), dtype=np.uint32)
            )
            score = (int(tiles.max()) * tiles.size + int(tiles.sum())) / (
                tiles.size * 16 * 18
            )
        candidates.append((i, score))
        previous = gray
    slots = min(18, max(2, math.ceil(duration / 15)))
    keep = {0, len(files) - 1}
    for s in range(slots):
        first, last = len(files) * s // slots, len(files) * (s + 1) // slots
        if first < last:
            best, score = max(candidates[first:last], key=lambda x: x[1])
            if score >= 6:
                keep.update((max(0, best - 1), best))
            # A page discussed between two cuts can matter as much as the transition.
            if duration > 40:
                keep.add((first + last) // 2)
    # Collapse truly identical cards, but retain widely separated chapters in talking-head material.
    selected, last_image, last_index = [], None, None
    for index in sorted(keep):
        with Image.open(files[index]) as im:
            mini = im.convert("L").resize((160, 96))
        if (
            last_image is not None
            and ImageChops.difference(mini, last_image).getextrema()[1] < 9
            and (index - last_index) / fps < 60
        ):
            continue
        selected.append(
            {
                "id": f"f{index + 1}",
                "at": round(index / fps, 3),
                "file": str(files[index].relative_to(job.path)),
            }
        )
        last_image, last_index = mini, index
    save(selection, {"version": SELECTION_VERSION, "count": len(files), "rows": selected})
    return selected, len(files)


def ocr_backend():
    if sys.platform == "darwin" and shutil.which("swift"):
        return "vision"
    if shutil.which("tesseract"):
        try:
            langs = command(["tesseract", "--list-langs"]).decode().split()
            if "chi_sim" in langs:
                return "tesseract"
        except ValueError:
            pass
    return None


def recognize(paths, backend):
    if backend == "vision":
        data = command(["swift", SKILL / "scripts/vision.swift", *paths], timeout=450)
        return {
            r["file"]: [line["text"] for line in r["lines"]]
            for r in map(json.loads, data.decode().splitlines())
        }
    result = {}
    langs = command(["tesseract", "--list-langs"]).decode().split()
    for path in paths:
        txt = command(
            [
                "tesseract",
                path,
                "stdout",
                "-l",
                "chi_sim+eng" if "eng" in langs else "chi_sim",
                "--psm",
                "11",
            ]
        ).decode()
        result[path.name] = [line.strip() for line in txt.splitlines() if line.strip()]
    return result


def writing_brief(data, budget):
    """Place the writing brief, primary speech and nearby frames in one reading order."""
    def stamp(seconds):
        minutes, seconds = divmod(int(seconds), 60)
        return f"{minutes:02d}:{seconds:02d}"

    speech = data["speech"]
    lines = ["作品 " + data["id"]]
    if data.get("canonical_url"):
        lines.append("原视频 " + data["canonical_url"])
    units, floor = budget["speech_units"], budget["minimum_body_units"]
    if floor is not None:
        lines.append(f"中文讲解 · 主转录 {units} 单位 · 防止过短的下限 {floor}（{budget['minimum_percent']}%）。按学懂所需取舍。")
    elif speech["method"] in {"silent", "visual-only"} or units < 25:
        lines.append("画面优先 · 无篇幅下限。让图呈现步骤和数值，文字点明该看哪里、为什么会变。")
    else:
        lines.append("短讲或跨语言 · 无篇幅下限。按有依据的讲述与演示分配篇幅。")
    lines.append("语音 " + speech["method"] + "。识字仅作定位；团队选型、数字和专名核对原话或画面。")
    if data.get("sheets"):
        lines.append(f"原片画面总览（{len(data['frames'])} 个候选，依次打开）：" + "、".join(data["sheets"]))
        media = data["media"]
        if media.get("width") and media.get("height"):
            lines.append(f"原片 {media['width']}×{media['height']}，按原像素裁剪。区间完整识字用 review --range 起秒 止秒 --text。")
    lines.extend(data.get("warnings", []))
    if speech.get("captions"):
        lines.append("另有原字幕，疑点可在 evidence.json 定位对照。")

    spoken, frames = defaultdict(list), defaultdict(list)
    for row in speech["segments"]:
        spoken[int(row["start"]) // 90].append(row)
    for frame in data["frames"]:
        frames[int(frame["at"]) // 90].append(frame)
    for index in sorted(spoken.keys() | frames.keys()):
        end = min((index + 1) * 90, data["media"]["duration"])
        lines.extend(["", f"材料 {stamp(index * 90)}–{stamp(end)}"])
        for _, group in groupby(spoken[index], key=lambda row: int(row["start"]) // 20):
            passage = list(group)
            lines.append(stamp(passage[0]["start"]) + "  " + " ".join(r["text"] for r in passage))
        # In spoken sections OCR is a locator. Visual-led intervals keep the detailed clue.
        rich_speech = floor is not None and sum(len(r["text"]) for r in spoken[index]) >= 120
        limit = 48 if rich_speech else 300
        for frame in frames[index]:
            hint = " ".join(frame.get("text", []))
            if len(hint) > limit:
                hint = hint[:limit // 2] + " […] " + hint[-(limit // 2):]
            lines.append(f"画面 {frame['id']} {stamp(frame['at'])}  {hint}".rstrip())
    return "\n".join(lines) + "\n"


def build(job, info, sidecar=None, asr="auto", lang="zh", fast=False, ocr=True,
          minimum_percent=DEFAULT_BODY_PERCENT):
    from PIL import Image, ImageOps, ImageDraw

    words, warnings = speech(job, info, sidecar, asr, lang)
    rows, scanned = frame_candidates(job, info["duration"], fast)
    backend = ocr_backend() if ocr else None
    unique_text = {}
    ocr_file = None
    if backend:
        try:
            paths = [job.path / r["file"] for r in rows]
            key = sha256(
                repr(
                    [
                        (str(p.relative_to(job.path)), p.stat().st_mtime_ns)
                        for p in paths
                    ]
                ).encode()
            ).hexdigest()[:16]
            cached_ocr = job.path / f"ocr-{backend}-{key}.json"
            if not cached_ocr.is_file():
                save(cached_ocr, recognize(paths, backend))
            extracted = read(cached_ocr)
            ocr_file = cached_ocr.name
            for r in rows:
                r["text"] = []
                for line in extracted.get(Path(r["file"]).name, []):
                    line = line.strip()
                    if line and line not in unique_text:
                        unique_text[line] = r["id"]
                        r["text"].append(line)
        except (OSError, ValueError) as exc:
            warnings.append("画面 OCR 失败，可查看候选原图：" + type(exc).__name__)
    elif ocr:
        warnings.append("未检测到中文 OCR，可查看候选原图")
    sheets = []
    for offset in range(0, len(rows), 12):
        part = rows[offset : offset + 12]
        sheet = Image.new("RGB", (3 * 256, math.ceil(len(part) / 3) * 168), "#181818")
        draw = ImageDraw.Draw(sheet)
        for i, r in enumerate(part):
            x, y = (i % 3) * 256, (i // 3) * 168
            with Image.open(job.path / r["file"]) as im:
                thumb = ImageOps.contain(im, (252, 145))
                sheet.paste(thumb, (x + (256 - thumb.width) // 2, y))
            draw.text(
                (x + 4, y + 145), r["id"] + "  " + str(r["at"]) + "s", fill="white"
            )
        name = f"sheet-{offset // 12 + 1}.jpg"
        sheet.save(job.path / name, quality=80)
        sheets.append(name)
    data = {
        "id": job.key,
        "source": read(job.path / "job.json")["source"],
        "media": info,
        "speech": words,
        "frames": rows,
        "sheets": sheets,
        "scanned": scanned,
        "warnings": warnings,
    }
    if ocr_file:
        data["ocr_file"] = ocr_file
    budget = speech_budget(words, minimum_percent)
    data["depth"] = budget
    if not job.key.startswith("local-"):
        data["canonical_url"] = canonical_video_url(job.key)
    save(job.path / "evidence.json", data)
    (job.path / "brief.txt").write_text(writing_brief(data, budget), encoding="utf-8")
    return {
        "evidence": str(job.path / "brief.txt"),
        "index": str(job.path / "evidence.json"),
        "sheets": [str(job.path / name) for name in sheets],
        "depth": budget,
        "method": words["method"],
        "segments": len(words["segments"]),
        "scanned": scanned,
        "selected": len(rows),
        "warnings": warnings,
    }
