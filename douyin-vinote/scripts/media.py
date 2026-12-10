"""Validated media acquisition and FFmpeg operations."""

import json
import math
import os
from pathlib import Path
import shutil
import subprocess
from urllib.parse import urlsplit
from common import parse_url, read, save
from runtime import attach


def command(args, timeout=600):
    try:
        result = subprocess.run(
            [str(x) for x in args], capture_output=True, timeout=timeout
        )
    except FileNotFoundError as exc:
        raise ValueError(f"未安装 {args[0]} 或未加入 PATH") from exc
    if result.returncode:
        raise ValueError(
            f"{Path(str(args[0])).name} 执行失败："
            + result.stderr.decode("utf-8", "replace")[-450:]
        )
    return result.stdout


def ff(args, timeout=600):
    return command(
        ["ffmpeg", "-hide_banner", "-loglevel", "error", "-nostdin", "-y", *args],
        timeout,
    )


def probe(path):
    data = json.loads(
        command(
            [
                "ffprobe",
                "-v",
                "error",
                "-show_entries",
                "format=duration:stream=index,codec_type,codec_name,width,height,duration:stream_tags=language",
                "-of",
                "json",
                path,
            ]
        )
    )
    streams = data["streams"]
    v = next((s for s in streams if s["codec_type"] == "video"), {})
    duration = float(data.get("format", {}).get("duration", 0))
    if not math.isfinite(duration) or duration <= 0:
        raise ValueError("媒体缺少有效时长")
    return dict(
        duration=duration,
        width=v.get("width", 0),
        height=v.get("height", 0),
        audio=any(s["codec_type"] == "audio" for s in streams),
        subtitles=[s for s in streams if s["codec_type"] == "subtitle"],
        video_seconds=float(v.get("duration", 0) or 0),
    )


def chromium(override=None):
    given = override or os.environ.get("DOUYIN_BROWSER")
    if given:
        if not Path(given).is_file():
            raise ValueError("指定的 Chromium 路径不存在")
        return str(Path(given).resolve())
    paths = []
    for key in ("ProgramFiles", "ProgramFiles(x86)", "LOCALAPPDATA"):
        if os.environ.get(key):
            base = Path(os.environ[key])
            paths += [
                base / "Google/Chrome/Application/chrome.exe",
                base / "Microsoft/Edge/Application/msedge.exe",
            ]
    paths += [
        Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"),
        Path("/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge"),
    ]
    return (
        next((str(p) for p in paths if p.is_file()), None)
        or shutil.which("chromium")
        or shutil.which("google-chrome")
    )


def scoped_url(value):
    u = urlsplit(value)
    domains = (
        "douyinvod.com",
        "douyin.com",
        "iesdouyin.com",
        "bytevod.com",
        "byteimg.com",
        "amemv.com",
    )
    if (
        u.scheme != "https"
        or u.username
        or u.password
        or u.port not in (None, 443)
        or not any(
            u.hostname == d or (u.hostname or "").endswith("." + d) for d in domains
        )
    ):
        raise ValueError("媒体地址未通过平台域名校验，请交接已下载文件")
    return value


def frame_spec(item, evidence):
    if not isinstance(item, dict) or not ("at" in item or "frame" in item):
        raise ValueError("每张截图需要图号 frame 或秒数 at")
    if "frame" in item:
        frame = next((f for f in evidence["frames"] if f["id"] == item["frame"]), None)
        if frame is None:
            raise ValueError("截图编号不在本作品证据中")
        at = frame["at"]
    else:
        try:
            at = float(item["at"])
        except (TypeError, ValueError) as exc:
            raise ValueError("截图秒数必须是数值") from exc
    info = evidence["media"]
    if not math.isfinite(at) or not 0 <= at < info["duration"]:
        raise ValueError("截图位置不在视频内")
    crop = item.get("crop")
    if crop is not None:
        if (
            not isinstance(crop, list)
            or len(crop) != 4
            or any(type(v) is not int for v in crop)
        ):
            raise ValueError("crop 需要 [x,y,宽,高] 整数")
        x, y, w, h = crop
        if (
            min(x, y) < 0
            or min(w, h) < 2
            or x + w > info["width"]
            or y + h > info["height"]
        ):
            raise ValueError("裁剪范围超出原图")
        crop = [w, h, x, y]
    return at, crop


def snap(path, at, out, crop=None):
    args = ["-ss", f"{at:.3f}", "-i", path, "-map", "0:v:0", "-frames:v", "1"]
    if crop:
        args += ["-vf", "crop=" + ":".join(str(i) for i in crop)]
    ff(args + ["-q:v", "2", out])
    if not out.is_file() or not out.stat().st_size:
        raise ValueError("指定位置无可解码的画面")


