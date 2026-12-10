"""Cross-platform command entrypoint. Host browsers supply work-scoped receipts."""

import argparse
import importlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

from common import (
    Job,
    LINK,
    SKILL,
    canonical_video_url,
    identify,
    output_root,
    read,
    save,
)
from runtime import attach, home, interpreter, REV
from depth import DEFAULT_BODY_PERCENT, LEGACY_BODY_PERCENT
from media import chromium, obtain, snap
from publish import finish, recover_publication, frame_spec


def output(value):
    print(json.dumps(value, ensure_ascii=False, indent=2))


def prepare(key, source, args):
    from evidence import build

    job = Job(output_root(args.output), key)
    with job.locked():
        recover_publication(job)
        previous = job.prior()
        if previous and not args.new:
            return {"id": key, "status": "existing", "note": str(previous)}
        meta = None
        if args.min_body_percent is not None:
            meta = job.start(source)
            if meta.get("min_body_percent") != args.min_body_percent:
                meta["min_body_percent"] = args.min_body_percent
                save(job.path / "job.json", meta)
        cached = (job.path / "media.mkv").is_file() and (
            job.path / "media.json"
        ).is_file()
        if not (
            cached
            or key.startswith("local-")
            or args.receipt
            or args.public
            or args.video
        ):
            return {
                "id": key,
                "status": "needs_browser",
                "source": source,
                "browser": "ego-browser"
                if sys.platform == "darwin"
                else "agent-background",
            }
        meta = meta or job.start(source)
        if "min_body_percent" not in meta:
            previous_evidence = job.path / "evidence.json"
            percent = DEFAULT_BODY_PERCENT
            if previous_evidence.is_file():
                # Older jobs recorded their promised floor only in the evidence.
                try:
                    percent = read(previous_evidence)["depth"]["minimum_percent"]
                except (ValueError, KeyError, TypeError):
                    percent = LEGACY_BODY_PERCENT
            meta["min_body_percent"] = percent
            save(job.path / "job.json", meta)
        for supplied in (args.receipt, args.captions):
            if supplied:
                job.protect_input(supplied)
        info = obtain(
            job,
            meta["source"],
            local=args.video,
            receipt=args.receipt,
            public=args.public,
            browser=args.browser,
        )
        result = build(
            job,
            info,
            args.captions,
            args.asr,
            args.language,
            args.fast,
            not args.no_ocr,
            minimum_percent=meta["min_body_percent"],
        )
        return {"id": key, "status": "ready", "work": str(job.path), **result}


