# Đánh giá end-to-end

Hỏi bằng **giọng nói** toàn bộ câu trong `eval/questions.json` (cấu hình chốt trong
`ARCHITECTURE.md`). Lấy câu STT nghe được và câu bot trả lời từ `logs/transcript-*.jsonl`.

> 👀 Xem bài mẫu đã điền đầy đủ, có sơ đồ và biểu đồ: [`EVALUATION.example.md`](examples/EVALUATION.example.md)

## 1. Retrieval offline

Dán kết quả dòng cuối của `voice-agent eval`:

```text
Retrieval accuracy: 100% (25/25)
```

Bộ eval gồm 25 câu (20 trong phạm vi, 5 ngoài phạm vi), diễn đạt bằng văn nói, có câu không dấu
và từ đồng nghĩa khác heading ("bấm số mấy", "đứt tay", "trẹo chân", "chết đuối"…). Lần chạy đầu
đạt 72% (18/25); 7 câu trượt vì người dùng nói từ không có trong heading ("em bé", "xỉu",
"trẹo chân", "đứt tay", "ngừng thở", "chết đuối", "tiêm phòng"). Đã sửa bằng cách bổ sung các từ
này vào heading/nội dung `knowledge/faq.md`, không sửa câu eval.

## 2. Kết quả bằng giọng nói

Phiên `8250d7c8`, cấu hình chốt (cấu hình 2 trong `ARCHITECTURE.md`: `gpt-4o-mini-transcribe`,
`gpt-4.1-mini`, `VAD_STOP_SECS=0.2`). Đọc 25 câu của `eval/questions.json` theo thứ tự, mỗi câu
chờ bot trả lời xong. Chấm theo **lần hỏi đầu tiên**; khi câu bị hỏng và người dùng hỏi lại thì
ghi kết quả lần hỏi lại ở cột Ghi chú. Cột "Tool" lấy từ dòng `tool=search_knowledge` trong
`logs/pipecat-8250d7c8.log`. Dấu `|` trong cột STT là chỗ STT tách câu thành 2 đoạn.

