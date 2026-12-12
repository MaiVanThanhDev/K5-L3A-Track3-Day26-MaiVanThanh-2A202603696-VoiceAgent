# Voice Agent Architecture Record

Team cập nhật tài liệu này cùng source. Ghi quyết định kiểm chứng được (số liệu, file, lệnh),
không ghi API key. `voice-agent submission-check` fail nếu còn chữ `TODO`.

> 👀 Xem bài mẫu đã điền đầy đủ, có sơ đồ và biểu đồ: [`ARCHITECTURE.example.md`](docs/examples/ARCHITECTURE.example.md)

## 1. System overview

```text
Mic ─► WebRTC (SmallWebRTC, localhost:7860/client) ─► Silero VAD ─► STT ─► LLM ◄──► search_knowledge
                                                                           │          (knowledge/faq.md)
Loa ◄── WebRTC ◄──────────────────────────────────────────────── TTS ◄─────┘
                                                                           │
                                                   logs/transcript-<session>.jsonl (user / assistant)
```

Luồng một lượt: trình duyệt gửi âm thanh qua WebRTC → Silero VAD xác định người dùng đã ngừng
nói (`VAD_STOP_SECS`) → STT chuyển thành văn bản → LLM gọi tool `search_knowledge` để tra
`knowledge/faq.md` → LLM trả lời ngắn chỉ dựa trên kết quả tool → TTS đọc thành tiếng, phát lại
qua WebRTC. Mỗi lượt user/assistant (kèm cờ `interrupted`) được ghi vào `logs/transcript-*.jsonl`
(`src/voice_agent/bot.py`, `src/voice_agent/transcript.py`).

**Domain:** *Trợ lý Sơ cứu* — hướng dẫn sơ cứu ban đầu tại nhà và nơi công cộng.

- **Người dùng mục tiêu:** người dân, sinh viên, phụ huynh cần hướng dẫn nhanh, rảnh tay
  (đang ở cạnh nạn nhân, không tiện gõ phím) — lý do voice phù hợp với domain này.
- **Phạm vi trả lời (20 mục):** số điện thoại khẩn cấp, nguyên tắc an toàn hiện trường, ép tim
  CPR, máy AED, hóc dị vật (người lớn và trẻ sơ sinh), chảy máu, bỏng, điện giật, gãy xương,
  bong gân, chảy máu cam, ngất, tư thế nằm nghiêng an toàn, co giật, đột quỵ, nhồi máu cơ tim,
  chó mèo cắn, ong đốt, đuối nước.
- **Ngoài phạm vi:** chẩn đoán bệnh, kê đơn thuốc, tin tức, thời tiết… → từ chối lịch sự.

## 2. Thành phần và cấu hình chốt

| Thành phần | Provider / model | Tham số chính | Lý do chọn |
| --- | --- | --- | --- |
| STT | OpenAI `gpt-4o-mini-transcribe` | `STT_PROVIDER=openai`, `AGENT_LANGUAGE=vi`, `STT_PROMPT` (ngữ cảnh sơ cứu tiếng Việt) | Nhanh gấp đôi `gpt-4o-transcribe` (1.10 so với 2.31 s, mục 4), vẫn nhận đúng tiếng Việt. Dùng chung một API key với LLM/TTS. Lần chạy thử đầu tiên STT nhận nhầm sang chữ Thái/Ả Rập/Do Thái nên thêm `STT_PROMPT` |
| LLM | OpenAI `gpt-4.1-mini` | `LLM_TEMPERATURE=0.3`, `LLM_MAX_TOKENS=300` | Nhanh, function calling ổn định; temperature thấp để bám tài liệu |
| TTS | OpenAI `gpt-realtime-2.1-mini`, voice `marin` | `TTS_SPEED=1.0`, `TTS_INSTRUCTIONS` đọc tiếng Việt giọng ấm | Streaming, đọc tiếng Việt tự nhiên; tốc độ vừa để người nghe kịp làm theo |
| VAD / turn-taking | Silero VAD | `VAD_STOP_SECS=0.2`, `VAD_CONFIDENCE=0.7`, `ALLOW_INTERRUPTIONS=true` | 0.2 và 0.6 đều không cắt lời trên bộ câu thử; 0.2 phản hồi nhanh hơn (mục 4) |
| Knowledge base | `knowledge/faq.md` — 20 mục, tổng hợp từ hướng dẫn sơ cứu phổ thông (Chữ thập đỏ) | `KB_TOP_K=3`, `KB_MIN_SCORE=0.2` | Retrieval offline 100% (25/25) trên `eval/questions.json`, cả 5 câu ngoài phạm vi đều có điểm 0 |

