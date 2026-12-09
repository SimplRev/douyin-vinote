"""Install the canonical package or project it into a personal alias."""

import argparse
from contextlib import contextmanager
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / "douyin-vinote"
MARKER = ".installation.json"


def managed(folder):
    result = {}
    for path in sorted(folder.rglob("*")):
        rel = path.relative_to(folder)
        if (
            "__pycache__" in rel.parts
            or path.name == ".DS_Store"
            or rel.as_posix() == MARKER
        ):
            continue
        if path.is_symlink():
            raise ValueError(f"发现符号链接，请先检查：{rel}")
        if path.is_file():
            result[rel.as_posix()] = sha256(path.read_bytes()).hexdigest()
    return result


def read_state(target):
    marker = target / MARKER
    if not marker.is_file() or marker.is_symlink():
        raise ValueError(f"已有目录缺少安装清单，请保留并检查：{target}")
    state = json.loads(marker.read_text(encoding="utf-8"))
    actual = managed(target)
    changed = sorted(
        k
        for k in set(state["files"]) | set(actual)
        if state["files"].get(k) != actual.get(k)
    )
    if changed:
        raise ValueError("安装副本有独有修改，已保留：" + "、".join(changed[:8]))
    return state


@contextmanager
def install_lock(directory):
    with (directory / ".douyin-vinote-install.lock").open("a+b") as f:
        if not f.tell():
            f.write(b"\0")
            f.flush()
        f.seek(0)
        if os.name == "nt":
            import msvcrt

            msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl

            fcntl.flock(f, fcntl.LOCK_EX)
        yield


def source_revision():
    if not shutil.which("git") or not (ROOT / ".git").exists():
        return None

    def git(*args):
        return subprocess.run(
            ["git", "-C", str(ROOT), *args], capture_output=True, text=True
        )

    status = git(
        "status",
        "--porcelain",
        "--untracked-files=all",
        "--",
        "douyin-vinote",
        "install.py",
    )
    if status.returncode or status.stdout.strip():
        return None
    head = git("rev-parse", "--verify", "HEAD")
    return head.stdout.strip() if head.returncode == 0 else None


def install(args):
    name = args.alias
    if not re.fullmatch(r"[a-z0-9]+(?:[-_][a-z0-9]+)*", name) or len(name) > 64:
        raise ValueError("别名只使用小写字母、数字和中间的连字符或下划线")
    directory = args.skills_dir.expanduser().resolve()
    directory.mkdir(parents=True, exist_ok=True)
    target = directory / name
    if target.resolve().is_relative_to(ROOT) and not target.resolve().is_relative_to(
        ROOT / "tmp"
    ):
        raise ValueError("安装目录不能覆盖源码")
    with install_lock(directory):
        backup = directory / ("." + name + ".install-backup")
        if target.is_symlink() or backup.is_symlink():
            raise ValueError("目标含符号链接，请保留现场")
        if backup.exists():
            if target.exists():
                raise ValueError("发现尚未核对的安装备份，请保留现场：" + str(backup))
            backup.rename(target)
        before = read_state(target) if target.exists() else {}
        revision = source_revision()
        with TemporaryDirectory(dir=directory, prefix=f".{name}.stage-") as tmp:
            stage = Path(tmp) / name
            stage.mkdir()
            for rel in managed(SOURCE):
                output = stage / rel
                output.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(SOURCE / rel, output)
            skill = stage / "SKILL.md"
            skill.write_text(
                skill.read_text(encoding="utf-8").replace(
                    "name: douyin-vinote\n", "name: " + name + "\n", 1
                ),
                encoding="utf-8",
                newline="\n",
            )
            ui = stage / "agents/openai.yaml"
            ui.write_text(
                ui.read_text(encoding="utf-8")
                .replace('"douyin-vinote"', json.dumps(name))
                .replace("$douyin-vinote", "$" + name),
                encoding="utf-8",
                newline="\n",
            )
            output = (
                str(args.output.expanduser().resolve())
                if args.output
                else before.get("output")
            )
            files = managed(stage)
            stamp = sha256(json.dumps(files, sort_keys=True).encode()).hexdigest()
            state = dict(
                name=name,
                output=output,
                files=files,
                package_hash=stamp,
                source_commit=revision or None,
            )
            (stage / MARKER).write_text(
                json.dumps(state, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
            )
            if before == state:
                print("安装副本已是此版本", target, stamp[:12])
                return
            if target.exists():
                if read_state(target) != before:
                    raise ValueError("安装目录在更新期间发生变化，已保留")
                target.rename(backup)
            try:
                if backup.exists() and read_state(backup) != before:
                    raise ValueError("安装过程中发现本地修改，已保留")
                stage.rename(target)
            except BaseException:
                if backup.exists() and not target.exists():
                    backup.rename(target)
                raise
            if backup.exists():
                shutil.rmtree(backup)
        print("已安装", target, stamp[:12])


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--skills-dir", type=Path, default=Path.home() / ".agents/skills"
    )
    parser.add_argument("--alias", default="douyin-vinote")
    parser.add_argument("--output", type=Path)
    try:
        install(parser.parse_args())
    except (ValueError, OSError, KeyError) as exc:
        print(str(exc), file=sys.stderr)
        raise SystemExit(1)
