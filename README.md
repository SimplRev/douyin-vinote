# douyin-vinote

当前版本为 **v0.8.1**。

给 Agent 一条或一批抖音链接，得到按作者思路整理的中文笔记。笔记按抖音发布日期和作品原标题集中排列，配原视频链接、真实截图和总结，可直接用 Typora 打开。

每条视频生成一篇。正文顺着原片的讲述，用能说明问题的例子讲透重点。操作、比较和易混细节按需配图，数值适合查阅时交给图表。独立复测也按每条原链接各跑一次。想比较写法时，可以另行指定同一条作品要几版。

本地程序把逐段原话和同时段的画面线索整理成一份材料，交给一个 Agent 写正文。主要中文口播达到 600 个计数单位时，新任务用 55% 的正文下限防止只剩摘要。已有任务沿用已给出的比例。画面演示按可见变化写。单篇可以在 `prepare` 时加 `--min-body-percent 90`，一直沿用到发布。

写作材料将原题、原话和同段画面放到一起。需要看清某段变化时，`review --range 起秒 止秒 --text` 可并看区间总览、口播或字幕和画面文字。本机有识字引擎时，还会在预选帧之间补读少量原图，重复查到同一位置可复用。写好后，`review --draft 草稿` 列出读者先扫到的标题和段首。加 `--frames 清单` 可一道核对最终裁图，加 `--text` 可在本机读出各裁图的标签。公式、位置关系或有疑问的数字可打开原像素核对。[成稿与交付](douyin-vinote/references/editorial.md)

依赖 [ViNote 的固定版本](https://github.com/zrt-ai-lab/ViNote/tree/dd912aa4b1233f4bf10351a4e303919f49d2d076)、FFmpeg、Python 3.12 和当前 Agent。转录使用本地多语种 Whisper，成稿使用当前 Agent。没有额外的大模型 API 密钥要求。

## 安装

先装 Git、uv、Python 3.12 和可从命令行调用的 FFmpeg / ffprobe。首次下载 Python 依赖和语音模型需要网络。macOS 的画面识字使用系统 Vision，Windows 可选 Tesseract 中文语言包。安装或更新时，从本仓库运行同一个安装器。自定义 `--skills-dir` 为该 Agent 实际扫描的目录。

**macOS 的通用名称**

```sh
python3 install.py
skill="$HOME/.agents/skills/douyin-vinote"
python3 "$skill/scripts/setup_runtime.py"
python3 "$skill/scripts/get_model.py"
python3 "$skill/scripts/note.py" doctor
```

**个人别名**可以在安装时指定。`--output` 设置长期笔记目录；更新时省略会沿用上次设置。安装器拒绝覆盖本地独有编辑。若网络不便，可在 `setup_runtime.py` 后加 `--index-url https://mirrors.aliyun.com/pypi/simple`，模型可用 `get_model.py --mirror modelscope`。

```sh
python3 install.py --skills-dir "$HOME/.agents/skills" --alias cfushn_douyin_vinote --output "$HOME/cfushn_agent/94_vinote"
```

**Windows PowerShell** 在源码仓库根目录执行。按所用 Agent 更换技能目录。已有本地兼容的 Whisper 模型时可设置 `$env:ASR_MODEL_DIR`。

```powershell
py -3.12 .\install.py --skills-dir "$HOME\.agents\skills"
$skill = Join-Path $HOME '.agents\skills\douyin-vinote'
py -3.12 "$skill\scripts\setup_runtime.py"
py -3.12 "$skill\scripts\get_model.py"
py -3.12 "$skill\scripts\note.py" doctor
```

默认输出在调用命令的工作区 `outputs/抖音笔记/`。一次性覆盖时对 `plan`、`prepare`、`frame` 和 `publish` 使用同一 `--output`。例如原片于 2026 年 12 月 4 日发布，成品为 `20261204_数学可视化.md` 和 `assets/20261204_数学可视化/`。连同对应资源目录一起移动就能继续看图。未知发布日期标记为「日期未知」。长标题以中间的 `...` 缩短，重名或显式重做添加 `_v2` 等。工作进度和作品索引放在 `.douyin-vinote/`。

旧笔记仍能按链接找到。核对原视频后可用 `note migrate 作品ID --title "视频原标题" --published-date 2026-12-04` 迁移该篇，原图直接移动，正文只更新图链。

## 在新会话使用

通用安装后，直接告诉 Agent「用 $douyin-vinote 将这几条抖音链接分别整理成适合初学者的带图笔记」，然后粘贴链接。个人别名安装后改用 `$cfushn_douyin_vinote`。仅想重做某篇时说「保留手改版，另生成一版」。首次使用前重开 Agent 的会话或刷新其技能列表。

从收藏或喜欢列表打开某条视频后，可以直接粘贴地址栏链接。只要其中有 `modal_id`，技能就能还原该作品的直达页，笔记也会链接到它。只复制整个列表地址时，需要先点开具体作品。

```mermaid
flowchart TB
  A["识别作品，检查重复与已有笔记"] --> B["宿主浏览器交接原片，或读取本地视频"]
  B --> C["解码校验，字幕或本地转录，筛选画面"]
  C --> D["按原顺序阅读讲解，浏览整片缩略总览"]
  D --> E["撰稿者回看关键原帧、选图，并按讲解详略写一稿"]
  E --> F["本地检查篇幅与配图，将笔记存入笔记库"]
```

Mac 默认 Ego 独立后台页。Windows 默认当前 Agent 的后台浏览器。宿主若只能打开页面，公开作品可走 ViNote 的独立 Chrome / Edge。遇到人工验证时交给用户。实际可用能力见 [浏览器交接规约](douyin-vinote/references/browser.md)。

## 验证

[首版验收记录与 Windows 实测步骤](tests/ACCEPTANCE.md) 包含离线样例、在线作品和分项通过条件。详细写作与例外策略在 [技能入口](douyin-vinote/SKILL.md)。源码维护顺序见 [开发约定](AGENTS.md)。