def cli():
    p = argparse.ArgumentParser(description=__doc__)
    proportion = argparse.ArgumentParser(add_help=False)
    proportion.add_argument(
        "--min-body-percent", type=int, choices=range(101), metavar="0..100",
        help=f"长中文讲解防止过短的下限，新任务默认 {DEFAULT_BODY_PERCENT}%%，准备后沿用",
    )
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("doctor")
    for key in ("plan", "prepare"):
        s = sub.add_parser(key, parents=[proportion] if key == "prepare" else [])
        s.add_argument("inputs", nargs="+")
        s.add_argument("--output", type=Path)
        if key == "plan":
            continue
        routes = s.add_mutually_exclusive_group()
        routes.add_argument("--receipt", type=Path)
        routes.add_argument("--video", type=Path)
        routes.add_argument("--public", action="store_true")
        s.add_argument("--browser")
        s.add_argument("--captions", type=Path)
        s.add_argument("--language", default="zh", choices=["zh", "en", "ja", "auto"])
        s.add_argument("--asr", choices=["auto", "always", "off"], default="auto")
        s.add_argument("--no-ocr", action="store_true")
        s.add_argument("--fast", action="store_true")
        s.add_argument("--new", action="store_true")
    for key in ("publish", "frame", "review", "migrate"):
        s = sub.add_parser(key, parents=[proportion] if key == "publish" else [])
        s.add_argument("id")
        s.add_argument("--output", type=Path)
        if key in {"publish", "migrate"}:
            s.add_argument(
                "--title", required=key == "migrate", help="核对过的原片标题"
            )
            s.add_argument("--published-date", help="原片在抖音的发布日期 YYYY-MM-DD")
        if key == "publish":
            s.add_argument("--draft", type=Path, required=True)
            s.add_argument("--frames", type=Path)
            s.add_argument("--new", action="store_true")
        elif key == "frame":
            s.add_argument("--at", type=float, required=True)
            s.add_argument("--crop", nargs=4, type=int)
        elif key == "review":
            mode = s.add_mutually_exclusive_group()
            mode.add_argument("--range", nargs=2, type=float, metavar=("START", "END"), help="从既有采样帧浏览时间区间")
            mode.add_argument("--frames", type=Path, help="按成稿清单导出高清图，并返回核对总览")
            s.add_argument("--draft", type=Path, help="扫读草稿中的标题层级和段首，可与核图合并")
            s.add_argument("--text", action="store_true", help="对照区间口播、字幕和画面文字，或读取清单中的高清裁图文字")
    s = sub.add_parser("transcribe", help="只输入音轨，完整转录至新 JSON")
    s.add_argument("audio", type=Path)
    s.add_argument("--result", type=Path, required=True)
    s.add_argument("--language", choices=["zh", "en", "ja", "auto"], default="zh")
    s = sub.add_parser("ego-receipt", help="为已核对的 Ego 独立任务页产生交接文件")
    s.add_argument("id")
    s.add_argument("--space", type=int, required=True)
    s.add_argument(
        "--open",
        action="store_true",
        help="在任务页打开直达链接并复用页面已加载的作品信息",
    )
    s.add_argument("--page", default="p1")
    s.add_argument("--file", type=Path, required=True)
    return p.parse_args()


def batch(args):
    items = []
    for value in args.inputs:
        items.extend(LINK.findall(value) or [value])
    if (
        args.cmd == "prepare"
        and len(items) > 1
        and (args.receipt or args.video or args.captions)
    ):
        raise ValueError("一份交接、文件或字幕只对应一个作品，请逐项 prepare")
    seen, results = set(), []
    for item in items:
        navigation = {}
        try:
            key, source = identify(item)
            if not key.startswith("local-"):
                navigation["canonical_url"] = canonical_video_url(key)
            if key in seen:
                results.append({"id": key, "status": "duplicate", **navigation})
                continue
            seen.add(key)
            if args.cmd == "plan":
                job = Job(output_root(args.output), key)
                if (job.path / "publishing.json").is_file():
                    with job.locked():
                        recover_publication(job)
                previous = job.prior()
                results.append(
                    {
                        "id": key,
                        **navigation,
                        "source": source,
                        "status": "existing" if previous else "pending",
                        "note": str(previous) if previous else None,
                    }
                )
            else:
                results.append({**prepare(key, source, args), **navigation})
        except Exception as exc:
            results.append(
                {"status": "failed", "item": item, "error": str(exc), **navigation}
            )
    output(results)
    return int(any(r["status"] == "failed" for r in results))


def doctor():
    from evidence import ocr_backend

    upstream = home() / "ViNote"
    rev = None
    if (upstream / ".git").exists() and shutil.which("git"):
        rev = subprocess.check_output(
            ["git", "-C", upstream, "rev-parse", "HEAD"], text=True
        ).strip()
    try:
        attach()
        importlib.import_module("faster_whisper")
        importlib.import_module("backend.services.audio_transcriber")
        asr_ready = True
    except (ImportError, OSError, ValueError):
        asr_ready = False
    return {
        "skill": SKILL.name,
        "python": sys.version.split()[0],
        "runtime": str(interpreter()),
        "output": str(output_root(None)),
        "vinote": rev,
        "pin_matches": rev == REV,
        "ffmpeg": shutil.which("ffmpeg"),
        "ffprobe": shutil.which("ffprobe"),
        "browser_default": "ego-browser"
        if sys.platform == "darwin"
        else "agent-background",
        "ego_cli": shutil.which("ego-browser"),
        "public_browser": chromium(),
        "browser_media_handoff": "须对具体宿主和目标作品分别实测",
        "ocr": ocr_backend(),
        "asr_library": asr_ready,
        "local_model": (
            Path(os.getenv("ASR_MODEL_DIR", home() / "models/whisper-base"))
            / "model.bin"
        ).is_file(),
    }


