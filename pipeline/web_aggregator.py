#!/usr/bin/env python3
"""
Web Article Aggregator — AI Monetization Daily Digest
Aggregates articles from RSS feeds, HN, and creates daily summary in Obsidian.
"""
import json
import time
from pathlib import Path
from datetime import datetime
import urllib.request
import urllib.error

# --- Config ---
VAULT_BASE = Path("/mnt/c/Users/deng1/Nutstore/1/Document/Studing Note Recoding")
OUTPUT_DIR = VAULT_BASE / "20-领域" / "AI变现" / "每日热点"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

HEADERS = {"User-Agent": "ai-monetization-hub/1.0"}

# HN search topics
HN_QUERIES = [
    "AI monetization",
    "AI side income",
    "AI SaaS business",
    "programming freelance AI",
    "AI agent income",
]

REQUEST_DELAY = 1.0


def search_hn(query: str) -> list:
    """Search Hacker News via Algolia API."""
    encoded = urllib.parse.quote(query)
    url = f"https://hn.algolia.com/api/v1/search?query={encoded}&hitsPerPage=5&tags=story"

    try:
        req = urllib.request.Request(url, headers=HEADERS)
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read().decode())
        hits = data.get("hits", [])
        results = []
        for h in hits:
            results.append({
                "title": h.get("title", ""),
                "url": h.get("url") or f"https://news.ycombinator.com/item?id={h.get('objectID')}",
                "points": h.get("points", 0),
                "comments": h.get("num_comments", 0),
                "date": h.get("created_at", "")[:10],
                "source": "Hacker News",
            })
        time.sleep(REQUEST_DELAY)
        return results
    except Exception as e:
        print(f"  HN [{query}]: {e}")
        return []


def generate_digest(items: list, date_str: str) -> str:
    """Generate a daily digest markdown file."""
    lines = [
        "---",
        f"title: {date_str} AI变现热点汇总",
        "source: web",
        f"updated: {date_str}",
        "tags: [每日热点, AI变现, 趋势]",
        "---",
        "",
        f"# {date_str} 热点汇总",
        "",
        "> 自动采集于 " + datetime.now().strftime("%Y-%m-%d %H:%M"),
        "",
    ]

    # Group by source
    sources = {}
    for item in items:
        src = item.get("source", "Other")
        if src not in sources:
            sources[src] = []
        sources[src].append(item)

    for src, src_items in sources.items():
        lines.append(f"## {src}")
        lines.append("")
        for item in src_items[:8]:
            title = item["title"]
            url = item["url"]
            points = item.get("points", 0)
            if points:
                lines.append(f"- **[{title}]({url})** — {points} points")
            else:
                lines.append(f"- **[{title}]({url})**")
        lines.append("")

    lines.extend([
        "---",
        "",
        "## 趋势观察",
        "",
        "（每日 AI 自动生成，等待 Phase 3 AI 摘要功能接入）",
        "",
        "---",
        "",
        "*由 AI 变现观察站自动采集*",
    ])

    return "\n".join(lines)


def main():
    today = datetime.now().strftime("%Y-%m-%d")
    print(f"=== Web Aggregator [{today}] ===")

    # Check if today's digest already exists
    today_file = OUTPUT_DIR / f"{today}-热点汇总.md"
    if today_file.exists():
        print(f"Today's digest already exists: {today_file}")
        print("Done (no new data).")
        return

    # Collect from sources
    all_items = []
    seen_urls = set()

    # Hacker News
    print("Searching Hacker News...")
    for query in HN_QUERIES:
        results = search_hn(query)
        for r in results:
            url = r["url"]
            if url in seen_urls:
                continue
            seen_urls.add(url)
            all_items.append(r)

    print(f"Total items collected: {len(all_items)}")

    if all_items:
        # Write digest
        digest = generate_digest(all_items, today)
        today_file.write_text(digest, encoding="utf-8")
        print(f"Digest written: {today_file}")
    else:
        print("No items collected, skipping digest.")

    # Notify server
    try:
        urllib.request.urlopen("http://localhost:8770/api/refresh", timeout=5)
        print("Cache refreshed.")
    except Exception:
        print("(Server not running, skipping cache refresh)")

    print("Done.")


if __name__ == "__main__":
    main()