Cách viết KB: heading chứa từ người dùng hay nói (ví dụ "đứt tay", "trẹo chân", "chết đuối",
"em bé") vì heading có trọng số khớp cao hơn nội dung; số điện thoại viết bằng chữ ("một một năm")
để TTS đọc rõ.

## 3. Grounding và an toàn

- **System prompt** (`src/voice_agent/prompts.py`): trả lời bằng tiếng Việt, không markdown/emoji/
  gạch đầu dòng, tối đa 3 câu ngắn; với câu hỏi kiến thức **bắt buộc gọi** `search_knowledge` và
  chỉ dùng thông tin tool trả về; câu chào/cảm ơn trả lời tự nhiên không gọi tool; câu mơ hồ thì
  hỏi lại một câu ngắn.
- **Persona** (`AGENT_PERSONA` trong `.env`): bình tĩnh, hướng dẫn từng bước, luôn nhắc gọi 115
  với tình huống nguy hiểm tính mạng, không chẩn đoán hay kê thuốc.
- **`found=false`:** `search_knowledge` (`src/voice_agent/tools.py`) trả `results: []` khi không mục
  nào đạt `KB_MIN_SCORE`, nên LLM không có dữ liệu để bịa; prompt yêu cầu nói "Xin lỗi, mình chưa có
  thông tin này trong tài liệu." rồi gợi ý chủ đề khác.
- **Giảm rủi ro trả lời ngoài tài liệu:** IDF cho n-gram không có trong KB trọng số cao nhất nên câu
  ngoài phạm vi có điểm thấp; `KB_MIN_SCORE=0.2` loại kết quả khớp yếu; temperature 0.3.
- **Log:** transcript chỉ ghi văn bản lượt nói (không ghi âm thanh, không ghi API key); `logs/*`
  bị gitignore. Khi trích transcript vào `docs/EVALUATION.md` phải xoá thông tin cá nhân.

## 4. Thí nghiệm tuning

Đo latency = từ lúc ngừng nói đến lúc nghe tiếng đầu tiên của bot (bấm giờ hoặc đọc TTFB
trong log). Mỗi cấu hình hỏi cùng ≥ 5 câu.

Cách đo: mỗi phiên ghi log đầy đủ vào `logs/pipecat-<session>.log`; lệnh `voice-agent latency`
(`src/voice_agent/latency.py`) tính cho từng lượt: `VAD_STOP_SECS` + thời gian STT
(`STTService processing time`) + khoảng từ `User stopped speaking` đến `Bot started speaking`
(gồm LLM, tool, TTS). Lưu ý: với STT dạng segment, dòng `User stopped speaking` xuất hiện *sau*
khi STT chép xong, nên chỉ đo từ dòng này sẽ bỏ sót 2–3 s của STT.

Bộ 5 câu dùng chung cho mọi cấu hình: "gọi cấp cứu thì bấm số mấy", "ép tim cho người ngừng thở
làm thế nào", "bị bỏng nước sôi có nên bôi kem đánh răng không", "làm sao biết ai đó bị đột quỵ",
"giá vàng hôm nay bao nhiêu".

