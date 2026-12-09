# 安装后首次准备

使用 Python 3.12、Git、uv、FFmpeg（含 ffprobe）。在已安装技能目录下执行，示例中的 `python` 可替换为 `py -3.12`。脚本接受绝对路径，因此可以从任意目录调用。

```text
python scripts/setup_runtime.py
python scripts/get_model.py
python scripts/note.py doctor
```

`setup_runtime.py` 固定 ViNote 提交、创建独立 Python 环境并安装本流程所需依赖。`--index-url` 可指定 Python 包镜像。`get_model.py` 下载并校验多语种 Whisper base。本地已有兼容模型时设置 `ASR_MODEL_DIR`；国内网络也可用 `get_model.py --mirror modelscope`，两种来源逐文件核对同一指纹。

Mac 的运行环境在 `~/.local/share/douyin-vinote`，Windows 在 `%LOCALAPPDATA%\douyin-vinote`，可用环境变量 `DOUYIN_VINOTE_HOME` 自定义。macOS 使用 Xcode Command Line Tools 中的 Swift 调用系统 Vision；Windows 安装 Tesseract，并在 `tesseract --list-langs` 中确认 `chi_sim`。缺 OCR 可看帧，缺转录依赖可先用可用字幕。`doctor` 独立显示两项能力。Mermaid 图可由本机可执行的 `mmdc` 渲染，或通过 `DOUYIN_MMDC` 指定路径。Mermaid 渲染器需要已有的 Chromium；必要时用环境变量 `PUPPETEER_EXECUTABLE_PATH` 指定 Chrome 的可执行文件。

默认笔记位置是当前工作区的 `outputs/抖音笔记/`。安装器可设置长期默认值，命令的 `--output` 优先。批量处理时为所有命令传同一输出根目录。
