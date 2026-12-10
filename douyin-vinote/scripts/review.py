"""View an interval or the exact crops intended for publication."""

import math
from pathlib import Path
import re
import shutil
import subprocess
from tempfile import TemporaryDirectory

from common import digest, read, save
from depth import HEADING, LINK, prose_lines
from media import frame_spec, snap


INDEX = "review-index-v1.json"


def reader_view(markdown):
    """Show the hierarchy and opening words as written, without grading them."""
    sections = []
    for line in prose_lines(markdown):
        if HEADING.match(line):
            sections.append({"heading": line.strip()})
            continue
        if not sections or "opening" in sections[-1]:
            continue
        text = LINK.sub(lambda m: "" if m[1] else m[2], line).strip()
        if not text or text.startswith("|") or re.match(r"^\[[^\]]+\]:", text):
            continue
        if sections[-1]["heading"].startswith("# ") and text.startswith(">"):
            continue  # The source citation sits between title and introduction.
        sections[-1]["opening"] = text if len(text) <= 80 else text[:80].rstrip() + "…"
    return sections


def contact_sheet(rows, output, columns, width, height):
    from PIL import Image, ImageDraw

    sheet = Image.new("RGB", (columns * width, math.ceil(len(rows) / columns) * (height + 22)), "#191919")
    draw = ImageDraw.Draw(sheet)
    for i, (file, label) in enumerate(rows):
        x, y = (i % columns) * width, (i // columns) * (height + 22)
        with Image.open(file) as im:
            im.thumbnail((width - 4, height), Image.Resampling.LANCZOS)
            sheet.paste(im, (x + (width - im.width) // 2, y + (height - im.height) // 2))
        draw.text((x + 5, y + height + 2), label, fill="white")
    sheet.save(output, quality=87)


def sampled_interval(job, evidence, start, end):
    if not evidence.get("frames"):
        return [], []
    folder = Path(evidence["frames"][0]["file"].replace("\\", "/")).parent
    if folder not in (Path("previews"), Path("previews-fast")):
        raise ValueError("无法定位本作品的采样预览，可用 frame --at 查看原帧")
    folder = job.path / folder
    fps = read(folder / "complete.json")["fps"]
    first = math.ceil(start * fps - 1e-8)
    last = min(evidence["scanned"] - 1, math.floor(min(end, evidence["media"]["duration"]) * fps + 1e-8))
    if first > last:
        return [], []
    count = min(12, last - first + 1)
    indices = [first + round(i * (last - first) / max(count - 1, 1)) for i in range(count)]
    times = [round(index / fps, 3) for index in indices]
    rows = [(folder / f"{index + 1:06d}.jpg", f"{at:g}s") for index, at in zip(indices, times)]
    portrait = evidence["media"]["height"] > evidence["media"]["width"]
    directory = job.review_dir(create=True)
    path = directory / f"review-range-{first}-{last}.jpg"
    with TemporaryDirectory(dir=directory) as tmp:
        stage = Path(tmp) / "interval.jpg"
        contact_sheet(rows, stage, min(count, 3), 256 if portrait else 320, 300 if portrait else 190)
        stage.replace(path)
    return [str(path)], times


def read_unindexed_frames(job, evidence, times, known_text):
    """Read a few original frames in the largest gaps in the candidate index."""
    if not times or not evidence.get("frames"):
        return []
    anchors = [f["at"] for f in evidence["frames"]]
    middle = (times[0] + times[-1]) / 2
    spacing = max(1.0, min(3.0, (times[-1] - times[0]) / 6))
    missing = []
    for _ in range(3):
        gap, _, at = max((min(abs(t - a) for a in anchors), -abs(t - middle), t) for t in times)
        if gap < spacing:
            break
        missing.append(at)
        anchors.append(at)
    if not missing:
        return []
    from evidence import ocr_backend, recognize

    backend = ocr_backend()
    if not backend:
        return []
    media = job.path / "media.mkv"
    directory = job.review_dir(create=True)
    stat = media.stat()
    cache = directory / f"range-text-v1-{backend}-{stat.st_size}-{stat.st_mtime_ns}.json"
    try:
        saved = read(cache)
        if not isinstance(saved, dict):
            saved = {}
    except (OSError, ValueError):
        saved = {}
    with TemporaryDirectory(dir=directory) as tmp:
        files = {str(at): Path(tmp) / f"{at:g}.jpg" for at in missing
                 if not isinstance(saved.get(str(at)), list) or not all(isinstance(s, str) for s in saved[str(at)])}
        if files:
            for key, file in files.items():
                snap(media, float(key), file)
            recognized = recognize(list(files.values()), backend)
            saved.update({key: recognized.get(file.name, []) for key, file in files.items()})
            save(cache, saved)
    # Indexed OCR is returned in full already. Suppress exact repeats only in this supplement.
    seen = set(known_text)
    result = []
    for at in sorted(missing):
        fresh = []
        for line in saved[str(at)]:
            if line.strip() and line not in seen:
                seen.add(line)
                fresh.append(line)
        if fresh:
            result.append({"at": at, "text": fresh})
    return result


def interval(job, evidence, bounds, with_text=False):
    start, end = bounds
    if not all(map(math.isfinite, bounds)) or not 0 <= start < end or start >= evidence["media"]["duration"]:
        raise ValueError("请选择视频内起点和更晚的终点")
    sheets, times = sampled_interval(job, evidence, start, end)
    result = {"sheets": sheets, "times": times}
    if not sheets:
        message = "区间内没有采样帧，可用 frame --at 查看精确瞬间"
        if not with_text:
            raise ValueError(message)
        result["visual_notice"] = message
    if with_text:
        speech = evidence.get("speech")
        if speech:
            passage = {"method": speech.get("method", "unknown")}
            for track in ("segments", "captions"):
                if track in speech:
                    passage[track] = [
                        row for row in speech[track]
                        if start <= row["start"] < end or row["start"] < start < row.get("end", row["start"])
                    ]
            result["speech"] = passage
        raw = {}
        name = evidence.get("ocr_file") or ""
        if re.fullmatch(r"ocr-(?:vision|tesseract)-[0-9a-f]+\.json", name):
            try:
                raw = read(job.path / name)
            except (OSError, ValueError):
                pass
        result["ocr_source"] = "full" if isinstance(raw, dict) and raw else "stored-clues"
        result["ocr"] = []
        for frame in evidence.get("frames", []):
            if start <= frame["at"] <= end:
                key = Path(frame["file"].replace("\\", "/")).name
                lines = raw.get(key, frame.get("text", [])) if isinstance(raw, dict) else frame.get("text", [])
                if lines:
                    result["ocr"].append({"id": frame["id"], "at": frame["at"], "text": lines})
        try:
            known = (line for row in result["ocr"] for line in row["text"])
            extra = read_unindexed_frames(job, evidence, times, known)
            if extra:
                result["additional_screen_text"] = extra
        except (OSError, ValueError, subprocess.SubprocessError) as exc:
            result["ocr_warning"] = f"区间补充识字未完成（{type(exc).__name__}），可查看总览和原图"
    return result


def reviewed_matches(job, points, media_hash=None):
    """Return the old file slot and checksum for each exact time and crop."""
    empty = [(i, None) for i in range(1, len(points) + 1)]
    directory = job.review_dir()
    if not points or directory is None:
        return empty
    index = directory / INDEX
    if index.is_symlink() or not index.is_file():
        return empty
    try:
        record = read(index)
        old_points, hashes = record["points"], record["images"]
        if not isinstance(old_points, list) or not isinstance(hashes, list) or len(hashes) != len(old_points):
            return empty
        if record["source"] != (media_hash or digest(job.path / "media.mkv")):
            return empty
        locations = {}
        for i, ((at, crop), checksum) in enumerate(zip(old_points, hashes), 1):
            if isinstance(checksum, str) and re.fullmatch(r"[0-9a-f]{64}", checksum):
                locations[(at, tuple(crop) if crop is not None else None)] = (i, checksum)
        return [locations.get((at, tuple(crop) if crop is not None else None), fallback)
                for (at, crop), fallback in zip(points, empty)]
    except (OSError, ValueError, KeyError, TypeError):
        return empty


def reviewed_hashes(job, points, media_hash=None):
    """Checksums for callers that address cached files by their current slot."""
    return [checksum if slot == i else None for i, (slot, checksum) in
            enumerate(reviewed_matches(job, points, media_hash), 1)]


def copy_reviewed(directory, number, checksum, target):
    if checksum:
        try:
            src = directory / f"reviewed-{number}.jpg"
            if not src.is_symlink():
                shutil.copyfile(src, target)
                if digest(target) == checksum:
                    return True
        except OSError:
            pass
        target.unlink(missing_ok=True)
    return False


def selected(job, evidence, entries, with_text=False):
    if not isinstance(entries, list):
        raise ValueError("截图清单需为数组")
    points = [list(frame_spec(f, evidence)) for f in entries]
    if not points:
        return {"sheets": [], "originals": []}
    media = job.path / "media.mkv"
    media_hash = digest(media)
    directory = job.review_dir(create=True)
    matches = reviewed_matches(job, points, media_hash)
    sheets, originals, rows, hashes = [], [], [], []
    with TemporaryDirectory(dir=directory) as tmp:
        for i, ((at, crop), (slot, checksum)) in enumerate(zip(points, matches), 1):
            name = f"reviewed-{i}.jpg"
            stage = Path(tmp) / name
            if not copy_reviewed(directory, slot, checksum, stage):
                snap(media, at, stage, crop)
                checksum = digest(stage)
            hashes.append(checksum)
            originals.append(name)
            rows.append((directory / name, f"#{i}  {at:g}s"))
        # Stage the entire group before replacing slots that a later entry may reuse.
        for name in originals:
            (Path(tmp) / name).replace(directory / name)
        for i in range(0, len(rows), 6):
            path = directory / f"review-sheet-{i // 6 + 1}.jpg"
            stage = Path(tmp) / "sheet.jpg"
            contact_sheet(rows[i:i + 6], stage, min(2, len(rows) - i), 448, 310)
            stage.replace(path)
            sheets.append(str(path))
    save(directory / INDEX, {"source": media_hash, "points": points, "images": hashes})
    result = {"sheets": sheets, "directory": str(directory), "originals": originals}
    if with_text:
        from evidence import ocr_backend, recognize

        try:
            backend = ocr_backend()
            if backend:
                lines = recognize([directory / name for name in originals], backend)
                result["ocr"] = [
                    {"path": entry["path"], "text": lines.get(name, [])}
                    for entry, name in zip(entries, originals)
                ]
            else:
                result["ocr_warning"] = "未检测到中文识字引擎，请查看合图或原图"
        except (OSError, ValueError, subprocess.SubprocessError) as exc:
            result["ocr_warning"] = f"本次识字未完成（{type(exc).__name__}），请查看合图或原图"
    return result
