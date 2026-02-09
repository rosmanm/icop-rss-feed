#!/usr/bin/env python3
"""
SOAS ICOP Briefings → RSS Feed Generator
==========================================
Scrapes the live ICOP Briefings page for PDF links and generates
a valid RSS 2.0 feed. Designed to run on a schedule (GitHub Actions,
cron, etc.) so your institution always has the latest briefings.

Usage:
    pip install requests beautifulsoup4
    python generate_rss.py

Output:
    docs/feed.xml  — the RSS 2.0 feed your institution subscribes to
"""

import re
import os
import xml.etree.ElementTree as ET
from xml.dom import minidom
from datetime import datetime, timezone

import requests
from bs4 import BeautifulSoup

# ── Configuration ──────────────────────────────────────────────

SOURCE_URL = "https://blogs.soas.ac.uk/cop/icop-briefings/"

FEED_TITLE = "SOAS ICOP Briefings"
FEED_LINK = SOURCE_URL
FEED_DESCRIPTION = (
    "Influencing the Corridors of Power — peer-reviewed university-based "
    "research briefings to inform Government and Parliamentary debates. "
    "Hosted by SOAS University of London."
)
FEED_LANGUAGE = "en-gb"
FEED_IMAGE = "https://blogs.soas.ac.uk/cop/wp-content/uploads/2021/03/cropped-ICOP-1.png"

# ⬇️  CHANGE THIS to your actual GitHub Pages URL after setup
FEED_SELF_URL = "https://YOUR-USERNAME.github.io/icop-rss-feed/feed.xml"

OUTPUT_DIR = "docs"
OUTPUT_FILE = os.path.join(OUTPUT_DIR, "feed.xml")

# ── Helpers ────────────────────────────────────────────────────

MONTHS = {
    "january": 1, "february": 2, "march": 3, "april": 4,
    "may": 5, "june": 6, "july": 7, "august": 8,
    "september": 9, "october": 10, "november": 11, "december": 12,
}

DATE_RE = re.compile(
    r"\(?(\d{1,2}(?:st|nd|rd|th)?\s+)?"
    r"(January|February|March|April|May|June|July|August|"
    r"September|October|November|December)\s+"
    r"(\d{4})\)?",
    re.IGNORECASE,
)

# Files to skip (templates, impact reports, infographics, sub-reports)
SKIP_FRAGMENTS = [
    "Template", "Introducing-SOAS-COP", "Lobbying-and-Activism",
    "ICOP-REPORT", "ICOP-Report", "SOAS-ICOP-Report",
    "SOAS-ICOP-APPG-2020-2023-Report", "SOAS-ICOP-two-year",
    "JAN2021-1-Year-Review", "9-Month-Review",
    "APPG-AGM-infographic", "HJS-Letter-of-Concern",
    "The_Threat_to_British-Democracy",
]


def parse_date(text: str) -> datetime | None:
    m = DATE_RE.search(text)
    if not m:
        return None
    day_raw, month_str, year_str = m.groups()
    day = int(re.sub(r"\D", "", day_raw)) if day_raw else 1
    return datetime(int(year_str), MONTHS[month_str.lower()], day,
                    tzinfo=timezone.utc)


def rfc822(dt: datetime) -> str:
    return dt.strftime("%a, %d %b %Y %H:%M:%S +0000")


# ── Scrape ─────────────────────────────────────────────────────

def scrape_briefings() -> list[dict]:
    print(f"⏳ Fetching {SOURCE_URL}")
    r = requests.get(SOURCE_URL, timeout=30,
                     headers={"User-Agent": "ICOP-RSS-Bot/1.0"})
    r.raise_for_status()
    soup = BeautifulSoup(r.text, "html.parser")

    seen, items = set(), []

    for a in soup.select("a[href]"):
        href = a["href"].strip()
        if not href:
            continue

        is_pdf = "wp-content/uploads" in href and href.endswith(".pdf")
        if not is_pdf:
            continue
        if any(frag in href for frag in SKIP_FRAGMENTS):
            continue
        if href in seen:
            continue
        seen.add(href)

        title = a.get_text(strip=True)
        title = re.sub(r"\[.*?\]\s*", "", title).strip()
        if not title or len(title) < 5:
            continue

        # Walk up the DOM to find a date in surrounding text
        pub_date = None
        for ancestor in [a.parent, getattr(a.parent, "parent", None)]:
            if ancestor:
                pub_date = parse_date(ancestor.get_text())
                if pub_date:
                    break

        items.append({
            "title": title,
            "link": href,
            "pub_date": pub_date,
        })

    # Newest first; undated at the end
    items.sort(key=lambda x: x["pub_date"] or datetime(2000, 1, 1,
               tzinfo=timezone.utc), reverse=True)
    print(f"✅ Found {len(items)} briefings")
    return items


# ── Build RSS ──────────────────────────────────────────────────

def build_rss(items: list[dict]) -> str:
    rss = ET.Element("rss", version="2.0")
    rss.set("xmlns:atom", "http://www.w3.org/2005/Atom")

    ch = ET.SubElement(rss, "channel")
    ET.SubElement(ch, "title").text = FEED_TITLE
    ET.SubElement(ch, "link").text = FEED_LINK
    ET.SubElement(ch, "description").text = FEED_DESCRIPTION
    ET.SubElement(ch, "language").text = FEED_LANGUAGE
    ET.SubElement(ch, "lastBuildDate").text = rfc822(
        datetime.now(timezone.utc))

    atom = ET.SubElement(ch, "atom:link")
    atom.set("href", FEED_SELF_URL)
    atom.set("rel", "self")
    atom.set("type", "application/rss+xml")

    img = ET.SubElement(ch, "image")
    ET.SubElement(img, "url").text = FEED_IMAGE
    ET.SubElement(img, "title").text = FEED_TITLE
    ET.SubElement(img, "link").text = FEED_LINK

    for b in items:
        item = ET.SubElement(ch, "item")
        ET.SubElement(item, "title").text = b["title"]
        ET.SubElement(item, "link").text = b["link"]
        guid = ET.SubElement(item, "guid")
        guid.text = b["link"]
        guid.set("isPermaLink", "true")
        ET.SubElement(item, "description").text = (
            f"SOAS ICOP Briefing: {b['title']}")
        if b["pub_date"]:
            ET.SubElement(item, "pubDate").text = rfc822(b["pub_date"])
        enc = ET.SubElement(item, "enclosure")
        enc.set("url", b["link"])
        enc.set("type", "application/pdf")
        enc.set("length", "0")

    raw = ET.tostring(rss, encoding="unicode")
    pretty = minidom.parseString(raw).toprettyxml(indent="  ")
    # minidom adds its own xml declaration; replace with ours
    lines = pretty.split("\n")
    lines[0] = '<?xml version="1.0" encoding="UTF-8"?>'
    return "\n".join(lines)


# ── Main ───────────────────────────────────────────────────────

def main():
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    items = scrape_briefings()
    xml = build_rss(items)

    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        f.write(xml)

    print(f"📄 Feed written → {OUTPUT_FILE}  ({len(items)} items)")
    if items:
        print(f"   Latest: {items[0]['title'][:70]}…")


if __name__ == "__main__":
    main()
