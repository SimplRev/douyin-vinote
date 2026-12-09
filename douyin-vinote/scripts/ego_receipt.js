// Run inside ego-browser nodejs. The caller supplies input { space, page, id, file }.
const task = await taskSpace(input.space);
const page = task.page(input.page);
let original;
if (input.open) {
  await page.cdp("Network.enable");
  try {
    await page.goto("https://www.douyin.com/video/" + input.id);
    await page.waitForFunction(() => [...document.querySelectorAll("video")].some(v =>
      v.readyState >= 2 && v.videoWidth && v.getBoundingClientRect().width > 0), undefined, { timeout: 16000 });
    // The page already fetched this work. Read only its response, without issuing another request.
    const detail = (await page.events()).find(event => {
      if (event.method !== "Network.responseReceived") return false;
      const url = new URL(event.params.response.url);
      return url.origin === "https://www.douyin.com" && url.pathname === "/aweme/v1/web/aweme/detail/" && url.searchParams.get("aweme_id") === input.id;
    });
    if (detail) {
      try {
        const response = await page.cdp("Network.getResponseBody", { requestId: detail.params.requestId });
        const item = JSON.parse(response.base64Encoded ? Buffer.from(response.body, "base64").toString("utf8") : response.body).aweme_detail;
        if (String(item?.aweme_id) === input.id) original = item;
      } catch { /* Visible title and publication date are available if the response was evicted. */ }
    }
  } finally {
    await page.cdp("Network.disable");
  }
}
const data = await page.evaluate(expected => {
  const here = new URL(location.href);
  const work = here.pathname.match(/^\/video\/(\d+)\/?$/)?.[1];
  const players = Array.from(document.querySelectorAll("video")).filter(video =>
    video.videoWidth > 0 && Number.isFinite(video.duration) && video.duration > 0 &&
    video.getBoundingClientRect().width > 0);
  if (here.hostname !== "www.douyin.com" || work !== expected || players.length !== 1) {
    throw Error("无法唯一确认目标作品和活动播放器，请核实任务页或使用页面下载");
  }
  const player = players[0];
  const card = document.querySelector('[data-e2e="detail-video-info"][data-e2e-aweme-id="' + work + '"]');
  const date = card?.querySelector('[data-e2e="detail-video-publish-time"]')?.textContent.match(/发布时间\s*[：:]\s*(\d{4}-\d{2}-\d{2})/)?.[1];
  const title = document.querySelector('meta[property="lark:url:video_title"],meta[name="lark:url:video_title"]')?.content || document.title;
  const info = { id: work, page_url: here.origin + here.pathname,
                 title, published_date: date || null, duration: player.duration };
  if (player.currentSrc.startsWith("https://")) {
    return { ...info, video_url: player.currentSrc };
  }
  // One freshly navigated work per task page. Ambiguous preloads need another route.
  const resources = performance.getEntriesByType("resource").map(r => new URL(r.name))
    .filter(u => u.protocol === "https:" && u.hostname.endsWith(".douyinvod.com"));
  function unique(kind) {
    const groups = new Map();
    for (const u of resources.filter(u => u.pathname.includes("/media-" + kind + "-"))) {
      groups.set(u.host + u.pathname, u.href);
    }
    if (groups.size !== 1) throw Error("无法绑定唯一的" + kind + "轨道，请使用页面下载或公开作品入口");
    return [...groups.values()][0];
  }
  return { ...info, video_url: unique("video"), audio_url: unique("audio") };
}, input.id);
if (original?.item_title?.trim()) data.title = original.item_title.trim();
if (!data.published_date && Number.isFinite(original?.create_time) && original.create_time > 0)
  data.published_date = new Intl.DateTimeFormat("sv-SE", { timeZone: "Asia/Shanghai" }).format(original.create_time * 1000);
const fs = await import("node:fs/promises");
await fs.writeFile(input.file, JSON.stringify(data), { mode: 0o600, flag: "wx" });
console.log({ id: data.id, title: data.title, published_date: data.published_date, duration: data.duration, splitAudio: Boolean(data.audio_url) });
