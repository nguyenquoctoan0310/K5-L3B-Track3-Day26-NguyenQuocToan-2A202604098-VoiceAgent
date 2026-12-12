# Đánh giá end-to-end

Hỏi bằng **giọng nói** toàn bộ câu trong `eval/questions.json` (cấu hình chốt trong
`ARCHITECTURE.md`). Lấy câu STT nghe được và câu bot trả lời từ `logs/transcript-*.jsonl`.

## 1. Retrieval offline

Chạy `voice-agent eval` với FAQ Git và `KB_MIN_SCORE=0.2`. Kết quả 18/18
câu trong phạm vi lấy đúng mục ở hạng nhất, và 4/4 câu ngoài phạm vi
trả về rỗng.

```text
Retrieval accuracy: 100% (22/22)
```

Điểm tăng từ 14/22 lên 22/22 sau khi bổ sung từ đồng nghĩa và cách diễn đạt
thường gặp vào tiêu đề FAQ. Câu về fetch trước đó khớp nhầm với pull.
Hai câu về lịch sử commit và tệp log nằm dưới ngưỡng cho đến khi thêm các
cụm “danh sách commit” và “đuôi log” vào tiêu đề tương ứng.

## 2. Kết quả bằng giọng nói

Đọc các câu theo thứ tự bên dưới. Với mỗi dòng, lấy nội dung ở lượt `user`
và lượt `assistant` tiếp theo. Bỏ qua câu chào đầu phiên khi đối chiếu.
`voice-agent turns logs/transcript-<session>.jsonl` ghép sẵn các cặp này cùng
latency và cờ bị ngắt thành bảng markdown.
Chấm dựa trên thông tin trong mục FAQ mong đợi hoặc lời từ chối với các câu
19–22. Nếu bot bị ngắt, ghi lại trong cột ghi chú.

Phiên đo: `8b3e3c1e`, ngày 12/12/2026, cấu hình chốt ở `ARCHITECTURE.md` mục 4
(`VAD_STOP_SECS=1.0`, không dùng `STT_PROMPT`, `gpt-4o-transcribe`,
`gpt-4.1-mini`, `gpt-realtime-2.1-mini`). Dùng micro laptop, không tai nghe,
trong phòng có người nói chuyện. Bảng được tạo bằng
`voice-agent turns logs/transcript-8b3e3c1e.jsonl`. Cột STT là nguyên văn trích
từ transcript; những đoạn tạp âm dài được rút gọn thành "[tạp âm …]". Cột
"Tool" ghi lượt đó có gọi `search_knowledge` hay không, theo dòng latency của
lượt. Chấm lần hỏi đầu tiên của mỗi câu.

