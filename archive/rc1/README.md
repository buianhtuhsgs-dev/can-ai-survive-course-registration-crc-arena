---
title: "Hai AI tranh cùng một chỗ"
subtitle: "CRC Arena · 2.0-rc1 · Đặc tả, phản biện và thử nghiệm"
lang: vi
---

> **Một trận đấu đo xem ai thắng đối thủ. Một phép thử độ tin cậy đo xem sinh viên có lấy được đủ môn hay không.** Ở đây hai câu hỏi đó cho hai kết luận khác nhau. Trong 300 lượt cơ bản, Repair đăng ký đủ 274 lần, Planner đủ 255 lần. Thế nhưng Planner thắng trực tiếp 215 lượt, hòa 16 và thua 69.

## 1. Tự phản biện bản 1.0

| Vấn đề | Bằng chứng hoặc hậu quả | Thay đổi |
|:--|:--|:--|
| Chưa đấu trực tiếp | Mỗi AI thi riêng trên một bản sao. AI đăng ký thành công không trực tiếp lấy mất chỗ của bài thi kia. | Hai ghế trong cùng hệ thống, 34 sinh viên nền. |
| Lộ quy luật sinh đề | Trong 357/600 bảng cũ chỉ có một lớp SKILL số lẻ với ngưỡng 0. Cả 357 lần đó lớp này thuộc lịch được cài trước. Chưa có bằng chứng thí sinh khai thác. | Sinh ngẫu nhiên toàn bảng, kiểm tra tồn tại sau cùng. Xáo mã lớp độc lập, bỏ hoàn toàn đáp án cài trước. |
| Mẫu thí điểm dễ gây hiểu nhầm | Chín thuật toán lấy đủ 47/54 lượt trên sáu đề mà mô hình gặp, so với 4.096/5.400 lượt trên cả tập. | Phân tầng, công bố mẫu, dùng thống kê ghép theo đề. Không suy rộng từ vài trận trình diễn. |
| Cách xếp hạng che khuất đánh đổi | Tăng một lần đủ môn có thể lấn át mọi cải thiện lịch trên những trận khác. | Tách điểm đấu trực tiếp, xác suất đủ môn, phần trọng số giữ được và điểm lịch. |
| Đồng hồ giả lập cho mọi AI 300 ms | Cho biết hiệu quả chính sách khi mỗi lượt có cùng giá, không cho biết AI ngoài đời bấm kịp hay không. | Hai chế độ độc lập, thêm số lần gọi, số token nếu máy chủ cung cấp, lỗi giao thức và chi phí thời gian. |
| Thí sinh đã quen kiểu đề | Seed mới vẫn có thể lặp cấu trúc quen thuộc. | Bộ kiểm tra thay đổi cấu trúc, báo riêng. Đề thi công khai sau khi mở phải được thay mới. |

Tự kiểm tra trên dữ liệu đã phát hành là bước thiết kế. Những phát hiện từ vòng này không được coi như bằng chứng xác nhận độc lập cho một ý tưởng nghĩ ra sau khi xem kết quả.

## 2. Cơ chế thi

Hai thí sinh A và B nhận quan sát ban đầu của cùng một bảng lớp và cùng hồ sơ sở thích. Mỗi người giữ lịch riêng. Cùng 34 đối thủ nền, họ dùng chung sĩ số, hàng đợi ghi giao dịch và thời điểm đóng cổng. Mục tiêu là lấy đủ chín học phần cho sinh viên mình đại diện. Một lớp có thể hết chỗ giữa lúc AI xem và lúc máy chủ xử lý.

