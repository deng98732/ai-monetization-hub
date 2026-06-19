#!/usr/bin/env python3
"""
AI Monetization Hub — FastAPI Backend
Reads Obsidian vault markdown files, serves REST API for retro frontend.
"""

import os
import re
import time
import logging
from collections import defaultdict
from pathlib import Path
from datetime import datetime
from typing import Optional

import yaml
from fastapi import FastAPI, Query, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("ai-monetization-hub")

# --- Config ---
PROJECT_DIR = Path(__file__).parent
STATIC_DIR = PROJECT_DIR / "static"

# Primary: local copy (works in sandbox). Fallback: Obsidian vault.
_LOCAL_VAULT = PROJECT_DIR / "local_vault"
if _LOCAL_VAULT.exists():
    CONTENT_ROOT = _LOCAL_VAULT
else:
    VAULT_BASE = Path("/mnt/c/Users/deng1/Nutstore/1/Document/Studing Note Recoding")
    CONTENT_ROOT = VAULT_BASE / "20-领域" / "AI变现"

CATEGORY_MAP = {
    "github": "GitHub项目",
    "bilibili": "视频精选",
    "web": "每日热点",
    "methods": "变现方法",
}

REVERSE_CATEGORY_MAP = {v: k for k, v in CATEGORY_MAP.items()}

