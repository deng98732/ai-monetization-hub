#!/usr/bin/env python3
"""
Bilibili Data Fetcher — AI Monetization Videos
Searches Bilibili for AI变现 videos, writes to Obsidian vault.
"""
import json
import re
import sys
import time
from pathlib import Path
from datetime import datetime
import urllib.request
import urllib.error

# --- Config ---
VAULT_BASE = Path("/mnt/c/Users/deng1/Nutstore/1/Document/Studing Note Recoding")
OUTPUT_DIR = VAULT_BASE / "20-领域" / "AI变现" / "视频精选"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

BILIBILI_SEARCH_API = "https://api.bilibili.com/x/web-interface/search/type"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    "Referer": "https://www.bilibili.com/",
}

KEYWORDS = [
    "AI编程变现",
    "AI副业",
    "AI赚钱",
    "Claude Code赚钱",
    "Cursor变现",
    "AI搞钱",
    "AI自媒体变现",
    "程序员AI变现",
]

MAX_RESULTS_PER_KEYWORD = 15
MIN_PLAY_COUNT = 1000  # Minimum views to include
REQUEST_DELAY = 1.0


def search_bilibili(keyword: str, page: int = 1) -> list:
    """Search Bilibili videos by keyword."""
    params = urllib.parse.urlencode({
        "search_type": "video",
        "keyword": keyword,
        "page": page,
        "order": "click",  # Sort by popularity
    })
    url = f"{BILIBILI_SEARCH_API}?{params}"

    try:
        req = urllib.request.Request(url, headers=HEADERS)
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read().decode())
    except Exception as e:
        print(f"  [{keyword}] Error: {e}")
        return []

    if data.get("code") != 0:
        print(f"  [{keyword}] API error: {data.get('message', 'unknown')}")
        return []

    result = data.get("data", {}).get("result", [])
    videos = []
    for v in result:
        if v.get("type") != "video":
            continue
        videos.append({
            "bvid": v.get("bvid", ""),
            "title": re.sub(r'<[^>]+>', '', v.get("title", "")),
            "author": v.get("author", ""),
            "play": v.get("play", 0),
            "duration": v.get("duration", ""),
            "pubdate": v.get("pubdate", 0),
            "description": re.sub(r'<[^>]+>', '', v.get("description", "")),
            "tag": v.get("tag", ""),
        })

    print(f"  [{keyword}] Found {len(videos)} videos")
    time.sleep(REQUEST_DELAY)
    return videos


def existing_ids() -> set:
    """Get set of already-collected bvids."""
    existing = set()
    if not OUTPUT_DIR.exists():
        return existing
    for md_file in OUTPUT_DIR.glob("*.md"):
        try:
            content = md_file.read_text(encoding="utf-8")
            match = re.search(r"bvid:\s*(\S+)", content)
            if match:
                existing.add(match.group(1))
        except Exception:
            pass
    return existing


def format_duration(seconds_str: str) -> str:
    """Convert duration string to mm:ss format."""
    try:
        parts = seconds_str.split(":")
        if len(parts) == 3:
            h, m, s = parts
            return f"{int(h)}:{m}:{s}" if int(h) > 0 else f"{m}:{s}"
        return seconds_str
    except Exception:
        return seconds_str


def write_entry(video: dict) -> bool:
    """Write a video as an Obsidian markdown note."""
    bvid = video["bvid"]
    title = video["title"]
    author = video["author"]
    play = video["play"]
    duration = format_duration(video.get("duration", ""))
    pubdate_ts = video.get("pubdate", 0)
    pubdate = datetime.fromtimestamp(pubdate_ts).strftime("%Y-%m-%d")
    description = video.get("description", "")

    tags = ["AI变现", "B站"]
    tag_str = video.get("tag", "")
    if tag_str:
        tags.extend(tag_str.split(",")[:5])

    filename = f"{bvid}.md"
    filepath = OUTPUT_DIR / filename

    content = f"""---
title: {title[:80]}
source: bilibili
author: {author}
views: {play}
duration: "{duration}"
pubdate: {pubdate}
bvid: {bvid}
tags: [{', '.join(tags[:8])}]
source_url: https://www.bilibili.com/video/{bvid}
---

## {title}

{description[:500] if description else 'No description available.'}

- **UP 主:** {author}
- **播放量:** {play:,}
- **时长:** {duration}
- **发布日期:** {pubdate}

[Watch on Bilibili](https://www.bilibili.com/video/{bvid})
"""
    filepath.write_text(content, encoding="utf-8")
    return True


def main():
    print(f"=== Bilibili Fetcher [{datetime.now().strftime('%Y-%m-%d %H:%M')}] ===")
    print(f"Output: {OUTPUT_DIR}")

    existing = existing_ids()
    print(f"Already collected: {len(existing)} videos")

    all_videos = []
    seen_bvids = set()

    for kw in KEYWORDS:
        videos = search_bilibili(kw)
        for v in videos:
            bvid = v["bvid"]
            play = v.get("play", 0)
            if bvid in seen_bvids or play < MIN_PLAY_COUNT:
                continue
            seen_bvids.add(bvid)
            all_videos.append(v)

    # Deduplicate and sort by views
    all_videos.sort(key=lambda v: v.get("play", 0), reverse=True)

    new_count = 0
    skip_count = 0
    for video in all_videos[:50]:  # Max 50 new per run
        bvid = video["bvid"]
        if bvid in existing:
            skip_count += 1
            continue
        if write_entry(video):
            new_count += 1
            print(f"  + [{video['play']:,} plays] {video['title'][:50]}")

    print(f"\nResult: {new_count} new, {skip_count} skipped (already collected)")
    print("Done.")

    # Notify server
    try:
        urllib.request.urlopen("http://localhost:8770/api/refresh", timeout=5)
        print("Cache refreshed.")
    except Exception:
        print("(Server not running, skipping cache refresh)")


if __name__ == "__main__":
    main()
