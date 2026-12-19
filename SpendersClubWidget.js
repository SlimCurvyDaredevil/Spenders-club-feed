// Spenders Club — Scriptable Home Screen Widget
// Add this file as a Scriptable script named "Spenders Club".
const FEED_URL = "https://raw.githubusercontent.com/SlimCurvyDaredevil/Spenders-club-feed/main/feed.json";
const CACHE_FILE = "spenders-club-feed-cache.json";
const fm = FileManager.local();
const cachePath = fm.joinPath(fm.documentsDirectory(), CACHE_FILE);

async function loadFeed() {
  try {
    const req = new Request(FEED_URL);
    req.timeoutInterval = 20;
    const data = await req.loadJSON();
    if (!data || !Array.isArray(data.posts)) throw new Error("Feed JSON is not ready yet");
    fm.writeString(cachePath, JSON.stringify(data));
    return { data, cached: false };
  } catch (e) {
    if (fm.fileExists(cachePath)) {
      return { data: JSON.parse(fm.readString(cachePath)), cached: true };
    }
    throw e;
  }
}

function shortDate(value) {
  if (!value) return "";
  const date = new Date(value);
  if (isNaN(date.getTime())) return "";
  return date.toLocaleString();
}

const widget = new ListWidget();
widget.setPadding(12, 14, 12, 14);
widget.backgroundColor = new Color("#151922");
const title = widget.addText("@spenders_club");
title.font = Font.boldSystemFont(15);
title.textColor = Color.white();
widget.addSpacer(5);

try {
  const result = await loadFeed();
  const posts = result.data.posts.slice(0, 3);
  if (posts.length === 0) {
    const empty = widget.addText("Waiting for the first successful feed refresh.");
    empty.font = Font.systemFont(12);
    empty.textColor = new Color("#D0D5DD");
  } else {
    for (let i = 0; i < posts.length; i++) {
      const post = posts[i];
      const text = widget.addText(post.text || "View post on X");
      text.font = Font.systemFont(12);
      text.textColor = Color.white();
      text.lineLimit = 4;
      widget.addSpacer(3);
      const meta = widget.addText(shortDate(post.created_at));
      meta.font = Font.systemFont(9);
      meta.textColor = new Color("#98A2B3");
      if (i < posts.length - 1) {
        widget.addSpacer(7);
        const line = widget.addText("──────────────");
        line.font = Font.systemFont(8);
        line.textColor = new Color("#394150");
        widget.addSpacer(5);
      }
    }
    const latest = posts[0];
    if (latest && latest.url) widget.url = latest.url;
  }
  const status = widget.addText(result.cached ? "Saved feed • source unavailable" : "Feed checked just now");
  status.font = Font.systemFont(8);
  status.textColor = new Color("#98A2B3");
} catch (e) {
  const msg = widget.addText("Feed not ready yet. Run the GitHub workflow first.");
  msg.font = Font.systemFont(11);
  msg.textColor = new Color("#D0D5DD");
}
widget.refreshAfterDate = new Date(Date.now() + 15 * 60 * 1000);
Script.setWidget(widget);
if (config.runsInApp) await widget.presentMedium();
Script.complete();
