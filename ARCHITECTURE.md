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
Với FAQ mẫu, phiên giọng nói `535c552b` chỉ ghi lại lời chào. Năm câu thử
bằng giọng nói chưa được hỏi trên FAQ mẫu, vì nhóm chuyển thẳng sang FAQ Git.
Các vấn đề quan sát được từ trình duyệt khi chạy với FAQ Git:

- Trang kẹt ở Connecting, không nghe thấy gì. Server đã tạo answer nhưng không
  có sự kiện client kết nối, và trình duyệt báo đã gửi xong ICE candidate. Một
  client WebRTC viết bằng `aiortc` vẫn bắt tay thành công (`ICE: completed`)
  với cùng server, nên lỗi nằm ở đường ICE giữa trình duyệt và server. Máy có
  thêm adapter ảo VMware và WSL, còn trình duyệt che IP local bằng mDNS. Các
  lần thử sau đó kết nối được, nhưng chưa xác định bước nào khắc phục.
- Phiên đầu tiên với FAQ Git (`4932b0a3`) có STT nhận sai rất nhiều: ra chữ
  Thái, Nhật, Hà Lan từ tạp âm, và câu hỏi bị cắt thành nhiều mảnh. Nhiều
  câu trả lời bị ngắt giữa chừng. Đây là lý do mục 4 thử thêm `STT_PROMPT`
  và các mức `VAD_STOP_SECS` dài hơn.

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

Bốn phiên đo ngày 12/12/2026, cùng FAQ Git, cùng người nói, micro laptop
(không tai nghe) và mạng Wi-Fi. Mỗi phiên đọc các câu số 3, 7, 12, 15 và 19
trong [bộ đánh giá](eval/questions.json): staging, diff, fetch, gitignore và
một câu ngoài phạm vi. Phòng đo có người nói chuyện xung quanh. Transcript
ghi lại cả tiếng nói của người khác, nên tạp âm là yếu tố gây nhiễu chung
cho cả bốn phiên.

Mỗi lần đổi cấu hình thì sửa `.env` và khởi động lại `voice-agent run`. Dòng
`role="latency"` trong transcript ghi kèm cấu hình đang chạy (mục 7), nên có
thể đối chiếu xem phiên có chạy đúng cấu hình không. Phiên `8fbc6c78` ban đầu
được định làm phiên VAD 0,6. Nó vẫn chạy ở 0,2 vì terminal còn giữ biến
`VAD_STOP_SECS` cũ, biến này được ưu tiên hơn `.env`. Phiên đó được giữ lại
làm phép thử `STT_PROMPT`.

Cách chấm và đo:

- **Đúng / tổng** chấm lần hỏi **đầu tiên** của mỗi câu theo nội dung mục FAQ,
  với câu 19 thì chấm hành vi từ chối. Câu được hỏi lại không tính điểm.
- **Latency 5 câu** là trung bình latency của các lần hỏi đầu tiên có số đo.
  Latency tính từ lúc người dùng thật sự im lặng (mốc VAD trừ `VAD_STOP_SECS`)
  đến lúc bot bắt đầu phát âm thanh, nên đã gồm cả thời gian chờ VAD. Lượt bị
  ngắt trước khi bot kịp nói thì không có số đo.
- **Latency cả phiên** lấy từ `voice-agent latency logs/transcript-<id>.jsonl`.
- **Lượt bot bị ngắt** là số câu trả lời có `interrupted=true` trên tổng số
  câu trả lời trong phiên. Phần lớn do tạp âm hoặc tiếng vọng làm VAD tưởng
  người dùng nói tiếp. Phiên đo không ghi riêng số lần bot chen vào khi người
  dùng còn đang nói.

