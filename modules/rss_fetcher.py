# -*- coding: utf-8 -*-
"""Module thu thập 5 tin tức mới nhất từ nguồn RSS chính thống (VnExpress)."""

from __future__ import annotations

import html
import re
import urllib.request
import xml.etree.ElementTree as ET
from dataclasses import dataclass, asdict
from email.utils import parsedate_to_datetime
from typing import Dict, List

RSS_FEEDS: Dict[str, str] = {
    "Công nghệ (Số hóa)": "https://vnexpress.net/rss/so-hoa.rss",
    "Thời sự": "https://vnexpress.net/rss/thoi-su.rss",
    "Thế giới": "https://vnexpress.net/rss/the-gioi.rss",
    "Kinh doanh": "https://vnexpress.net/rss/kinh-doanh.rss",
    "Thể thao": "https://vnexpress.net/rss/the-thao.rss",
    "Du lịch": "https://vnexpress.net/rss/du-lich.rss",
}


@dataclass
class NewsItem:
    index: int
    title: str
    url: str
    published_at: str
    author: str
    summary: str
    topic: str

    def to_dict(self) -> Dict[str, str | int]:
        return asdict(self)


def _clean_html(raw: str) -> str:
    if not raw:
        return ""
    text = html.unescape(raw)
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def _format_pubdate(pub_date: str) -> str:
    if not pub_date:
        return ""
    try:
        dt = parsedate_to_datetime(pub_date)
        return dt.strftime("%d/%m/%Y %H:%M")
    except Exception:
        return pub_date.strip()


def fetch_top_news(topic: str = "Công nghệ (Số hóa)", limit: int = 5, timeout: int = 15) -> List[NewsItem]:
    """Lấy danh sách `limit` tin mới nhất từ RSS của VnExpress."""
    feed_url = RSS_FEEDS.get(topic, RSS_FEEDS["Công nghệ (Số hóa)"])
    req = urllib.request.Request(
        feed_url,
        headers={"User-Agent": "NewsContentBot/1.0 (+https://github.com/hoaianh1505-dev)"},
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        xml_bytes = resp.read()

    root = ET.fromstring(xml_bytes)
    channel = root.find("channel")
    if channel is None:
        raise ValueError("RSS không chứa thẻ <channel> hợp lệ.")

    items: List[NewsItem] = []
    seen_urls = set()
    for node in channel.findall("item"):
        title = _clean_html(node.findtext("title", ""))
        link = (node.findtext("link") or "").strip()
        desc = _clean_html(node.findtext("description", ""))
        pub = _format_pubdate(node.findtext("pubDate", ""))
        author = _clean_html(node.findtext("author", "")) or "VnExpress"

        if not title or not link or link in seen_urls:
            continue
        seen_urls.add(link)

        # Cắt gọn phần tóm tắt nếu quá dài, giữ trọn câu
        if len(desc) > 260:
            desc = desc[:257].rsplit(" ", 1)[0] + "..."

        items.append(
            NewsItem(
                index=len(items) + 1,
                title=title,
                url=link,
                published_at=pub,
                author=author,
                summary=desc or title,
                topic=topic,
            )
        )
        if len(items) >= limit:
            break

    if not items:
        raise RuntimeError(f"Không lấy được tin nào từ nguồn RSS: {feed_url}")
    return items