| # | Thay đổi so với baseline | Latency TB (s) | Số lần bị cắt lời | Đúng / tổng | Nhận xét |
| --- | --- | ---: | ---: | ---: | --- |
| 0 | Baseline (`.env.example` + KB/persona sơ cứu, `STT_PROMPT`, `KB_STOPWORDS`) | 5.81 | 0 | 5/5 | VAD 0.20 + STT 2.31 + LLM/tool/TTS 3.30 s. LLM gọi 2 lần mỗi câu (quyết định gọi tool rồi trả lời): TTFB 0.93–2.25 s + 0.68–1.25 s. TTS TTFB chỉ 0.14–0.68 s |
| 1 | `VAD_STOP_SECS=0.6` | 5.70 | 0 | 5/5 | VAD 0.60 + STT 1.86 + LLM/tool/TTS 3.23 s. VAD chờ thêm 0.4 s nhưng tổng không tăng vì STT lần này nhanh hơn (dao động 1.4–2.7 s giữa các lượt), nên khác biệt nằm trong nhiễu. Không bị cắt lời ở cả hai cấu hình vì 5 câu đều ngắn, nói liền |
| 2 | `STT_MODEL=gpt-4o-mini-transcribe` | 4.15 | 0 | 5/5 | VAD 0.20 + STT 1.10 + LLM/tool/TTS 2.85 s. STT nhanh gấp đôi (1.10 so với 2.31 s), giảm 1.7 s tổng. Một lỗi STT nhỏ: "Bị bỏng" nghe thành "Vị bỏng" nhưng LLM vẫn hiểu và trả lời đúng |
| 3 | `LLM_MODEL=gpt-4o-mini` | 4.73 | 0 | 5/5 | VAD 0.20 + STT 1.60 + LLM/tool/TTS 2.93 s. LLM TTFB ổn định hơn (0.80–1.06 s, baseline 0.93–2.25 s) nhưng phần sau STT chỉ giảm 0.37 s. Trả lời bám sát nguyên văn tài liệu hơn, nhưng câu CPR dài 4 câu, vượt giới hạn 3 câu của prompt. Lần thử đầu với `gpt-4.1-nano` thất bại (404, model đã ngừng), xem mục 5 |

Kết luận cấu hình chốt và trade-off: chọn **cấu hình 2** (`STT_MODEL=gpt-4o-mini-transcribe`,
giữ `LLM_MODEL=gpt-4.1-mini`, `VAD_STOP_SECS=0.2`), latency trung bình thấp nhất (4.15 s, baseline
5.81 s) mà vẫn đúng 5/5.

- **STT là nút thắt lớn nhất** (trung bình 1.9–2.3 s với `gpt-4o-transcribe`). Đổi sang bản mini giảm
  STT còn 1.10 s. Trade-off: nhận dạng kém hơn một chút ("Bị bỏng" thành "Vị bỏng"), nhưng LLM vẫn
  hiểu đúng ý; `STT_PROMPT` giúp giữ đúng thuật ngữ sơ cứu.
- **LLM gọi 2 lần mỗi câu** (quyết định gọi tool rồi mới trả lời), chiếm khoảng 1.6–2.6 s. Đổi sang
  `gpt-4o-mini` chỉ giảm 0.37 s và trả lời dài hơn quy định, nên giữ `gpt-4.1-mini`. Muốn giảm tiếp
  phải bỏ bớt một lượt gọi LLM (vd: tra cứu trước rồi đưa kết quả vào prompt), không phải chỉnh tham số.
- **VAD 0.6 s** không làm tăng tổng latency đo được (STT dao động 1.4–2.7 s lấn át chênh lệch 0.4 s)
  và cả 0.2 lẫn 0.6 đều không cắt lời, vì 5 câu thử đều ngắn và nói liền. Giữ 0.2 cho nhanh; nếu người
  dùng hay ngập ngừng khi hoảng (tình huống cấp cứu) thì tăng lên 0.6.
- Hạn chế: mỗi cấu hình chỉ đo 5 lượt trong một phiên, latency dao động giữa các lượt (vd: STT
  0.85–3.29 s), nên chênh lệch dưới khoảng 0.5 s chưa đủ tin cậy.