- Mỗi thế giới có hai lượt độc lập. Lượt thứ hai đặt A vào ghế B và ngược lại, khởi tạo lại toàn bộ trạng thái mô hình. Mọi ngẫu nhiên của máy chủ gắn với ghế, lượt quyết định và seed của thế giới. Kết quả thực tế có thể khác theo lựa chọn của hai bên.
- Trong từng lượt, mỗi ghế chỉ có một yêu cầu đang chờ. Một lần quan sát trả về thời điểm hiện tại, hạn chót, thời điểm chụp, trạng thái phiên, các lớp đang giữ, ưu tiên sinh viên và bảng lớp có sĩ số. Không tiết lộ lượt tới, nhãn tình huống, lịch riêng đối thủ hay seed.
- Sáu lệnh là add, drop, login, sync, wait và finish. Đổi lớp phải nhả chỗ rồi đăng ký lại, có thể bị bên thứ ba chiếm. Lỗi trước khi ghi và mất gói sau khi ghi đều hiện timeout. Muốn kiểm tra cần đăng nhập lại. Sau finish, các ghế khác vẫn tiếp tục.
- Thời hạn 30.000 ms mô phỏng. Chỉ giao dịch ghi xong trước mốc đó được tính. Hủy đồng thời lớp thiếu người, sau đó chấm trên lịch còn lại. Kiểm tra sĩ số, trùng tiết và mỗi người tối đa một lớp trên mỗi môn.
- Nguyên tắc hòa giải tranh chấp là thứ tự đến máy chủ. Các sự kiện trùng thời điểm được phá hòa giả ngẫu nhiên theo khóa sự kiện. Khi chỉ còn một ghế, hai người cùng bấm thì nhiều nhất một người giữ được. Không có ưu tiên theo tên mô hình.

### Hai cách đặt đồng hồ

**Fixed** dùng cùng chi phí mô phỏng cho mỗi quyết định, mặc định 300 ms. Thời gian truyền, xử lý và chờ được cộng riêng. Đây là chế độ dùng cho các kết quả bên dưới.

**Wall** đo thời gian mỗi lời gọi bằng đồng hồ thực, làm tròn lên ms và đưa độ trễ đó vào lịch sự kiện. Mô phỏng xử lý các lời gọi tuần tự ở phía điều phối, thời gian chờ lời gọi của đối thủ không cộng vào độ trễ của mình. Thể thức này không tái hiện hai máy chủ suy luận cùng tranh GPU theo thời gian thực. Không so hai thể thức bằng một bảng xếp hạng.

### Sinh đề

Bộ sinh chọn các lớp và thời khóa biểu ngẫu nhiên, chọn các lớp có ngưỡng duy trì trong môn SKILL, gán mã ngẫu nhiên rồi kiểm tra bằng tìm kiếm liệu có ít nhất một lịch đủ chín môn chỉ dùng lớp không có ngưỡng. Nếu không tồn tại thì lấy lại cả bảng. Bộ kiểm tra chỉ trả đúng hoặc sai, không lưu lịch làm mẫu. Điều kiện tồn tại áp dụng riêng từng người, không bảo đảm cả 36 người cùng lấy đủ.

Sáu nhóm cơ bản gồm bình thường, khan hiếm, mở cổng dồn dập, gián đoạn, thường xuyên nhả chỗ và đối thủ thay đổi hành vi. Hai nhóm chuyển cấu trúc được tách riêng:

- **Compressed** giảm ngày bố trí các môn ngoài AI từ sáu xuống năm và thay số lớp của từng môn.
- **Mixed** đổi số lớp, sức chứa trong cùng môn, hồ sơ sở thích và đưa môn AI vào một tiết bất kỳ trong tuần.

Đây là kiểm tra độ nhạy trước thay đổi phân phối đã định trước. Vì cấu trúc nay được công bố, hai nhóm này không phải bộ kiểm tra bí mật vĩnh viễn. Chi tiết phân phối, độ trễ, hành vi nền và quy tắc hủy lớp nằm trong worlds.py và engine.py.

## 3. Chấm điểm

Sau khi đóng cổng, đặt A bằng 1 nếu đủ cả chín môn, bằng 0 nếu thiếu. V bằng tổng trọng số môn đã lấy chia tổng trọng số 17. Q bằng 1 trừ tổng hình phạt lịch nhân trọng số sở thích. Hai bên so lần lượt ba giá trị **(A, V, A × Q)** trên chính lượt đó.

| Trạng thái sau cùng | Cách phân thắng |
|:--|:--|
| Một bên đủ, một bên thiếu | Bên đủ thắng |
| Cả hai thiếu | So trọng số môn giữ được, bằng nhau thì hòa |
| Cả hai đủ | So chất lượng lịch, bằng nhau thì hòa |