app = FastAPI(title="AI Monetization Hub", version="0.1.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

# In-memory cache
_entries_cache: list = []
_cache_time: float = 0
CACHE_TTL = 300  # 5 minutes


def parse_frontmatter(filepath: Path) -> Optional[dict]:
    """Parse YAML frontmatter from a markdown file. Returns (meta, body)."""
    try:
        text = filepath.read_text(encoding="utf-8")
    except Exception:
        return None

    if not text.startswith("---"):
        # No frontmatter — treat whole file as body
        return {"_body": text, "_file": str(filepath.relative_to(CONTENT_ROOT))}

    parts = text.split("---", 2)
    if len(parts) < 3:
        return {"_body": text, "_file": str(filepath.relative_to(CONTENT_ROOT))}

    try:
        meta = yaml.safe_load(parts[1]) or {}
    except yaml.YAMLError:
        meta = {}

    meta["_body"] = parts[2].strip()
    meta["_file"] = str(filepath.relative_to(CONTENT_ROOT))
    return meta


def scan_vault(force: bool = False) -> list:
    """Scan Obsidian vault for AI变现 content. Cached for 5 minutes."""
    global _entries_cache, _cache_time

    now = time.time()
    if not force and _entries_cache and (now - _cache_time) < CACHE_TTL:
        return _entries_cache

    entries = []
    if not CONTENT_ROOT.exists():
        logger.warning(f"Content root not found: {CONTENT_ROOT}")
        _entries_cache = entries
        _cache_time = now
        return entries

    for md_file in CONTENT_ROOT.rglob("*.md"):
        meta = parse_frontmatter(md_file)
        if meta is None:
            continue

        # Determine category from parent dir
        parent_dir = md_file.parent.name
        category = REVERSE_CATEGORY_MAP.get(parent_dir, "web")

        entry = {
            "id": md_file.stem,
            "title": meta.get("title", md_file.stem),
            "category": category,
            "source": meta.get("source", "web"),
            "author": meta.get("author", ""),
            "stars": meta.get("stars", 0),
            "views": meta.get("views", 0),
            "language": meta.get("language", ""),
            "updated": str(meta.get("updated", "")),
            "pubdate": str(meta.get("pubdate", "")),
            "tags": meta.get("tags", []),
            "source_url": meta.get("source_url", ""),
            "summary": (meta.get("_body", "")[:300] + "..." if len(meta.get("_body", "")) > 300 else meta.get("_body", "")),
            "body": meta.get("_body", ""),
            "file": meta.get("_file", ""),
            "duration": meta.get("duration", ""),
            "bvid": meta.get("bvid", ""),
        }
        entries.append(entry)

    # Sort by date (newest first), fallback to title
    entries.sort(key=lambda e: str(e.get("updated") or e.get("pubdate") or ""), reverse=True)

    _entries_cache = entries
    _cache_time = now
    logger.info(f"Scanned {len(entries)} entries from vault")
    return entries


# Query expansion synonyms (Chinese tech/AI monetization domain)
QUERY_EXPANSIONS = {
    "变现": ["赚钱", "搞钱", "收入", "盈利", "monetization", "副业"],
    "编程": ["写代码", "开发", "coding", "编程思维", "vibe coding"],
    "AI": ["人工智能", "大模型", "LLM", "GPT", "Claude", "智能"],
    "短视频": ["抖音", "快手", "视频号", "视频", "混剪"],
    "SaaS": ["订阅", "saas", "平台", "付费", "API"],
    "副业": ["变现", "赚钱", "搞钱", "side hustle", "第二收入"],
    "Agent": ["智能体", "AI Agent", "agent", "自动化", "Coze"],
    "Cursor": ["cursor", "AI编程", "AI IDE", "代码助手"],
    "Claude": ["claude", "claude code", "AI编程"],
    "自媒体": ["公众号", "小红书", "抖音", "内容创作", "IP"],
}


def _tokenize(text: str) -> list:
    """Simple tokenization for Chinese + English text."""
    # Split on whitespace and punctuation
    tokens = re.findall(r"[\w]+", text.lower())
    # Also extract Chinese bigrams
    chinese_chars = re.findall(r"[\u4e00-\u9fff]", text.lower())
    bigrams = ["".join(chinese_chars[i : i + 2]) for i in range(len(chinese_chars) - 1)]
    return tokens + bigrams


def _expand_query(query: str) -> list:
    """Expand query with related terms."""
    terms = [query.lower()]
    for key, expansions in QUERY_EXPANSIONS.items():
        if key.lower() in query.lower() or key.lower() in terms[0]:
            terms.extend(expansions)
    return list(set(terms))  # Dedupe


def search_entries(query: str, entries: list, category: Optional[str] = None) -> list:
    """Semantic-aware full-text search with TF-IDF scoring and query expansion."""
    query_terms = _expand_query(query)

    # Build document index (title tokens + tag tokens + body tokens)
    doc_tokens = []
    doc_freq = defaultdict(int)
    for e in entries:
        title_tokens = _tokenize(e.get("title", ""))
        tag_tokens = []
        for t in e.get("tags", []):
            tag_tokens.extend(_tokenize(t))
        body_tokens = _tokenize(e.get("body", ""))
        all_tokens = title_tokens + tag_tokens + body_tokens
        unique = set(all_tokens)
        doc_tokens.append(unique)
        for tok in unique:
            doc_freq[tok] = doc_freq.get(tok, 0) + 1

    N = len(entries)

    results = []
    for i, e in enumerate(entries):
        if category and e["category"] != category:
            continue

        score = 0.0
        title_lower = e["title"].lower()
        body_lower = e.get("body", "").lower()
        tags_lower = [t.lower() for t in e.get("tags", [])]

        for term in query_terms:
            # IDF weighting
            df = doc_freq.get(term, 1)
            idf = 1.0 + (N / df) ** 0.5 if df > 0 else 1.0

            # Title match (highest weight)
            tf_title = title_lower.count(term) / max(len(title_lower), 1) * 100
            score += tf_title * idf * 10

            # Tag match (medium weight)
            tag_match = sum(1 for t in tags_lower if term in t)
            if tag_match > 0:
                score += tag_match * idf * 5

            # Body match (lower weight)
            tf_body = body_lower.count(term) / max(len(body_lower), 1) * 100
            score += tf_body * idf * 1

            # Exact phrase bonus
            if term in title_lower:
                score += 15
            if any(term in t for t in tags_lower):
                score += 8

        if score > 0.5:
            e_copy = dict(e)
            e_copy["_score"] = round(score, 1)
            results.append(e_copy)

    results.sort(key=lambda x: x["_score"], reverse=True)
    return results


# --- API Routes ---

@app.get("/api/entries")
async def get_entries(
    category: Optional[str] = Query(None, description="github | bilibili | web | methods"),
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    sort: str = Query("date", description="date | stars | views"),
):
    entries = scan_vault()
    if category:
        entries = [e for e in entries if e["category"] == category]

    if sort == "stars":
        entries.sort(key=lambda e: e.get("stars", 0), reverse=True)
    elif sort == "views":
        entries.sort(key=lambda e: e.get("views", 0), reverse=True)

    total = len(entries)
    start = (page - 1) * limit
    end = start + limit

    return {
        "entries": entries[start:end],
        "total": total,
        "page": page,
        "pages": max(1, (total + limit - 1) // limit),
    }


@app.get("/api/entries/{entry_id}")
async def get_entry(entry_id: str):
    entries = scan_vault()
    for e in entries:
        if e["id"] == entry_id:
            return e
    raise HTTPException(status_code=404, detail="Entry not found")


@app.get("/api/search")
async def search(
    q: str = Query(..., min_length=1),
    category: Optional[str] = Query(None),
    limit: int = Query(20, ge=1, le=50),
):
    entries = scan_vault()
    results = search_entries(q, entries, category)
    return {
        "query": q,
        "results": results[:limit],
        "total": len(results),
    }


@app.get("/api/stats")
async def get_stats():
    entries = scan_vault()
    categories = {}
    for e in entries:
        cat = e["category"]
        if cat not in categories:
            categories[cat] = 0
        categories[cat] += 1

    # Get last update time
    last_update = datetime.now().strftime("%Y-%m-%d %H:%M")
    if entries:
        newest = max(
            entries,
            key=lambda e: str(e.get("updated") or e.get("pubdate") or "1970-01-01"),
        )
        last_update = str(newest.get("updated") or newest.get("pubdate") or last_update)

    # Top 5 by stars (github)
    github_entries = [e for e in entries if e["category"] == "github"]
    top_github = sorted(github_entries, key=lambda e: e.get("stars", 0), reverse=True)[:5]

    # Top 5 by views (bilibili)
    bilibili_entries = [e for e in entries if e["category"] == "bilibili"]
    top_bilibili = sorted(bilibili_entries, key=lambda e: e.get("views", 0), reverse=True)[:5]

    return {
        "total_entries": len(entries),
        "categories": categories,
        "last_update": last_update,
        "top_github": [{"title": e["title"], "stars": e["stars"], "id": e["id"]} for e in top_github],
        "top_bilibili": [{"title": e["title"], "views": e["views"], "id": e["id"]} for e in top_bilibili],
    }


@app.post("/api/refresh")
async def refresh_cache():
    scan_vault(force=True)
    return {"status": "ok", "message": "Cache refreshed"}


# Static files (must be last)
@app.get("/favicon.ico")
async def favicon():
    from fastapi.responses import Response
    return Response(content=b"", media_type="image/x-icon")

if STATIC_DIR.exists():
    app.mount("/", StaticFiles(directory=str(STATIC_DIR), html=True), name="static")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=int(os.environ.get("PORT", "8770")), log_level="info")