- Chưa đo tổ hợp STT mini + `gpt-4o-mini`; cấu hình chốt chỉ gồm thay đổi đã đo.
- **Sau khi đánh giá đủ 25 câu** (`docs/EVALUATION.md`), cấu hình chốt bộc lộ 2 trade-off mà bộ 5 câu
  tuning không thấy: STT mini nghe sai từ khoá ở 5/20 câu, và VAD 0.2 s tách câu khi người nói ngập
  ngừng (4 lần). Latency trung bình trên 28 lượt là 3.66 s. Hướng chỉnh tiếp: thêm từ dễ nhầm vào
  `STT_PROMPT`, tăng `VAD_STOP_SECS` lên 0.4–0.6, và bắt buộc tra cứu trước mỗi lượt (mục 4 của
  `docs/EVALUATION.md`).

## 5. Failure policy

| Tình huống | Hành vi mong muốn | Đã kiểm tra? |
| --- | --- | --- |
| Câu hỏi ngoài tài liệu | Từ chối lịch sự, gợi ý chủ đề khác | Offline: 5/5 câu ngoài phạm vi `found=false` (`voice-agent eval`). Bằng giọng: "Giá vàng hôm nay bao nhiêu?" bị từ chối đúng ở cả 4 cấu hình (5/5 phiên) |
| STT nghe sai / câu mơ hồ | Hỏi lại một câu ngắn | Có. STT nghe "Giải bài hôm nay thế nào?" → bot hỏi lại cần giúp gì; STT nghe "Oi." → bot hỏi lại "Bạn cần giúp gì?". Trước khi thêm `STT_PROMPT`, một câu STT lẫn chữ Thái/Ả Rập bị bot từ chối như câu ngoài phạm vi thay vì hỏi lại  Phát hiện thêm: khi chỉ có tiếng ồn, STT trả lại nguyên văn `STT_PROMPT` và bot trả lời câu người dùng không nói. Đã thêm bộ lọc `src/voice_agent/stt_filter.py` bỏ các câu này |
| Người dùng ngắt lời | Bot dừng phát ngay, nghe câu mới; lượt bị ngắt ghi `interrupted=true` trong transcript | Có (phiên quay video). Đang đọc hướng dẫn ép tim thì người dùng nói "Thế bị ong đốt thì sao?": bot dừng ngay, lượt ép tim ghi `interrupted=true`, rồi trả lời đúng mục ong đốt |
| Provider lỗi 401/404/429/timeout | `voice-agent check --online` phát hiện trước khi chạy: key sai, hết quota, và (đã bổ sung) model trong `.env` không còn trong `/models` của provider. Lỗi giữa phiên: ghi `ERROR` trong log | Có. Lần thử đầu cấu hình 3 dùng `gpt-4.1-nano`: OpenAI trả 404 (model đã ngừng), cả 5 câu bot **im lặng**, không báo gì cho người dùng. Đã sửa `check --online` để bắt lỗi này (test `test_missing_models_flags_deprecated_llm`). Bot vẫn chưa nói câu báo lỗi khi provider hỏng giữa phiên |
| Người dùng im lặng lâu | Bot không tự nói (không có idle timeout trong pipeline), chờ người dùng hỏi tiếp | Có. Một phiên người dùng im lặng 75 giây: bot không nói gì, rồi trả lời bình thường khi người dùng nói tiếp |

## 6. Reproducibility

- Python 3.12.10, `pipecat-ai` 1.18.0, Windows 10 Pro; cài bằng `python -m pip install -e ".[dev]"`.
- Model chốt: `gpt-4o-mini-transcribe` (STT), `gpt-4.1-mini` (LLM), `gpt-realtime-2.1-mini` (TTS).
- Đo latency: `voice-agent latency` (đọc `logs/pipecat-*.log` mới nhất).
- Lệnh: `voice-agent check --online` → `voice-agent eval` → `voice-agent run`, mở
  <http://localhost:7860/client> bằng Chrome/Edge.
- Phần cứng / mạng khi đo latency: laptop Core i5, RAM 8GB, Windows 10, wifi nhà. STT/LLM/TTS đều gọi API OpenAI qua mạng.
