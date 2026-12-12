# Hỏi đáp Git cơ bản cho sinh viên

Tài liệu dành cho sinh viên lần đầu quản lý mã nguồn bài tập và làm việc trên nhánh trong repo nhóm.
Nguồn tham khảo chính thức của Git:

- [Pro Git — Tạo và sao chép repo](https://git-scm.com/book/en/v2/Git-Basics-Getting-a-Git-Repository)
- [Pro Git — Theo dõi và ghi lại thay đổi](https://git-scm.com/book/en/v2/Git-Basics-Recording-Changes-to-the-Repository)
- [Pro Git — Làm việc với remote](https://git-scm.com/book/en/v2/Git-Basics-Working-with-Remotes)
- [Pro Git — Tạo nhánh, gộp nhánh và xử lý xung đột](https://git-scm.com/book/en/v2/Git-Branching-Basic-Branching-and-Merging)
- [Tài liệu git-config](https://git-scm.com/docs/git-config), [git-log](https://git-scm.com/docs/git-log),
  [git-switch](https://git-scm.com/docs/git-switch), [git-restore](https://git-scm.com/docs/git-restore),
  [git-stash](https://git-scm.com/docs/git-stash) và [gitignore](https://git-scm.com/docs/gitignore).

## Khởi tạo kho Git mới trong thư mục hiện có
Mở terminal tại thư mục bài tập và chạy `git init`. Git tạo thư mục ẩn `.git` để lưu dữ liệu quản lý phiên bản. Để có bản ghi đầu tiên, đưa các tệp cần lưu vào staging bằng `git add`, rồi tạo commit.

## Sao chép và tải repo về máy bằng git clone
Dùng `git clone <URL>` để tải repo cùng lịch sử commit về một thư mục mới. Git đặt tên mặc định cho địa chỉ nguồn là `origin`. Sau khi sao chép, chuyển terminal vào thư mục repo để làm việc.

## Xem tệp đã sửa và trạng thái staging bằng git status
Chạy `git status` để biết đang ở nhánh nào, tệp nào đã sửa, tệp nào đã vào staging và tệp nào chưa được Git theo dõi. Đây là lệnh kiểm tra nhanh trước khi tạo commit.

## Đưa tệp vào vùng staging bằng git add
Dùng `git add <tệp>` để chọn nội dung hiện tại của tệp cho commit kế tiếp. Nếu bạn sửa tiếp sau khi chạy lệnh, hãy chạy `git add` lại để cập nhật staging.

## Lưu commit kèm mô tả thay đổi
Sau khi chọn các thay đổi muốn ghi lại, chạy `git commit -m "Mô tả thay đổi"`. Commit lưu một bản chụp nội dung trong staging cùng thông điệp. Bản ghi này nằm trong repo trên máy.

## Xem danh sách commit cũ và lịch sử bằng git log
Chạy `git log` để xem mã commit, tác giả, thời gian và thông điệp. Muốn xem dạng gọn, dùng `git log --oneline` để mỗi commit hiện trên một dòng.

## So sánh nội dung thay đổi bằng git diff
Chạy `git diff` để xem chênh lệch giữa tệp đang sửa và staging. Để xem nội dung đã stage so với commit hiện tại, dùng `git diff --staged`.

## Tạo nhánh mới và chuyển sang nhánh đó
Dùng `git switch -c <tên-nhánh>` để tạo nhánh từ vị trí hiện tại và chuyển sang đó. Ví dụ, `git switch -c sua-giao-dien` cho phép bạn làm phần giao diện trên nhánh riêng.

## Chuyển nhánh đã có hoặc quay lại main bằng git switch
Chạy `git switch <tên-nhánh>`, ví dụ `git switch main`. Git có thể chặn thao tác nếu việc chuyển nhánh sẽ ghi đè nội dung đang sửa. Khi đó, bạn có thể commit phần đang làm hoặc cất tạm bằng stash trước.

## Gộp nhánh bằng git merge
Chuyển đến nhánh nhận thay đổi, rồi chạy `git merge <nhánh-nguồn>`. Ví dụ, để gộp nhánh `sua-giao-dien` vào `main`, chuyển sang `main` rồi chạy `git merge sua-giao-dien`.

## Xử lý xung đột khi gộp nhánh (merge conflict)
Dùng `git status` để tìm tệp đang xung đột. Mở từng tệp, quyết định nội dung cuối cùng và xóa các dấu đánh dấu xung đột. Sau khi kiểm tra kết quả, chạy `git add <tệp>` cho các tệp đã sửa rồi dùng `git merge --continue` để hoàn tất.

## Tải commit mới từ origin bằng git fetch
Chạy `git fetch origin` để lấy commit mới và cập nhật các tham chiếu theo dõi như `origin/main`. Nội dung nhánh đang làm được giữ nguyên. Bạn có thể kiểm tra thay đổi vừa tải trước khi tích hợp.

## Kéo thay đổi vào nhánh đang làm bằng git pull
Chạy `git pull` trên nhánh đã thiết lập upstream để tải thay đổi từ máy chủ và tích hợp vào nhánh hiện tại. Cách tích hợp phụ thuộc vào tùy chọn hoặc cấu hình. Nếu xảy ra xung đột, Git sẽ yêu cầu bạn xử lý để hoàn tất.

## Gửi commit lên remote lần đầu bằng git push
Dùng `git push origin <tên-nhánh>` để gửi các commit của nhánh địa phương lên repo từ xa. Với lần đẩy đầu tiên, có thể dùng `git push -u origin <tên-nhánh>` để đặt nhánh theo dõi cho các lần sau.

## Bỏ qua file đuôi log và tệp chưa theo dõi bằng gitignore
Thêm mẫu đường dẫn vào `.gitignore`, ví dụ `*.log` để bỏ qua tệp đuôi log và `.venv/` để bỏ qua thư mục môi trường ảo. Quy tắc áp dụng cho tệp Git chưa theo dõi. Các tệp đã được theo dõi vẫn xuất hiện khi thay đổi.

## Bỏ tệp khỏi staging và giữ nội dung đang sửa
Dùng `git restore --staged <tệp>` sau khi repo đã có commit đầu tiên. Lệnh đưa mục tương ứng trong staging về trạng thái ở commit hiện tại và giữ nguyên tệp trong thư mục làm việc.

## Cất tạm thay đổi chưa commit bằng git stash
Dùng `git stash push` để cất tạm thay đổi trên các tệp đã được theo dõi. Thêm `-u` nếu cần cất cả tệp mới chưa được theo dõi. Khi quay lại, dùng `git stash pop` để lấy lại nội dung đã cất gần nhất.

## Đặt tên và email tác giả commit
Chạy `git config user.name "Tên của bạn"` và `git config user.email "ten@example.com"` trong repo để đặt danh tính cho các commit mới của repo đó. Thêm `--global` vào mỗi lệnh nếu cần đặt mặc định cho tài khoản trên máy.
