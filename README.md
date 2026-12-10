# douyin-vinote

[English](README_en.md) | 简体中文

把抖音链接或本地视频发给 Agent，它会按原视频的讲解顺序写成中文 Markdown 笔记，一条视频一篇。讲到具体操作时，配的是视频里的真实截图。下次想查某一步，用 Typora 打开笔记就能看，不用拖着进度条找。

## 第一次用

把这句话发给你的 Agent：

> 帮我安装 https://github.com/SimplRev/douyin-vinote 里的技能，准备好本地转录模型，再检查能不能用。

支持 macOS 和 Windows。首次安装需要联网下载依赖和模型；之后在本机转录、当前 Agent 写笔记，不用另配大模型 API 密钥。手动安装可从仓库根目录运行 `python3 install.py`（Windows 用 `py -3.12 install.py`），再按[安装与检查指南](douyin-vinote/references/setup.md)完成准备。

## 平时怎么用

- 「用 douyin-vinote 把这几条视频分别整理成笔记。公式怎么来的，保留作者举的例子。」然后粘贴链接或抖音分享文本。
- 「把这个本地录屏整理成操作笔记，关键步骤配截图。」然后给出视频路径。
- 「这篇我手改过，保留原稿，另外写一版。」

从收藏或喜欢列表分享时，先点开具体视频，再复制链接。

笔记默认在当前工作目录的 `outputs/抖音笔记/`，按发布日期和原标题命名。图片在旁边的 `assets/` 里；搬笔记时一起带走，图就不会丢。

## 技术与致谢

本地语音转录和公开抖音视频的备用获取方式来自 [ViNote](https://github.com/zrt-ai-lab/ViNote)。感谢 ViNote 作者和贡献者开放源码。

本项目采用 [MIT 许可证](LICENSE)；ViNote 保留[上游 MIT 许可及版权声明](https://github.com/zrt-ai-lab/ViNote/blob/dd912aa4b1233f4bf10351a4e303919f49d2d076/LICENSE)。

## Agent 必读

[技能使用指南](douyin-vinote/SKILL.md) · [Mac 与 Windows 验收记录](tests/ACCEPTANCE.md)
