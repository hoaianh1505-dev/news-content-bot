# -*- coding: utf-8 -*-
"""CLI chạy toàn bộ quy trình: Lấy 5 tin RSS -> Biên tập -> Podcast MP3 -> Video MP4 -> Nháp / Telegram."""

from __future__ import annotations

import argparse
import json
import os
from typing import Dict, Any

from modules.editor import build_edited_bulletin, build_media_script, build_telegram_draft
from modules.media_builder import DEFAULT_VOICE, generate_podcast_audio, generate_short_video
from modules.rss_fetcher import fetch_top_news
from modules.telegram_publisher import send_telegram_bundle


def run_pipeline(
    topic: str = "Công nghệ (Số hóa)",
    output_dir: str = "output",
    voice: str = DEFAULT_VOICE,
    publish_telegram: bool = False,
    bot_token: str = "",
    chat_id: str = "",
) -> Dict[str, Any]:
    os.makedirs(output_dir, exist_ok=True)

    # 1. Lấy 5 tin tức từ RSS
    items = fetch_top_news(topic=topic, limit=5)
    news_json_path = os.path.join(output_dir, "news_5.json")
    with open(news_json_path, "w", encoding="utf-8") as f:
        json.dump([it.to_dict() for it in items], f, ensure_ascii=False, indent=2)

    # 2. Biên tập bản tin, kịch bản media và bản nháp Telegram
    bulletin = build_edited_bulletin(items, topic)
    bulletin_path = os.path.join(output_dir, "bulletin.md")
    with open(bulletin_path, "w", encoding="utf-8") as f:
        f.write(bulletin)

    script_text, scenes = build_media_script(items, topic)
    script_path = os.path.join(output_dir, "script.txt")
    with open(script_path, "w", encoding="utf-8") as f:
        f.write(script_text)

    draft_text = build_telegram_draft(items, topic)
    draft_path = os.path.join(output_dir, "telegram_draft.txt")
    with open(draft_path, "w", encoding="utf-8") as f:
        f.write(draft_text)

    # 3. Tạo Podcast MP3
    podcast_path = os.path.join(output_dir, "podcast.mp3")
    generate_podcast_audio(script_text, podcast_path, voice=voice)

    # 4. Tạo Video ngắn MP4 kèm phụ đề
    video_path = os.path.join(output_dir, "short_video.mp4")
    preview_path = os.path.join(output_dir, "video_preview.png")
    generate_short_video(scenes, podcast_path, video_path, preview_png=preview_path)

    # 5. Xuất bản lên Telegram (chỉ khi người dùng bật cờ publish_telegram và có token/chat_id)
    telegram_result = None
    if publish_telegram:
        env_file = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env")
        if os.path.exists(env_file):
            with open(env_file, "r", encoding="utf-8") as ef:
                for line in ef:
                    line = line.strip()
                    if line and not line.startswith("#") and "=" in line:
                        k, v = line.split("=", 1)
                        os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))
        token = bot_token or os.getenv("TELEGRAM_BOT_TOKEN", "")
        cid = chat_id or os.getenv("TELEGRAM_CHAT_ID", "")
        telegram_result = send_telegram_bundle(
            token=token,
            chat_id=cid,
            draft_text=draft_text,
            audio_mp3=podcast_path,
            video_mp4=video_path,
        )

    return {
        "topic": topic,
        "items": items,
        "bulletin": bulletin,
        "script_text": script_text,
        "draft_text": draft_text,
        "news_json_path": news_json_path,
        "bulletin_path": bulletin_path,
        "script_path": script_path,
        "draft_path": draft_path,
        "podcast_path": podcast_path,
        "video_path": video_path,
        "preview_path": preview_path,
        "telegram_result": telegram_result,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Bot tự động tạo Podcast & Video từ 5 tin tức RSS.")
    parser.add_argument("--topic", default="Công nghệ (Số hóa)", help="Chủ đề tin tức (VnExpress RSS)")
    parser.add_argument("--out", default="output", help="Thư mục lưu đầu ra")
    parser.add_argument("--voice", default=DEFAULT_VOICE, help="Giọng đọc Edge TTS")
    parser.add_argument("--publish", action="store_true", help="Gửi lên Telegram sau khi tạo xong")
    args = parser.parse_args()

    res = run_pipeline(
        topic=args.topic,
        output_dir=args.out,
        voice=args.voice,
        publish_telegram=args.publish,
    )
    print(f"Đã lấy {len(res['items'])} tin chủ đề '{res['topic']}'.")
    print(f"- JSON 5 tin: {res['news_json_path']}")
    print(f"- Bản tin biên tập: {res['bulletin_path']}")
    print(f"- Kịch bản đọc: {res['script_path']}")
    print(f"- Podcast MP3: {res['podcast_path']}")
    print(f"- Video MP4: {res['video_path']}")
    print(f"- Bản nháp Telegram: {res['draft_path']}")
    if res["telegram_result"]:
        print("- Đã gửi thành công lên Telegram.")
    else:
        print("- Chế độ an toàn: Đã xuất bản nháp để duyệt thủ công (chưa gửi Telegram).")


if __name__ == "__main__":
    main()
