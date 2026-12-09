"""Write and recover root Markdown notes with a matching assets directory."""

from datetime import date
from hashlib import sha256
from pathlib import Path
import re
import shutil
import unicodedata
from uuid import uuid4

from common import canonical_video_url, digest, read, save


# A draft's simple img/ references are substituted only outside fenced/inline code.
TOKENS = re.compile(
    r"^`{3,}[^\n]*\n.*?^`{3,}[^\S\n]*$|^~{3,}[^\n]*\n.*?^~{3,}[^\S\n]*$|"
    r"(`+)[^`\n]*?\1|!\[[^\]\n]*\]\(<?(?P<path>img/[\w.\-]+\.jpg)>?\)",
    re.M | re.S,
)


def file_stem(raw_title, day, fallback):
    title = re.sub(r"\s+[-–|]\s*抖音\s*$", "", (raw_title or "").strip())
    line = next((s.strip() for s in title.splitlines() if s.strip()), "")
    line = re.sub(r"\s+#[^\s#]+(?:\s*#[^\s#]+)*\s*$", "", line).strip()
    title = line or fallback
    clean = unicodedata.normalize("NFC", re.sub(r'[\x00-\x1f<>:"/\\|?*]', "_", title))
    clean = " ".join(clean.split()).strip(" .") or fallback
    if len(clean) > 48:
        clean = clean[:39].rstrip(" .") + "..." + clean[-6:].lstrip(" .")
    if day:
        if not isinstance(day, str) or not re.fullmatch(
            r"\d{4}-\d{2}-\d{2}|\d{8}", day
        ):
            raise ValueError("原片发布日期需要 YYYY-MM-DD")
        parsed = date.fromisoformat(day)
        day = parsed.isoformat()
        prefix = day.replace("-", "")
    else:
        day, prefix = None, "日期未知"
    return f"{prefix}_{clean}", {"title": title, "published_date": day}


def rewrite_images(text, stem, images, *, migrating):
    def replace(match):
        path = match["path"]
        if path is None:
            return match[0]
        name = path[4:]
        if not (images / name).is_file() or (images / name).is_symlink():
            raise ValueError(f"找不到安全的本地截图 {path}")
        # Angle-bracket destinations preserve spaces; encode fragment/percent characters.
        target = f"assets/{stem}/{name}".replace("%", "%25").replace("#", "%23")
        return match[0][: match[0].rfind("](") + 2] + "<" + target + ">)"

    if migrating:
        remaining = TOKENS.sub("", text)
        destinations = re.findall(
            r"\]\(\s*<?([^\s)>]+)|^\s*\[[^\]]+\]:\s*<?([^\s>]+)", remaining, re.M
        )
        if any(
            not re.match(r"^(?:[a-z][a-z0-9+.-]*:|#|//)", a or b, re.I)
            for a, b in destinations
        ) or re.search(
            r"!?\[\[|<(?:img|audio|video)\b|\b(?:src|href)\s*=", remaining, re.I
        ):
            raise ValueError("旧笔记包含额外的本地引用，请先核对，原件已保留")
    return TOKENS.sub(replace, text)


def plain(path):
    if path.is_symlink():
        raise ValueError(f"发布位置含符号链接，已保留 {path.name}")
    return path


def legacy_note(job, relative):
    rel = Path(relative)
    if (
        rel.is_absolute()
        or len(rel.parts) != 2
        or rel.parts[0].startswith(".")
        or rel.name != "笔记.md"
    ):
        raise ValueError("旧笔记路径无效")
    folder = plain(job.root / rel.parent)
    return plain(folder / rel.name)


def choose_stem(job, base):
    reserved = set()
    for path in job.path.parent.glob("*/publishing.json"):
        entry = read(path)
        if entry.get("layout") == 2:
            reserved.add(entry["note"].casefold())
    version = 1
    while True:
        stem = base if version == 1 else f"{base}_v{version}"
        note, assets = job.root / (stem + ".md"), job.root / "assets" / stem
        if not (
            note.name.casefold() in reserved
            or note.exists()
            or note.is_symlink()
            or assets.exists()
            or assets.is_symlink()
        ):
            return stem
        version += 1