| # | Cấu hình (phiên) | Latency 5 câu (s) | Latency cả phiên TB / p50 (s) | TTFB STT TB (s) | Lượt bot bị ngắt | Đúng / tổng | Nhận xét |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- |
| 0 | `VAD_STOP_SECS=0.2` (`e9f838d6`) | 3,75 (n=4) | 3,33 / 3,36 (n=16) | 1,01 | 8 / 19 | 3 / 5 | Câu 12: STT mất chữ "khoan", bot trả `git pull` thay vì `git fetch`. Câu 15: STT nghe thành "máy bay đuôi lốc", bot trả `git config` dù không có mục FAQ nào khớp. |
| 1 | `VAD_STOP_SECS=0.2` + `STT_PROMPT` (`8fbc6c78`) | không đo được | 3,73 / 3,35 (n=21) | 1,26 | 18 / 23 | không chấm được | 29/51 lượt `user` chứa lại nguyên văn prompt ("Sinh viên hỏi bằng tiếng Việt về Git: git init, clone…"). `gpt-4o-transcribe` chép prompt khi đoạn âm thanh chỉ có tạp âm, nên các câu chuẩn không còn nhận ra được trong transcript. |
| 2 | `VAD_STOP_SECS=0.6` (`fe084cd6`) | 4,51 (n=5) | 3,73 / 3,95 (n=13) | 1,67 | 6 / 14 | 3 / 5 | Câu 7: STT nghe "đã stage" thành "đã xóa", bot giải thích dòng bị xóa. Câu 12: tạp âm "Em muốn cắt mic?" bị ghép vào câu hỏi, bot hỏi có muốn dừng không. Hỏi lại thì đúng `git fetch`. |
| 3 | `VAD_STOP_SECS=1.0` (`7483de20`) | 4,54 (n=3) | 4,48 / 4,29 (n=5) | 2,08 | 7 / 9 | 5 / 5 | Cả năm câu đúng ngay lần đầu, kể cả câu 12 và 15 từng sai ở cấu hình 0. Câu hỏi không còn bị cắt đôi. Đổi lại, STT nhận đoạn âm thanh dài hơn nên TTFB STT tăng. |

TTFB LLM (0,60–0,73 s) và TTS (0,49–0,71 s) gần như không đổi giữa các cấu
hình. Chênh lệch latency chủ yếu đến từ thời gian chờ VAD và độ dài đoạn âm
thanh gửi cho STT. Từ 0,2 lên 1,0 giây, latency 5 câu tăng 0,79 s, xấp xỉ
0,8 s chờ thêm của VAD. Mức 0,6 tăng 0,76 s, cao hơn mức 0,4 s dự kiến, vì
phiên đó có các đoạn tạp âm dài làm TTFB STT tăng lên 1,67 s.

**Kết luận: chọn `VAD_STOP_SECS=1.0`, không dùng `STT_PROMPT`.** Đây là cấu
hình duy nhất trả lời đúng cả 5 câu. Latency trên 5 câu gần như bằng mức 0,6
(4,54 so với 4,51 s) và chậm hơn mức 0,2 khoảng 0,8 s. Với trợ lý hỏi đáp,
trả lời sai lệnh Git (`git pull` thay vì `git fetch`) gây hại hơn việc chờ
thêm chưa tới một giây. `STT_PROMPT` bị loại vì làm hỏng transcript; biến này
vẫn được giữ trong code nhưng để trống trong `.env.example`.

Hạn chế: mỗi cấu hình chỉ có 5 câu, môi trường ồn và mỗi phiên có tạp âm
khác nhau, nên chênh lệch 3/5 so với 5/5 chưa đủ để kết luận chắc chắn về
VAD. Đeo tai nghe có mic và đo lại ở phòng yên tĩnh là bước kiểm chứng tiếp
theo. Pipeline còn nạp Smart Turn v3 (log khởi động), mô hình này cũng tham
gia quyết định kết thúc lượt. Vì vậy ảnh hưởng của `VAD_STOP_SECS` có thể nhỏ
hơn so với một pipeline chỉ dùng VAD. Bốn phiên đo chưa tách riêng được tác
động này.

## 5. Failure policy

