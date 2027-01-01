# Thêm bài thi vào CRC Arena

Một bài thi có thể dùng lại cách tổ chức trận đấu, đổi ghế, kết nối mô hình và kiểm tra kết quả của CRC. Người ra đề quyết định điều gì người chơi được thấy, hành động nào hợp lệ và thế nào là thành công.

Bắt đầu ở thư mục gốc của CRC Arena RC3 với Python 3.11 trở lên. Trên Windows, thay `python3` bằng `py`. Những lệnh thực hành dưới đây chạy ngoại tuyến.

| Cậu muốn làm gì? | Bắt đầu ở đâu? |
|---|---|
| Thay đổi tải máy chủ, giờ mất kết nối hoặc ngưỡng hủy lớp | Chọn `--engine registration` rồi sửa JSON |
| Thay đổi số đợt giao hàng, hạn giao hoặc chỉ tiêu | Chọn `--engine dispatch` rồi sửa JSON |
| Đổi cả luật chơi, hành động, cách sinh đề và tiêu chí thắng | Chọn `--engine custom` rồi sửa Python và JSON |
| Giữ đề làm dự phòng, chưa cho người chơi biết | Tạo đề riêng bằng `seal` trên máy của ban tổ chức |

## 1. Thử một giả thuyết với JSON

Giả sử hai lần sập cổng đều kéo dài 1,5 giây. Nếu cổng sập ngay đầu trận, liệu sinh viên có dễ mất môn hơn khi cổng sập lúc đã đăng ký được vài lớp?

```bash
python3 -m crc_arena.tasks new outage-study --engine registration --out community/outage-study
python3 -m crc_arena.tasks check community/outage-study/task.json
python3 -m crc_arena.tasks run community/outage-study/task.json anchor planner --cases 2 --public-seed 42 --out runs/outage-study
python3 -m crc_arena.tasks verify runs/outage-study
```

Mở `community/outage-study/task.json`. Mẫu đã có ba điều kiện dùng chung lịch, cùng đối thủ và cùng các nguồn ngẫu nhiên trong mỗi khối. Trường `windows` quy định khoảng máy chủ ngừng xử lý, theo mili giây. Ví dụ dưới đây bổ sung một điều kiện sập cổng giữa trận. Đặt đối tượng vào danh sách `cases` và dùng dấu phẩy ngăn với phần tử trước.

```json
{
  "group": "middle",
  "config": {"regime": "rush", "down": 0, "lost": 0, "windows": [[2000, 3500]]}
}
```

Đổi tên hiển thị, tăng `version`, chạy lại `check` và chọn thư mục kết quả mới. Chữ `group` chỉ dùng khi chấm. Các lệnh học phần vẫn giữ quy tắc gốc. Hai khối với bốn điều kiện và hai ghế tạo 16 lượt, nhưng chỉ có hai khối ngẫu nhiên độc lập.

Để xem danh mục kể cả bài cộng đồng, chạy `python3 -m crc_arena.tasks list --directory community`. Lệnh này chỉ đọc dữ liệu và không tự nạp mã Python đi kèm.

## 2. Viết bài có luật riêng

```bash
python3 -m crc_arena.tasks new ferry --engine custom --out community/ferry
python3 -m crc_arena.tasks check community/ferry/task.json --trust-engine community/ferry/engine.py
python3 -m crc_arena.tasks run community/ferry/task.json first spend --public-seed 7 --out runs/ferry --trust-engine community/ferry/engine.py
python3 -m crc_arena.tasks verify runs/ferry --trust-engine community/ferry/engine.py
```

Bốn lệnh trên chạy **bài mẫu đấu giá giấy phép** trong thư mục mới đặt tên `ferry`. Đổi tên thư mục chưa tạo ra luật đi phà. Đây là cách kiểm tra bộ khung trước khi thay luật của cậu.

| Nội dung | Việc cần làm |
|---|---|
| `task.json` | Đặt mã riêng, phiên bản, tên và các nhóm cấu hình công khai |
| `engine.py` | Viết bốn hàm trong bảng dưới. Dùng thư viện chuẩn, giữ luật trong một tệp để mã kiểm tra bao phủ toàn bộ bài |
| `test_task.py` | Thêm bài kiểm thử có đáp án tính tay, tình huống biên và tình huống lộ thông tin |
| `README.md` | Nêu câu hỏi, luật, điều kiện dừng, đối chứng, hạn chế, nguồn dữ liệu và cách chạy |

| Hàm | Hợp đồng API 1 |
|---|---|
| `validate(config)` | Chặn khóa sai, số âm vô lý, kích thước vượt giới hạn. Cấu hình sai phải phát sinh `ValueError` |
| `prompt(config, step_ms)` | Hướng dẫn công khai về mục tiêu, thời gian, trường quan sát và cú pháp hành động |
| `policy(name)` | Trả về một đối chứng mới cho từng ghế ở từng lượt. Hàm này chỉ nhận quan sát riêng khi chơi |
| `play(config, seed, players, step_ms)` | Sinh thế giới, gọi hai người chơi, xử lý tranh chấp và trả về hai kết quả theo thứ tự ghế |

