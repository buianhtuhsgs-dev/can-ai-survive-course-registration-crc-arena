# AI có sống sót qua mùa đăng ký học phần? · CRC Arena 🐇

**Lấy đủ 9 môn trong 30 giây mô phỏng.** Còn 35 người cùng đăng ký, lớp chỉ còn một chỗ và máy chủ vừa ngừng phản hồi. Lệnh của bạn đã được ghi nhận chưa?

> Trân trọng giới thiệu sản phẩm sau một buổi đăng ký học phần mệt mỏi. 🐇

Trước 8 giờ, tôi muốn có một ngày trống, ít tiết đầu buổi sáng và được về nhà sớm. Đến 8 giờ, tôi muốn được học. Một lát sau, tôi muốn nhìn thấy cái CAPTCHA.

Sau một hồi cố chứng minh mình không phải robot, tôi quyết định mời robot vào thi.

**CRC Arena** (Course Registration Challenge) là bài thi đa tác nhân cho AI và các thuật toán. Hai thí sinh cùng 34 sinh viên mô phỏng tranh cùng một quỹ chỗ. Mỗi bên cần lấy đủ chín môn, tránh trùng tiết và cố giữ lịch hợp ý. Lớp có thể đầy trong lúc AI đang nghĩ. Máy chủ có thể đã nhận lệnh dù không trả lời. Lớp lấy được rồi vẫn có thể bị hủy khi đóng cổng.

