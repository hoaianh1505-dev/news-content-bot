# -*- coding: utf-8 -*-
"""Module biên tập bản tin ngắn, kịch bản Video/Podcast và bản nháp Telegram."""

from __future__ import annotations

from datetime import datetime
from typing import List, Tuple

from modules.rss_fetcher import NewsItem


def _shorten_sentence(text: str, max_chars: int = 190) -> str:
    clean = text.strip()
    if len(clean) <= max_chars:
        return clean
    return clean[: max_chars - 3].rsplit(" ", 1)[0].rstrip(",;:") + "..."


def build_edited_bulletin(items: List[NewsItem], topic: str) -> str:
    """Biên tập 5 tin thành bản tin ngắn bằng lời văn cô đọng, ghi rõ nguồn."""
    today = datetime.now().strftime("%d/%m/%Y")
    lines = [
        f"# ĐIỂM TIN {topic.upper()} – NGÀY {today}",
        "",
        f"Tổng hợp nhanh {len(items)} tin tức đáng chú ý trong ngày từ nguồn RSS chính thống VnExpress. "
        "Nội dung dưới đây được biên tập ngắn gọn theo ý chính và dẫn kèm liên kết gốc để người đọc đối chiếu.",
        "",
    ]
    for it in items:
        brief = _shorten_sentence(it.summary, 210)
        lines.extend(
            [
                f"## {it.index}. {it.title}",
                f"- **Thời gian đăng:** {it.published_at or 'Trong ngày'} | **Nguồn:** {it.author}",
                f"- **Tóm lược biên tập:** {brief}",
                f"- **Đường dẫn gốc:** {it.url}",
                "",
            ]
        )
    lines.append(
        "> *Lưu ý kiểm duyệt:* Bản tin chỉ tổng hợp ý chính, không sao chép toàn văn bài báo; "
        "vui lòng kiểm tra lại tính chính xác và thông tin nhạy cảm trước khi xuất bản."
    )
    return "\n".join(lines)


def build_media_script(items: List[NewsItem], topic: str) -> Tuple[str, List[Tuple[str, str]]]:
    """
    Tạo kịch bản đọc Podcast (chuỗi văn bản đầy đủ) và danh sách phân cảnh cho Video ngắn.
    Trả về: (full_narration_text, [(slide_title, slide_subtitle), ...])
    """
    today = datetime.now().strftime("%d/%m/%Y")
    intro = (
        f"Xin chào các bạn đến với bản tin nhanh chuyên mục {topic}, cập nhật ngày {today}. "
        f"Sau đây là {len(items)} điểm tin đáng chú ý nhất trong ngày."
    )
    outro = (
        "Vừa rồi là 5 điểm tin nổi bật trong ngày, tổng hợp và biên tập từ nguồn VnExpress. "
        "Cảm ơn các bạn đã lắng nghe và hẹn gặp lại ở bản tin tiếp theo."
    )

    scenes: List[Tuple[str, str]] = [
        (f"ĐIỂM TIN {topic.upper()}", f"Cập nhật ngày {today} – Nguồn: VnExpress")
    ]
    spoken_parts = [intro]

    for it in items:
        short_brief = _shorten_sentence(it.summary, 165)
        spoken_parts.append(f"Tin số {it.index}: {it.title}. {short_brief}")
        scenes.append((f"TIN {it.index}: {it.title}", short_brief))

    spoken_parts.append(outro)
    scenes.append(("CẢM ƠN ĐÃ THEO DÕI", f"Nguồn tham khảo: VnExpress ({today})"))

    full_script = "\n\n".join(spoken_parts)
    return full_script, scenes


def build_telegram_draft(items: List[NewsItem], topic: str) -> str:
    """Tạo nội dung bản nháp sẵn sàng đăng lên Telegram (HTML-safe plain text)."""
    today = datetime.now().strftime("%d/%m/%Y %H:%M")
    lines = [
        f"ĐIỂM TIN {topic.upper()} ({today})",
        "----------------------------------------",
    ]
    for it in items:
        brief = _shorten_sentence(it.summary, 150)
        lines.append(f"{it.index}. {it.title}")
        lines.append(f"   {brief}")
        lines.append(f"   Nguồn ({it.published_at}): {it.url}")
        lines.append("")
    lines.append("Tổng hợp tự động bởi News Content Bot – Kèm file Podcast & Video ngắn.")
    return "\n".join(lines)