def store_note(job, text, pictures, title, day, *, staged=(), old=None):
    base, metadata = file_stem(title, day, job.key)
    with job.locked(library=True):
        plain(job.root / "assets").mkdir(exist_ok=True)
        stem = choose_stem(job, base)
        rewritten = rewrite_images(text, stem, pictures, migrating=old is not None)
        stage = job.path / ("layout-" + uuid4().hex)
        stage.mkdir()
        journal = job.path / "publishing.json"
        try:
            doc = stage / "note.md"
            doc.write_bytes(rewritten.encode("utf-8"))
            txn = dict(
                layout=2,
                note=stem + ".md",
                stage=stage.name,
                sha256=digest(doc),
                metadata=metadata,
                staged=list(staged),
            )
            if old is None:
                pictures.rename(stage / "img")
            else:
                txn.update(
                    legacy=old.relative_to(job.root).as_posix(),
                    old_sha256=sha256(text.encode("utf-8")).hexdigest(),
                )
                shutil.copystat(old, doc)
                if pictures.is_dir():
                    txn["move_legacy_images"] = True
                else:
                    (stage / "img").mkdir()
            save(journal, txn)
        except BaseException:
            if not journal.exists():
                shutil.rmtree(stage)
            raise
        retained = complete_move(job, txn)
    return {
        "note": str(job.root / txn["note"]),
        **metadata,
        **({"preserved": retained} if retained else {}),
    }


def complete_move(job, txn):
    """Caller holds the work and library locks. Resume either rename before indexing."""
    filename = txn["note"]
    if (
        Path(filename).name != filename
        or not filename.endswith(".md")
        or not re.fullmatch(r"layout-[0-9a-f]{32}", txn["stage"])
    ):
        raise ValueError("笔记发布记录路径无效")
    stage = plain(job.path / txn["stage"])
    note = plain(job.root / filename)
    assets = plain(plain(job.root / "assets") / note.stem)
    src = legacy_note(job, txn["legacy"]) if "legacy" in txn else None
    if src and src.exists() and digest(src) != txn["old_sha256"]:
        raise ValueError("旧笔记在迁移时被修改，已保留两个位置")
    pictures = plain(
        src.parent / "img" if src and txn.get("move_legacy_images") else stage / "img"
    )
    if pictures.is_dir():
        if assets.exists():
            raise ValueError("资源目录已被占用，保留迁移现场")
        pictures.rename(assets)
    if not assets.is_dir():
        raise ValueError("未找到此次发布的资源目录")
    doc = plain(stage / "note.md")
    if doc.is_file():
        if note.exists():
            raise ValueError("笔记路径已被占用，保留迁移现场")
        doc.rename(note)
    if not note.is_file() or digest(note) != txn["sha256"]:
        raise ValueError("笔记内容在发布时发生变化，已保留现场")
    save(job.record, {"note": note.name, **txn["metadata"]})
    if src and src.exists():
        if digest(src) != txn["old_sha256"]:
            raise ValueError("旧笔记在迁移时被修改，已保留原件")
        src.unlink()
    if src and src.parent.exists() and not any(src.parent.iterdir()):
        src.parent.rmdir()
    if stage.is_dir():
        stage.rmdir()
    return job.clean(set(txn.get("staged", [])) & {"draft.md", "frames.json"})


def migrate(job, title, day):
    note = job.prior()
    if note is None:
        raise ValueError("找不到已登记的旧笔记")
    if note.parent == job.root:
        return {"status": "existing", "note": str(note)}
    old = legacy_note(job, note.relative_to(job.root))
    marker = job.path / "job.json"
    if job.path.exists() and (
        not marker.is_file()
        or read(marker).get("migrating") != note.relative_to(job.root).as_posix()
    ):
        raise ValueError("此作品还有未完成的任务，请先完成再迁移")
    images = plain(old.parent / "img")
    if any(
        p.name not in {"img", "笔记.md", ".DS_Store"} for p in old.parent.iterdir()
    ) or (
        images.exists()
        and (not images.is_dir() or any(p.is_symlink() for p in images.rglob("*")))
    ):
        raise ValueError("旧目录有其他附件或链接，已保留原布局")
    text = old.read_bytes().decode("utf-8")
    base, _ = file_stem(title, day, job.key)
    rewrite_images(text, base, images, migrating=True)
    info = job.start(
        canonical_video_url(job.key) if not job.key.startswith("local-") else str(old)
    )
    save(marker, {**info, "migrating": note.relative_to(job.root).as_posix()})
    result = store_note(job, text, images, title, day, old=old)
    return {"status": "migrated", **result}