def obtain(job, source, *, local=None, receipt=None, public=False, browser=None):
    target = job.path / "media.mkv"
    meta_path = job.path / "media.json"
    expected = None
    title = ""
    published_date = None
    if receipt:
        item = read(receipt)
        if (
            str(item.get("id")) != job.key
            or parse_url(item.get("page_url", "")) != job.key
        ):
            raise ValueError("浏览器交接的作品 ID 不匹配")
        title = item.get("title", "")
        published_date = item.get("published_date")
        expected = float(item["duration"])
        if not math.isfinite(expected) or expected <= 0:
            raise ValueError("交接缺少活动播放器时长")
    if target.is_file() and meta_path.is_file():
        info = read(meta_path)
        info["video_seconds"] = info.get("video_seconds") or None
        if expected and abs(info["duration"] - expected) > max(2, expected * 0.015):
            raise ValueError("交接与上次已验证的视频时长不一致，已保留现有工作")
        if receipt and (published_date or title):
            info.update(
                published_date=published_date or info.get("published_date"),
                title=title or info.get("title"),
            )
            save(meta_path, info)
        return info
    if receipt:
        if item.get("file"):
            path = Path(item["file"]).expanduser()
            if not path.is_absolute():
                raise ValueError("交接文件需要绝对路径")
            job.protect_input(path)
            inputs = ["-i", path]
            route = "browser-file"
        else:
            attach()
            from backend.services.douyin_web import download

            video = job.path / "video.part"
            download([scoped_url(item["video_url"])], video)
            inputs, route = ["-i", video], "browser-media"
            if item.get("audio_url"):
                audio = job.path / "audio.part"
                download([scoped_url(item["audio_url"])], audio)
                audio_info = probe(audio)
                if not audio_info["audio"] or abs(
                    audio_info["duration"] - expected
                ) > max(2, expected * 0.015):
                    raise ValueError("分离音轨与播放器时长不符")
                inputs += ["-i", audio]
    elif local or job.key.startswith("local-"):
        path = Path(local or source).expanduser().resolve(strict=True)
        job.protect_input(path)
        inputs, title, route = ["-i", path], path.stem, "local-file"
    elif public:
        attach()
        from backend.services.douyin_web import download

        from public_browser import public_detail

        item = public_detail(job.key, job.path / "browser-tmp", chromium(browser))
        if item["id"] != job.key:
            raise ValueError("ViNote 返回了另一个作品")
        title, route = item["title"], "vinote-public"
        published_date = item.get("published_date")
        expected = (
            float(item["duration_ms"]) / 1000 if item.get("duration_ms") else None
        )
        video = job.path / "video.part"
        download([scoped_url(u) for u in item["play_urls"]], video)
        inputs = ["-i", video]
    else:
        raise ValueError(
            "等待宿主浏览器交接。使用 --receipt 文件，或确认是公开作品后使用 --public"
        )
    stage = job.path / "media.pending.mkv"
    original = probe(inputs[1])
    text_codecs = {"mov_text", "subrip", "webvtt", "ass", "ssa", "text"}
    captions = [
        track
        for track in original["subtitles"]
        if track.get("codec_name") in text_codecs
    ]
    embedded = job.path / "embedded.srt"
    embedded.unlink(missing_ok=True)
    for track in sorted(
        captions,
        key=lambda s: s.get("tags", {}).get("language") not in ("zh", "chi", "zho"),
    ):
        try:
            ff(
                [
                    "-i",
                    inputs[1],
                    "-map",
                    f"0:{track['index']}",
                    "-c:s",
                    "srt",
                    embedded,
                ]
            )
            if embedded.stat().st_size:
                break
        except (ValueError, OSError):
            embedded.unlink(missing_ok=True)
    separate = len(inputs) == 4
    ff(
        [
            *inputs,
            "-map",
            "0:v:0",
            "-map",
            "1:a:0" if separate else "0:a:0?",
            "-c",
            "copy",
            stage,
        ]
    )
    info = probe(stage)
    if (
        not info["width"]
        or not info["height"]
        or (expected and abs(info["duration"] - expected) > max(2, expected * 0.015))
    ):
        raise ValueError("成片与浏览器目标时长或画轨不符")
    # Truncated downloads may contain a readable header and initial frames.
    # Matroska may omit track durations after a lossless stream copy.
    info["video_seconds"] = original["video_seconds"] or info["video_seconds"] or None
    length = info["video_seconds"] or info["duration"]
    for index, at in enumerate((0.0, max(0.0, min(length * 0.9, length - 1)))):
        sample = job.path / f"decoded-{index}.jpg"
        sample.unlink(missing_ok=True)
        snap(stage, at, sample)
        sample.unlink()
    info["embedded_text"] = embedded.is_file() and embedded.stat().st_size > 0
    info["subtitle_streams"] = len(original["subtitles"])
    stage.replace(target)
    info.update(title=title, route=route, published_date=published_date)
    save(meta_path, info)
    for name in ("video.part", "audio.part"):
        (job.path / name).unlink(missing_ok=True)
    return info
