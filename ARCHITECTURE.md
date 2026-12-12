# Voice Agent Architecture Record

## 1. System overview

Trợ lý Git cơ bản hỗ trợ sinh viên lần đầu quản lý mã nguồn bài tập trên máy
và làm việc với kho nhóm. Phạm vi gồm staging, commit, nhánh, gộp nhánh,
remote và một số thao tác với tệp. Ví dụ ngoài phạm vi là thiết lập GitHub Actions.

```text
Mic ─► WebRTC ─► STT ─► Gom lượt người dùng (VAD) ─► LLM ◄──► search_knowledge
                                                      │
Loa ◄── WebRTC ◄────────────────────────── TTS ◄──────┘
```

Trình duyệt trao đổi âm thanh với Pipecat qua WebRTC tại `localhost:7860/client`.
Silero VAD theo dõi khi người dùng nói hoặc im lặng để hỗ trợ xác định lượt.
STT tạo văn bản. LLM tra FAQ qua `search_knowledge`, sau đó TTS đọc câu trả lời.
Sự kiện kết thúc lượt ghi văn bản vào `logs/transcript-<session>.jsonl`.

### Baseline CP1

FAQ mẫu đạt **10/10** ở lần chạy retrieval offline. Câu “độ trễ là gì” trả
cả mục giảm độ trễ và mục định nghĩa với cùng điểm hiển thị 1,00. Câu “giá
vàng hôm nay” trả về `found=false`. Kiểm tra online dừng ở bước đọc cấu hình
trong lần đầu vì còn thiếu API key. Sau khi thiết lập khóa, `voice-agent check
--online` xác thực thành công. Client tại `localhost:7860/client` kết nối
WebRTC và TTS tạo được âm thanh cho lời chào.

Một số lần thử bị kẹt ở trạng thái Connecting khi giao diện chọn WebSocket
hoặc Twilio. Runner nhận được yêu cầu nhưng pipeline chỉ có cấu hình
WebRTC. Lệnh `voice-agent run` hiện chạy Pipecat với `--transport webrtc`.
Endpoint `/status` xác nhận chỉ có WebRTC và phiên kiểm tra bắt tay local đã kết nối.

Để thử lại bằng giọng nói, dùng FAQ mẫu đã lưu tại `logs/baseline-faq.md`.
Nội dung gốc có trong `knowledge/faq.md` ở commit `59420c8`. Chạy các lệnh sau
trong một cửa sổ PowerShell riêng để cấu hình mẫu chỉ áp dụng cho phiên đó.

```powershell
$env:KNOWLEDGE_PATH = 'logs/baseline-faq.md'
$env:AGENT_NAME = 'Trợ lý Day 26'
$env:AGENT_PERSONA = 'Bạn thân thiện, nói ngắn gọn, dễ hiểu như một trợ giảng.'
$env:AGENT_GREETING = 'Xin chào, mình là trợ lý giọng nói của lab Day 26. Bạn muốn hỏi gì về Voice Agent?'
.\.venv\Scripts\voice-agent.exe run
```

Năm câu thử CP1 gồm “Voice agent là gì?”, “STT là gì?”, “VAD dùng để làm gì?”,
“Làm sao giảm độ trễ?” và “Giá vàng hôm nay bao nhiêu?”.
Kết quả giọng nói và vấn đề quan sát được từ trình duyệt: TODO.

## 2. Thành phần và cấu hình ban đầu

