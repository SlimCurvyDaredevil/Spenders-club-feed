#!/usr/bin/env python3
"""Fetch recent public posts from X via FxTwitter, with X syndication as fallback."""
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

import requests
from bs4 import BeautifulSoup

USERNAME = "spenders_club"
OUTPUT = Path("feed.json")
HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; SpendersClubFeed/1.0)",
    "Accept": "application/json,text/html;q=0.9,*/*;q=0.8",
}

def normalise_api_posts(data):
    results = data.get("results", [])
    posts = []
    seen = set()
    for item in results:
        # The endpoint normally returns flat statuses; tolerate grouped threads too.
        statuses = item.get("statuses", []) if item.get("type") == "thread" else [item]
        for status in statuses:
            post_id = str(status.get("id", ""))
            if not post_id or post_id in seen:
                continue
            media = status.get("media") or {}
            photos = media.get("photos") or []
            images = [p.get("url") for p in photos if p.get("url")]
            posts.append({
                "id": post_id,
                "text": status.get("text") or "",
                "url": status.get("url") or f"https://x.com/{USERNAME}/status/{post_id}",
                "created_at": status.get("created_at"),
                "images": images,
            })
            seen.add(post_id)
    return posts

def parse_syndication(html):
    soup = BeautifulSoup(html, "html.parser")
    posts, seen = [], set()
    for article in soup.select("article"):
        link = article.select_one('a[href*="/status/"]')
        if not link:
            continue
        match = re.search(r"/status/(\d+)", link.get("href", ""))
        if not match:
            continue
        post_id = match.group(1)
        if post_id in seen:
            continue
        text_node = article.select_one('[data-testid="tweetText"]')
        time_node = article.select_one("time[datetime]")
        images = [img.get("src") for img in article.select('img[src*="pbs.twimg.com/media"]') if img.get("src")]
        posts.append({
            "id": post_id,
            "text": text_node.get_text(" ", strip=True) if text_node else "",
            "url": f"https://x.com/{USERNAME}/status/{post_id}",
            "created_at": time_node.get("datetime") if time_node else None,
            "images": images,
        })
        seen.add(post_id)
    return posts

def main():
    sources = [
        ("fxtwitter", f"https://api.fxtwitter.com/2/profile/{USERNAME}/statuses?count=20"),
        ("syndication", f"https://syndication.twitter.com/srv/timeline-profile/screen-name/{USERNAME}"),
    ]
    errors = []
    for source_name, url in sources:
        try:
            response = requests.get(url, headers=HEADERS, timeout=30)
            response.raise_for_status()
            if source_name == "fxtwitter":
                data = response.json()
                if data.get("code", 200) >= 400:
                    raise RuntimeError(data.get("message", "API returned an error"))
                posts = normalise_api_posts(data)
            else:
                posts = parse_syndication(response.text)
            if not posts or not any(p["text"].strip() for p in posts):
                raise RuntimeError("Source responded, but no usable posts were returned.")
            posts.sort(key=lambda p: p.get("created_at") or "", reverse=True)
            payload = {
                "username": USERNAME,
                "updated_at": datetime.now(timezone.utc).isoformat(),
                "source": source_name,
                "posts": posts[:20],
            }
            OUTPUT.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            print(f"SUCCESS: saved {len(payload['posts'])} posts using {source_name}.")
            return 0
        except Exception as exc:
            message = f"{source_name}: {type(exc).__name__}: {exc}"
            errors.append(message)
            print(f"Source failed: {message}", file=sys.stderr)

    print("ERROR: no usable posts were retrieved. Existing feed.json was preserved.", file=sys.stderr)
    for error in errors:
        print(f" - {error}", file=sys.stderr)
    return 1

if __name__ == "__main__":
    raise SystemExit(main())
