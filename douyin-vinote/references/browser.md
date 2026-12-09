# 从后台浏览器交付作品

运行 `plan` 后，用独立任务页打开返回的 `canonical_url`。例如 `/user/self/?from_tab_name=main&modal_id=作品ID&showTab=like` 会得到 `https://www.douyin.com/video/作品ID`。原始输入继续传给 `prepare` 以保留来源，成品链接指向作品直达页。核对可见标题、页面 ID、活动播放器的尺寸和时长。视频轮播或页面预加载的其他作品容易混入。先确认选中的播放器。个人列表要求登录、页首有登录按钮，都不足以判定作品受限。直达页已能播放目标视频时继续；若作品本身确实要求验证、设为私密或已下架，按页面情况逐项反馈。

## Mac 的 ego-browser

按 ego-browser 自身指南执行 `ego-browser skill`，新建 task space 与任务页，记下 space 数字和页标签。等播放器加载，优先用该作品的页面下载。如播放器把当前作品以独立音、画轨交付，运行下列命令生成受限于本页的交接文件。交接文件含临时媒体地址。由 Agent 在本次工作区的临时目录创建，确认取片成功后即删除自己创建的交接文件。用户提供的原始文件要保留。

```text
note ego-receipt 作品ID --space 数字 --page p1 --file "本次任务目录/receipt.json"
note prepare "原始链接" --receipt "本次任务目录/receipt.json"
```

这个命令只读已打开任务页，通过 Ego 的 SDK 执行。遇到多个可用播放器或候选流有歧义，会提示改用页面下载。在已确认取片后按 Ego 指南结束本作品的任务页。需要用户登录或验证时使用宿主的人工接管，用户处理后在原页继续。

## Windows 等 Agent 的内置浏览器

在工具列表中发现宿主提供的后台打开、检查活动作品、下载和交付本地文件能力，各 Agent 接口不同。如果拿到用户/宿主可读的下载文件，生成 UTF-8 JSON，将下面四个字段替换为实值。`duration` 单位是秒。

```json
{"id":"7708631832333956459","page_url":"https://www.douyin.com/video/7708631832333956459","title":"页面显示的作品名","duration":347.234,"file":"C:\\资料\\本次任务\\原片.mp4"}
```

若宿主明确交付了属于当前活动作品的 HTTPS 媒体地址，可将 `file` 换成 `video_url`，音画分轨再加 `audio_url`。使用 `note prepare "原始链接" --receipt "交接文件"`。不从推荐流猜测目标，不记录 Cookie、令牌、个人浏览器配置。只拿到页面标题或 `blob:` 时，还没有取得可供 FFmpeg 解码的视频。

## 公开作品回退与本地素材

宿主缺少交付能力、且作品公开可访问时，使用 `note prepare "原始链接" --public`。ViNote 会在独立的临时 Chromium 中读取公开作品。Windows 自动寻找 Chrome、Edge，支持 `--browser "完整可执行文件路径"` 或 `DOUYIN_BROWSER`。遇到登录或人工验证时回到用户可操作的任务页；不以更换浏览器绕过验证。直播、图集、下架、无权限的作品逐项告知。用户也可直接提供原视频。

`note prepare "本地视频"` 会用内容指纹识别本地素材。用户明确给出「这个文件就是这条链接的原片」时可用 `note prepare "原始链接" --video "文件"`；该绑定来自用户，区别于浏览器核对。程序只复制或封装输入文件，清理仅针对受管工作副本。
