# -*- coding: utf-8 -*-
"""Ứng dụng Streamlit: News Content Bot – Tạo Podcast, Video ngắn từ 5 tin RSS & Đăng Telegram."""

from __future__ import annotations

import os
import streamlit as st

from modules.media_builder import DEFAULT_VOICE
from modules.rss_fetcher import RSS_FEEDS
from modules.telegram_publisher import send_telegram_bundle
from pipeline import run_pipeline

st.set_page_config(
    page_title="News Content Bot – 5 Tin Tức -> Podcast & Video -> Telegram",
    page_icon="📰",
    layout="wide",
)

VOICES = {
    "Nữ miền Bắc – Hoài My (vi-VN-HoaiMyNeural)": "vi-VN-HoaiMyNeural",
    "Nam miền Bắc – Nam Minh (vi-VN-NamMinhNeural)": "vi-VN-NamMinhNeural",
}


def _load_dotenv_if_present() -> None:
    env_file = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env")
    if not os.path.exists(env_file):
        return
    with open(env_file, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


_load_dotenv_if_present()


def _get_secret(key: str) -> str:
    try:
        if key in st.secrets:
            return str(st.secrets[key]).strip()
    except Exception:
        pass
    return os.getenv(key, "").strip()


st.title("News Content Bot – Tự động tạo Bản tin, Podcast & Video từ 5 tin tức")
st.caption(
    "Không cần Gemini API Key – Lấy 5 tin mới nhất từ RSS chính thống (VnExpress) -> Biên tập ngắn gọn có nguồn -> "
    "Tạo Podcast MP3 & Video ngắn có phụ đề -> Duyệt thủ công & Gửi lên Telegram."
)

preset_token = _get_secret("TELEGRAM_BOT_TOKEN")
preset_chat_id = _get_secret("TELEGRAM_CHAT_ID")

with st.sidebar:
    st.header("Cấu hình")
    topic = st.selectbox("Chủ đề tin tức (VnExpress RSS)", list(RSS_FEEDS.keys()), index=0)
    voice_label = st.selectbox("Giọng đọc Podcast / Video (TTS)", list(VOICES.keys()), index=0)
    voice = VOICES[voice_label]

    st.divider()
    st.subheader("Kết nối Telegram Bot")
    if preset_token and preset_chat_id:
        st.success("Telegram Bot đã kết nối sẵn từ Secrets / .env (không cần nhập lại).")
        bot_token = preset_token
        chat_id = preset_chat_id
        with st.expander("Tùy chỉnh Token / Chat ID khác (tùy chọn)"):
            custom_token = st.text_input("TELEGRAM_BOT_TOKEN mới", value="", type="password")
            custom_chat = st.text_input("TELEGRAM_CHAT_ID mới", value="")
            if custom_token.strip():
                bot_token = custom_token.strip()
            if custom_chat.strip():
                chat_id = custom_chat.strip()
    else:
        bot_token = st.text_input(
            "TELEGRAM_BOT_TOKEN",
            value="",
            type="password",
            help="Lấy từ @BotFather. Khi deploy Streamlit Cloud hãy lưu vào App Settings -> Secrets.",
        )
        chat_id = st.text_input(
            "TELEGRAM_CHAT_ID",
            value="",
            help="Chat ID cá nhân hoặc Channel ID (bot phải được cấp quyền gửi tin).",
        )
    st.info("Mặc định ứng dụng xuất bản nháp để bạn kiểm duyệt trước khi bấm gửi lên Telegram.")

run_btn = st.button("1. Lấy 5 tin & Tạo Podcast + Video", type="primary", use_container_width=True)

if run_btn:
    with st.spinner("Đang lấy 5 tin RSS, biên tập, tổng hợp giọng đọc Podcast và dựng Video có phụ đề..."):
        try:
            result = run_pipeline(topic=topic, output_dir="output", voice=voice, publish_telegram=False)
            st.session_state["pipeline_result"] = result
            st.success(f"Hoàn tất! Đã tạo đủ 5 tin, bản tin biên tập, Podcast MP3 và Video MP4 cho chủ đề '{topic}'.")
        except Exception as exc:
            st.error(f"Đã xảy ra lỗi khi chạy quy trình: {exc}")

res = st.session_state.get("pipeline_result")

if res:
    tab1, tab2, tab3, tab4 = st.tabs(
        ["5 Tin gốc (RSS)", "Bản tin & Kịch bản", "Podcast & Video", "Duyệt & Gửi Telegram"]
    )

    with tab1:
        st.subheader(f"5 tin mới nhất – Chủ đề: {res['topic']}")
        for it in res["items"]:
            with st.container(border=True):
                st.markdown(f"**{it.index}. {it.title}**")
                st.caption(f"Thời gian: {it.published_at} | Nguồn: {it.author}")
                st.write(it.summary)
                st.markdown(f"[Xem bài viết gốc]({it.url})")

    with tab2:
        col_a, col_b = st.columns(2)
        with col_a:
            st.subheader("Bản tin biên tập ngắn")
            st.markdown(res["bulletin"])
        with col_b:
            st.subheader("Kịch bản đọc Podcast / Video")
            st.text_area("Nội dung kịch bản", value=res["script_text"], height=420)

    with tab3:
        col_p, col_v = st.columns(2)
        with col_p:
            st.subheader("Podcast Audio (MP3)")
            with open(res["podcast_path"], "rb") as f:
                audio_bytes = f.read()
            st.audio(audio_bytes, format="audio/mp3")
            st.download_button("Tải Podcast (.mp3)", audio_bytes, file_name="podcast.mp3", mime="audio/mpeg")

        with col_v:
            st.subheader("Video ngắn có phụ đề (MP4)")
            with open(res["video_path"], "rb") as f:
                video_bytes = f.read()
            st.video(video_bytes)
            st.download_button("Tải Video (.mp4)", video_bytes, file_name="short_video.mp4", mime="video/mp4")

    with tab4:
        st.subheader("Kiểm duyệt bản nháp trước khi đăng Telegram")
        edited_draft = st.text_area("Nội dung tin nhắn Telegram (có thể chỉnh sửa trước khi gửi)", value=res["draft_text"], height=260)
        send_audio = st.checkbox("Đính kèm file Podcast (.mp3)", value=True)
        send_video = st.checkbox("Đính kèm file Video ngắn (.mp4)", value=True)
        approved = st.checkbox("Tôi đã kiểm tra tính chính xác, nguồn trích dẫn và đồng ý gửi lên Telegram.")

        if st.button("2. Duyệt & Gửi lên Telegram", type="primary", disabled=not approved):
            if not bot_token.strip() or not chat_id.strip():
                st.warning("Vui lòng nhập TELEGRAM_BOT_TOKEN và TELEGRAM_CHAT_ID ở thanh bên trái (hoặc Streamlit Secrets).")
            else:
                with st.spinner("Đang gửi bản tin và media lên Telegram..."):
                    try:
                        send_telegram_bundle(
                            token=bot_token,
                            chat_id=chat_id,
                            draft_text=edited_draft,
                            audio_mp3=res["podcast_path"] if send_audio else None,
                            video_mp4=res["video_path"] if send_video else None,
                        )
                        st.success("Đã gửi thành công bản tin lên Telegram!")
                    except Exception as exc:
                        st.error(f"Gửi Telegram thất bại: {exc}")
else:
    st.info("Bấm nút **1. Lấy 5 tin & Tạo Podcast + Video** để bắt đầu tạo nội dung mẫu từ 5 tin tức mới nhất.")