| Tình huống | Hành vi mong muốn | Bằng chứng hiện có |
| --- | --- | --- |
| Câu hỏi ngoài tài liệu | Từ chối lịch sự và gợi ý một chủ đề Git có trong FAQ. | Retrieval offline trả rỗng đúng 4/4. Bằng giọng nói, phiên CP5 `8b3e3c1e` từ chối đúng 3/4 câu (GitHub Actions, thời tiết Huế, luộc trứng). Câu thứ tư hỏng do STT, bot hỏi lại chứ không bịa. Câu GitHub Actions cũng bị từ chối ở ba phiên tuning có hỏi câu này (`e9f838d6`, `fe084cd6`, `7483de20`). |
| STT nghe sai hoặc câu mơ hồ | Bot hỏi lại một câu ngắn khi nhận ra cần làm rõ. | Phiên CP5: ở câu 14, 15 và 22, STT trả về câu vô nghĩa hoặc chữ Thái. Bot đáp "Mình chưa hiểu câu hỏi của bạn, bạn có thể nói rõ hơn được không?" hoặc hỏi lại ý định, không bịa câu trả lời. Ngược lại, STT sai nhẹ ("stage" thành "start test", "commit" thành "con mịt") thì LLM vẫn hiểu đúng. |
| Người dùng ngắt lời | Bot dừng đọc và lắng nghe câu mới khi bật `ALLOW_INTERRUPTIONS`. | Cơ chế hoạt động: phiên CP5 có 18/25 câu trả lời mang cờ `interrupted=true`, bot dừng đọc khi VAD nghe thấy tiếng. Phần lớn số lần ngắt này do tạp âm, không phải người dùng chủ động chen vào. Đây là mặt trái của việc bật ngắt lời khi dùng micro laptop trong phòng ồn. Lần chủ động ngắt lời được ghi trong video demo. |
| Provider lỗi 401/429/timeout | Kiểm tra mã lỗi trong terminal hoặc dùng `voice-agent check --online` để chẩn đoán kết nối và khóa. | Đã thấy kiểm tra dừng khi thiếu khóa. Sau khi đặt khóa, `voice-agent check --online` báo hợp lệ. Trong tám phiên giọng nói ngày 12/12/2026 không gặp lỗi 401, 429 hay timeout nào, nên hành vi khi provider lỗi chưa được quan sát thực tế. |
| Người dùng im lặng lâu | Agent chờ lượt mới trong phiên kết nối. | Trong transcript, khoảng từ lúc bot trả lời xong đến khi lượt người dùng kế tiếp kết thúc lên tới 22,1 s (`4932b0a3`) và 20,5 s (`8b3e3c1e`). Bot không tự nói gì trong lúc đó và phiên vẫn giữ kết nối. Chưa có cơ chế nhắc khi im lặng lâu (bài nâng cao D). |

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

Điều kiện phần cứng và mạng của các phiên đo giọng nói: laptop Intel Core
i7-1260P, 15,7 GB RAM, Windows 11 Home. Micro tích hợp (Intel Smart Sound
Technology microphone array), không dùng tai nghe, trong phòng có người nói
chuyện. Kết nối Wi-Fi tốc độ liên kết 459 Mbps, gọi API OpenAI qua Internet.
Server và client WebRTC cùng chạy trên máy này (`localhost:7860`). Silero VAD
và Smart Turn v3 chạy trên CPU.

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

So sánh trước/sau: trước khi có observer, số liệu sẵn có là TTFB của từng dịch
vụ in trong terminal, còn latency đầu-cuối phải bấm giờ trên bản ghi màn hình.
Không có phiên nào được bấm giờ thủ công song song, nên phần so sánh dùng hai
nguồn mà observer ghi cùng lúc:

| Phiên | Số lượt | Latency đầu-cuối TB (s) | Tổng TTFB STT+LLM+TTS TB (s) | Phần TTFB không thấy (s) |
| --- | ---: | ---: | ---: | ---: |
| `e9f838d6` (VAD 0,2) | 16 | 3,33 | 2,27 | 1,06 |
| `fe084cd6` (VAD 0,6) | 13 | 3,73 | 2,63 | 1,10 |
| `7483de20` (VAD 1,0) | 5 | 4,48 | 3,39 | 1,09 |
| `8b3e3c1e` (CP5, VAD 1,0) | 25 | 4,32 | 3,03 | 1,29 |

Nếu chỉ cộng TTFB từ terminal, độ trễ người dùng cảm nhận bị đánh giá thấp
khoảng 1,1–1,3 s mỗi lượt. Phần chênh lệch là thời gian chờ endpointing, phần
ghép chữ trước khi đọc và đường truyền âm thanh ra. Observer ghi tổng cộng
124 lượt có số đo qua bảy phiên mà không cần bấm giờ tay, và gom được theo
cấu hình, đó là cách bảng ở mục 4 được lập.
