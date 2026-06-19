#!/usr/bin/env python3
"""
GitHub Data Fetcher — AI Monetization Repos
Searches GitHub for AI变现/AI赚钱 related repositories, writes to Obsidian vault.
"""
import json
import re
import sys
import time
from pathlib import Path
from datetime import datetime, timezone
import urllib.request
import urllib.error

# --- Config ---
VAULT_BASE = Path("/mnt/c/Users/deng1/Nutstore/1/Document/Studing Note Recoding")
OUTPUT_DIR = VAULT_BASE / "20-领域" / "AI变现" / "GitHub项目"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

API_BASE = "https://api.github.com"
HEADERS = {
    "Accept": "application/vnd.github.v3+json",
    "User-Agent": "ai-monetization-hub/1.0",
}
# Add GitHub token if available
TOKEN_PATH = Path.home() / ".github_token"
if TOKEN_PATH.exists():
    HEADERS["Authorization"] = f"token {TOKEN_PATH.read_text().strip()}"

# Keywords to search (Chinese + English)
KEYWORDS = [
    "AI变现",
    "AI赚钱",
    "AI副业",
    "ai monetization",
    "ai side hustle",
    "ai agent SaaS",
    "gpt赚钱",
    "AI搞钱",
    "ai money making",
]

MIN_STARS = 5
MAX_RESULTS_PER_KEYWORD = 15
REQUEST_DELAY = 1.5  # seconds between API calls (rate limiting)


def search_github(keyword: str) -> list:
    """Search GitHub repositories for a keyword."""
    query = urllib.parse.quote(f"{keyword} sort:stars")
    url = f"{API_BASE}/search/repositories?q={query}&sort=stars&order=desc&per_page={MAX_RESULTS_PER_KEYWORD}"

    try:
        req = urllib.request.Request(url, headers=HEADERS)
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read().decode())
        items = data.get("items", [])
        print(f"  [{keyword}] Found {len(items)} repos")
        time.sleep(REQUEST_DELAY)
        return items
    except urllib.error.HTTPError as e:
        print(f"  [{keyword}] HTTP {e.code}: {e.reason}")
        if e.code == 403:
            # Rate limit hit — wait and retry once
            print("  Rate limited, waiting 30s...")
            time.sleep(30)
            try:
                req = urllib.request.Request(url, headers=HEADERS)
                with urllib.request.urlopen(req, timeout=15) as resp:
                    data = json.loads(resp.read().decode())
                return data.get("items", [])
            except Exception:
                return []
        return []
    except Exception as e:
        print(f"  [{keyword}] Error: {e}")
        return []


def slugify(text: str) -> str:
    """Create a safe filename from text."""
    text = re.sub(r"[^\w\s-]", "", text.lower())
    text = re.sub(r"[-\s]+", "-", text).strip("-")
    return text[:80]


def existing_ids() -> set:
    """Get set of already-collected repo full_names."""
    existing = set()
    if not OUTPUT_DIR.exists():
        return existing
    for md_file in OUTPUT_DIR.glob("*.md"):
        try:
            content = md_file.read_text(encoding="utf-8")
            match = re.search(r"source_url:\s*https://github\.com/([^/\s]+/[^/\s]+)", content)
            if match:
                existing.add(match.group(1).rstrip("/"))
        except Exception:
            pass
    return existing


def write_entry(repo: dict) -> bool:
    """Write a single repo as an Obsidian markdown note."""
    full_name = repo.get("full_name", "")
    name = repo.get("name", "unknown")
    desc = repo.get("description") or "No description"
    stars = repo.get("stargazers_count", 0)
    language = repo.get("language") or "Unknown"
    updated = repo.get("updated_at", "")[:10]
    html_url = repo.get("html_url", "")
    topics = repo.get("topics", [])

    # Build tags
    tags = ["AI变现", "GitHub"]
    tags.extend(topics[:5])

    # Build content
    filename = f"{slugify(name)}.md"
    filepath = OUTPUT_DIR / filename

    content = f"""---
title: {name} — {desc[:60].strip()}
source: github
author: {full_name.split('/')[0]}
stars: {stars}
language: {language}
updated: {updated}
tags: [{', '.join(tags)}]
source_url: {html_url}
---

## {name}

{desc}

- **Stars:** {stars:,}
- **Language:** {language}
- **Last Updated:** {updated}
- **Topics:** {', '.join(topics[:8]) if topics else 'N/A'}

[View on GitHub]({html_url})
"""
    filepath.write_text(content, encoding="utf-8")
    return True


def main():
    print(f"=== GitHub Fetcher [{datetime.now().strftime('%Y-%m-%d %H:%M')}] ===")
    print(f"Output: {OUTPUT_DIR}")

    existing = existing_ids()
    print(f"Already collected: {len(existing)} repos")

    all_repos = []
    seen = set()

    for kw in KEYWORDS:
        repos = search_github(kw)
        for repo in repos:
            full_name = repo.get("full_name", "")
            stars = repo.get("stargazers_count", 0)
            if full_name in seen or stars < MIN_STARS:
                continue
            seen.add(full_name)
            all_repos.append(repo)

    # Deduplicate and sort by stars
    all_repos.sort(key=lambda r: r.get("stargazers_count", 0), reverse=True)

    new_count = 0
    skip_count = 0
    for repo in all_repos:
        full_name = repo.get("full_name", "")
        if full_name in existing:
            skip_count += 1
            continue
        if write_entry(repo):
            new_count += 1
            print(f"  + {full_name} ({repo.get('stargazers_count', 0):,} stars)")

    print(f"\nResult: {new_count} new, {skip_count} skipped (already collected)")
    print("Done.")

    # Notify the server to refresh cache
    try:
        urllib.request.urlopen("http://localhost:8770/api/refresh", timeout=5)
        print("Cache refreshed.")
    except Exception:
        print("(Server not running, skipping cache refresh)")


if __name__ == "__main__":
    main()