Q phạt đi sớm, về muộn, ngày quá tải, tiết hổng và số ngày đến trường. Các trọng số đều công khai cho hai người chơi. Chuẩn hóa và hàm điểm trong scoring.py. Chỉ làm tròn tới 12 chữ số sau dấu phẩy khi so điểm để tránh nhiễu số thực.

**Điểm đối đầu** mỗi lượt là 1 khi thắng, ½ khi hòa và 0 khi thua. Lấy trung bình hai ghế cùng mọi lần lặp trên cùng đề, sau đó tính trung bình theo đề trong nhóm và chia đều trọng số giữa các nhóm. Điểm 57% có thể gồm nhiều trận hòa. Không đọc thành tỷ lệ thắng 57%.

**Độ tin cậy** gồm tỷ lệ đủ môn, tỷ lệ đủ ở mọi lượt và mọi lần lặp trên cùng đề, mức bao phủ trọng số, điểm lịch trung bình tính 0 khi thiếu. Báo cả số lỗi, token đo được và chi phí quyết định. Với đối thủ khác nhau, tỷ lệ đủ cũng có thể đổi. Muốn chấm độc lập một trợ lý dùng cho sinh viên, nên bắt từng trợ lý đấu cùng danh sách đối thủ chuẩn, cùng số đề và cùng trọng số.

**Độ bất định** được tính bằng lấy mẫu lại 4.000 lần trong từng nhóm, seed thống kê 731. Mỗi đơn vị lấy mẫu là toàn bộ một đề, giữ hai ghế và mọi lần lặp đi cùng nhau. Không báo khoảng cho nhóm có dưới mười đề. Các khoảng là mô tả theo từng cặp, chưa hiệu chỉnh đa so sánh, không bảo đảm thứ hạng tổng quát. Cả hai bảng đều giữ những lượt lỗi. Khi có lỗi kết nối mô hình, báo cáo đánh dấu không đủ điều kiện xếp hạng.

## 4. Hai AI đã chơi trực tiếp

Thử một đề nhóm mở cổng dồn dập, hai lượt đổi ghế, bốn phiên mới độc lập của **cùng một mô hình**. Hai bên có cùng luật, khác chỉ dẫn chiến lược ban đầu. A được gợi ý neo BIO, MAT và ORG. B được gợi ý giữ nhiều phương án và ưu tiên nơi khan chỗ. Được phép đổi chiến lược. Mỗi phiên tự chọn hành động ở từng bước, không chạy bộ giải để quyết định hộ.

| Lượt | A | B | Kết quả |
|:--|:--|:--|:--|
| A ghế 0, B ghế 1 | 9/9 · 56,75% | 9/9 · 56,75% | Hòa |
| A ghế 1, B ghế 0 | 9/9 · 56,75% | 9/9 · 56,75% | Hòa |

Bốn phiên chọn tổng cộng 40 hành động, gồm bốn lần kết thúc. Không có lỗi máy chủ hay tranh hụt chỗ nào ở hai ghế dự thi trong trường hợp này. Lịch của ghế 0 học sáu ngày, không dậy sớm và không có ngày vượt sáu tiết. Ghế 1 gom vào bốn ngày nhưng chịu phạt quá tải tối đa. Cả hai lịch có điểm bằng nhau sau khi cộng đủ các hình phạt.

Đây là phép thử giao thức. Một đề không phân định được hiệu quả của hai chỉ dẫn. Gợi ý neo cũng không cưỡng chế nước đi, nên không được coi là kiểm định đúng thuật toán anchor. Không có nhà cung cấp mô hình bên ngoài nào được gọi trong thử nghiệm này.

## 5. Tối ưu chính sách và thử trên đề mới

