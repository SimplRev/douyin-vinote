# douyin-vinote

English | [简体中文](README.md)

Give your agent a Douyin link or a local video and it will write one set of **Chinese Markdown notes** per video. The notes follow the speaker’s explanation and use frames from the video to illustrate steps. Next time you need a particular step, you can look it up in Typora instead of scrubbing through the video.

## First-time setup

Ask your agent:

> Install the skill from https://github.com/SimplRev/douyin-vinote, set up the local transcription model, and check that it's ready to use.

It runs on macOS and Windows. The first setup downloads dependencies and a speech model. Transcription runs on your computer, and your current agent writes the notes. No separate language model API key is needed. For a manual install, run `python3 install.py` from the repository root (`py -3.12 install.py` on Windows), then follow the [setup guide](douyin-vinote/references/setup.md).

## Everyday use

- “Use douyin-vinote to make a separate note for each video. Keep the speaker’s example that explains how the formula works.” Paste the links or the share text from Douyin.
- “Turn this screen recording into a walkthrough with screenshots of the key steps.” Include the local video path.
- “I’ve edited this note. Keep my copy and write a new version.”

When sharing from Favorites or Likes, open the individual video before copying its link.

By default, notes go in `outputs/抖音笔记/` under your current working directory. Each filename uses the publication date and original title. If you move the notes, take the adjacent `assets/` folder with them so the images still load.

## Built with ViNote

We use [ViNote](https://github.com/zrt-ai-lab/ViNote) for local transcription and as a fallback for fetching public Douyin videos. Thanks to its author and contributors for sharing their work.

This project uses the [MIT License](LICENSE). ViNote retains its [upstream MIT license and copyright notice](https://github.com/zrt-ai-lab/ViNote/blob/dd912aa4b1233f4bf10351a4e303919f49d2d076/LICENSE).

## Agent guide

[How to use the skill](douyin-vinote/SKILL.md) · [macOS and Windows test notes](tests/ACCEPTANCE.md)
