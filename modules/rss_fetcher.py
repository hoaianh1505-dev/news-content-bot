# -*- coding: utf-8 -*-
"""Module thu thập 5 tin tức mới nhất từ nguồn RSS chính thống (có tự động dự phòng đa nguồn)."""

from __future__ import annotations

import html
import re
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from dataclasses import dataclass, asdict
from email.utils import parsedate_to_datetime
from typing import Dict, List, Tuple

# Mỗi chủ đề có danh sách nguồn RSS ưu tiên (VnExpress -> Tuổi Trẻ -> Google News VN)
# để đảm bảo chạy ổn định cả ở máy cá nhân tại VN lẫn server cloud quốc tế (GitHub Actions / Streamlit Cloud).
RSS_FEEDS: Dict[str, List[Tuple[str, str]]] = {
    "Công nghệ (Số hóa)": [
        ("VnExpress", "https://vnexpress.net/rss/so-hoa.rss"),
        ("Tuổi Trẻ", "https://tuoitre.vn/rss/nhip-song-so.rss"),
        ("Google News VN", "https://news.google.com/rss/search?q=c%C3%B4ng+ngh%E1%BB%87+AI+when:2d&hl=vi&gl=VN&ceid=VN:vi"),
    ],
    "Thời sự": [
        ("VnExpress", "https://vnexpress.net/rss/thoi-su.rss"),
        ("Tuổi Trẻ", "https://tuoitre.vn/rss/thoi-su.rss"),
        ("Google News VN", "https://news.google.com/rss/search?q=th%E1%BB%9Di+s%E1%BB%B1+Vi%E1%BB%87t+Nam+when:2d&hl=vi&gl=VN&ceid=VN:vi"),
    ],
    "Thế giới": [
        ("VnExpress", "https://vnexpress.net/rss/the-gioi.rss"),
        ("Tuổi Trẻ", "https://tuoitre.vn/rss/the-gioi.rss"),
        ("Google News VN", "https://news.google.com/rss/search?q=tin+th%E1%BA%BF+gi%E1%BB%9Bi+when:2d&hl=vi&gl=VN&ceid=VN:vi"),
    ],
    "Kinh doanh": [
        ("VnExpress", "https://vnexpress.net/rss/kinh-doanh.rss"),
        ("Tuổi Trẻ", "https://tuoitre.vn/rss/kinh-doanh.rss"),
        ("Google News VN", "https://news.google.com/rss/search?q=kinh+doanh+Vi%E1%BB%87t+Nam+when:2d&hl=vi&gl=VN&ceid=VN:vi"),
    ],
    "Thể thao": [
        ("VnExpress", "https://vnexpress.net/rss/the-thao.rss"),
        ("Tuổi Trẻ", "https://tuoitre.vn/rss/the-thao.rss"),
        ("Google News VN", "https://news.google.com/rss/search?q=th%E1%BB%83+thao+Vi%E1%BB%87t+Nam+when:2d&hl=vi&gl=VN&ceid=VN:vi"),
    ],
    "Du lịch": [
        ("VnExpress", "https://vnexpress.net/rss/du-lich.rss"),
        ("Tuổi Trẻ", "https://tuoitre.vn/rss/du-lich.rss"),
        ("Google News VN", "https://news.google.com/rss/search?q=du+l%E1%BB%8Bch+Vi%E1%BB%87t+Nam+when:2d&hl=vi&gl=VN&ceid=VN:vi"),
    ],
}

BROWSER_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
    ),
    "Accept": "application/rss+xml, application/xml, text/xml;q=0.9, */*;q=0.8",
    "Accept-Language": "vi-VN,vi;q=0.9,en-US;q=0.8,en;q=0.7",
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


def _parse_feed(source_name: str, feed_url: str, topic: str, limit: int, timeout: int) -> List[NewsItem]:
    req = urllib.request.Request(feed_url, headers=BROWSER_HEADERS)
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
        src_el = node.find("source")
        author = (
            _clean_html(src_el.text) if (src_el is not None and src_el.text) else ""
        ) or _clean_html(node.findtext("author", "")) or source_name

        if not title or not link or link in seen_urls:
            continue
        seen_urls.add(link)

        # Với Google News RSS, description thường lặp lại title + tên báo -> làm gọn
        if not desc or desc == title:
            desc = title
        if len(desc) > 260:
            desc = desc[:257].rsplit(" ", 1)[0] + "..."

        items.append(
            NewsItem(
                index=len(items) + 1,
                title=title,
                url=link,
                published_at=pub,
                author=author,
                summary=desc,
                topic=topic,
            )
        )
        if len(items) >= limit:
            break

    return items


def fetch_top_news(topic: str = "Công nghệ (Số hóa)", limit: int = 5, timeout: int = 15) -> List[NewsItem]:
    """Lấy danh sách `limit` tin mới nhất, tự động chuyển sang nguồn dự phòng nếu nguồn chính bị chặn IP."""
    candidates = RSS_FEEDS.get(topic, RSS_FEEDS["Công nghệ (Số hóa)"])
    errors: List[str] = []

    for source_name, feed_url in candidates:
        try:
            items = _parse_feed(source_name, feed_url, topic, limit, timeout)
            if items:
                return items
        except Exception as exc:
            errors.append(f"{source_name} ({feed_url}): {exc}")

    raise RuntimeError("Không lấy được tin từ tất cả nguồn RSS dự phòng:\n- " + "\n- ".join(errors))