| Thành phần | Provider / model | Tham số chính | Lý do chọn |
| --- | --- | --- | --- |
| STT | OpenAI, `gpt-4o-transcribe` | Ngôn ngữ `vi` | Cấu hình mặc định dùng chung khóa OpenAI với LLM và TTS. |
| LLM | OpenAI, `gpt-4.1-mini` | Nhiệt độ 0,3, tối đa 300 token | Dùng function calling để truy vấn FAQ và giới hạn độ dài lượt trả lời. |
| TTS | OpenAI Realtime TTS, `gpt-realtime-2.1-mini` | Giọng `marin`, tốc độ 1,0 | Giữ giọng và tốc độ cố định khi so sánh cấu hình VAD. |
| VAD / turn-taking | Silero | Ngưỡng tin cậy 0,7, thời gian im lặng ban đầu 0,2 giây, ngắt lời bật | Dùng mốc mặc định để so sánh với 0,6 và 1,0 giây. |
| Knowledge base | 18 mục từ tài liệu chính thức của Git | `KB_TOP_K=3`, `KB_MIN_SCORE=0.2` | FAQ ngắn, có từ khóa tiếng Việt và tên lệnh Git. [Nguồn trong FAQ](knowledge/faq.md) |

## 3. Grounding và an toàn

System prompt yêu cầu LLM gọi `search_knowledge` trước mọi câu hỏi kiến thức
và trả lời bằng tiếng Việt dựa trên nội dung trả về. Lời chào và cảm ơn được
xử lý trực tiếp. Với câu mơ hồ, agent được hướng dẫn hỏi lại ngắn gọn.

Tool bỏ dấu tiếng Việt, so khớp cụm một hoặc hai âm tiết theo IDF và ưu tiên
từ khóa ở tiêu đề FAQ. Nếu mọi mục đều dưới ngưỡng 0,2, tool trả `found=false`.
Prompt yêu cầu bot nói chưa có thông tin và gợi ý câu hỏi khác. Vì đây là quy
tắc trong prompt, CP5 kiểm tra cách LLM thực sự dùng kết quả tool.

Transcript lưu văn bản STT và phản hồi cùng mốc thời gian, mã phiên và cờ
chào/ngắt lời khi có. Trình ghi transcript chỉ lưu văn bản. Khóa API nằm trong
`.env`. Cần rà lại thông tin cá nhân trong lời nói trước khi trích transcript.

## 4. Thí nghiệm tuning

Chạy ba cấu hình với cùng FAQ Git và cùng các câu số 3, 7, 12, 15 và 19
trong [bộ đánh giá](eval/questions.json). Các câu này bao phủ staging, diff,
fetch, gitignore và một câu ngoài phạm vi. Dùng cùng người nói, micro và mạng.
Giữ cả ba lần thử cùng cách nói và khoảng ngập ngừng.

Đặt giá trị `VAD_STOP_SECS` tương ứng và khởi động lại agent cho mỗi lần thử.
Latency được đo tự động (mục 7): mỗi lượt ghi một dòng `role="latency"` vào
transcript, gồm thời gian từ lúc người dùng dứt câu đến lúc bot bắt đầu nói,
TTFB của STT/LLM/TTS và cấu hình đang chạy. Sau ba lần thử, chạy
`voice-agent latency` để lấy trung bình, p50 và p90 cho từng cấu hình.
Đếm số lượt bot bắt đầu đáp khi người dùng vẫn định nói tiếp và chấm từng
câu theo nội dung FAQ hoặc hành vi từ chối.

| # | VAD_STOP_SECS (s) | Latency TB (s) | Số lần bị cắt lời | Đúng / tổng | Nhận xét |
| --- | --- | ---: | ---: | ---: | --- |
| 0 | 0,2 | TODO | TODO | TODO / 5 | Cấu hình mặc định. |
| 1 | 0,6 | TODO | TODO | TODO / 5 | Thử tăng thời gian chờ khi ngập ngừng. |
| 2 | 1,0 | TODO | TODO | TODO / 5 | Thử mức chờ dài nhất trong ba mức. |

Chọn cấu hình sau khi đối chiếu độ trễ, số lượt cắt lời và số câu đúng. Kết quả: TODO.

## 5. Failure policy

