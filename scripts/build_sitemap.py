#!/usr/bin/env python3
"""Regenerate sitemap.xml from the pages that actually exist on disk.

Index (1) + tools hub (1) + 4 tool pages + 51 state pages + free checklist (1) = 58 URLs.
(privacy.html is noindex and stays out of the sitemap.)
Run: python3 scripts/build_sitemap.py [--date YYYY-MM-DD]
"""
import json
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE = "https://superlaja50.github.io/freelance-tax-tool"

TOOLS = ["tools/1099-vs-w2.html", "tools/s-corp-salary.html", "tools/late-fee-gross-up.html", "tools/safe-harbor.html"]


def main():
    lastmod = "2026-12-31"
    for i, a in enumerate(sys.argv):
        if a == "--date" and i + 1 < len(sys.argv):
            lastmod = sys.argv[i + 1]
    states = json.loads((ROOT / "data" / "states-2027.json").read_text(encoding="utf-8"))["states"]

    entries = [("", "1.0", "weekly")]
    entries.append(("tools/index.html", "0.8", "weekly"))
    for t in TOOLS:
        entries.append((t, "0.9", "monthly"))
    entries.append(("checklist-free.html", "0.8", "monthly"))
    for s in sorted(states, key=lambda x: x["name"]):
        entries.append((f"states/{s['slug']}-1099-tax-calculator-2027.html", "0.7", "monthly"))

    # every URL must correspond to a real file
    missing = [path for path, _, _ in entries if not (ROOT / path).is_file() and path != ""]
    if missing:
        raise SystemExit("missing files for sitemap: " + ", ".join(missing))

    lines = ['<?xml version="1.0" encoding="UTF-8"?>',
             '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for path, priority, freq in entries:
        loc = SITE + "/" + path
        lines.append("  <url>")
        lines.append(f"    <loc>{loc}</loc>")
        lines.append(f"    <lastmod>{lastmod}</lastmod>")
        lines.append(f"    <changefreq>{freq}</changefreq>")
        lines.append(f"    <priority>{priority}</priority>")
        lines.append("  </url>")
    lines.append("</urlset>")
    (ROOT / "sitemap.xml").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"wrote sitemap.xml — {len(entries)} URLs (lastmod {lastmod})")


if __name__ == "__main__":
    main()
