"""Offline acceptance. Runs real FFmpeg, CLI, installer, validation and cleanup."""

import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "douyin-vinote"
sys.path.insert(0, str(PACKAGE / "scripts"))
from common import identify, Job, safe_name, save  # noqa: E402
from depth import body_units, check_depth, speech_budget  # noqa: E402
from evidence import captions, writing_brief  # noqa: E402
from media import ff, probe, chromium  # noqa: E402
from publish import inspect_markdown, diagrams  # noqa: E402

ID = "7708631832333956459"
URL = "https://www.douyin.com/jingxuan?modal_id=" + ID


def shell(args, cwd, good=True):
    result = subprocess.run(
        [str(x) for x in args],
        cwd=cwd,
        capture_output=True,
        encoding="utf-8",
        errors="replace",
    )
    if (result.returncode == 0) != good:
        raise AssertionError(f"{result.returncode}: {result.stdout} {result.stderr}")
    return result.stdout.strip() if good else result.stdout + result.stderr


def md(url, local=False):
    source = (
        "> 来源：用户提供的本地视频" if local else f"> 原视频：[打开抖音原片]({url})"
    )
    return f"# 开关与作者的偏好\n\n{source}\n\n一位作者展示了自己喜欢的设置。\n\n## 作者偏爱深色\n\n这是一种偏好。\n\n![开关点亮后的局部](img/开关.jpg)\n\n## 总结回顾\n\n从开关的变化可以看出偏好如何体现在界面上。\n"


