#!/usr/bin/env python3
"""Best-effort public X profile reader. No credentials or cookies are used."""
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

import requests
from bs4 import BeautifulSoup

USERNAME = "spenders_club"
OUTPUT = Path("feed.json")
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
}

def get_page(url):
    response = requests.get(url, headers=HEADERS, timeout=25)
    response.raise_for_status()
    if not response.text or len(response.text) < 1000:
        raise RuntimeError("The source returned an empty or unexpectedly small response.")
    return response.text

def parse_posts(html):
    soup = BeautifulSoup(html, "html.parser")
    posts = []
    seen = set()

    for article in soup.select("article"):
        link = article.select_one('a[href*="/status/"]')
        if not link:
            continue
        href = link.get("href", "")
        match = re.search(r"/status/(\d+)", href)
        if not match:
            continue
        post_id = match.group(1)
        if post_id in seen:
            continue

        text_node = article.select_one('[data-testid="tweetText"]')
        text = text_node.get_text(" ", strip=True) if text_node else ""
        time_node = article.select_one("time[datetime]")
        created_at = time_node.get("datetime") if time_node else None
        images = []
        for img in article.select('img[src*="pbs.twimg.com/media"]'):
            src = img.get("src")
            if src and src not in images:
                images.append(src)

        posts.append({
            "id": post_id,
            "text": text,
            "url": f"https://x.com/{USERNAME}/status/{post_id}",
            "created_at": created_at,
            "images": images,
        })
        seen.add(post_id)

    return posts

def main():
    sources = [
        f"https://x.com/{USERNAME}",
        f"https://syndication.twitter.com/srv/timeline-profile/screen-name/{USERNAME}",
    ]
    last_error = None
    for source in sources:
        try:
            html = get_page(source)
            posts = parse_posts(html)
            if not posts:
                raise RuntimeError("The page loaded, but no public posts could be parsed.")
            posts.sort(key=lambda p: p.get("created_at") or "", reverse=True)
            payload = {
                "username": USERNAME,
                "updated_at": datetime.now(timezone.utc).isoformat(),
                "source": urlparse(source).netloc,
                "posts": posts[:20],
            }
            OUTPUT.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            print(f"Saved {len(payload['posts'])} posts from {source}")
            return 0
        except Exception as exc:
            last_error = f"{source}: {exc}"
            print(f"Source unavailable: {last_error}", file=sys.stderr)

    print("No feed update was published. The previous feed.json is being preserved.", file=sys.stderr)
    print(f"Last error: {last_error}", file=sys.stderr)
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