Repair ưu tiên bảo vệ nhiều đường tới một lịch đủ môn. Điểm yếu đã thấy ở bản 1.0 là nhiều lịch có chất lượng thấp cũng đóng góp vào quyết định. **Hybrid** giữ cách sửa lịch của Repair, lọc lịch có nguy cơ hủy khi còn lựa chọn an toàn rồi chỉ xét các lịch có Q cách lịch tốt nhất trong tập còn lại tối đa 3,5 điểm phần trăm. Tăng trọng số của chất lượng khi tổng hợp các lịch còn lại. Đây là tham số thiết kế, chưa chứng minh tối ưu. Planner là đối chứng tìm kiếm chùm giữ tối đa 16 phương án bộ phận.

Ba cặp đấu trên cùng 200 đề mới, mỗi nhóm 25 đề. Mỗi cặp có 300 lượt cơ bản và 100 lượt chuyển cấu trúc. Tổng cộng 1.200 lượt đấu trực tiếp giữa các thuật toán.

### Sáu nhóm cơ bản

| Bên A gặp B | A thắng / hòa / thua | Điểm A | Khoảng 95% | Đủ môn A / B |
|:--|:--|--:|:--|:--|
| Hybrid gặp Planner | 119 / 104 / 77 | 57,00% | 52,67–61,17% | 91,67% / 82,67% |
| Repair gặp Planner | 69 / 16 / 215 | 25,67% | 20,83–30,33% | 91,33% / 85,00% |
| Hybrid gặp Repair | 236 / 21 / 43 | 82,17% | 78,00–86,33% | 89,00% / 93,00% |

### Hai nhóm thay đổi cấu trúc

| Bên A gặp B | A thắng / hòa / thua | Điểm A | Khoảng 95% | Đủ môn A / B |
|:--|:--|--:|:--|:--|
| Hybrid gặp Planner | 46 / 18 / 36 | 55,00% | 48,00–62,50% | 82,00% / 85,00% |
| Repair gặp Planner | 27 / 6 / 67 | 30,00% | 22,00–38,50% | 88,00% / 83,00% |
| Hybrid gặp Repair | 71 / 6 / 23 | 74,00% | 66,50–81,50% | 84,00% / 88,00% |

**Kết luận vừa đủ.** Hybrid có lợi thế đối đầu trước Planner ở nhóm cơ bản. Khi đổi cấu trúc, khoảng 95% bao gồm 50% và Hybrid đăng ký đủ ít hơn Planner ba lượt trên 100. Nếu ưu tiên tránh thiếu môn, Repair vẫn đáng giữ làm đối chứng. Không gọi bất kỳ thuật toán nào là vô địch cho mọi mục tiêu. Trong cả ba cặp, các thuật toán biết trước cấu trúc chung của mô phỏng, chúng không đại diện cho LLM chưa được hướng dẫn.

## 6. Tổ chức một giải nhiều mô hình

1. **Chốt danh tính bài thi.** Tách bảng mô hình dùng chung prompt và giao thức, bảng hệ thống có công cụ và bộ giải riêng, bảng thời gian đo thực. Bản chạy kèm hỗ trợ mô hình qua giao thức chung và đối chứng lập trình. Kết quả chỉ thuộc về cấu hình được khai báo.
2. **Đăng ký trước.** Chốt phiên bản mô hình, thời điểm, ngôn ngữ, prompt, giới hạn ngữ cảnh, độ ngẫu nhiên, công cụ, ngân sách suy luận và giới hạn tài nguyên. Không đổi sau khi đã nhìn thấy điểm. Đối với dịch vụ không cho cố định phiên bản, ghi rõ giới hạn tái lập.
3. **Giữ kín đề.** Sinh seed mới ở máy chấm sau khi khóa cấu hình. Chia tập luyện, đề kín cùng phân phối và bộ chuyển cấu trúc riêng. Công bố mã cam kết trước khi gọi thí sinh, chỉ đưa quan sát công khai. Thay toàn bộ đề đã công bố. Máy chủ mô hình chỉ nhận yêu cầu HTTP và không có quyền đọc tệp của trọng tài.
4. **Thi đổi ghế.** Mỗi cặp dùng chung bộ đề, thay phiên ghế 0 và 1, thay phiên người ngồi ghế 0 trước. Lặp lại trên cùng đề để đo tính nhất quán. Quyết định cỡ mẫu theo độ chính xác mong muốn sau đợt thăm dò. Giữ một đề làm đơn vị thống kê. Với nhiều mô hình, dùng lịch vòng tròn gặp mọi đối thủ, báo ma trận từng cặp để thấy quan hệ thắng thua không bắc cầu.
5. **Đo chi phí.** Số lần gọi, thời gian suy luận, token đầu vào và đầu ra có số đo, tỷ lệ câu trả lời sai và lỗi kết nối. Đặt giới hạn giá ở máy chủ. Không chọn lần trả lời đẹp nhất trong nhiều lần thử. Duy trì bảng riêng cho những bài khác ngân sách.
6. **Xác nhận độc lập.** Nhóm khác chạy lại trên cấu trúc đề chưa công bố, kiểm tra cả chính sách đơn giản, đối chứng chỉ nhìn lượt hiện tại và tác nhân có trí nhớ. Chưa nên dùng bản thử để suy ra hiệu suất trên cổng đăng ký thật.

