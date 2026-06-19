#!/usr/bin/env python3
"""
Monetization Method Knowledge Base Extractor
Scans all collected entries, identifies monetization patterns, builds structured index.
"""
import re
import yaml
from pathlib import Path
from datetime import datetime
from collections import defaultdict

# --- Config ---
VAULT_BASE = Path("/mnt/c/Users/deng1/Nutstore/1/Document/Studing Note Recoding")
CONTENT_DIR = VAULT_BASE / "20-领域" / "AI变现"
OUTPUT_FILE = CONTENT_DIR / "变现方法" / "方法索引.md"
OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)

# Monetization method keywords and their categories
METHOD_PATTERNS = {
    "AI短视频自动化": {
        "keywords": ["短视频", "视频生成", "混剪", "抖音", "快手", "视频号", "小红书", "MoneyPrinter", "自动发布", "批量生成"],
        "difficulty": "medium",
        "investment": "low",
        "summary": "利用 AI 工具批量生成短视频内容，自动发布到多平台赚取流量收益。",
    },
    "AI SaaS 产品": {
        "keywords": ["SaaS", "订阅", "Stripe", "付费", "API", "平台", "saas", "subscription", "monetize", "计费"],
        "difficulty": "high",
        "investment": "medium",
        "summary": "开发 AI 驱动的 SaaS 产品，通过订阅制或按用量计费获取持续性收入。",
    },
    "AI Agent 开发与部署": {
        "keywords": ["Agent", "AI Agent", "智能体", "agent", "MCP", "自动化工作流", "n8n", "Coze", "扣子"],
        "difficulty": "high",
        "investment": "medium",
        "summary": "构建和销售 AI Agent / 智能体解决方案，为企业或个人提供自动化服务。",
    },
    "AI 内容创作": {
        "keywords": ["写作", "内容创作", "文案", "自媒体", "博客", "公众号", "写作变现", "AI写作", "AI绘画", "图像生成"],
        "difficulty": "low",
        "investment": "low",
        "summary": "利用 AI 辅助进行内容创作（写作、绘画、设计），通过平台分成或接单获取收入。",
    },
    "AI 课程与教育": {
        "keywords": ["教程", "课程", "教学", "培训", "教育", "知识付费", "训练营", "共学"],
        "difficulty": "medium",
        "investment": "low",
        "summary": "制作 AI 相关的教学课程和培训内容，通过知识付费平台或私域变现。",
    },
    "AI 编程接单": {
        "keywords": ["接单", "外包", "freelance", "副业", "freelancer", "Claude Code", "Cursor", "独立开发", "MVP"],
        "difficulty": "medium",
        "investment": "low",
        "summary": "利用 AI 编程工具（Cursor、Claude Code）提高开发效率，接外包项目或开发 MVP。",
    },
    "AI 工具套壳": {
        "keywords": ["套壳", "wrapper", "壳", "API包装", "GPT套壳", "AI工具开发", "P图套壳"],
        "difficulty": "low",
        "investment": "low",
        "summary": "基于现有 AI API 快速开发工具类应用（套壳），低门槛快速变现。",
    },
    "AI 数据标注与服务": {
        "keywords": ["数据标注", "数据采集", "数据服务", "标注", "数据清洗", "RLHF"],
        "difficulty": "low",
        "investment": "low",
        "summary": "提供 AI 训练所需的数据标注、采集、清洗等服务赚取收入。",
    },
    "AI 自媒体运营": {
        "keywords": ["自媒体", "涨粉", "带货", "广告变现", "流量", "IP", "个人品牌"],
        "difficulty": "medium",
        "investment": "low",
        "summary": "运营 AI 主题的自媒体账号，通过广告、带货、品牌合作等方式变现。",
    },
    "AI 咨询与解决方案": {
        "keywords": ["咨询", "解决方案", "企业", "数字化转型", "consulting", "咨询顾问"],
        "difficulty": "high",
        "investment": "medium",
        "summary": "为企业提供 AI 转型咨询、技术方案设计和落地实施服务。",
    },
}


def parse_entries() -> list:
    """Read all markdown entries from the vault."""
    entries = []
    if not CONTENT_DIR.exists():
        return entries
    for md_file in CONTENT_DIR.rglob("*.md"):
        if "变现方法" in str(md_file):
            continue  # Skip the knowledge base itself
        try:
            text = md_file.read_text(encoding="utf-8")
            parts = text.split("---", 2)
            if len(parts) >= 3:
                meta = yaml.safe_load(parts[1]) or {}
                meta["_body"] = parts[2]
                meta["_file"] = str(md_file.relative_to(CONTENT_DIR))
                entries.append(meta)
        except Exception:
            pass
    return entries


