---
name: douyin-vinote
description: 将一个或多个抖音作品链接、分享口令中的链接或用户给的本地视频整理成中文 Markdown 笔记，按原讲述顺序配真实截图、相对图链与总结。用于视频转笔记、批量收藏整理、无字幕转录和无声操作演示。支持 macOS、Windows 及不同 Agent 的后台浏览器。
metadata:
  version: "0.7.0"
---

# 抖音视频笔记

`note` 即 `python "<本技能目录>/scripts/note.py"`（Windows 可用 `py -3.12`）。同一作品的命令依次运行。自定目录统一用 `--output 目录`，浏览器交接命令 `ego-receipt` 只用 `--file` 指定交接文件。

1. **取片。** `note plan "链接或分享文本" ...`，逐项处理，已有成品直接返回。收藏链接先打开 `canonical_url` 核对目标作品。Mac 在 ego-browser 独立任务页用 `note ego-receipt ID --space 数字 --page p1 --open --file 临时交接.json`；Windows 用 Agent 后台浏览器交付音画。阅读[交接说明](references/browser.md)处理其他路径、公开回退或人工登录验证。`note prepare "原始链接" --receipt 临时交接.json`；本地片直接 `note prepare "文件"`。确认取片后删除自己生成的临时交接。单项失败继续其余作品。
2. **读材料。** `ready` 后通读 `brief.txt` 的原话，一次打开它列出的全部画面总览。候选跳过一段变化，用 `note review ID --range 起秒 止秒` 看区间，附 `--text` 可查完整候选识字。小字用 `note frame ID --at 秒 --crop 左 上 宽 高` 看原像素。同一材料只读一次，疑点就近回查。[字幕、无声和例外](references/evidence.md)
3. **一条一篇。** 按[成稿约定](references/editorial.md)沿原片主线，把值得带走的判断用例子讲明白。图数随内容。先列 `frames.json`，用 `note review ID --frames 清单路径` 看合图。卡片小字可加 `--text` 一次读出各裁图文字；只放大仍存疑的字、公式或看不清的操作。看清后直接写 `draft.md`，同一幅已核图不用反复送给模型。
4. **发布。** `note publish ID --draft 草稿路径 --frames 清单路径`。只对具体缺口局部补一次，仍缺证据就说明并保留现场。交付笔记链接。明确重做时 `prepare` 和 `publish` 都加 `--new`。[独立复测](references/trials.md)每条链接一个干净会话。[安装与诊断](references/setup.md)
