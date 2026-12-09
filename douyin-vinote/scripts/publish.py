"""Validate reader-facing Markdown and publish a note to the library."""

from pathlib import Path
import math
import os
import re
import shutil
from tempfile import TemporaryDirectory
from urllib.parse import urlsplit

from common import canonical_video_url, read, save, safe_name
from depth import DEFAULT_BODY_PERCENT, check_depth
from library import complete_move, store_note
from media import command, snap


def inspect_markdown(text, source, local, *, alternate_source=None):
    lines = text.strip().splitlines()
    if not lines or not lines[0].startswith("# ") or not lines[0][2:].strip():
        raise ValueError("第一行需要内容标题")
    heads = [i for i, line in enumerate(lines) if re.match(r"^##\s+", line)]
    if len(heads) < 2 or lines[heads[-1]].strip() != "## 总结回顾":
        raise ValueError("需要至少一个正文主题和末尾的「总结回顾」")
    top = [line.strip() for line in lines[1 : heads[0]] if line.strip()]
    if not top or not top[0].startswith(">"):
        raise ValueError("标题之后需要引用块，注明原视频来源")
    if local and "本地" not in top[0]:
        raise ValueError("本地作品需注明本地来源")
    if not local and not any(
        re.search(r"\[[^]\n]+\]\(" + re.escape(url) + r"\)", top[0])
        for url in (source, alternate_source)
        if url
    ):
        raise ValueError("请将来源行的原视频链接指向 " + source)
    intro = next((line for line in top[1:] if not line.startswith(">")), "")
    if not intro or intro.startswith(("```", "![", "#", "-", "|")):
        raise ValueError("请在来源之后添加一句简介")
    recap = "\n".join(lines[heads[-1] + 1 :]).strip()
    if not recap or re.search(r"\n\s*\n|^#|^[-*]\s|^```", recap, re.M):
        raise ValueError("总结回顾需要恰好一段正文")
    prose = re.sub(r"^```[^\n]*\n.*?^```[ \t]*$", "", text, flags=re.M | re.S)
    stamp = r"(?:\d{1,2}:)?\d{1,2}:[0-5]\d(?![\d:])"
    timeline = (
        r"(?m)^(?:#{1,6}\s+|>\s*|[-*]\s+)?" + stamp + r"(?=\s*[｜|—–-]|\s|$)|"
        r"(?:原片|视频|片中|时间码|播放进度|跳转到)\s*(?:的|第|在|到)?\s*"
        + stamp
        + r"|[（(\[]"
        + stamp
        + r"[）)\]]"
    )
    if re.search(timeline, prose):
        raise ValueError("读者正文仍含视频时间码，请改用内容说明")
    if re.search(r"<(?:img|video|iframe)\b", prose, re.I):
        raise ValueError("截图请用 Markdown 相对图片链接")
    images = re.findall(r"!\[([^\]\n]+)\]\(([^)\n]+)\)", prose)
    if prose.count("![") != len(images):
        raise ValueError("请为每张图填写图意，并直接引用 img/ 下的文件")
    for _, path in images:
        if (
            not re.fullmatch(r"img/[\w.-]+\.jpg", path)
            or safe_name(Path(path).stem) != Path(path).stem
        ):
            raise ValueError("图片需使用 img/安全名称.jpg 相对路径")
    return lines[0][2:].strip(), {p for _, p in images}


def diagrams(text, directory):
    blocks = re.findall(r"^```mermaid\s*\n(.*?)^```\s*$", text, re.M | re.S)
    if not blocks:
        return
    cli = os.environ.get("DOUYIN_MMDC") or shutil.which("mmdc")
    if not cli:
        raise ValueError("笔记含 Mermaid，需安装 mmdc 渲染校验，或改用简短文字")
    with TemporaryDirectory(dir=directory, prefix="diagram-") as temp:
        for i, block in enumerate(blocks):
            src, dest = Path(temp) / f"{i}.mmd", Path(temp) / f"{i}.svg"
            src.write_text(block, encoding="utf-8")
            command([cli, "-i", src, "-o", dest], timeout=90)
            if not dest.is_file() or "<svg" not in dest.read_text(encoding="utf-8"):
                raise ValueError("Mermaid 未渲染出 SVG")


def frame_spec(item, evidence):
    if "frame" in item:
        frame = next((f for f in evidence["frames"] if f["id"] == item["frame"]), None)
        if frame is None:
            raise ValueError("截图编号不在本作品证据中")
        at = frame["at"]
    else:
        at = float(item["at"])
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


def finish(
    job, draft, frames, new=False, *, original_title=None,
    published_date=None, min_body_percent=None,
):
    previous = job.prior()
    if previous and (not new or not job.path.exists()):
        return {"status": "existing", "note": str(previous)}
    evidence = read(job.path / "evidence.json")
    text = draft.read_text(encoding="utf-8-sig").strip() + "\n"
    submitted = evidence["source"]
    local = job.key.startswith("local-")
    source = submitted if local else canonical_video_url(job.key)
    # Drafts with a previously valid public link can still be published.
    alternate = (
        submitted
        if not local and not urlsplit(submitted).path.startswith("/user/")
        else None
    )
    _, wanted = inspect_markdown(text, source, local, alternate_source=alternate)
    if min_body_percent is None:
        min_body_percent = evidence.get("depth", {}).get("minimum_percent", DEFAULT_BODY_PERCENT)
    depth = check_depth(text, evidence.get("speech", {}), min_body_percent)
    entries = read(frames) if frames else []
    if not isinstance(entries, list) or len(
        {e["path"].casefold() for e in entries}
    ) != len(entries):
        raise ValueError("截图清单需为数组，名称不能重复")
    if {e["path"] for e in entries} != wanted:
        raise ValueError("截图清单与 Markdown 图链不一致")
    diagrams(text, job.path)
    media = evidence["media"]
    with TemporaryDirectory(prefix="frames-", dir=job.path) as staging:
        from PIL import Image

        pictures = Path(staging)
        for item in entries:
            at, crop = frame_spec(item, evidence)
            dest = pictures / Path(item["path"]).name
            snap(job.path / "media.mkv", at, dest, crop)
            with Image.open(dest) as im:
                im.verify()
        staged = [
            p.name
            for p in (draft, frames)
            if p
            and p.resolve().parent == job.path
            and p.name in {"draft.md", "frames.json"}
        ]
        result = store_note(
            job,
            text,
            pictures,
            original_title or media.get("title"),
            published_date or media.get("published_date"),
            staged=staged,
        )
    return {"status": "published", "screenshots": len(entries), "depth": depth, **result}


def recover_publication(job):
    journal = job.path / "publishing.json"
    if not journal.is_file():
        return
    txn = read(journal)
    if txn.get("layout") == 2:
        with job.locked(library=True):
            return complete_move(job, txn)
    rel = Path(txn["note"])
    if (
        rel.is_absolute()
        or len(rel.parts) != 2
        or ".." in rel.parts
        or rel.name != "笔记.md"
    ):
        raise ValueError("发布记录路径无效")
    if (job.root / rel).is_file():
        save(job.record, {"note": txn["note"]})
        return job.clean(set(txn.get("staged", [])) & {"draft.md", "frames.json"})