class Workflow(unittest.TestCase):
    def setUp(self):
        (ROOT / "tmp").mkdir(exist_ok=True)
        self.scratch = TemporaryDirectory(dir=ROOT / "tmp", prefix="验收 空间-")
        self.base = Path(self.scratch.name)
        self.addCleanup(self.scratch.cleanup)
        self.raw = self.base / "源 片.mkv"
        self.out = self.base / "笔 记"
        self.cli = PACKAGE / "scripts/note.py"

    def note(self, *args, good=True):
        return shell([sys.executable, self.cli, *args], self.base, good)

    def fixture(self):
        # One small yellow switch appears for 1/2 second, the rest stays identical.
        ff(
            [
                "-f",
                "lavfi",
                "-i",
                "color=c=0x303030:s=480x240:r=24:d=5",
                "-vf",
                "drawgrid=w=40:h=40:t=1:c=0x555555,drawbox=x=327:y=42:w=18:h=12:color=yellow:t=fill:enable='between(t,2,2.49)'",
                "-c:v",
                "ffv1",
                self.raw,
            ]
        )

    def test_urls_batch_and_windows_filenames(self):
        self.assertEqual(identify(URL), (ID, URL))
        alt = "https://www.douyin.com/video/" + ID
        results = json.loads(
            self.note(
                "plan",
                f"分享 {URL} {alt}",
                "无效链接",
                alt,
                "--output",
                self.out,
                good=False,
            )
        )
        self.assertEqual(
            [r["status"] for r in results],
            ["pending", "duplicate", "failed", "duplicate"],
        )
        self.assertEqual(safe_name("CON.txt"), "_CON.txt")
        self.assertNotIn(":", safe_name("参数:20 / 40?"))
        with self.assertRaises(ValueError):
            Job(self.out, "../../elsewhere")
        fake = self.base / "Windows" / "Microsoft/Edge/Application/msedge.exe"
        fake.parent.mkdir(parents=True)
        fake.touch()
        with patch.dict(
            os.environ,
            {"ProgramFiles": str(self.base / "Windows"), "DOUYIN_BROWSER": ""},
        ):
            self.assertEqual(chromium(), str(fake))

    def test_collection_modal_produces_one_browser_target(self):
        profile = "https://www.douyin.com/user/self/"
        favorite = profile + "?from_tab_name=main&modal_id=" + ID + "&showTab=like"
        direct = "https://www.douyin.com/video/" + ID
        planned = json.loads(self.note("plan", favorite, direct, "--output", self.out))
        self.assertEqual([r["status"] for r in planned], ["pending", "duplicate"])
        self.assertEqual([r["canonical_url"] for r in planned], [direct, direct])
        self.assertEqual(planned[0]["source"], favorite)
        waiting = json.loads(self.note("prepare", favorite, "--output", self.out))[0]
        self.assertEqual(
            (waiting["status"], waiting["canonical_url"]), ("needs_browser", direct)
        )
        other = "1234567890123456789"
        results = json.loads(
            self.note(
                "plan",
                profile,
                favorite + "&modal_id=" + other,
                direct + "?modal_id=" + other,
                direct,
                "--output",
                self.out,
                good=False,
            )
        )
        self.assertEqual(
            [r["status"] for r in results], ["failed", "failed", "failed", "pending"]
        )
        self.assertIn("列表", results[0]["error"])

    def test_collection_source_link_survives_resume(self):
        self.fixture()
        favorite = "https://www.douyin.com/user/self/?modal_id=" + ID + "&showTab=like"
        direct = "https://www.douyin.com/video/" + ID
        raw = json.loads(self.note("plan", self.raw, "--output", self.out))[0]
        self.assertNotIn("canonical_url", raw)
        waiting = json.loads(self.note(
            "prepare", favorite, "--min-body-percent", "92", "--output", self.out
        ))[0]
        self.assertEqual(waiting["status"], "needs_browser")
        record = json.loads(
            self.note(
                "prepare",
                favorite,
                "--video",
                self.raw,
                "--no-ocr",
                "--output",
                self.out,
            )
        )[0]
        self.assertEqual(record["canonical_url"], direct)
        self.assertEqual(record["depth"]["minimum_percent"], 92)
        index = Path(record["index"])
        evidence = json.loads(index.read_text(encoding="utf-8"))
        self.assertEqual(evidence["source"], favorite)
        self.assertEqual(evidence.pop("canonical_url"), direct)
        evidence.pop("depth")
        self.assertIn(direct, Path(record["evidence"]).read_text(encoding="utf-8"))
        # A v0.1.0 job has only the submitted URL in its evidence.
        index.write_text(json.dumps(evidence), encoding="utf-8")
        draft = self.base / "笔记草稿.md"
        args = ["publish", ID, "--draft", draft, "--output", self.out]
        draft.write_text(
            md(favorite).replace("![开关点亮后的局部](img/开关.jpg)", ""),
            encoding="utf-8",
        )
        self.assertIn(direct, self.note(*args, good=False))
        draft.write_text(
            md(direct).replace("![开关点亮后的局部](img/开关.jpg)", ""),
            encoding="utf-8",
        )
        published = Path(json.loads(self.note(*args))["note"]).read_text(
            encoding="utf-8"
        )
        self.assertIn(direct, published)
        self.assertNotIn("/user/self", published)

    def test_install_alias_update_and_conflict(self):
        src = self.base / "工程"
        src.mkdir()
        shutil.copytree(
            PACKAGE, src / "douyin-vinote", ignore=shutil.ignore_patterns("__pycache__")
        )
        shutil.copyfile(ROOT / "install.py", src / "install.py")
        skills = self.base / "Agent skills"
        args = [
            sys.executable,
            src / "install.py",
            "--skills-dir",
            skills,
            "--output",
            self.out,
            "--alias",
            "my_video_notes",
        ]
        shell(args, self.base)
        target = skills / "my_video_notes"
        self.assertIn(
            "name: my_video_notes", (target / "SKILL.md").read_text(encoding="utf-8")
        )
        self.assertIn(
            'display_name: "my_video_notes"',
            (target / "agents/openai.yaml").read_text(encoding="utf-8"),
        )
        self.assertIn("已是此版本", shell(args, self.base))
        change = src / "douyin-vinote/references/editorial.md"
        change.write_text(
            change.read_text(encoding="utf-8") + "\n新规范\n", encoding="utf-8"
        )
        shell(args, self.base)
        local = target / "references/editorial.md"
        self.assertIn("新规范", local.read_text(encoding="utf-8"))
        local.write_text("本地编辑", encoding="utf-8")
        self.assertIn("独有修改", shell(args, self.base, False))
        self.assertEqual(local.read_text(encoding="utf-8"), "本地编辑")
        diag = json.loads(
            shell([sys.executable, target / "scripts/note.py", "doctor"], self.base)
        )
        self.assertEqual(Path(diag["output"]), self.out)
        self.assertEqual(diag["skill"], "my_video_notes")

    def test_overview_keeps_a_quiet_state_and_replaces_an_old_selection(self):
        # A passing bright card is followed by a quieter change to the actual setting.
        ff(["-f", "lavfi", "-i", "color=c=0x303030:s=160x96:r=1:d=64",
            "-vf", "drawbox=w=iw:h=ih:c=white:t=fill:enable='eq(t,1)',"
                   "drawbox=x=60:y=30:w=25:h=20:c=yellow:t=fill:enable='between(t,5,10)'",
            "-c:v", "ffv1", self.raw])
        args = ("prepare", self.raw, "--output", self.out, "--no-ocr")
        first = json.loads(self.note(*args))[0]
        work = Path(first["work"])
        evidence = json.loads(Path(first["index"]).read_text(encoding="utf-8"))
        self.assertTrue(any(5 <= frame["at"] <= 10 for frame in evidence["frames"]))
        old_selection = work / "previews/selection.json"
        save(old_selection, {"count": first["scanned"], "rows": evidence["frames"][:1]})
        (work / "sheet-99.jpg").touch()

        resumed = json.loads(self.note(*args))[0]
        self.assertEqual(resumed["selected"], first["selected"])
        self.assertEqual(resumed["sheets"], first["sheets"])
        self.assertNotIn(str(work / "sheet-99.jpg"), resumed["sheets"])
        brief = Path(resumed["evidence"]).read_text(encoding="utf-8")
        for sheet in resumed["sheets"]:
            self.assertTrue(Path(sheet).is_file())
            self.assertIn(Path(sheet).name, brief)

    def test_real_media_retry_publish_move_and_revision(self):
        self.fixture()
        self.assertFalse(probe(self.raw)["audio"])
        outcome = json.loads(
            self.note("prepare", self.raw, "--output", self.out, "--fast", "--no-ocr")
        )[0]
        self.assertEqual(outcome["method"], "visual-only")
        key = outcome["id"]
        work = Path(outcome["work"])
        data = json.loads((work / "evidence.json").read_text(encoding="utf-8"))
        self.assertTrue(any(2 <= f["at"] < 2.5 for f in data["frames"]), data["frames"])
        self.assertLess(outcome["selected"], outcome["scanned"])
        frame = json.loads(
            self.note(
                "frame",
                key,
                "--at",
                "2.2",
                "--crop",
                320,
                35,
                40,
                30,
                "--output",
                self.out,
            )
        )
        from PIL import Image

        with Image.open(frame["file"]) as im:
            self.assertEqual(im.size, (40, 30))
            r, g, b = im.getpixel((14, 12))
            self.assertGreater(min(r, g) - b, 100)
        draft = self.base / "draft.md"
        draft.write_text(md("", True), encoding="utf-8")
        frames = self.base / "frames.json"
        args = [
            "publish",
            key,
            "--draft",
            draft,
            "--frames",
            frames,
            "--output",
            self.out,
        ]
        frames.write_text('[{"path":"img/开关.jpg","at":20}]', encoding="utf-8")
        self.assertIn("不在视频", self.note(*args, good=False))
        self.assertTrue((work / "media.mkv").is_file())
        frames.write_text(
            '[{"path":"img/开关.jpg","at":2.2,"crop":[320,35,40,30]}]', encoding="utf-8"
        )
        note = Path(json.loads(self.note(*args))["note"])
        self.assertFalse(work.exists())
        self.assertTrue(self.raw.exists())
        note.write_text(
            note.read_text(encoding="utf-8") + "\n手改留存\n", encoding="utf-8"
        )
        repeated = json.loads(self.note("prepare", self.raw, "--output", self.out))[0]
        self.assertEqual(Path(repeated["note"]), note)
        self.note("prepare", self.raw, "--output", self.out, "--new", "--no-ocr")
        revision = Path(json.loads(self.note(*args, "--new"))["note"])
        self.assertNotEqual(note, revision)
        self.assertIn("手改留存", note.read_text(encoding="utf-8"))
        moved = self.base / "移动后的笔记"
        shutil.move(str(revision.parent), moved)
        with Image.open(moved / "assets" / revision.stem / "开关.jpg") as im:
            im.verify()
        self.assertTrue(note.name.startswith("日期未知_源 片"))
        self.assertIn(
            f"(<assets/{revision.stem}/开关.jpg>)",
            (moved / revision.name).read_text(encoding="utf-8"),
        )

    def test_invalid_handoff_and_retry(self):
        self.fixture()
        receipt = self.base / "交接.json"
        receipt.write_text(
            json.dumps({"id": "9999999999999", "page_url": URL}), encoding="utf-8"
        )
        args = ["prepare", URL, "--receipt", receipt, "--output", self.out, "--no-ocr"]
        self.assertIn("ID 不匹配", self.note(*args, good=False))
        receipt.write_text(
            json.dumps(
                {"id": ID, "page_url": URL, "duration": 5, "file": str(self.raw)}
            ),
            encoding="utf-8",
        )
        good = json.loads(self.note(*args))[0]
        self.assertEqual(good["status"], "ready")
        self.assertEqual(
            json.loads(Path(good["index"]).read_text(encoding="utf-8"))["media"][
                "route"
            ],
            "browser-file",
        )

    def test_original_title_date_and_root_assets(self):
        self.fixture()
        receipt = self.base / "交接.json"
        receipt.write_text(
            json.dumps(
                dict(
                    id=ID,
                    page_url=URL,
                    duration=5,
                    file=str(self.raw),
                    title="原片 文件标题 #话题 - 抖音",
                    published_date="2025-03-06",
                )
            )
        )
        self.note(
            "prepare", URL, "--receipt", receipt, "--output", self.out, "--no-ocr"
        )
        draft, frames = self.base / "draft.md", self.base / "frames.json"
        draft.write_text(md(URL), encoding="utf-8")
        frames.write_text('[{"path":"img/开关.jpg","at":2.2}]', encoding="utf-8")
        note = Path(
            json.loads(
                self.note(
                    "publish",
                    ID,
                    "--draft",
                    draft,
                    "--frames",
                    frames,
                    "--output",
                    self.out,
                )
            )["note"]
        )
        self.assertEqual(note, self.out / "20250306_原片 文件标题.md")
        self.assertTrue((self.out / "assets" / note.stem / "开关.jpg").is_file())
        self.assertIn("<assets/20250306_原片 文件标题/开关.jpg>", note.read_text())
        self.assertTrue(note.read_text().startswith("# 开关与作者的偏好"))

    def legacy(self, key, content=None):
        job = Job(self.out, key)
        old = self.out / ("旧目录_" + key) / "笔记.md"
        old.parent.mkdir(parents=True)
        (old.parent / "img").mkdir()
        (old.parent / "img/开关.jpg").write_bytes(b"owned screenshot bytes")
        old.write_bytes((content or md(URL)).encode("utf-8"))
        save(job.record, {"note": old.relative_to(self.out).as_posix()})
        return job, old

    def test_migrate_resumes_after_assets_move(self):
        from library import migrate

        text = (
            md(URL).replace("\n", "\r\n")
            + "\r\n手改的内容和示例 `![示例](img/其他.jpg)`。\r\n"
        )
        job, old = self.legacy(ID, text)
        rename = Path.rename

        def interrupt(path, dest):
            if path.name == "note.md":
                raise OSError("模拟发布中断")
            return rename(path, dest)

        with (
            patch.object(Path, "rename", interrupt),
            job.locked(),
            self.assertRaises(OSError),
        ):
            migrate(job, "C# 入门", "2026-01-03")
        self.assertTrue(old.exists())
        result = json.loads(self.note("plan", URL, "--output", self.out))[0]
        target = Path(result["note"])
        self.assertEqual(target.parent, self.out)
        self.assertEqual(
            target.read_bytes().decode("utf-8"),
            text.replace("](img/开关.jpg)", "](<assets/20260103_C%23 入门/开关.jpg>)"),
        )
        self.assertEqual(
            (self.out / "assets" / target.stem / "开关.jpg").read_bytes(),
            b"owned screenshot bytes",
        )
        self.assertFalse(old.parent.exists())
        self.assertFalse(job.path.exists())
        self.assertEqual(
            json.loads(
                self.note("migrate", ID, "--title", "C# 入门", "--output", self.out)
            )["status"],
            "existing",
        )

    def test_migrate_preserves_attachments_and_same_name(self):
        from concurrent.futures import ThreadPoolExecutor
        from library import file_stem

        jobs = [self.legacy(key) for key in (ID, "1234567890123456789")]
        extra = jobs[0][1].parent / "手写附件.txt"
        extra.write_text("保留", encoding="utf-8")
        root = self.out

        def migrate(pair):
            return json.loads(
                self.note(
                    "migrate",
                    pair[0].key,
                    "--title",
                    "同名",
                    "--published-date",
                    "20250306",
                    "--output",
                    root,
                )
            )

        with self.assertRaisesRegex(AssertionError, "其他附件"):
            migrate(jobs[0])
        self.assertTrue(extra.is_file())
        extra.rename(self.base / extra.name)
        with ThreadPoolExecutor(max_workers=2) as pool:
            notes = [Path(r["note"]) for r in pool.map(migrate, jobs)]
        self.assertEqual(
            {p.name for p in notes}, {"20250306_同名.md", "20250306_同名_v2.md"}
        )
        for note in notes:
            self.assertTrue((root / "assets" / note.stem / "开关.jpg").is_file())
        stem, meta = file_stem("长" * 60 + "保留结尾", None, ID)
        self.assertTrue(
            stem.startswith("日期未知_") and "..." in stem and stem.endswith("保留结尾")
        )
        self.assertEqual(meta["title"], "长" * 60 + "保留结尾")
        with self.assertRaises(ValueError):
            file_stem("错误日期", "2026-02-30", ID)

    def test_caption_priority_and_readers_format(self):
        self.fixture()
        with_audio = self.base / "声音.avi"
        ff(
            [
                "-i",
                self.raw,
                "-f",
                "lavfi",
                "-i",
                "sine=f=440:d=5",
                "-map",
                "0:v",
                "-map",
                "1:a",
                "-c:v",
                "ffv1",
                "-c:a",
                "pcm_s16le",
                "-shortest",
                with_audio,
            ]
        )
        subs = self.base / "原字幕.vtt"
        subs.write_text(
            "WEBVTT\n\n00:00.000 --> 00:04.900\n我偏爱这个开关。\n", encoding="utf-8"
        )
        outcome = json.loads(
            self.note(
                "prepare",
                with_audio,
                "--captions",
                subs,
                "--no-ocr",
                "--output",
                self.out,
            )
        )[0]
        self.assertEqual(outcome["method"], "captions")
        self.assertEqual(
            captions(subs.read_text(encoding="utf-8"))[0]["text"], "我偏爱这个开关。"
        )
        self.assertEqual(inspect_markdown(md(URL), URL, False)[0], "开关与作者的偏好")
        for bad in (
            md(URL).replace("作者偏爱深色", "00:15｜作者偏爱深色"),
            md(URL).replace("img/开关.jpg", "../图.jpg"),
            md(URL).replace(URL, "https://example.org"),
            md(URL).replace("总结回顾", "小结"),
        ):
            with self.assertRaises(ValueError):
                inspect_markdown(bad, URL, False)

    def test_depth_counts_one_comparable_track_and_readable_body(self):
        speech = {
            "language": "zh-CN",
            "segments": [{"text": "例" * 600 + end} for end in (" Web-UI", " web-ui。")],
            "captions": [{"text": "额外字幕" * 1000}],
        }
        self.assertEqual(speech_budget(speech)["speech_units"], 601)
        self.assertEqual(speech_budget(speech)["minimum_body_units"], 331)
        for line, lang in [
            ("", ""), ("词" * 599, "zh"), ("tools are useful " * 300, "en"),
            ("検査する" * 300, ""), ("例" * 700, "ja"),
        ]:
            self.assertIsNone(speech_budget({
                "segments": [{"text": line}], "language": lang,
            })["minimum_body_units"])
        noise = "注" * 1250
        markup = (
            f"# {noise}\n> 来源\n\n{noise}\n## {noise}\n"
            f"![{noise}](img/{noise}.jpg)\n<!--\n{noise}\n-->\n"
            f"~~~text\n{noise}\n~~~\n```mermaid\n{noise}\n```\n"
            f"[索引]: https://example.com/{noise}\n"
            f"**正文**与[图例](https://example.com/{noise})，数值 2.5。\n"
            f"## 总结回顾\n\n{noise}\n"
        )
        self.assertEqual(body_units(markup), 8)
        self.assertEqual(check_depth(markup, {})["minimum_body_units"], None)
        with self.assertRaisesRegex(ValueError, "还差 323"):
            check_depth(markup, speech)
        for invalid in (-1, 101, 50.5):
            with self.assertRaises(ValueError):
                check_depth(markup, speech, invalid)

    def test_writing_brief_preserves_source_and_places_screen_evidence_near_it(self):
        rows = [
            {"start": 0, "text": "为什么要测试？"},
            {"start": 3, "text": "先加一个真实样例。"},
            {"start": 25, "text": "只有符合规则才能提交。"},
            {"start": 99, "text": "但这里有个例外。"},
        ]
        speech = {"method": "captions", "segments": rows}
        long_hint = "控件名称" + "中" * 340 + "新参数"
        data = {"id": ID, "canonical_url": URL, "speech": speech, "media": {"duration": 110},
                "frames": [{"id": "f1", "at": 8, "text": [long_hint]}, {"id": "f2", "at": 102}]}
        result = writing_brief(data, speech_budget(speech))
        self.assertLess(result.index("无篇幅下限"), result.index("材料 00:00"))
        self.assertLess(result.index("captions"), result.index("材料 00:00"))
        for row in rows:
            self.assertEqual(result.count(row["text"]), 1)
        self.assertIn("为什么要测试？ 先加一个真实样例。", result)
        self.assertIn("控件名称", result)
        self.assertIn("新参数", result)
        self.assertLess(result.index("画面 f1"), result.index("只有符合规则"))
        self.assertLess(result.index("画面 f1"), result.index("但这里有个例外"))
        self.assertLess(result.index("但这里有个例外"), result.index("画面 f2"))
        self.assertEqual(data["frames"][0]["text"], [long_hint])

    def test_brief_compacts_only_speech_rich_intervals(self):
        spoken = "沿售后案例解释先查订单、再等审批的原因。" * 40
        clue = "起点" + "甲" * 60 + "关键控件" + "乙" * 60 + "终点"
        speech = {"method": "captions", "segments": [{"start": 0, "text": spoken}]}
        frames = [{"id": "f1", "at": 2, "text": [clue]}, {"id": "f2", "at": 41, "text": [clue]}]
        data = {"id": ID, "speech": speech, "media": {"duration": 80, "title": "原题：甲 #标签 - 抖音"}, "frames": frames}
        result = writing_brief(data, speech_budget(speech))
        self.assertIn("原题：甲", result)
        self.assertNotIn("#标签", result)
        early, late = result.split("画面 f2", 1)
        self.assertIn(spoken, early)
        self.assertNotIn("关键控件", early)
        self.assertIn(clue, late)
        self.assertEqual(frames[0]["text"], [clue])

    def test_range_text_includes_overlapping_sources_separately(self):
        from common import read

        self.fixture()
        ready = json.loads(self.note("prepare", self.raw, "--output", self.out, "--no-ocr"))[0]
        job = Job(self.out, ready["id"])
        ev = read(job.path / "evidence.json")
        speech = [
            {"start": 0, "end": 1, "text": "前一句"},
            {"start": 0.9, "end": 1.5, "text": "重要区别"},
            {"start": 2, "end": 3.5, "text": "举个例子"},
            {"start": 3, "end": 4, "text": "下一段"},
        ]
        caption = {"start": 1.8, "end": 2.2, "text": "原字幕中的术语"}
        ev["speech"] = {"method": "vinote-asr", "segments": speech, "captions": [caption]}
        save(job.path / "evidence.json", ev)
        cmd = ("review", job.key, "--output", self.out, "--range", 1, 3)
        result = json.loads(self.note(*cmd, "--text"))
        self.assertEqual(result["speech"], {"method": "vinote-asr", "segments": speech[1:3], "captions": [caption]})
        self.assertNotIn("speech", json.loads(self.note(*cmd)))
        gap = ("review", job.key, "--output", self.out, "--range", 1.11, 1.12)
        gap_result = json.loads(self.note(*gap, "--text"))
        self.assertEqual(gap_result["sheets"], [])
        self.assertEqual(gap_result["speech"]["segments"], [speech[1]])
        self.assertIn("没有采样帧", gap_result["visual_notice"])
        self.assertIn("没有采样帧", self.note(*gap, good=False))
        del ev["speech"]
        save(job.path / "evidence.json", ev)
        self.assertNotIn("speech", json.loads(self.note(*cmd, "--text")))

    def test_prepared_media_keeps_the_video_track_duration_when_audio_is_longer(self):
        from common import read

        clip = self.base / "两条不等长的轨道.mp4"
        ff(["-f", "lavfi", "-i", "color=s=160x120:r=10:d=2",
            "-f", "lavfi", "-i", "anullsrc=r=16000:cl=mono:d=4",
            "-c:v", "mpeg4", "-c:a", "aac", clip])
        entry = json.loads(self.note("prepare", clip, "--output", self.out, "--no-ocr", "--asr", "off"))[0]
        work = Path(entry["work"])
        media = read(work / "evidence.json")["media"]
        self.assertAlmostEqual(media["video_seconds"], 2, places=2)
        self.assertGreater(media["duration"], 3.9)
        legacy = read(work / "media.json")
        save(work / "media.json", {**legacy, "video_seconds": 0})
        self.note("prepare", clip, "--output", self.out, "--no-ocr", "--asr", "off")
        self.assertIsNone(read(work / "evidence.json")["media"]["video_seconds"])

    def test_interval_reads_and_reuses_original_frames_between_indexed_positions(self):
        from common import read
        from review import interval
        from PIL import Image

        self.fixture()
        ready = json.loads(self.note("prepare", self.raw, "--output", self.out, "--no-ocr"))[0]
        job = Job(self.out, ready["id"])
        ev = read(job.path / "evidence.json")
        ev["frames"] = [dict(ev["frames"][0], text=["页眉"])]
        def recognize_full(paths, backend):
            self.assertEqual(backend, "vision")
            self.assertLessEqual(len(paths), 3)
            for path in paths:
                with Image.open(path) as im:
                    self.assertEqual(im.size, (480, 240))
            return {p.name: ["页眉", "只在中间出现的条件"] for p in paths}
        with patch("evidence.ocr_backend", return_value="vision"), patch("evidence.recognize", side_effect=recognize_full) as ocr:
            result = interval(job, ev, (0, 4.8), True)
            self.assertEqual(ocr.call_count, 1)
            supplement = result["additional_screen_text"]
            self.assertEqual([r["text"] for r in supplement], [["只在中间出现的条件"]])
            self.assertGreater(supplement[0]["at"], 0)
            self.assertEqual(interval(job, ev, (0, 4.8), True)["additional_screen_text"], supplement)
            self.assertEqual(ocr.call_count, 1)
        with patch("evidence.ocr_backend", return_value=None):
            self.assertNotIn("additional_screen_text", interval(job, ev, (0, 4.8), True))
        with patch("evidence.ocr_backend", side_effect=ValueError("unavailable")):
            fallback = interval(job, ev, (0, 4.8), True)
            self.assertIn("ocr_warning", fallback)
            self.assertTrue(fallback["sheets"])
        self.assertIsNone(job.clean())
        self.assertFalse(job.path.exists())

    def test_reader_view_of_text_only_draft_uses_readable_openings(self):
        draft = self.base / "草稿.md"
        content = """# 两张票
> 来源：[原片](https://example.com/)

一张票找到了主人。

<!--
## 忽略的标题
-->
## 雨停之前
![失物牌](img/票.jpg)
[出处]: https://example.com/
| 字段 | 内容 |
| --- | --- |

[站台](https://example.com/)空了，两个人还在等。
~~~md
## 这是代码示例
~~~
### 信封里的纸条
> 记得留下回信地址。
"""
        draft.write_bytes(content.encode("utf-8-sig"))
        result = json.loads(self.note("review", ID, "--output", self.out, "--draft", draft))
        self.assertEqual(result["reader_view"], [
            {"heading": "# 两张票", "opening": "一张票找到了主人。"},
            {"heading": "## 雨停之前", "opening": "站台空了，两个人还在等。"},
            {"heading": "### 信封里的纸条", "opening": "> 记得留下回信地址。"},
        ])
        self.assertEqual(draft.read_bytes(), content.encode("utf-8-sig"))
        self.assertNotIn("sheets", result)

    def test_review_interval_and_safe_pixel_reuse(self):
        from PIL import Image, ImageChops
        from common import read
        from media import snap
        from publish import finish
        from review import INDEX, reviewed_hashes

        self.fixture()
        ready = json.loads(self.note("prepare", self.raw, "--output", self.out, "--no-ocr"))[0]
        job = Job(self.out, ready["id"])
        ev = read(job.path / "evidence.json")
        # Repeated OCR labels are retained on disk even when the compact clue is empty.
        f = ev["frames"][0]
        ocr_name = "ocr-vision-0123456789abcdef.json"
        save(job.path / ocr_name, {Path(f["file"]).name: ["重复标记", "真实参数"]})
        ev["ocr_file"] = ocr_name
        save(job.path / "evidence.json", ev)
        interval = json.loads(self.note("review", job.key, "--output", self.out, "--range", 0, 8, "--text"))
        self.assertTrue(Path(interval["sheets"][0]).is_file())
        self.assertEqual(interval["times"][0], 0)
        self.assertLess(interval["times"][-1], ev["media"]["duration"])
        self.assertEqual(interval["ocr"][0]["text"], ["重复标记", "真实参数"])
        self.assertIn("起点", self.note("review", job.key, "--output", self.out, "--range", 6, 2, good=False))
        legacy = dict(ev)
        legacy.pop("ocr_file")
        legacy["frames"] = [dict(row, file=row["file"].replace("/", "\\")) for row in ev["frames"]]
        legacy["frames"][0]["text"] = ["旧版保留的文字"]
        save(job.path / "evidence.json", legacy)
        older = json.loads(self.note("review", job.key, "--output", self.out, "--range", 0, 8, "--text"))
        self.assertEqual(older["ocr_source"], "stored-clues")
        self.assertEqual(older["ocr"][0]["text"], ["旧版保留的文字"])
        save(job.path / "evidence.json", ev)

        draft, frames = job.path / "draft.md", job.path / "frames.json"
        draft.write_text(md("", True), encoding="utf-8")
        entry = {"path": "img/开关.jpg", "at": 2.2, "crop": [320, 35, 40, 30]}
        save(frames, [entry])
        args = ("review", job.key, "--frames", frames, "--output", self.out)
        checked = json.loads(self.note(*args, "--draft", draft))
        self.assertEqual(checked["reader_view"][1]["opening"], "这是一种偏好。")
        directory = Path(checked["directory"])
        original = directory / checked["originals"][0]
        self.assertTrue(Path(checked["sheets"][0]).is_file())
        expected = self.base / "独立核对.jpg"
        snap(job.path / "media.mkv", 2.2, expected, [40, 30, 320, 35])
        self.assertEqual(original.read_bytes(), expected.read_bytes())
        points = [[2.2, [40, 30, 320, 35]]]
        self.assertEqual(reviewed_hashes(job, [[2.4, None]]), [None])
        record = read(directory / INDEX)
        save(directory / INDEX, {**record, "source": "changed"})
        self.assertEqual(reviewed_hashes(job, points), [None])
        (directory / INDEX).write_text("{", encoding="utf-8")
        self.assertEqual(reviewed_hashes(job, points), [None])
        save(directory / INDEX, record)
        original.write_bytes(b"interrupted copy")
        self.note(*args)
        self.assertEqual(original.read_bytes(), expected.read_bytes())
        with patch("publish.snap", side_effect=AssertionError("unexpected second decode")):
            result = finish(job, draft, frames)
        delivered = Path(result["note"])
        with Image.open(delivered.parent / "assets" / delivered.stem / "开关.jpg") as got, Image.open(expected) as want:
            self.assertIsNone(ImageChops.difference(got.convert("RGB"), want.convert("RGB")).getbbox())
        self.assertFalse(job.path.exists())

    def test_review_reads_the_selected_crops_and_keeps_images_without_ocr(self):
        from common import read
        from review import selected

        self.fixture()
        ready = json.loads(self.note("prepare", self.raw, "--output", self.out, "--no-ocr"))[0]
        job = Job(self.out, ready["id"])
        ev = read(job.path / "evidence.json")
        frames = [{"path": "img/开关.jpg", "at": 2.2, "crop": [320, 35, 40, 30]},
                  {"path": "img/全图.jpg", "at": 3}]

        def read_crops(paths, backend):
            from PIL import Image
            self.assertEqual(backend, "vision")
            with Image.open(paths[0]) as first:
                self.assertEqual(first.size, (40, 30))
            return {paths[0].name: ["开关已打开"], paths[1].name: []}

        with patch("evidence.ocr_backend", return_value="vision"), patch("evidence.recognize", side_effect=read_crops):
            proof = selected(job, ev, frames, with_text=True)
        self.assertEqual(proof["ocr"], [{"path": "img/开关.jpg", "text": ["开关已打开"]},
                                        {"path": "img/全图.jpg", "text": []}])
        with patch("evidence.ocr_backend", return_value=None):
            missing = selected(job, ev, frames, with_text=True)
        with patch("evidence.ocr_backend", return_value="vision"), patch("evidence.recognize", side_effect=ValueError):
            failed = selected(job, ev, frames, with_text=True)
        for result in (missing, failed):
            self.assertIn("ocr_warning", result)
            self.assertTrue(Path(result["sheets"][0]).is_file())

    def test_publish_recovers_only_the_damaged_reviewed_picture(self):
        from media import snap
        from publish import finish

        self.fixture()
        ready = json.loads(self.note("prepare", self.raw, "--output", self.out, "--no-ocr"))[0]
        job = Job(self.out, ready["id"])
        draft, manifest = job.path / "draft.md", job.path / "frames.json"
        draft.write_text(md("", True).replace("## 总结回顾", "![开关全貌](img/全貌.jpg)\n\n## 总结回顾"), encoding="utf-8")
        save(manifest, [{"path": "img/开关.jpg", "at": 0.3}, {"path": "img/全貌.jpg", "at": 2.2}])
        proof = json.loads(self.note("review", job.key, "--frames", manifest, "--output", self.out))
        originals = [Path(proof["directory"]) / name for name in proof["originals"]]
        expected = [img.read_bytes() for img in originals]
        originals[1].write_bytes(b"truncated")
        with patch("publish.snap", wraps=snap) as extract:
            note = Path(finish(job, draft, manifest)["note"])
        self.assertEqual([call.args[1] for call in extract.call_args_list], [2.2])
        files = note.parent / "assets" / note.stem
        self.assertEqual([(files / name).read_bytes() for name in ("开关.jpg", "全貌.jpg")], expected)

    def test_depth_refuses_short_draft_then_publishes_revision(self):
        self.fixture()
        subs = self.base / "原字幕.srt"
        subs.write_text(
            "1\n00:00:00,000 --> 00:00:04,900\n" + "例" * 601 + "\n", encoding="utf-8"
        )
        prepare = ["prepare", self.raw, "--captions", subs, "--no-ocr", "--output", self.out]
        record = json.loads(self.note(*prepare))[0]
        self.assertEqual(record["depth"]["minimum_body_units"], 331)
        work = Path(record["work"])
        template = md("", True).replace("![开关点亮后的局部](img/开关.jpg)", "")
        draft = self.base / "draft.md"
        publish = ["publish", record["id"], "--draft", draft, "--output", self.out]
        draft.write_text(template.replace("这是一种偏好。", "例" * 330), encoding="utf-8")
        self.assertIn("还差 1", self.note(*publish, good=False))
        self.assertTrue((work / "media.mkv").is_file())
        self.assertTrue((work / "evidence.json").is_file())
        self.assertFalse(list(self.out.glob("*.md")))
        draft.write_text(template.replace("这是一种偏好。", "例" * 331), encoding="utf-8")
        result = json.loads(self.note(*publish))
        self.assertEqual(result["depth"]["body_units"], 331)
        previous = Path(result["note"])
        previous.write_text("手改笔记", encoding="utf-8")
        self.assertFalse(work.exists())
        strict = json.loads(self.note(*prepare, "--new", "--min-body-percent", "90"))[0]
        self.assertEqual(strict["depth"]["minimum_body_units"], 541)
        brief = Path(strict["evidence"]).read_text(encoding="utf-8")
        self.assertLess(brief.index("下限 541"), brief.index("例" * 601))
        resumed = json.loads(self.note(*prepare, "--new"))[0]
        self.assertEqual(resumed["depth"], strict["depth"])
        self.assertIn("至少需要 541", self.note(*publish, "--new", good=False))
        self.assertTrue((work / "evidence.json").is_file())
        self.assertEqual(previous.read_text(encoding="utf-8"), "手改笔记")
        draft.write_text(template.replace("这是一种偏好。", "例" * 451), encoding="utf-8")
        revision = json.loads(self.note(*publish, "--new", "--min-body-percent", "75"))
        self.assertNotEqual(Path(revision["note"]), previous)
        self.assertEqual(revision["depth"]["minimum_body_units"], 451)
        self.assertFalse(work.exists())

    def test_resume_preserves_the_floor_quoted_by_an_older_prepare(self):
        from common import read

        self.fixture()
        args = ["prepare", self.raw, "--output", self.out, "--no-ocr"]
        ready = json.loads(self.note(*args))[0]
        work = Path(ready["work"])
        marker = read(work / "job.json")
        marker.pop("min_body_percent")
        save(work / "job.json", marker)
        evidence = read(work / "evidence.json")
        evidence["depth"]["minimum_percent"] = 80
        save(work / "evidence.json", evidence)
        self.assertEqual(json.loads(self.note(*args))[0]["depth"]["minimum_percent"], 80)
        self.assertEqual(json.loads(self.note(*args, "--min-body-percent", "75"))[0]["depth"]["minimum_percent"], 75)

    def test_reorder_remove_and_replace_reviewed_frames(self):
        from common import read
        from media import snap
        from publish import finish
        from review import selected

        self.fixture()
        ready = json.loads(self.note("prepare", self.raw, "--output", self.out, "--no-ocr"))[0]
        job = Job(self.out, ready["id"])
        ev = read(job.path / "evidence.json")
        a = {"path": "img/全貌.jpg", "at": 0.3}
        b = {"path": "img/开关.jpg", "at": 2.2, "crop": [320, 35, 40, 30]}
        c = {"path": "img/稍后.jpg", "at": 2.6}
        proof = selected(job, ev, [a, b, c])
        path = Path(proof["directory"])
        original_a, original_b, _ = [(path / n).read_bytes() for n in proof["originals"]]
        changed = dict(b, crop=[0, 0, 80, 60])
        with patch("review.snap", side_effect=ValueError("frame unavailable")):
            with self.assertRaisesRegex(ValueError, "frame unavailable"):
                selected(job, ev, [b, a, changed])
        self.assertEqual([(path / n).read_bytes() for n in proof["originals"][:2]], [original_a, original_b])
        with patch("review.snap", wraps=snap) as render:
            second = selected(job, ev, [b, a, changed])
        self.assertEqual(len(render.call_args_list), 1)
        self.assertEqual([(path / n).read_bytes() for n in second["originals"][:2]], [original_b, original_a])
        (path / second["originals"][0]).write_bytes(b"unreadable")
        draft, manifest = job.path / "draft.md", job.path / "frames.json"
        draft.write_text(md("", True).replace("## 总结回顾", "![起始状态](img/更名.jpg)\n\n## 总结回顾"), encoding="utf-8")
        save(manifest, [dict(a, path="img/更名.jpg"), b])
        with patch("publish.snap", wraps=snap) as render:
            note = Path(finish(job, draft, manifest)["note"])
        self.assertEqual([call.args[1] for call in render.call_args_list], [2.2])
        assets = note.parent / "assets" / note.stem
        self.assertEqual((assets / "更名.jpg").read_bytes(), original_a)
        self.assertEqual((assets / "开关.jpg").read_bytes(), original_b)

    def test_embedded_mp4_subtitle_and_browser_request(self):
        self.fixture()
        subtitle = self.base / "原字幕.srt"
        subtitle.write_text(
            "1\n00:00:00,000 --> 00:00:04,900\n看右边的开关。\n", encoding="utf-8"
        )
        embedded = self.base / "内嵌字幕.mp4"
        ff(
            [
                "-i",
                self.raw,
                "-i",
                subtitle,
                "-map",
                "0:v:0",
                "-map",
                "1:0",
                "-c:v",
                "mpeg4",
                "-c:s",
                "mov_text",
                "-metadata:s:s:0",
                "language=zho",
                embedded,
            ]
        )
        ready = json.loads(
            self.note("prepare", embedded, "--no-ocr", "--output", self.out)
        )[0]
        self.assertEqual(ready["method"], "captions")
        self.assertIn(
            "看右边的开关", Path(ready["evidence"]).read_text(encoding="utf-8")
        )
        waiting = json.loads(self.note("prepare", URL, "--output", self.out))[0]
        self.assertEqual(waiting["status"], "needs_browser")
        self.assertEqual(
            waiting["browser"],
            "ego-browser" if sys.platform == "darwin" else "agent-background",
        )

    def test_preserve_unowned_work_files(self):
        self.fixture()
        outcome = json.loads(
            self.note("prepare", self.raw, "--output", self.out, "--no-ocr")
        )[0]
        work = Path(outcome["work"])
        (work / "我的想法.txt").write_text("留下这条记录", encoding="utf-8")
        (work / "reviewed-1.jpg").write_bytes(b"user file from an earlier job")
        draft, frames = work / "draft.md", work / "frames.json"
        draft.write_text(md("", True), encoding="utf-8")
        frames.write_text('[{"path":"img/开关.jpg","at":2.2}]', encoding="utf-8")
        result = json.loads(
            self.note(
                "publish",
                outcome["id"],
                "--draft",
                draft,
                "--frames",
                frames,
                "--output",
                self.out,
            )
        )
        retained = Path(result["preserved"])
        self.assertEqual(
            (retained / "我的想法.txt").read_text(encoding="utf-8"), "留下这条记录"
        )
        self.assertEqual((retained / "reviewed-1.jpg").read_bytes(), b"user file from an earlier job")
        self.assertFalse((retained / "media.mkv").exists())
        self.assertFalse((retained / "draft.md").exists())
        self.assertFalse(work.exists())
        inspect_markdown(
            md(URL).replace("这是一种偏好。", "每天 08:30 他会打开这一设置。"),
            URL,
            False,
        )

    def test_silent_audio_and_mermaid(self):
        from evidence import transcribe

        audio = self.base / "静音.wav"
        ff(["-f", "lavfi", "-i", "anullsrc=r=16000:cl=mono", "-t", "2", audio])
        self.assertEqual(transcribe(audio, self.base / "检测.wav")["method"], "silent")
        if os.environ.get("DOUYIN_MMDC") or shutil.which("mmdc"):
            diagrams("```mermaid\nflowchart TB\n A[原图] --> B[说明]\n```\n", self.base)


if __name__ == "__main__":
    unittest.main(verbosity=2)