def classify_entry(entry: dict) -> list:
    """Classify an entry into monetization method categories."""
    text = (entry.get("title", "") + " " + entry.get("_body", "") + " " +
            " ".join(str(t) for t in entry.get("tags", []))).lower()
    matches = []
    for method, config in METHOD_PATTERNS.items():
        score = 0
        for kw in config["keywords"]:
            if kw.lower() in text:
                score += 1
        if score > 0:
            matches.append((method, score))
    matches.sort(key=lambda x: x[1], reverse=True)
    return [m[0] for m in matches[:2]]  # Top 2 matching methods


def build_knowledge_base(entries: list) -> str:
    """Build the structured knowledge base markdown."""
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    method_entries = defaultdict(list)
    unclassified = []

    for entry in entries:
        methods = classify_entry(entry)
        if methods:
            for m in methods:
                method_entries[m].append(entry)
        else:
            unclassified.append(entry)

    lines = [
        "---",
        "title: AI变现方法知识库",
        "source: ai-generated",
        f"updated: {datetime.now().strftime('%Y-%m-%d')}",
        "tags: [知识库, 变现方法, 索引, AI变现]",
        "---",
        "",
        "# AI 变现方法知识库",
        "",
        f"> 自动生成于 {now} | 基于 {len(entries)} 条内容的模式识别",
        "",
        "## 方法总览",
        "",
        "| 变现方法 | 难度 | 投入 | 匹配条目数 |",
        "|----------|------|------|------------|",
    ]

    for method, config in METHOD_PATTERNS.items():
        count = len(method_entries.get(method, []))
        diff_icon = {"low": "低", "medium": "中", "high": "高"}[config["difficulty"]]
        invest_icon = {"low": "低", "medium": "中", "high": "高"}[config["investment"]]
        lines.append(f"| {method} | {diff_icon} | {invest_icon} | {count} |")

    lines.append("")
    lines.append("---")
    lines.append("")

    # Detail per method
    for method, config in METHOD_PATTERNS.items():
        items = method_entries.get(method, [])
        lines.append(f"## {method}")
        lines.append("")
        lines.append(f"**难度:** {config['difficulty']} | **投入:** {config['investment']}")
        lines.append("")
        lines.append(config["summary"])
        lines.append("")

        if items:
            lines.append(f"### 相关内容 ({len(items)} 条)")
            lines.append("")
            for item in items[:10]:  # Top 10 per method
                title = item.get("title", "Untitled")[:60]
                source = item.get("source", "web")
                stars = item.get("stars", 0)
                views = item.get("views", 0)
                metric = f"{stars:,} stars" if stars else (f"{views:,} plays" if views else "")
                lines.append(f"- **{title}** {f'({metric})' if metric else ''} [{source}]")
            if len(items) > 10:
                lines.append(f"- *...还有 {len(items) - 10} 条相关内容*")
        lines.append("")

    lines.append("---")
    lines.append(f"*自动生成，每周更新 | AI 变现观察站*")

    return "\n".join(lines)


def main():
    print(f"=== Knowledge Base Extractor [{datetime.now().strftime('%Y-%m-%d %H:%M')}] ===")

    entries = parse_entries()
    print(f"Parsed {len(entries)} entries")

    if not entries:
        print("No entries found. Skipping.")
        return

    knowledge_base = build_knowledge_base(entries)
    OUTPUT_FILE.write_text(knowledge_base, encoding="utf-8")
    print(f"Knowledge base written: {OUTPUT_FILE}")
    print(f"Size: {len(knowledge_base):,} chars")

    # Summary stats
    method_counts = defaultdict(int)
    unclassified_count = 0
    for entry in entries:
        methods = classify_entry(entry)
        if methods:
            for m in methods:
                method_counts[m] += 1
        else:
            unclassified_count += 1

    print(f"\nMethod distribution:")
    for method, count in sorted(method_counts.items(), key=lambda x: x[1], reverse=True):
        print(f"  {method}: {count}")
    print(f"  [未分类]: {unclassified_count}")

    print("Done.")


if __name__ == "__main__":
    main()
