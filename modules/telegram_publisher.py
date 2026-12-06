# -*- coding: utf-8 -*-
"""Module xuất bản nháp và gửi bản tin / Podcast / Video lên Telegram khi được duyệt."""

from __future__ import annotations

import os
from typing import Dict, Any

import requests


def _api_url(token: str, method: str) -> str:
    return f"https://api.telegram.org/bot{token.strip()}/{method}"


def send_telegram_bundle(
    token: str,
    chat_id: str,
    draft_text: str,
    audio_mp3: str | None = None,
    video_mp4: str | None = None,
    timeout: int = 60,
) -> Dict[str, Any]:
    """Gửi lần lượt bản tin văn bản, file Podcast MP3 và Video MP4 tới Telegram."""
    token = token.strip()
    chat_id = str(chat_id).strip()
    if not token or not chat_id:
        raise ValueError("Thiếu TELEGRAM_BOT_TOKEN hoặc TELEGRAM_CHAT_ID.")

    results: Dict[str, Any] = {}

    # 1. Gửi bản tin văn bản
    r_msg = requests.post(
        _api_url(token, "sendMessage"),
        json={"chat_id": chat_id, "text": draft_text[:4090], "disable_web_page_preview": True},
        timeout=timeout,
    )
    r_msg.raise_for_status()
    results["message"] = r_msg.json()

    # 2. Gửi Podcast MP3 (nếu có)
    if audio_mp3 and os.path.exists(audio_mp3):
        with open(audio_mp3, "rb") as f:
            r_aud = requests.post(
                _api_url(token, "sendAudio"),
                data={"chat_id": chat_id, "title": "Ban tin Podcast 5 tin tuc", "performer": "News Content Bot"},
                files={"audio": (os.path.basename(audio_mp3), f, "audio/mpeg")},
                timeout=timeout,
            )
            r_aud.raise_for_status()
            results["audio"] = r_aud.json()

    # 3. Gửi Video MP4 (nếu có)
    if video_mp4 and os.path.exists(video_mp4):
        with open(video_mp4, "rb") as f:
            r_vid = requests.post(
                _api_url(token, "sendVideo"),
                data={"chat_id": chat_id, "caption": "Video điểm tin ngắn (có phụ đề) – Nguồn: VnExpress"},
                files={"video": (os.path.basename(video_mp4), f, "video/mp4")},
                timeout=timeout,
            )
            r_vid.raise_for_status()
            results["video"] = r_vid.json()

    return results
