#!/usr/bin/env python3
"""Fetch a public X profile using best-effort third-party timeline mirrors."""
import html
import json
import re
import sys
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path

import requests
from bs4 import BeautifulSoup

USERNAME = "spenders_club"
OUTPUT = Path("feed.json")
HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; SpendersClubFeed/1.0)",
    "Accept": "application/rss+xml, application/xml, application/json, text/html;q=0.9, */*;q=0.8",
}

def parse_fxtwitter(data):
    posts, seen = [], set()
    for item in data.get("results", []):
        statuses = item.get("statuses", []) if item.get("type") == "thread" else [item]
        for status in statuses:
            post_id = str(status.get("id", ""))
            if not post_id or post_id in seen:
                continue
            media = status.get("media") or {}
            images = [p.get("url") for p in media.get("photos", []) if p.get("url")]
            posts.append({
                "id": post_id,
                "text": status.get("text") or "",
                "url": status.get("url") or f"https://x.com/{USERNAME}/status/{post_id}",
                "created_at": status.get("created_at"),
                "images": images,
            })
            seen.add(post_id)
    return posts

def parse_rss(xml_text):
    root = ET.fromstring(xml_text)
    posts, seen = [], set()
    for item in root.findall(".//item"):
        link = (item.findtext("link") or "").strip()
        guid = (item.findtext("guid") or link).strip()
        match = re.search(r"/status/(\d+)", guid + " " + link)
        if not match:
            continue
        post_id = match.group(1)
        if post_id in seen:
            continue
        description = item.findtext("description") or ""
        soup = BeautifulSoup(html.unescape(description), "html.parser")
        text = soup.get_text(" ", strip=True)
        images = [img.get("src") for img in soup.select("img[src]") if img.get("src")]
        pub_date = item.findtext("pubDate")
        try:
            created_at = parsedate_to_datetime(pub_date).astimezone(timezone.utc).isoformat() if pub_date else None
        except Exception:
            created_at = pub_date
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
        ("fxtwitter", f"https://api.fxtwitter.com/2/profile/{USERNAME}/statuses?count=20", "json"),
        ("nitter-mie", f"https://nitter.mie.foundation/{USERNAME}/rss", "rss"),
        ("nitter-mizuki", f"https://nitter.mizuki.st/{USERNAME}/rss", "rss"),
        ("syndication", f"https://syndication.twitter.com/srv/timeline-profile/screen-name/{USERNAME}", "rss"),
    ]
    errors = []
    session = requests.Session()
    for name, url, kind in sources:
        try:
            response = session.get(url, headers=HEADERS, timeout=25)
            response.raise_for_status()
            posts = parse_fxtwitter(response.json()) if kind == "json" else parse_rss(response.text)
            posts = [p for p in posts if p.get("text", "").strip()]
            if not posts:
                raise RuntimeError("Source responded, but returned no usable posts.")
            posts.sort(key=lambda p: p.get("created_at") or "", reverse=True)
            payload = {
                "username": USERNAME,
                "updated_at": datetime.now(timezone.utc).isoformat(),
                "source": name,
                "posts": posts[:20],
            }
            OUTPUT.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            print(f"SUCCESS: saved {len(payload['posts'])} posts using {name}.")
            return 0
        except Exception as exc:
            message = f"{name}: {type(exc).__name__}: {exc}"
            errors.append(message)
            print(f"Source failed: {message}", file=sys.stderr)

    print("ERROR: no usable posts were retrieved. Existing feed.json was preserved.", file=sys.stderr)
    for error in errors:
        print(f" - {error}", file=sys.stderr)
    return 1

if __name__ == "__main__":
    raise SystemExit(main())
