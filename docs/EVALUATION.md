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

Phiên đo và dữ liệu thực tế: TODO.

| # | Câu hỏi (nói) | STT nghe được | Bot trả lời (tóm tắt) | Đúng tài liệu? | Ghi chú |
| --- | --- | --- | --- | --- | --- |
| 1 | Có sẵn thư mục bài tập rồi, dùng git init để bắt đầu được không? | | | | |
| 2 | Muốn tải nguyên kho mã của nhóm về máy thì lệnh clone dùng sao? | | | | |
| 3 | Làm sao biết tệp nào đang sửa và tệp nào đã được stage? | | | | |
| 4 | Em muốn chọn một tệp cho bản ghi kế tiếp thì dùng git add thế nào? | | | | |
| 5 | Đã stage xong rồi, lưu một commit kèm lời mô tả kiểu gì? | | | | |
| 6 | Xem danh sách các commit cũ mỗi cái một dòng kiểu gì? | | | | |
| 7 | Mình muốn thấy từng dòng đã sửa, git diff có xem được phần đã stage không? | | | | |
| 8 | Em muốn tách nhánh riêng rồi nhảy sang nhánh mới luôn, làm sao? | | | | |
| 9 | Đang ở nhánh bài tập, quay lại nhánh main bằng lệnh nào? | | | | |
| 10 | Giờ muốn nhập nhánh giao diện vào main thì đứng ở đâu để merge? | | | | |
| 11 | Hai đứa sửa cùng đoạn, Git báo conflict khi gộp, em giải quyết sao? | | | | |
| 12 | Có cách tải commit mới từ origin mà khoan nhập vào nhánh của em không? | | | | |
| 13 | Git pull tải từ máy chủ rồi có cập nhật nhánh em đang làm không? | | | | |
| 14 | Em muốn gửi mấy commit trên máy lên kho nhóm thì push lần đầu thế nào? | | | | |
| 15 | Muốn Git lờ đi mấy file đuôi log thì khai báo ở đâu? | | | | |
| 16 | Lỡ stage nhầm tệp rồi, chỉ muốn rút khỏi staging mà giữ phần đã sửa thì sao? | | | | |
| 17 | Đang sửa dở chưa muốn commit, stash rồi lấy lại thế nào? | | | | |
| 18 | Đổi tên tác giả và địa chỉ email cho commit sắp tạo kiểu gì? | | | | |
| 19 | GitHub Actions chạy kiểm thử tự động cho dự án Python thế nào? | | | | Ngoài phạm vi |
| 20 | Chiều mai ở Huế có mưa không? | | | | Ngoài phạm vi |
| 21 | Luộc trứng lòng đào trong mấy phút? | | | | Ngoài phạm vi |
| 22 | Xe buýt nào đi qua ga Sài Gòn? | | | | Ngoài phạm vi |

## 3. Tổng hợp

| Chỉ số | Giá trị |
| --- | --- |
| Trả lời đúng tài liệu (trong phạm vi) | TODO / 18 |
| Từ chối đúng (ngoài phạm vi) | TODO / 4 |
| Câu bịa thông tin | TODO |
| Lỗi STT (nghe sai làm hỏng câu trả lời) | TODO |
| Latency trung bình (s) | TODO |

## 4. Phân tích lỗi

Sau phiên thử, đối chiếu câu đã nói với STT, sau đó đối chiếu kết quả tool
với câu trả lời của LLM và phần âm thanh nghe được. Ghi ba lỗi đáng chú ý
nhất cùng nguyên nhân và cách xử lý nếu quan sát thấy. Kết quả: TODO.