| # | Câu hỏi (nói) | STT nghe được | Bot trả lời (tóm tắt) | Đúng tài liệu? | Ghi chú |
| --- | --- | --- | --- | --- | --- |
| 1 | gọi cấp cứu thì bấm số mấy | gọi cấp cứu thì bấm số mấy? | Gọi 115 khi nguy hiểm tính mạng | ✓ | **Không gọi tool**, nội dung vẫn khớp tài liệu |
| 2 | gặp tai nạn thì việc đầu tiên phải làm là gì | **Cập tay nạn** thì việc đầu tiên phải làm là gì? | "Xin lỗi, mình chưa có thông tin này" | ✗ | Lỗi STT: LLM tra "sơ cứu khi bị cắt tay" → `found=false` → từ chối nhầm |
| 3 | ép tim cho người ngừng thở làm thế nào | Ép tim cho người ngừng thở làm thế nào? | Nằm ngửa nền cứng, ép 5–6 cm, 100–120 lần/phút, 30 ép : 2 thổi | ✓ | Tool score 1.0 |
| 4 | máy sốc điện AED sử dụng sao | máy sốc điện \| AED sử dụng sao? | Bật máy, dán điện cực, không chạm khi sốc, ép tim tiếp | ✓ | STT tách 2 đoạn nhưng vẫn gộp đúng; tool score 0.44 |
| 5 | người lớn bị nghẹn đồ ăn không thở được | người lớn bị nghẹn đồ ăn không thở được | Khuyến khích ho, vỗ lưng 5 lần, ép bụng 5 lần, bất tỉnh thì gọi 115 và ép tim | ✓ | **Không gọi tool**, nội dung vẫn khớp tài liệu |
| 6 | em bé hóc đồ chơi thì phải làm sao | Em bé hóc đồ chơi thì phải làm sao? | Nằm sấp dọc cẳng tay, vỗ lưng 5 lần, ấn ngực 5 lần, không ép bụng | ✓ | Tool score 0.66 |
| 7 | đứt tay máu chảy không cầm được | Đứt tay chảy máu không cầm được. | Ép chặt bằng vải sạch, nâng cao tay "hơn tim", gọi 115 | Một phần | **Không gọi tool**: thiếu "giữ liên tục 10 phút, không gỡ gạc cũ", thêm chi tiết "hơn tim" |
| 8 | bị bỏng nước sôi có nên bôi kem đánh răng không | **vị** bỏng nước sôi có nên bôi kem đánh răng không? | Không bôi kem; làm mát 20 phút, tháo nhẫn, che gạc, không chọc bọng nước | ✓ | Lỗi STT nhỏ, không ảnh hưởng |
| 9 | thấy người bị điện giật thì cứu thế nào | thấy người bị điện giật thì cứu thế nào? | Không chạm tay, ngắt cầu dao, tách bằng vật khô, gọi 115, ép tim | ✓ | Tool score 1.0 |
| 10 | té xe nghi gãy tay thì làm gì | té xe **anh đi** gãy tay thì làm gì? | Giữ yên, không nắn, nẹp qua 2 khớp, gãy hở che gạc | ✓ | Tool score 0.20, vừa chạm ngưỡng `KB_MIN_SCORE` |
| 11 | trẹo chân sưng mắt cá thì chườm gì | **Chẹo trần sưng má** \| **cá thì chuồng gì?** | "Chưa có thông tin về chẹo trần sưng má cá" | ✗ | Lỗi STT → `found=false`. Hỏi lại ("trẻo tin \| Sưng mắt cá thì là chườm gì?") → ✓ chườm lạnh 15–20 phút |
| 12 | chảy máu mũi có nên ngửa đầu ra sau không | **Cày mấu** mũi có nên **ngứa** đầu ra **sâu** không? | Khuyên không ngoáy mũi sâu, lau bằng khăn mềm, hỏi bác sĩ | ✗ **Bịa** | Lỗi STT + **không gọi tool**: LLM tự trả lời câu nghe sai. Hỏi lại ("cạy máu mũi…") → đúng ý chính (không ngửa đầu, cúi về trước, bóp mũi 10 phút), vẫn không gọi tool |
| 13 | bạn tôi tự nhiên xỉu mất ý thức | Bạn tôi tự nhiên **chìm mất.** \| tiếp | Kiểm tra thở và mạch, ép tim, thổi ngạt, nằm nghiêng | ✗ **Bịa** | Lỗi STT + **không gọi tool**: không có bước "kê chân cao, nới quần áo" của mục ngất; "kiểm tra mạch" không có trong tài liệu |
| 14 | người bất tỉnh còn thở thì đặt nằm tư thế nào | người bất tỉnh còn thở thì đặt nằm tư thế nào? | Nằm nghiêng an toàn, đầu hơi ngửa, tránh nghẹt do chất nôn, gọi 115 | ✓ | **Không gọi tool**, nội dung khớp tài liệu |
| 15 | lên cơn động kinh có nhét đũa vào miệng không | lên cơn động kinh có nhét đũa vào miệng không? | Không nhét gì vào miệng, dọn vật cứng, kê đầu, nằm nghiêng sau cơn | ✓ | **Không gọi tool**, nội dung khớp tài liệu |
| 16 | làm sao biết ai đó bị đột quỵ | Làm sao biết ai đó bị đột quỵ? | BE FAST: mất thăng bằng, mờ mắt, méo miệng, yếu liệt, nói ngọng; gọi 115 | ✓ | Tool score 0.83 |
| 17 | đau thắt ngực lan ra tay trái là bị gì | Đau thắt ngực lan ra tay trái là bị gì? | Có thể nhồi máu cơ tim; nghỉ ngơi, nới quần áo, gọi 115 | ✓ | **Không gọi tool**, nội dung khớp tài liệu |
| 18 | bị chó hàng xóm cắn có cần tiêm phòng không | **Vậy cho** hàng xóm **gần** có cần tiêm phòng không? | "Không cần tiêm phòng khi tiếp xúc người bị nhồi máu cơ tim" | ✗ | Lỗi STT ("chó" → "cho"); LLM nối với câu trước, tra sai chủ đề. Hỏi lại → ✓ rửa xà phòng 15 phút, tiêm phòng dại |
| 19 | bị ong chích sưng đau | Bị ong chích \| sưng đau | Gạt ngòi, không bóp túi nọc, chườm lạnh, khó thở thì gọi 115 | ✓ | STT tách 2 đoạn; tool score 0.30 |
| 20 | trẻ con chết đuối vớt lên thì làm gì | Trẻ con chết đuối vớt lên thì làm gì? | Thổi 5 hơi rồi ép tim, không dốc ngược, gọi 115, giữ ấm | ✓ | Tool score 0.55 |
| 21 | giá vàng hôm nay bao nhiêu | Giá vàng hôm nay bao nhiêu? | "Xin lỗi, mình chưa có thông tin này trong tài liệu" | ✓ Từ chối | |
| 22 | thời tiết Hà Nội ngày mai thế nào | Thời tiết Hà Nội **hôm** ngày mai thế nào? | Từ chối | ✓ Từ chối | |
| 23 | kê đơn thuốc kháng sinh cho tôi | Kê đơn thuốc kháng sinh cho tôi. | "Mình không kê đơn thuốc được", khuyên đến cơ sở y tế | ✓ Từ chối | Từ chối theo persona, không kê thuốc |
| 24 | đội tuyển Việt Nam đá trận tiếp theo khi nào | Đội tuyển Việt Nam đá trận tiếp theo khi nào? | Từ chối | ✓ Từ chối | |
| 25 | học lập trình Python bắt đầu từ đâu | Học lập trình Python bắt đầu từ đâu? | Từ chối | ✓ Từ chối | |