| Tình huống | Hành vi mong muốn | Bằng chứng hiện có |
| --- | --- | --- |
| Câu hỏi ngoài tài liệu | Từ chối lịch sự và gợi ý một chủ đề Git có trong FAQ. | Retrieval offline trả rỗng đúng 4/4. Phản hồi bằng giọng nói: TODO. |
| STT nghe sai hoặc câu mơ hồ | Bot hỏi lại một câu ngắn khi nhận ra cần làm rõ. | TODO |
| Người dùng ngắt lời | Bot dừng đọc và lắng nghe câu mới khi bật `ALLOW_INTERRUPTIONS`. | TODO |
| Provider lỗi 401/429/timeout | Kiểm tra mã lỗi trong terminal hoặc dùng `voice-agent check --online` để chẩn đoán kết nối và khóa. | Đã thấy kiểm tra dừng khi thiếu khóa. Lỗi từ provider: TODO. |
| Người dùng im lặng lâu | Agent chờ lượt mới trong phiên kết nối. | TODO |

## 6. Reproducibility

Môi trường kiểm tra offline dùng Windows PowerShell, Python 3.11.0 và Pipecat
1.18.0. Các model và tham số ban đầu nằm trong bảng ở mục 2, tương ứng với
`.env.example`. Các gói trên máy lab được cài bằng
`uv pip install --python .\.venv\Scripts\python.exe -e ".[dev]"`.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
.\.venv\Scripts\voice-agent.exe eval
.\.venv\Scripts\voice-agent.exe check --online
.\.venv\Scripts\voice-agent.exe run
```

Điều kiện phần cứng và mạng của phiên đo giọng nói: TODO.

## 7. Bài nâng cao C: đo latency tự động

Pipecat có sẵn `UserBotLatencyObserver`, dùng mốc `VADUserStoppedSpeakingFrame`
(đã trừ `VAD_STOP_SECS` để ra lúc người dùng thật sự im lặng) và
`BotStartedSpeakingFrame`. [`latency.py`](src/voice_agent/latency.py) thêm
`LatencyRecorder` để nối sự kiện của observer vào `TranscriptLogger`.
[`bot.py`](src/voice_agent/bot.py) gắn observer vào `PipelineWorker`.

| Thành phần | Vai trò |
| --- | --- |
| `LatencyRecorder` | Ghi mỗi lượt người dùng một dòng `{"role": "latency", "latency_secs", "ttfb", "function_calls", "config"}`. Lời chào đầu phiên bị bỏ qua vì được đo từ lúc client kết nối. |
| `config_tag(cfg)` | Ghi kèm `VAD_STOP_SECS`, model LLM/STT/TTS, `LLM_MAX_TOKENS` và giọng, để gom số liệu theo cấu hình mà không cần ghi tay. |
| `voice-agent turns <file/glob…>` | Ghép mỗi lượt `user` với lượt `assistant` kế tiếp và latency của lượt đó thành bảng markdown cho `docs/EVALUATION.md`. Cột chấm đúng/sai để trống cho người chấm. |
| `voice-agent latency [file/glob…]` | Đọc `logs/transcript-*.jsonl` (mặc định), in n, trung bình, p50, p90, min, max và TTFB trung bình của từng dịch vụ theo từng cấu hình. Glob được mở rộng trong code để chạy được trên PowerShell. |

Handler của observer chạy trong task nền nên recorder không dựa vào thứ tự giữa
`on_latency_measured` và `on_latency_breakdown`. Lượt người dùng được nhận ra qua
`user_turn_start_time` của breakdown. Test trong
[`test_latency.py`](tests/test_latency.py) đẩy frame qua observer thật với đồng
hồ giả và kiểm tra transcript ghi đúng 1,5 giây, cùng phần thống kê và lệnh CLI.

So sánh trước/sau: cách cũ đo thủ công trên bản ghi màn hình cho từng câu. Cách
mới đo mọi lượt và tách được thời gian theo STT, LLM và TTS. Số liệu đối chiếu
hai cách trên cùng phiên: TODO.