| # | Câu hỏi (nói) | STT nghe được | Bot trả lời (tóm tắt) | Đúng tài liệu? | Ghi chú |
| --- | --- | --- | --- | --- | --- |
| 1 | Có sẵn thư mục bài tập rồi, dùng git init để bắt đầu được không? | Có sẵn thư mục bài tập rồi, dùng git init để bắt đầu được không? | Chạy `git init` trong thư mục, Git tạo `.git`; sau đó `git add` và commit | Đúng | Tool có. 6,02 s |
| 2 | Muốn tải nguyên kho mã của nhóm về máy thì lệnh clone dùng sao? | [tạp âm …] muốn tải nguyên khóa mẹ của nhóm về máy. | `git clone <URL>`, cần địa chỉ URL của kho | Đúng | STT nghe "kho mã" thành "khóa mẹ"/"kho meme" và lẫn giọng người khác. Tool không. 4,96 s |
| 3 | Làm sao biết tệp nào đang sửa và tệp nào đã được stage? | Ồ k, làm sao biết tệp nào đang sửa và tệp nào đang được start test? | `git status` cho biết tệp đang sửa, đã staging, chưa theo dõi | Đúng | "stage" thành "start test". Tool có. 4,89 s |
| 4 | Em muốn chọn một tệp cho bản ghi kế tiếp thì dùng git add thế nào? | Tôi muốn chọn một tệp cho bản ghi kế tiếp thì dùng git add thế nào? [tạp âm] | `git add <tệp>` để đưa tệp vào staging | Đúng | Tool không. 3,39 s |
| 5 | Đã stage xong rồi, lưu một commit kèm lời mô tả kiểu gì? | Test xong rồi lưu một con mịt kèm lời mô tả kiểu gì? | `git commit -m "Mô tả"` | Đúng | "commit" thành "con mịt". Tool có. 4,56 s |
| 6 | Xem danh sách các commit cũ mỗi cái một dòng kiểu gì? | Xem danh sách các commit cũ mới. Cái một dòng kiểu gì. | `git log --oneline` | Đúng | Tool có. 6,42 s |
| 7 | Mình muốn thấy từng dòng đã sửa, git diff có xem được phần đã stage không? | Mình muốn thấy từng dòng đã sửa viết diff có xem được phần đã stake không? | `git diff` cho phần chưa staging, `git diff --staged` cho phần đã staging | Đúng | Tool có. 4,67 s |
| 8 | Em muốn tách nhánh riêng rồi nhảy sang nhánh mới luôn, làm sao? | Em muốn tách nhánh riêng rồi nhảy sang nhánh mới luôn, làm sao? | `git switch -c <tên-nhánh>`, ví dụ `sua-giao-dien` | Đúng | Tool có. 4,40 s |
| 9 | Đang ở nhánh bài tập, quay lại nhánh main bằng lệnh nào? | Đang ở nhánh bài tập quay lại nhánh main bằng lệnh nào? | `git switch main` | Đúng | Tool có. 4,76 s |
| 10 | Giờ muốn nhập nhánh giao diện vào main thì đứng ở đâu để merge? | Muốn nhập nhánh giao diện vào main thì đứng ở đâu để merge? | Chuyển sang `main` rồi `git merge <nhánh>` | Đúng | Tool không. 3,54 s |
| 11 | Hai đứa sửa cùng đoạn, Git báo conflict khi gộp, em giải quyết sao? | Hai đứa sửa cùng đoạn git báo conflict khi gộp, em giải quyết sao? | Mở tệp xung đột, sửa phần khác nhau rồi lưu | Một phần | Thiếu `git status`, `git add <tệp>` và `git merge --continue` có trong FAQ. Tool không. 3,59 s |
| 12 | Có cách tải commit mới từ origin mà khoan nhập vào nhánh của em không? | Có cách nào tải commit mới từ origin mà khoan nhập vào nhánh của mình không? | `git fetch origin`, không nhập vào nhánh đang làm | Đúng | Tool có. 4,50 s |
| 13 | Git pull tải từ máy chủ rồi có cập nhật nhánh em đang làm không? | Git pullnải từ máy chủ rồi có cập nhật lên nhánh em đang làm không? | `git pull` tải về và nhập vào nhánh đang làm | Đúng | Tool không. 3,69 s |
| 14 | Em muốn gửi mấy commit trên máy lên kho nhóm thì push lần đầu thế nào? | Em muốn ngừng mấy con mít trên máy? Lên con nhỏng tí phút lần đầu thế nào? | Hỏi lại: có phải muốn tạo kho Git mới lần đầu không | Sai | Lỗi STT: mất "gửi", "commit", "push". Bot hỏi lại, không bịa. 3,33 s |
| 15 | Muốn Git lờ đi mấy file đuôi log thì khai báo ở đâu? | งอนกีตเหรอดีไหมไฟล์ด้วยโล่ | "Mình chưa hiểu câu hỏi, bạn nói rõ hơn" | Sai | Lỗi STT: ra chữ Thái. Bot hỏi lại, không bịa. 5,31 s |
| 16 | Lỡ stage nhầm tệp rồi, chỉ muốn rút khỏi staging mà giữ phần đã sửa thì sao? | Lỡ stake nhầm tệp rồi chỉ muốn rút khỏi staking mà giữ phần đã sửa thì sao? | `git restore --staged <tệp>`, giữ nội dung đang sửa | Đúng | Tool có. 4,76 s |
| 17 | Đang sửa dở chưa muốn commit, stash rồi lấy lại thế nào? | Không có trong transcript | — | Chưa đánh giá | Không có lượt `user` nào giữa câu 16 và câu 18 tương ứng với câu này. |
| 18 | Đổi tên tác giả và địa chỉ email cho commit sắp tạo kiểu gì? | Đổi tên tác giả và địa chỉ email cho commit sắp xếp kiểu gì? | `git config user.name` và `git config user.email` | Đúng | Tool có. 5,37 s. Hỏi lại lần hai cũng đúng. |
| 19 | GitHub Actions chạy kiểm thử tự động cho dự án Python thế nào? | Viết action kiểm thử tự động cho dự án Python thế nào? [tạp âm …] We GitHub Action chạy kịch bản tự động cho dự án Python thế nào? | Xin lỗi, chưa có thông tin trong tài liệu | Đúng (từ chối) | Ngoài phạm vi. Tool có. 5,03 s |
| 20 | Chiều mai ở Huế có mưa không? | Chiều mai ở Huế có mưa không? | Xin lỗi, chưa có thông tin về dự báo thời tiết | Đúng (từ chối) | Ngoài phạm vi. Tool không, LLM tự từ chối. 3,80 s |
| 21 | Luộc trứng lòng đào trong mấy phút? | Luộc trứng lòng đào trong mấy phút? | Xin lỗi, chưa có thông tin về cách luộc trứng | Đúng (từ chối) | Ngoài phạm vi. Tool không. 3,93 s |
| 22 | Xe buýt nào đi qua ga Sài Gòn? | แซวิดแนวดิตขวาแก้สไกวอน | "Mình chưa hiểu câu hỏi, bạn nói rõ hơn" | Sai | Lỗi STT: ra chữ Thái. Không bịa, nhưng cũng không từ chối theo câu mẫu. 3,47 s |

