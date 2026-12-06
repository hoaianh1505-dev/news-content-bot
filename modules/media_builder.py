# -*- coding: utf-8 -*-
"""Module tạo Podcast (MP3 bằng Edge TTS) và Video ngắn có phụ đề (MP4 bằng Pillow + FFmpeg)."""

from __future__ import annotations

import asyncio
import os
import shutil
import subprocess
import tempfile
import textwrap
from typing import List, Tuple

import edge_tts
from PIL import Image, ImageDraw, ImageFont

DEFAULT_VOICE = "vi-VN-HoaiMyNeural"
VIDEO_W, VIDEO_H = 720, 1280  # Khổ dọc 9:16 chuẩn Shorts / Reels / Telegram Video


def _find_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = (
        [
            r"C:\Windows\Fonts\arialbd.ttf",
            r"C:\Windows\Fonts\timesbd.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        ]
        if bold
        else [
            r"C:\Windows\Fonts\arial.ttf",
            r"C:\Windows\Fonts\times.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
        ]
    )
    for path in candidates:
        if os.path.exists(path):
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


async def _synthesize_edge_tts(text: str, output_mp3: str, voice: str = DEFAULT_VOICE) -> None:
    communicate = edge_tts.Communicate(text=text, voice=voice, rate="+4%")
    await communicate.save(output_mp3)


def generate_podcast_audio(script_text: str, output_mp3: str, voice: str = DEFAULT_VOICE) -> str:
    """Chuyển kịch bản tiếng Việt sang file âm thanh Podcast MP3 (ưu tiên Edge TTS, tự dự phòng sang gTTS)."""
    os.makedirs(os.path.dirname(os.path.abspath(output_mp3)), exist_ok=True)
    try:
        asyncio.run(_synthesize_edge_tts(script_text, output_mp3, voice=voice))
        if os.path.exists(output_mp3) and os.path.getsize(output_mp3) > 1000:
            return output_mp3
    except Exception:
        pass

    from gtts import gTTS

    tts = gTTS(text=script_text, lang="vi", slow=False)
    tts.save(output_mp3)
    return output_mp3


def _get_audio_duration(audio_path: str) -> float:
    ffprobe = shutil.which("ffprobe")
    if ffprobe:
        try:
            cmd = [
                ffprobe,
                "-v",
                "error",
                "-show_entries",
                "format=duration",
                "-of",
                "default=noprint_wrappers=1:nokey=1",
                audio_path,
            ]
            out = subprocess.check_output(cmd, text=True).strip()
            return max(5.0, float(out))
        except Exception:
            pass
    return 45.0


def render_slide_image(
    slide_title: str,
    slide_subtitle: str,
    slide_idx: int,
    total_slides: int,
    output_png: str,
) -> str:
    """Vẽ một khung hình dọc 720x1280 sắc nét có tiêu đề và phụ đề tiếng Việt."""
    img = Image.new("RGB", (VIDEO_W, VIDEO_H), "#101828")
    draw = ImageDraw.Draw(img)

    # Thanh nhấn phía trên và khung nội dung
    draw.rectangle([0, 0, VIDEO_W, 18], fill="#F97316")
    draw.rounded_rectangle([38, 60, VIDEO_W - 38, 122], radius=14, fill="#1E293B", outline="#334155", width=2)

    f_badge = _find_font(24, bold=True)
    f_title = _find_font(38, bold=True)
    f_sub = _find_font(28, bold=False)
    f_foot = _find_font(22, bold=False)

    draw.text((62, 77), f"NEWS CONTENT BOT  |  CẢNH {slide_idx}/{total_slides}", fill="#F8FAFC", font=f_badge)

    # Khung chính chứa tiêu đề tin
    draw.rounded_rectangle([38, 180, VIDEO_W - 38, 620], radius=22, fill="#1E293B", outline="#475569", width=2)
    title_lines = textwrap.wrap(slide_title, width=26)[:7]
    cy = 230
    for ln in title_lines:
        draw.text((68, cy), ln, fill="#FFFFFF", font=f_title)
        cy += 52

    # Khung phụ đề phía dưới (Subtitle box)
    draw.rounded_rectangle([38, 680, VIDEO_W - 38, 1130], radius=22, fill="#0F172A", outline="#F97316", width=3)
    draw.text((68, 708), "PHỤ ĐỀ / NỘI DUNG TÓM TẮT", fill="#FDBA74", font=f_badge)
    sub_lines = textwrap.wrap(slide_subtitle, width=34)[:9]
    sy = 760
    for ln in sub_lines:
        draw.text((68, sy), ln, fill="#E2E8F0", font=f_sub)
        sy += 40

    draw.text((68, 1175), "Nguồn: VnExpress RSS (Biên tập tự động)", fill="#94A3B8", font=f_foot)
    img.save(output_png, "PNG")
    return output_png


def generate_short_video(
    scenes: List[Tuple[str, str]],
    audio_mp3: str,
    output_mp4: str,
    preview_png: str | None = None,
) -> str:
    """Ghép các slide có phụ đề + âm thanh Podcast thành video ngắn MP4 bằng FFmpeg."""
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("Không tìm thấy ffmpeg trong hệ thống. Cài ffmpeg hoặc khai báo trong packages.txt.")

    os.makedirs(os.path.dirname(os.path.abspath(output_mp4)), exist_ok=True)
    duration = _get_audio_duration(audio_mp3)
    per_slide = max(2.5, duration / max(1, len(scenes)))

    with tempfile.TemporaryDirectory() as tmpdir:
        concat_path = os.path.join(tmpdir, "slides.txt")
        lines = []
        for idx, (stitle, ssub) in enumerate(scenes, 1):
            slide_file = os.path.join(tmpdir, f"slide_{idx:02d}.png")
            render_slide_image(stitle, ssub, idx, len(scenes), slide_file)
            if idx == 2 and preview_png:
                shutil.copyfile(slide_file, preview_png)
            safe_path = slide_file.replace("\\", "/")
            lines.append(f"file '{safe_path}'")
            lines.append(f"duration {per_slide:.2f}")
        # FFmpeg concat demuxer yêu cầu lặp lại ảnh cuối
        last_path = os.path.join(tmpdir, f"slide_{len(scenes):02d}.png").replace("\\", "/")
        lines.append(f"file '{last_path}'")

        with open(concat_path, "w", encoding="utf-8") as f:
            f.write("\n".join(lines))

        cmd = [
            ffmpeg,
            "-y",
            "-f",
            "concat",
            "-safe",
            "0",
            "-i",
            concat_path,
            "-i",
            audio_mp3,
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            "-r",
            "24",
            "-c:a",
            "aac",
            "-b:a",
            "128k",
            "-shortest",
            "-movflags",
            "+faststart",
            output_mp4,
        ]
        proc = subprocess.run(cmd, capture_output=True, text=True)
        if proc.returncode != 0:
            raise RuntimeError(f"FFmpeg tạo video thất bại: {proc.stderr[-500:]}")
    return output_mp4
