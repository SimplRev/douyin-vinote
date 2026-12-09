---
name: douyin-vinote
description: 将一个或多个抖音作品链接、分享口令中的链接或用户给的本地视频整理成中文 Markdown 笔记，按原讲述顺序配真实截图、相对图链与总结。用于视频转笔记、批量收藏整理、无字幕转录和无声操作演示。支持 macOS、Windows 及不同 Agent 的后台浏览器。
metadata:
  version: "0.2.0"
---

# 抖音视频笔记

将本文件所在目录记为 `SKILL`。运行 `python "<SKILL>/scripts/note.py"`（Windows 可用 `py -3.12`），下文用 `note` 简写这个命令。Python 会自动切到本技能的持久运行环境。打开 `references/setup.md` 处理首装和诊断。

1. 先运行 `note plan "链接或分享文本" "另一条链接"`。线上条目的 `canonical_url` 是程序按作品 ID 还原的直达链接，`source` 保存用户粘贴的地址。收藏、喜欢或推荐列表弹窗里的 `modal_id` 可以直接还原。已发布的直接返回路径。如用户明确要求重做，`prepare` 和 `publish` 都加 `--new`。有失败项就记下原因并做完其他项。单次指定目录时，所有相关命令统一带 `--output "目录"`。
2. **取片。浏览器第一步直接打开该条目的 `canonical_url`。** 即使原输入是 `/user/self/`，也从作品直达页开始。Mac 优先读 ego-browser 技能，在独立任务页用 `ego-receipt --open` 一次完成导航和交接。Windows 优先用当前 Agent 的内置后台浏览器。顺手记录当前作品的原题和抖音页面的「发布时间」。按 [浏览器交接](references/browser.md) 把文件或可绑定的媒体地址交给 `prepare`。拿到可解码视频才算完成取片。以直达页上的目标播放器为准。能正常播放时继续取片；若访问该作品确实被登录或验证码拦住，再交还用户。用户给了本地视频，可直接 `note prepare "文件路径"`。
3. **取证。** 等 `prepare` 返回 `ready`。先读 `brief.txt` 的讲述与画面索引，再按需要看 `sheet-*.jpg` 或少量单图。低置信术语、数字和操作看前后帧或 `note frame 作品ID --at 秒数 --crop x y 宽 高`；快速演示用 `--fast`。无音轨、稀疏字幕、纯观点、图文或失败续跑详见 [证据与例外](references/evidence.md)。ASR 是本地语音转文字，OCR 是从画面辨认文字。
4. **写作。** 依据实际内容写中文，在任务工作目录保存草稿 `draft.md` 与截图清单 `frames.json`。线上笔记开头的原视频链接使用 `canonical_url`。依原作者讲述的顺序组织事实、观点、举例和转折，标题按内容命名。针对初学者需要补充时就近解释，重要推断交代依据。图解遵循 [成稿与交付](references/editorial.md) 的阅读价值原则。
5. **交付。** `note publish 作品ID --draft "草稿路径" --frames "清单路径"`。成品在输出根目录，文件名按原视频的发布日期和原标题，配图在同名的 `assets/` 子目录。逐篇返回 Markdown 路径和影响理解的缺口。成功发布后程序会清理该作品的受管素材；用户提供的文件由用户保管。只有正在重做时使用 `--new`。
