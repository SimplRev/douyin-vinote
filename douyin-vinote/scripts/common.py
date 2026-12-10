"""Paths, identity, job ownership and serialization."""

from contextlib import contextmanager
from hashlib import sha256
from pathlib import Path
from tempfile import NamedTemporaryFile, mkdtemp
from urllib.parse import parse_qs, urlsplit
import json
import os
import re
import time
import shutil

SKILL = Path(__file__).resolve().parents[1]
VIDEO_ID = re.compile(r"[0-9]{10,25}")
ID = re.compile(r"(?:[0-9]{10,25}|local-[a-f0-9]{20})\Z")
LINK = re.compile(r"https?://[^\s<>\"，。；！、）】]+")
SITES = {
    "www.douyin.com",
    "douyin.com",
    "m.douyin.com",
    "v.douyin.com",
    "www.iesdouyin.com",
    "www.amemv.com",
}


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(
        dir=path.parent, delete=False, mode="w", encoding="utf-8"
    ) as f:
        temp = Path(f.name)
        try:
            json.dump(data, f, ensure_ascii=False, indent=2, allow_nan=False)
        except BaseException:
            f.close()
            temp.unlink(missing_ok=True)
            raise
    try:
        os.replace(temp, path)
    finally:
        temp.unlink(missing_ok=True)


def digest(path):
    h = sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def safe_name(value):
    name = (
        re.sub(r'[\x00-\x1f<>:"/\\|?*#%\[\]()]', "_", value)
        .strip(" .")[:65]
        .rstrip(" .")
    )
    if not name or name.split(".")[0].upper() in {
        "CON",
        "PRN",
        "AUX",
        "NUL",
        "CONIN$",
        "CONOUT$",
        *(f"{p}{n}" for p in ("COM", "LPT") for n in "123456789¹²³"),
    }:
        name = "_" + name
    return name


def canonical_video_url(key):
    if not VIDEO_ID.fullmatch(key):
        raise ValueError("无效的视频作品 ID")
    return f"https://www.douyin.com/video/{key}"


def source_title(raw_title):
    title = re.sub(r"\s+[-–|]\s*抖音\s*$", "", (raw_title or "").strip())
    line = next((s.strip() for s in title.splitlines() if s.strip()), "")
    return re.sub(r"\s+#[^\s#]+(?:\s*#[^\s#]+)*\s*$", "", line).strip()


def parse_url(value):
    u = urlsplit(value)
    if (
        u.scheme not in ("https", "http")
        or u.hostname not in SITES
        or u.username
        or u.password
        or u.port not in (None, 443, 80)
    ):
        raise ValueError("需要抖音单条作品或分享链接")
    m = re.search(rf"/(?:share/)?(video|note)/({VIDEO_ID.pattern})(?:/|$)", u.path)
    if m and m[1] == "note":
        raise ValueError("链接指向图文作品，当前仅支持视频")
    modal = parse_qs(u.query, keep_blank_values=True).get("modal_id")
    if modal is not None:
        if (
            len(modal) != 1
            or not VIDEO_ID.fullmatch(modal[0])
            or (m and m[2] != modal[0])
        ):
            raise ValueError("链接中的作品编号无效或有歧义，请复制单条作品的链接")
        return modal[0]
    if not m and u.path.startswith("/user/"):
        raise ValueError(
            "这个链接只指向个人列表，请点开一条作品，再复制带 modal_id 或 /video/ 的链接"
        )
    return m[2] if m else None


def identify(value):
    urls = LINK.findall(value)
    if urls:
        url = urls[0].rstrip(".,);]")
        key = parse_url(url)
        if key is None and urlsplit(url).hostname == "v.douyin.com":
            import httpx
            from urllib.parse import urljoin

            current = url
            with httpx.Client(
                timeout=15, headers={"User-Agent": "Mozilla/5.0"}
            ) as client:
                for _ in range(6):
                    with client.stream("GET", current) as response:
                        if not response.is_redirect:
                            break
                        current = urljoin(current, response.headers["location"])
                    key = parse_url(current)
                    if key:
                        break
        if not key:
            raise ValueError("未识别出视频作品 ID，请提供完整作品链接")
        return key, url
    source = Path(value).expanduser()
    if not source.is_file():
        raise ValueError("未识别出视频链接或本地文件")
    return "local-" + digest(source)[:20], str(source.resolve())


def output_root(override):
    config = SKILL / ".installation.json"
    default = read(config).get("output") if config.is_file() else None
    return (
        Path(override or default or Path.cwd() / "outputs/抖音笔记")
        .expanduser()
        .resolve()
    )


def remove_tree(path):
    for attempt in range(5):
        try:
            shutil.rmtree(path)
            return
        except FileNotFoundError:
            return
        except PermissionError:
            if attempt == 4:
                raise
            time.sleep(0.15 * (attempt + 1))


