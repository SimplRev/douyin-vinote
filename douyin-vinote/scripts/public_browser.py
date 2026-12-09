"""Isolate the upstream public-browser adapter and close only this worker's children."""

import json
import os
from pathlib import Path
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from tempfile import TemporaryDirectory

from runtime import attach


def stop_children(pid):
    import psutil

    try:
        children = psutil.Process(pid).children(recursive=True)
    except psutil.NoSuchProcess:
        return
    for child in reversed(children):
        try:
            child.terminate()
        except psutil.NoSuchProcess:
            pass
    _, alive = psutil.wait_procs(children, timeout=2)
    for child in alive:
        try:
            child.kill()
        except psutil.NoSuchProcess:
            pass
    psutil.wait_procs(alive, timeout=2)


def public_detail(identifier, scratch, browser=None):
    scratch.mkdir(exist_ok=True)
    env = os.environ.copy()
    bypass = env.get("NO_PROXY") or env.get("no_proxy", "")
    env["NO_PROXY"] = env["no_proxy"] = ",".join(
        filter(None, (bypass, "localhost", "127.0.0.1", "::1"))
    )
    for k in ("TEMP", "TMP", "TMPDIR"):
        env[k] = str(scratch)
    if browser:
        env["DOUYIN_BROWSER"] = browser
    env["PYTHONIOENCODING"] = "utf-8"
    with subprocess.Popen(
        [sys.executable, str(Path(__file__).resolve()), identifier],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        encoding="utf-8",
        env=env,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    ) as proc:
        try:
            stdout, stderr = proc.communicate(timeout=110)
        except (subprocess.TimeoutExpired, KeyboardInterrupt) as exc:
            stop_children(proc.pid)
            proc.kill()
            proc.communicate()
            if isinstance(exc, KeyboardInterrupt):
                raise
            raise ValueError("公开作品浏览器取片超时，可用原任务页交接") from exc
        if proc.returncode:
            raise ValueError(
                stderr.strip().splitlines()[-1]
                if stderr.strip()
                else "公开作品没有可用媒体"
            )
    return json.loads(stdout)


def dated_detail(identifier, url):
    # The pinned ViNote detail() discards create_time. Read the same work response once.
    from backend.services import douyin_web

    with TemporaryDirectory(prefix="douyin-browser-") as directory:
        proc, ws_url = douyin_web._launch(Path(directory))
        try:
            item = douyin_web._read_detail(ws_url, url)["aweme_detail"]
        finally:
            stop_children(proc.pid)
            if proc.poll() is None:
                proc.kill()
            proc.wait(timeout=10)
    if str(item.get("aweme_id")) != identifier:
        raise douyin_web.DouyinError("作品详情编号不匹配")
    video = item.get("video") or {}
    choices = [
        video,
        *sorted(
            video.get("bit_rate") or [],
            key=lambda r: r.get("bit_rate") or 0,
            reverse=True,
        ),
    ]
    urls = next(
        (
            a["url_list"]
            for choice in choices
            if (a := choice.get("play_addr")) and a.get("url_list")
        ),
        [],
    )
    if not urls:
        raise douyin_web.DouyinError("作品详情没有可用的播放地址")
    created = item.get("create_time")
    day = (
        datetime.fromtimestamp(created, timezone(timedelta(hours=8))).date()
        if isinstance(created, (float, int)) and 0 < created < 253402214400
        else None
    )
    return dict(
        id=identifier,
        title=(item.get("item_title") or item.get("desc") or "").strip(),
        published_date=day.isoformat() if day else None,
        duration_ms=item.get("duration"),
        play_urls=urls,
    )


if __name__ == "__main__":
    from common import canonical_video_url

    try:
        url = canonical_video_url(sys.argv[1])
    except ValueError as exc:
        raise SystemExit(str(exc))
    attach()
    from backend.services.douyin_web import DouyinError

    try:
        print(
            json.dumps(
                dated_detail(sys.argv[1], url),
                ensure_ascii=False,
            )
        )
    except Exception as exc:
        # Keep signed addresses out of returned diagnostics.
        msg = (
            str(exc)
            if isinstance(exc, DouyinError) and "://" not in str(exc)
            else type(exc).__name__
        )
        raise SystemExit("ViNote 公开取片：" + msg)
    finally:
        stop_children(os.getpid())