def main():
    if (
        interpreter().is_file()
        and Path(sys.prefix).resolve() != interpreter().parent.parent.resolve()
    ):
        return subprocess.run(
            [str(interpreter()), str(Path(__file__).resolve()), *sys.argv[1:]]
        ).returncode
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    args = cli()
    if args.cmd == "doctor":
        output(doctor())
    elif args.cmd in ("prepare", "plan"):
        return batch(args)
    elif args.cmd == "ego-receipt":
        from common import ID

        if not ID.fullmatch(args.id) or not args.id.isdecimal():
            raise ValueError("需要作品数字 ID")
        inp = {
            "space": args.space,
            "open": args.open,
            "page": args.page,
            "id": args.id,
            "file": str(args.file.resolve()),
        }
        script = (
            "const input="
            + json.dumps(inp)
            + ";\n"
            + (SKILL / "scripts/ego_receipt.js").read_text(encoding="utf-8")
        )
        subprocess.run(
            ["ego-browser", "nodejs"], input=script, encoding="utf-8", check=True
        )
    elif args.cmd == "transcribe":
        from evidence import transcribe
        from tempfile import TemporaryDirectory

        if args.result.exists():
            raise ValueError("结果文件已存在，请指定新文件")
        args.result.parent.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(dir=args.result.parent, prefix="audio-") as tmp:
            data = transcribe(args.audio, Path(tmp) / "audio.wav", args.language)
            save(args.result, data)
        output(
            {
                "method": data["method"],
                "segments": len(data["segments"]),
                "duration": data["duration"],
                "result": str(args.result),
            }
        )
    else:
        job = Job(output_root(args.output), args.id)
        with job.locked():
            recover_publication(job)
            if args.cmd == "publish":
                output(
                    finish(
                        job,
                        args.draft,
                        args.frames,
                        args.new,
                        original_title=args.title,
                        published_date=args.published_date,
                        min_body_percent=args.min_body_percent,
                    )
                )
            elif args.cmd == "migrate":
                from library import migrate

                output(migrate(job, args.title, args.published_date))
            elif args.cmd == "review":
                from review import interval, reader_view, selected

                result = {}
                if args.range is not None or args.frames is not None:
                    ev = read(job.path / "evidence.json")
                    if args.range is not None:
                        result = interval(job, ev, args.range, args.text)
                    else:
                        result = selected(job, ev, read(args.frames), with_text=args.text)
                elif args.text or not args.draft:
                    raise ValueError("review 需要 --draft、--range 或 --frames；--text 配合区间或裁图使用")
                if args.draft:
                    result["reader_view"] = reader_view(args.draft.read_text(encoding="utf-8-sig"))
                output(result)
            else:
                ev = read(job.path / "evidence.json")
                at, crop = frame_spec({"at": args.at, "crop": args.crop}, ev)
                dest = job.path / (
                    "detail-" + str(at) + "-" + "-".join(map(str, crop or [])) + ".jpg"
                )
                snap(job.path / "media.mkv", at, dest, crop)
                output({"file": str(dest)})
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (
        ValueError,
        OSError,
        ImportError,
        KeyError,
        subprocess.SubprocessError,
    ) as exc:
        print(str(exc), file=sys.stderr)
        raise SystemExit(1)