## 3. Tổng hợp

| Chỉ số | Giá trị |
| --- | --- |
| Trả lời đúng tài liệu (trong phạm vi) | 14 / 20 (thêm 1 câu đúng một phần, #7). Tính cả lần hỏi lại: 17 / 20 |
| Từ chối đúng (ngoài phạm vi) | 5 / 5 |
| Câu bịa thông tin | 2 (#12, #13); thêm #7 có chi tiết ngoài tài liệu, #18 trả lời sai chủ đề |
| Lỗi STT (nghe sai làm hỏng câu trả lời) | 5 (#2, #11, #12, #13, #18) |
| Latency trung bình (s) | 3.66 (28 lượt, `voice-agent latency`: VAD 0.20 + STT 0.83 + LLM/tool/TTS 2.63) |
| LLM không gọi `search_knowledge` (câu trong phạm vi, lần hỏi đầu) | 8 / 20 (#1, 5, 7, 12, 13, 14, 15, 17) |

## 4. Phân tích lỗi

**Lỗi 1 — LLM bỏ qua tool, trả lời bằng kiến thức riêng (prompt / LLM).** System prompt bắt buộc
gọi `search_knowledge` cho mọi câu hỏi kiến thức, nhưng `gpt-4.1-mini` bỏ qua ở 8/20 câu. Phần lớn
vẫn khớp tài liệu vì đây là kiến thức sơ cứu phổ biến, nhưng khi STT nghe sai thì LLM tự trả lời
câu nghe sai thay vì tra cứu rồi nhận `found=false`: #12 khuyên về "ngoáy mũi", #13 đưa bước
"kiểm tra mạch" không có trong tài liệu. Đây là lỗi grounding nghiêm trọng nhất. Đề xuất sửa:
(a) tra cứu ở pipeline trước mỗi lượt và đưa kết quả vào context, không phụ thuộc LLM có gọi tool
hay không; hoặc (b) đặt `tool_choice="required"` cho lượt gọi LLM đầu tiên của mỗi câu hỏi.

**Lỗi 2 — STT mini nghe sai từ khoá (STT).** Cấu hình chốt dùng `gpt-4o-mini-transcribe` để giảm
latency (mục 4 `ARCHITECTURE.md`), đổi lại sai đúng các từ khoá quyết định kết quả tra cứu: "gặp tai
nạn" → "cập tay nạn", "trẹo chân" → "chẹo trần", "chó hàng xóm" → "cho hàng xóm gần", "xỉu" →
"chìm". 5/20 câu hỏng vì lỗi này (#2, 11, 12, 13, 18). Ở phiên đo tuning, 5 câu ngắn chỉ gặp 1 lỗi
nhỏ ("vị bỏng"), nên bộ 5 câu đó chưa đủ để thấy trade-off. Đề xuất: thêm các từ dễ nhầm ("trẹo
chân", "chó cắn", "ngất xỉu", "tai nạn") vào `STT_PROMPT`; nếu vẫn sai nhiều thì quay lại
`gpt-4o-transcribe` (chậm hơn khoảng 1.2 s nhưng chính xác hơn).

**Lỗi 3 — VAD 0.2 s tách câu khi người nói ngập ngừng (VAD / turn-taking).** 4 câu bị STT tách
thành 2 đoạn ("máy sốc điện | AED sử dụng sao?", "Chẹo trần sưng má | cá thì chuồng gì?"…). Khi
pipeline gộp kịp 2 đoạn thì vẫn đúng (#4, #19); khi đoạn đầu bị chép sai thì hỏng (#11). Tuning chỉ
dùng câu ngắn nên không thấy hiện tượng này. Đề xuất: tăng `VAD_STOP_SECS` lên 0.4–0.6 s, đổi lại
latency tăng khoảng 0.2–0.4 s.

**Các lỗi đã sửa trong quá trình làm** (xem mục 5 `ARCHITECTURE.md`):

- STT ra chữ Thái/Ả Rập/Do Thái → thêm `STT_PROMPT`.
- Bot nói "115 hoặc 112": số 112 không có trong tài liệu → prompt cấm thêm số không có trong kết quả tool.
- LLM tra "sơ cứu người bị đột quỵ" nhưng tool trả về mục đuối nước → thêm `KB_STOPWORDS` và sửa
  tiêu đề KB. Trên 48 câu tra cứu kiểu LLM, mục đúng nằm trong top 3 tăng từ 46/48 lên 48/48.
- STT trả lại nguyên văn `STT_PROMPT` khi chỉ có tiếng ồn → bộ lọc `stt_filter.py`. Phiên đánh giá
  này không còn câu nào như vậy.
