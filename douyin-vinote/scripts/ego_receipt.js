// Run inside ego-browser nodejs. The caller supplies input { space, page, id, file }.
const task = await taskSpace(input.space);
const page = task.page(input.page);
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
  const info = { id: work, page_url: here.origin + here.pathname,
                 title: document.title, duration: player.duration };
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
const fs = await import("node:fs/promises");
await fs.writeFile(input.file, JSON.stringify(data), { mode: 0o600, flag: "wx" });
console.log({ id: data.id, title: data.title, duration: data.duration, splitAudio: Boolean(data.audio_url) });
