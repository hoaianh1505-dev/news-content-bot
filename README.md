# News Content Bot – Tự động tạo Podcast & Video từ 5 tin tức và Đăng Telegram

Ứng dụng Python + Streamlit cho **Nhiệm vụ 16**: tự động lấy 5 tin mới nhất từ RSS chính thống (VnExpress), biên tập thành bản tin ngắn có ghi rõ nguồn, tạo **Podcast MP3** (giọng đọc tiếng Việt bằng `edge-tts`), dựng **Video ngắn MP4 khổ dọc 9:16 có phụ đề** (Pillow + FFmpeg), xuất bản nháp để kiểm duyệt và gửi lên **Telegram** khi được người dùng phê duyệt.

## Chức năng chính
- **Thu thập 5 tin RSS chính thống:** Chọn 6 chuyên mục VnExpress (Công nghệ, Thời sự, Thế giới, Kinh doanh, Thể thao, Du lịch), lưu đủ tiêu đề, đường dẫn, thời gian đăng, tác giả/nguồn và tóm tắt (`output/news_5.json`).
- **Biên tập & tạo kịch bản:** Tóm lược ngắn gọn không sao chép toàn văn bài báo (`output/bulletin.md`, `output/script.txt`, `output/telegram_draft.txt`).
- **Tạo Podcast MP3:** Tổng hợp giọng đọc tiếng Việt tự nhiên (`vi-VN-HoaiMyNeural` / `vi-VN-NamMinhNeural`).
- **Tạo Video ngắn MP4 có phụ đề:** Sinh slide dọc 720×1280 sắc nét kèm hộp phụ đề tiếng Việt và ghép âm thanh Podcast bằng `ffmpeg`.
- **Duyệt thủ công & Đăng Telegram:** Xuất bản nháp mặc định; khi người dùng tích xác nhận kiểm duyệt và nhập `TELEGRAM_BOT_TOKEN` + `TELEGRAM_CHAT_ID`, bot gửi bản tin, file Podcast và file Video lên Telegram.

## Chạy cục bộ (Local)
```bash
pip install -r requirements.txt
streamlit run app.py
```
Hoặc chạy nhanh bằng dòng lệnh (xuất bản nháp vào thư mục `output/`):
```bash
python pipeline.py --topic "Công nghệ (Số hóa)"
```

## Triển khai lên Streamlit Community Cloud
1. Tạo repository mới trên GitHub (ví dụ `news-content-bot`) và đẩy toàn bộ thư mục này lên nhánh `main` (lưu ý không đẩy `.env`).
2. Truy cập [share.streamlit.io](https://share.streamlit.io) -> bấm **Create app** -> chọn repo vừa tạo, nhánh `main`, file chính `app.py`.
3. Streamlit Cloud sẽ tự đọc `requirements.txt` (thư viện Python) và `packages.txt` (`ffmpeg` + `fonts-dejavu-core`).
4. Vào **App Settings -> Secrets** và thêm (nếu muốn lưu sẵn khóa Telegram):
```toml
TELEGRAM_BOT_TOKEN = "123456:ABC-DEF..."
TELEGRAM_CHAT_ID = "123456789"
```
5. Mở link app, bấm **1. Lấy 5 tin & Tạo Podcast + Video**, kiểm tra nội dung rồi bấm **2. Duyệt & Gửi lên Telegram**.
