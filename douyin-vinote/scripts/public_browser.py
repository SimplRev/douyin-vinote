"""Isolate the upstream public-browser adapter and close only this worker's children."""

import json
import os
from pathlib import Path
import subprocess
import sys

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


if __name__ == "__main__":
    from common import canonical_video_url

    try:
        url = canonical_video_url(sys.argv[1])
    except ValueError as exc:
        raise SystemExit(str(exc))
    attach()
    from backend.services.douyin_web import detail, DouyinError

    try:
        print(
            json.dumps(
                detail(url),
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