[Chạy ngay](#chạy-ngay) · [Tải bản xem lại trận đấu](https://github.com/buianhtuhsgs-dev/can-ai-survive-course-registration-crc-arena/raw/refs/heads/main/examples/CRC_Replay.html) · [Đọc Perspective](docs/PERSPECTIVE.vi.md) · [Thêm bài thi](CONTRIBUTING.vi.md) · [English](README.md)

## Có 188 lần đủ môn, đối thủ có 187. Hòa nhé?

Khoan. Hai chương trình nhắm đúng một thời khóa biểu. Đưa ba môn lên trước giúp tăng 23,96 điểm phần trăm ở một đám đông và làm giảm 23,44 điểm ở đám đông còn lại.

Khi từng người chọn theo nhu cầu và sở thích riêng, hai cách lập kế hoạch cá nhân không còn cho thấy đảo hạng rõ ràng. Chúng tôi giữ cả kết quả đó. [Xem thí nghiệm, thử chiến lược và kiểm tra số liệu](research/README.md) · `python3 research/check_results.py`

## Nếu cả lớp đều có AI, ai được học Giải tích 2?

Người ra đề có lý do để tìm những câu mà hai mô hình trả lời khác nhau. Còn tôi thì có việc gì, tôi hỏi việc ấy. Nếu năm điểm vừa tăng đều nằm ở những câu tôi chẳng bao giờ hỏi, tôi có thể không nhận ra AI của mình vừa được nâng cấp.

Nhưng nếu AI **của bạn** vừa được nâng cấp và lấy chỗ cuối cùng trước tôi, tôi sẽ nhận ra ngay.

Trong một đề mô phỏng, chúng tôi đổi chiến lược của đúng một sinh viên. Người ấy lấy đủ môn cả hai lần. Cả lớp cũng vẫn có **15 trên 36** người đủ môn. Chỉ khi so tên từng người mới thấy hai bạn vừa đủ môn và hai bạn khác vừa mất môn.

[**Đọc bài đầy đủ**](docs/PERSPECTIVE.vi.md) · [Bản HTML tiếng Việt có thể tải về và mở ngoại tuyến](examples/CRC_Arena_Goc_nhin.html) · [Xem số liệu của 180 cặp so sánh](examples/spillovers.json)

## Tự thêm bài thi

**Bản 2.0.0-rc.3** · [Giấy phép MIT](LICENSE) · [Hướng dẫn đóng góp bằng tiếng Việt](CONTRIBUTING.vi.md)

CRC là bài đầu tiên của bộ khung này. Cậu có thể đổi kịch bản bằng JSON, hoặc tạo hẳn luật chơi khác bằng Python. Bộ chấm lo việc đổi ghế, giữ kín đề, kết nối mô hình và kiểm tra lại kết quả.

```bash
python3 -m crc_arena.tasks list --directory community
python3 -m crc_arena.tasks new my-task --engine registration --out community/my-task
python3 -m crc_arena.tasks check community/my-task/task.json
```

Đã có sẵn bài giao hàng, bài so sánh thời điểm sập cổng và mẫu đấu giá giấy phép. [380 lượt chạy mới](docs/TASK_RESULTS.md) có dữ liệu riêng. Lệnh gốc dưới đây vẫn dùng bộ chấm RC2 để tái lập các kết quả đã công bố.

## Chạy ngay

Dùng Python từ 3.11. Bản demo chạy ngoại tuyến sau khi tải mã về, không cần khóa API. Nếu đã mở terminal tại thư mục chứa README, chỉ cần chạy dòng cuối. Trên Windows có thể dùng `py` thay cho `python3`.

```bash
git clone https://github.com/buianhtuhsgs-dev/can-ai-survive-course-registration-crc-arena.git crc-arena
cd crc-arena
python3 -m crc_arena demo
```

Mở `runs/demo/CRC_Replay.html`. Dùng phím ← và → để đi từng bước, hoặc kéo thanh thời gian. Muốn xem ngay thì tải [trận Repair gặp Hybrid](examples/CRC_Replay.html) hoặc [trận Rond gặp Planner](examples/Rond_vs_Planner.html) về và mở bằng trình duyệt.

**Điểm đáng xem nằm ở giây 9,856 trong trận Repair gặp Hybrid.** Lúc mở cổng có 2.780 cách ghép đủ lịch. Đến đây Hybrid lần đầu mất mọi cách ghép đủ nếu giữ nguyên những lớp đã đăng ký. Sau đó, cơ hội mở lại hai lần. Trận này được chọn vì dễ quan sát hiện tượng ấy.

Ω là số lịch có thể ghép ngay khi giữ nguyên các lớp đã có. Dấu ! cho biết một lớp chỉ còn đúng một chỗ mà lịch nào cũng cần. Một trăm lịch cùng phụ thuộc một chỗ có thể mất sạch sau đúng một giao dịch. Ω không dự báo xác suất lấy đủ môn. Các số này do trọng tài tính sau trận.

## Ai đáng được giao việc đăng ký hộ?

Trong 300 lượt cơ bản, cùng mức 300 mili giây cho mỗi quyết định, Hybrid thắng 225 lượt, hòa 18 và thua 57. Nếu điều quan trọng nhất là lấy đủ môn, kết quả đáng chú ý lại nằm ở cột cuối.

| Chiến lược | Thắng trực tiếp | Lấy đủ 9 môn |
|---|---:|---:|
| Hybrid | 225/300 | 263/300 |
| Repair | 57/300 | **277/300** |

Có 243 lượt cả hai bên cùng lấy đủ môn. Trong số đó Hybrid có lịch đẹp hơn tới 205 lần. Vì thế một bảng chỉ đếm thắng thua sẽ dễ khiến người đọc bỏ qua 14 lượt lấy đủ môn chênh lệch.

Chiến lược **Anchor** bắt nguồn từ cách ưu tiên ba môn khó đăng ký trước, rồi tối ưu phần còn lại. Nó là một trong mười thuật toán đối chứng. Khi gặp Hybrid ở nhóm cơ bản, Anchor lấy đủ môn 190/300 lượt. Bản mã hóa này chỉ mô phỏng một quy tắc chọn lớp, không đo năng lực của người nghĩ ra nó.

## Tự tổ chức một trận

```bash
python3 -m crc_arena duel anchor planner --groups outage rush --cases 2 --public-seed 42 --out runs/thu --audit
python3 -m crc_arena report runs/thu
python3 -m crc_arena verify runs/thu --diagnostics runs/thu/phan-tich.csv
python3 -m crc_arena replay runs/thu --board 0 --seat 0 --out runs/thu/tran.html
```

Mỗi đề đấu hai lượt đổi ghế. `--cases 2` là hai đề cho mỗi nhóm. Lệnh trên dùng hai nhóm, tổng cộng bốn đề và tám lượt. Dùng thư mục mới mỗi lần chạy.

- **Luyện tập** dùng seed công khai để mọi người chạy lại.
- **Thi kín** dùng `--seal` để tạo đề mới. Công bố mã cam kết trước, giữ kín thư mục đề và dùng `launch` sau khi chốt cấu hình. Tách máy chấm khỏi hệ thống dự thi.
- **Thời gian** mặc định tính cùng một chi phí cho hai thí sinh. Chế độ `--wall` tính thời gian chờ quyết định thực tế. Hai chế độ cần báo cáo riêng.
- **Đánh giá** dùng cả tỷ lệ đủ môn và điểm đối đầu. Khoảng ước lượng lấy mẫu lại theo đề, giữ hai ghế và mọi lần lặp cùng nhau.

## Độ tin cậy đến đâu?

Bản 2.0.0-rc.2 có 2.250 lượt trong nghiên cứu chính và 1.800 lượt [đối chiếu cả 10 thuật toán với cùng một đối thủ](docs/BASELINES.md). Tổng cộng là 4.050 lượt trên 315 đề mô phỏng khác nhau. Tớ đã cho hai phiên trợ lý AI mới lần lượt đối đầu Planner trên **một đề**. Cả hai lượt đều hòa, cùng đạt Q = 0,6725 và đủ chín môn. Đây là ví dụ vận hành qua cầu nối văn bản. Bộ kết nối API được kiểm thử bằng máy chủ giả lập cục bộ.

Đây là bản ứng viên benchmark. Chưa có giải chấm độc lập nhiều mô hình, bộ đề do bên khác giữ kín hoặc dữ liệu thực để xác nhận mức độ giống hành vi sinh viên. Bộ mô phỏng không truy cập cổng trường.

[Đặc tả và công thức](docs/PROTOCOL.md) · [Kết quả và phản biện](docs/RESULTS.md) · [Cách kết nối AI](docs/RUN.md) · [Quy trình công bố](docs/SUBMISSION.md) · [Nghiên cứu liên quan](docs/RELATED.md) · [English](README.md)