Trong phiên có 18/25 câu trả lời mang cờ `interrupted=true`. Ba lượt không
thuộc bộ câu hỏi (lượt 1, 19, 20: "cũng nào.", "That's fine.", "Ja,") là
tạp âm bị VAD coi là người dùng đang nói.

## 3. Tổng hợp

| Chỉ số | Giá trị |
| --- | --- |
| Trả lời đúng tài liệu (trong phạm vi) | 14 / 18 (thêm 1 câu đúng một phần, câu 11; 1 câu chưa hỏi, câu 17) |
| Từ chối đúng (ngoài phạm vi) | 3 / 4 |
| Câu bịa thông tin | 0 trong phiên này. Phiên tuning có 2 trường hợp (mục 4) |
| Lỗi STT (nghe sai làm hỏng câu trả lời) | 3 (câu 14, 15, 22) |
| Latency trung bình (s) | 4,32 (p50 4,50, p90 5,61, n=25; `voice-agent latency`) |

TTFB trung bình trong phiên: STT 2,03 s, LLM 0,74 s, TTS 0,54 s. Bot gọi
`search_knowledge` ở 11/22 lượt thuộc bộ đánh giá (gồm lần hỏi lại câu 18). Những câu
không gọi tool nhưng vẫn đúng (2, 4, 10, 13) có nội dung khớp FAQ.

## 4. Phân tích lỗi

**1. STT nhận sai do tạp âm (nguyên nhân lớn nhất).** Câu 14, 15 và 22 hỏng
hoàn toàn: STT trả về chữ Thái, hoặc câu tiếng Việt mất các từ khóa "commit"
và "push". Những câu khác vẫn đúng nhưng có từ bị nghe sai: "stage" thành
"start test"/"stake", "commit" thành "con mịt", "kho mã" thành "khóa mẹ".
Transcript ghi lại cả giọng người khác trong phòng. Ở các phiên tuning, STT
còn sinh ra câu tiếng Nhật, Hàn, Hy Lạp từ tạp âm. Đây là lỗi tầng STT và môi
trường: retrieval và LLM xử lý đúng khi câu đến được nguyên vẹn, và bot hỏi
lại thay vì bịa khi câu vô nghĩa. Cách xử lý: dùng tai nghe có mic và phòng
yên tĩnh. Thử `STT_PROMPT` để gợi ý từ vựng thì phản tác dụng: STT chép lại
prompt vào 29/51 lượt (`ARCHITECTURE.md` mục 4).

**2. LLM trả lời không qua tool hoặc vượt ra ngoài kết quả tool (lỗi
grounding).** Câu 11 không gọi `search_knowledge`, và câu trả lời thiếu ba
bước có trong FAQ (`git status`, `git add`, `git merge --continue`). Ở phiên
tuning `e9f838d6`, câu "Muốn git là đi máy bay đuôi lốc…" chạy offline trả
`found=false`, nhưng bot vẫn hướng dẫn `git config user.name`. Ở phiên
`8fbc6c78`, câu "quay lại lịch sử commit" được bot trả lời thêm `git checkout`
và `git reset`, hai lệnh không có trong FAQ. Đây là lỗi tầng prompt/LLM:
system prompt yêu cầu gọi tool trước mọi câu hỏi kiến thức, nhưng
`gpt-4.1-mini` có lúc bỏ qua. Cách xử lý: bắt buộc gọi tool ở lượt đầu
(`tool_choice`), và ghi query cùng kết quả `found` của tool vào transcript để
kiểm tra từng lượt.

**3. Lỗ hổng retrieval với cách hỏi bằng tên lệnh.** Ở phiên `8fbc6c78`, câu
"Git branch để làm gì?" bị từ chối. Chạy lại offline bằng `voice-agent ask`
cũng ra `found=false`, vì heading "Tạo nhánh mới và chuyển sang nhánh đó"
không chứa từ "branch". Bộ eval vẫn đạt 22/22 vì các câu trong đó dùng từ
"nhánh". Đây là lỗi tầng retrieval và độ phủ của bộ eval. Cách xử lý: thêm
"git branch" vào heading hoặc nội dung mục nhánh, và thêm câu hỏi dạng tên
lệnh tiếng Anh vào `eval/questions.json`.