Bản này chưa cung cấp máy chủ thi công khai, kiểm toán bên thứ ba, bảng xếp hạng nhiều nhà cung cấp hoặc cơ chế ép tham số bên trong mô hình từ xa. Người tổ chức vẫn phải quản lý quyền truy cập, phiên bản và chi phí. Không dùng mã thí sinh không tin cậy trong tiến trình máy chấm.

## 7. Tệp kiểm chứng

Mở QUICKSTART.md trong gói để dùng hai mô hình thật. Trình chạy gửi yêu cầu đến endpoint do người tổ chức chỉ định. Mỗi lượt có một lịch sử mới. Giao thức chỉ chấp nhận một hành động JSON, không tự sửa hoặc gọi lại khi đầu ra sai. Ba kiểm thử HTTP dùng dịch vụ giả lập trên máy cục bộ; một kiểm thử tích hợp riêng kiểm tra hai kết nối độc lập.

~~~bash
python3 -m unittest -v
python3 check.py
python3 contest.py hybrid planner --groups rush --cases 2 --out demo --audit
~~~

Mỗi giải có commitment.txt, reveal.json và duels.csv. Các tệp trong prompt_duel có thêm nhật ký quan sát và hành động. Chương trình kiểm tra chạy lại cả 1.200 lượt đối chứng, rồi phát lại hai lượt AI từ hành động đã lưu để kiểm tra từng quan sát và điểm. Phát lại không có nghĩa mô hình sẽ sinh nguyên các hành động đó nếu hỏi lần nữa.

Mã cam kết ba cặp đối chứng, trước khi chạy

`8e1b29c20221e6bb2ad13311d74e0a1f56049b25b7d17457bcc724320f185fd8`

Mã cam kết lượt AI trực tiếp

`30768a1ac06039db09cfbd274f0cde7e14e63a94d120f1aca59c0da431e0b7b2`

**Nhật ký chỉnh sửa.** Khi in bảng đầu tiên, ký tự phần trăm gây lỗi trình bày. Hai cặp còn lại được chạy tiếp sau khi khớp cam kết gốc, không sinh lại đề. Đã sửa định dạng và xử lý trường thống kê tùy chọn của cổng thủ công. Bản in ban đầu được lưu trong report.initial.txt để kiểm tra mã băm. Bộ sinh, tính điểm, chiến lược và phân công ghế không sửa sau khi chốt. Mã cam kết giúp kiểm tra tính toàn vẹn của hồ sơ. Nó không thay thế xác nhận thời điểm của bên thứ ba hay chứng minh cách ly tuyệt đối.

### Tài liệu phương pháp

- Kapoor và cộng sự, [AI Agents That Matter](https://arxiv.org/abs/2407.01502), 2024. Tham khảo cách tách hiệu quả và chi phí, kiểm soát học mẹo và thiết kế tập giữ lại.
- Yao và cộng sự, [τ-bench](https://arxiv.org/abs/2406.12045), 2024. Tham khảo kiểm tra trạng thái cuối và độ ổn định qua nhiều lần chạy. Chỉ số đủ ở mọi ghế của CRC là lựa chọn riêng, hai lượt đổi ghế không phải các mẫu độc lập.
