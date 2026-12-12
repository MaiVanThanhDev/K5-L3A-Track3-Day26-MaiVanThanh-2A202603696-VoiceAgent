# Báo cáo nộp bài

## Người nộp

- Họ tên và MSSV (hoặc tên nhóm): Mai Văn Thành — 2A202603696
- Lớp (L3A / L3B): L3A
- Domain đã chọn: Trợ lý Sơ cứu — hướng dẫn sơ cứu ban đầu (20 mục, `knowledge/faq.md`)

## Video demo

Dài 1–2 phút, có đủ: một câu trả lời đúng, một câu ngoài phạm vi bị từ chối, một lần ngắt lời bot.
Đặt quyền _Bất kỳ ai có đường liên kết đều xem được_.

Link video: (https://drive.google.com/file/d/1b58G1RAiFg95ZoX70K2aXZmcmtWvBGBL/view?usp=sharing)

## Khai báo sử dụng AI

| Công cụ                       | Dùng cho phần nào                                                                                                                                                 |
| ----------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Claude Code (Claude Opus 5.5) | Soạn nháp `knowledge/faq.md` (domain sơ cứu) và `eval/questions.json`; viết code mới: biến `STT_PROMPT`, `KB_STOPWORDS`, lệnh `voice-agent latency` (`latency.py`), bộ lọc `stt_filter.py`, sửa câu chào bị ghi trùng trong `bot.py`, kiểm tra model trong `check --online`, kèm test; đọc transcript và log các phiên tôi chạy để tính latency, chấm từng câu và viết `ARCHITECTURE.md`, `docs/EVALUATION.md` |

Mọi số liệu latency, transcript và kết quả đánh giá đều lấy từ các phiên tôi tự chạy bằng giọng nói
(`logs/`, không commit). AI chỉ đọc log và tính toán, không tạo số liệu. Tôi đã đọc lại code, đối chiếu
nội dung sơ cứu với hướng dẫn sơ cứu phổ thông, và giải thích được các phần đã nộp.

Không dùng AI thì ghi "Không sử dụng".