Mỗi kết quả gồm `score` là danh sách số và `metrics` là các số đo bổ sung. Ví dụ `{"score":[1,7,2],"metrics":{"invalid":0}}`. Tên tiêu chí lấy từ `SCORE`. Phần tử đầu tiên phải là `complete`, nhận 0 hoặc 1. So từng phần tử từ trái sang phải, điểm cao hơn thắng. Nếu cần tối thiểu hóa chi phí thì dùng số âm của chi phí làm tiêu chí sau, hoặc chỉ ghi chi phí trong `metrics`.

**Lưu ý khi nhận bài từ người khác.** Chỉ dùng `--trust-engine` sau khi đọc và tin cậy mã Python. Mã được chạy với quyền của người vận hành, cả lúc xác minh. Không đưa khóa API cho bài chưa duyệt. Mọi tệp Python và tệp kiểm thử tải từ ngoài đều cần được xem xét.

## 3. Ví dụ biến bài mẫu thành bài đi phà

1. Mỗi người phải đưa ba kiện hàng qua sông trước khi chuyến cuối rời bến. Mỗi chuyến có số chỗ hữu hạn và thời gian khởi hành khác nhau.
2. Người chơi chỉ thấy lịch đã công bố, vé đã giữ và số chỗ ở lần cập nhật gần nhất. Giữ kín thời gian mở thêm vé và hành động của đối thủ.
3. Cho phép đặt một chỗ, trả vé hoặc chờ. Đặt trượt vẫn tốn thời gian. Quy định rõ cách xử lý hai yêu cầu đến cùng lúc.
4. Chấm đủ ba kiện trước, rồi số kiện giao kịp, sau cùng là chi phí. Đối chứng một chọn chuyến sớm nhất. Đối chứng hai chọn chuyến rẻ nhất còn khả thi.
5. Viết kiểm thử với đúng một chỗ cuối, hai yêu cầu trùng thời điểm và một yêu cầu đến sau giờ khởi hành. Nếu cả hai người đều được chỗ cuối, bộ chấm sai.

Đây là gợi ý thiết kế. Hai ví dụ đã chạy được với luật riêng nằm ở `crc_arena/tasks/dispatch.py` và `community/permits/engine.py`.

## 4. Giữ một bộ đề dự phòng

Trước giải, trên máy riêng, tạo hai thư mục khác nhau. Ví dụ dưới đây dùng đúng hai thuật toán đối chứng nên không phát sinh phí API.

```bash
python3 -m crc_arena.tasks seal dispatch greedy nearest --cases 30 --out runs/main
python3 -m crc_arena.tasks seal dispatch greedy nearest --cases 30 --out runs/reserve
```

Lưu hai mã cam kết ở một nơi có dấu thời gian độc lập. Công bố trước trường hợp nào được dùng bộ dự phòng, chẳng hạn tệp đề chính bị tiết lộ trước khi thi. Cất riêng hai thư mục. Thư mục đề có `private.json` chứa hạt giống. Không đưa thư mục lên GitHub hay gửi cho thí sinh. Nếu đổi đề, ghi lại lý do và kết quả lần chạy trước. Điểm thấp không phải lý do hợp lệ để rút lại một lượt đã cam kết.

Thay `MA_DA_CONG_BO` bằng mã đã lưu ngoài máy chấm của bộ đề được chọn.

```bash
python3 -m crc_arena.tasks launch runs/main --expect MA_DA_CONG_BO
python3 -m crc_arena.tasks verify runs/main --expect MA_DA_CONG_BO
```

Bộ dự phòng này thay **lần rút đề**, vẫn dùng cùng luật và phân phối. Muốn kiểm tra khả năng thích nghi với luật chưa biết, hãy chuẩn bị riêng một họ bài và giữ kín cả mã sinh đề đến lúc kết thúc. Người chơi vẫn cần biết mục tiêu, hành động được phép và cách chấm.

## 5. Trước khi gửi bài

- Bài có mã riêng, phiên bản và mục tiêu phân biệt được ít nhất hai chiến lược.
- Ghi đủ điều kiện khiến một hành động thất bại, thời gian bị trừ và cách phán xử hòa.
- Có kiểm thử không lộ đề, ca biết trước đáp án và ca thất bại cố ý. Giới hạn số vòng để mọi chuỗi hành động đều kết thúc.
- Công bố cả trường hợp bài quá dễ, quá khó hoặc hai chiến lược cho kết quả gần như nhau.
- Gửi mã nguồn và ví dụ công khai trong `community/<ma-bai>/`. Loại bỏ bí mật, thông tin riêng tư và đề dự phòng.
- Đọc `docs/TASK_API.md` để biết chi tiết kỹ thuật, phiên bản và giới hạn của bộ chấm.