class Job:
    def __init__(self, root, key):
        if not ID.fullmatch(key):
            raise ValueError("无效的作品 ID")
        self.root, self.key = root.resolve(), key
        base = self.root / ".douyin-vinote"
        self.path = base / "jobs" / key
        self.record = base / "published" / (key + ".json")
        self.lock = base / "locks" / key
        for path in (self.path, self.record, self.lock):
            if not path.resolve().is_relative_to(self.root) or any(
                p.is_symlink()
                for p in (path, *path.parents)
                if p.is_relative_to(self.root)
            ):
                raise ValueError("任务路径含符号链接，已保留现场")

    @contextmanager
    def locked(self, *, library=False):
        path = self.lock.with_name(".library") if library else self.lock
        if path.is_symlink():
            raise ValueError("锁文件含符号链接")
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a+b") as lock:
            if not lock.tell():
                lock.write(b"\0")
                lock.flush()
            lock.seek(0)
            try:
                if os.name == "nt":
                    import msvcrt

                    msvcrt.locking(
                        lock.fileno(), msvcrt.LK_LOCK if library else msvcrt.LK_NBLCK, 1
                    )
                else:
                    import fcntl

                    fcntl.flock(
                        lock,
                        fcntl.LOCK_EX if library else fcntl.LOCK_EX | fcntl.LOCK_NB,
                    )
            except OSError as exc:
                raise ValueError("同一作品正在另一进程处理中") from exc
            try:
                yield
            finally:
                if os.name == "nt":
                    lock.seek(0)
                    msvcrt.locking(lock.fileno(), msvcrt.LK_UNLCK, 1)

    def prior(self):
        if self.record.is_file():
            data = read(self.record)
            rel = Path(data["note"])
            if (
                not rel.is_absolute()
                and ".." not in rel.parts
                and (self.root / rel).is_file()
            ):
                return self.root / rel
        return None

    def start(self, source):
        marker = self.path / "job.json"
        if self.path.exists():
            if not marker.is_file() or read(marker).get("id") != self.key:
                raise ValueError("已有目录缺少本作品标记，已保留")
            return read(marker)
        self.path.mkdir(parents=True)
        meta = {"id": self.key, "source": source}
        save(marker, meta)
        return meta

    def protect_input(self, path):
        """Preserve a user input even if it was put inside this job."""
        path = Path(path).expanduser().resolve()
        if not path.is_relative_to(self.path):
            return
        marker = self.path / "job.json"
        state = read(marker)
        protected = set(state.get("user_inputs", []))
        protected.add(path.relative_to(self.path).as_posix())
        state["user_inputs"] = sorted(protected)
        save(marker, state)

    def review_dir(self, create=False):
        marker = self.path / "job.json"
        state = read(marker)
        name = state.get("review_dir")
        if isinstance(name, str) and re.fullmatch(r"review-[a-zA-Z0-9_-]+", name):
            directory = self.path / name
            if directory.is_dir() and not directory.is_symlink():
                return directory
        if create:
            directory = Path(mkdtemp(dir=self.path, prefix="review-"))
            state["review_dir"] = directory.name
            try:
                save(marker, state)
            except BaseException:
                directory.rmdir()
                raise
            return directory
        return None

    def clean(self, staged_inputs=()):
        marker = self.path / "job.json"
        if not marker.is_file() or read(marker).get("id") != self.key:
            raise ValueError("缺少作品标记，未执行清理")
        protected = set(read(marker).get("user_inputs", []))
        fixed = {
            "media.mkv",
            "media.pending.mkv",
            "media.json",
            "embedded.srt",
            "speech.wav",
            "audio.part",
            "video.part",
            "evidence.json",
            "brief.txt",
            *staged_inputs,
        }
        generated = re.compile(
            r"(?:sheet-\d+|decoded-\d+|detail-[0-9.]+-[0-9-]*)\.jpg"
            r"|asr-(?:zh|en|ja|auto)(?:-[a-f0-9]+)?\.json|ocr-(?:vision|tesseract)-[a-f0-9]+\.json"
        )
        directory = self.review_dir()
        if directory:
            for item in directory.iterdir():
                if (item.is_file() and not item.is_symlink()
                    and item.relative_to(self.path).as_posix() not in protected
                    and re.fullmatch(
                        r"review-index-v1\.json|range-text-v1-(?:vision|tesseract)-\d+-\d+\.json"
                        r"|(?:review-range-\d+-\d+|review-sheet-\d+|reviewed-\d+)\.jpg", item.name)):
                    item.unlink()
            if not any(directory.iterdir()):
                directory.rmdir()
        for path in self.path.iterdir():
            if path.is_symlink() or path.name in protected:
                continue
            if path.is_file() and (
                path.name in fixed or generated.fullmatch(path.name)
            ):
                path.unlink()
            if path.name in {"previews", "previews-fast"} and path.is_dir():
                for item in path.iterdir():
                    if (
                        not item.is_symlink()
                        and item.is_file()
                        and item.relative_to(self.path).as_posix() not in protected
                    ):
                        if item.name in {
                            "selection.json",
                            "complete.json",
                        } or re.fullmatch(r"\d{6,}\.jpg", item.name):
                            item.unlink()
                if not any(path.iterdir()):
                    path.rmdir()
            if path.name == "browser-tmp" and path.is_dir():
                for item in path.glob("douyin-browser-*"):
                    rel = item.relative_to(self.path).as_posix()
                    if (
                        item.is_dir()
                        and not item.is_symlink()
                        and not any(p.startswith(rel + "/") for p in protected)
                    ):
                        remove_tree(item)
                if not any(path.iterdir()):
                    path.rmdir()
        remains = [
            p
            for p in self.path.iterdir()
            if p.name not in {"job.json", "publishing.json"}
        ]
        if not remains:
            remove_tree(self.path)
            return
        # Preserve unrecognized files in their original relative layout without blocking a later revision.
        from uuid import uuid4

        base = self.record.parent.parent / "preserved"
        if base.is_symlink():
            raise ValueError("保留目录含符号链接，已保留原现场")
        base.mkdir(exist_ok=True)
        dest = base / (self.key + "-" + uuid4().hex[:10])
        self.path.rename(dest)
        return str(dest)
