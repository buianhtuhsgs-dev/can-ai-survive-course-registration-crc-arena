# CRC Arena 2.0-rc1

Đọc **CRC_Arena.html** để xem kết quả và giới hạn. Bộ chấm ngoại tuyến dùng Python 3.11+ và thư viện chuẩn. Mở terminal trong thư mục có contest.py. Trên Windows có thể thay python3 bằng py.

## Thử hai thuật toán

~~~bash
python3 -m unittest -v
python3 contest.py hybrid planner --cases 2 --public-seed 42 --out practice --audit
python3 report.py practice
python3 check.py practice
~~~

Mỗi lệnh thi cần đường dẫn đầu ra chưa tồn tại. --cases là số đề mỗi nhóm. Mặc định có sáu nhóm cơ bản. Bỏ --public-seed để sinh đề mới kín trong bộ nhớ. Bật --audit để ghi lại quan sát và hành động sau khi thi. Thư mục kết quả sau trận chứa seed thật, không sử dụng làm đề thi mù tiếp theo. --jobs chỉ dùng cho chế độ Fixed với hai chiến lược lập trình sẵn. Mặc định 300 ms tính cho mọi quyết định. Ví dụ kiểm tra riêng hai nhóm thay đổi cấu trúc với 1.200 ms mỗi lần quyết định:

~~~bash
python3 contest.py repair planner --groups compressed mixed --fixed 1200 --cases 5 --out stress
~~~

## Đấu hai mô hình qua máy chủ của người tổ chức

Chỉ định URL đầy đủ của máy chủ đã được phép dùng. Chuẩn giao tiếp quy định riêng trong model_client.py. POST JSON có model, messages, stream=false. Cần trả choices[0].message.content dạng chuỗi chứa đúng một đối tượng JSON hành động. Nếu có số đếm, trả usage.prompt_tokens và usage.completion_tokens. Hỗ trợ HTTPS hoặc HTTP cục bộ, không tự chuyển hướng. Không nạp tệp thực thi tùy ý từ thí sinh.

Ví dụ Bash minh họa cấu hình khi đã có hai máy chủ cục bộ, không kèm mô hình hoặc dịch vụ.

~~~bash
export CRC_A_URL='http://127.0.0.1:8001/v1/chat/completions'
export CRC_A_MODEL='model-a'
export CRC_B_URL='http://127.0.0.1:8002/v1/chat/completions'
export CRC_B_MODEL='model-b'
python3 contest.py model model --groups rush --cases 1 --out first_duel --audit
python3 check.py first_duel
~~~

Nếu máy chủ cần mã truy cập, nạp CRC_A_KEY và CRC_B_KEY riêng bằng cơ chế quản lý bí mật cục bộ. Không ghi mã truy cập vào tệp đề hoặc tham số dòng lệnh. Không dùng dữ liệu cá nhân. Khi chạy với endpoint ngoài, quan sát và lịch sử trong trận sẽ được gửi tới máy chủ đã chọn. Có thể phát sinh chi phí. Chỉ chạy một đề thăm dò trước. Một đề gồm hai lượt đổi ghế. Nếu mỗi thí sinh cần 12 hành động mỗi lượt thì hai bên cùng dùng khoảng 48 lần gọi mô hình mỗi đề, con số thực tế biến động. Không có hạn mức tiền tự động. Cấu hình hạn mức tại máy chủ trước khi chạy dài.

~~~bash
python3 contest.py model hybrid --groups rush --out versus_baseline --audit
python3 contest.py model model --groups scarce --cases 1 --repeats 2 --out repeated --audit
python3 contest.py model model --groups rush --cases 1 --wall --out measured --audit
~~~

Hãy thay nhãn model-a/model-b bằng định danh chính xác, ưu tiên bản mô hình cố định. Người tổ chức tự cố định tham số lấy mẫu, mức suy luận, cửa sổ ngữ cảnh, truy cập công cụ và ngân sách bên máy chủ. Hai bên có cùng hướng dẫn và luồng dữ liệu. Không đổi prompt hoặc tham số sau khi mở kết quả. Nếu máy chủ không hỗ trợ vai system hoặc định dạng trên, cần chuyển đổi ở dịch vụ do người tổ chức kiểm soát.

## Chạy lại và kiểm toán

~~~bash
python3 check.py --jobs 4
~~~

Lệnh này kiểm tra ba cặp đối chứng kèm theo, phát lại 1.200 lượt và hai lượt của phiên trực tiếp từ các hành động đã ghi. Chạy bằng Python bình thường, không dùng -O, giữ nguyên xuống dòng khi giải nén. Lần gốc dùng CPython 3.12.16. Bản kiểm tra dùng mã băm của tệp nguồn, nên sửa mã nguồn sẽ làm thay đổi kết quả kiểm tra. Tập đi kèm có một bản report.initial.txt để giữ khả năng đối chiếu phiên bản trước khi sửa ký tự phần trăm lúc in báo cáo. Mã chấm điểm không đổi.

Sử dụng report.py với thư mục một cặp để đọc điểm. Trường prompt_tokens và completion_tokens chỉ tính phản hồi có khai báo đủ số đếm. Nếu metered_calls nhỏ hơn calls thì chi phí token chưa đầy đủ. Số 0 ở phần token khi không có số đo không có nghĩa là miễn phí. Bộ chấm đánh dấu lượt hỏng kết nối bên ngoài bằng fault. Nếu có lỗi kết nối thì bảng đó không dùng để xếp hạng. JSON sai định dạng của mô hình vẫn bị tính là hành động lỗi, không thử lại. Hạn đọc mỗi yêu cầu HTTP 45 giây và ngưỡng chờ phản hồi của bộ điều phối 60 giây thực. Thuật toán phục vụ nhanh không được cố tình trì hoãn đối thủ bằng cách chiếm tài nguyên.

Để chạy giải đối chứng mới gồm hybrid, planner và repair trên cùng bộ đề, dùng lệnh sau. Kết quả sẽ không giống bảng đi kèm vì đề được sinh mới.

~~~bash
python3 duos.py another_pilot --cases 25 --jobs 4
~~~

Các tệp live.py, turn.py là cầu nối dùng cho phiên minh họa có bốn phiên trợ lý, không cần dùng cho hai endpoint thật. Nếu vận hành lại phải dùng thư mục mã mới chưa có gate/ và prompt_duel/, mở terminal tại chính thư mục đó, người điều hành cách ly bốn phiên và chỉ chuyển quan sát của từng người. Chạy python3 live.py. Lượt đầu K/N, lượt sau J/U. Một lượt lệnh có dạng python3 turn.py K rồi python3 turn.py K '{"op":"sync"}'. Hai người chờ luân phiên sự kiện. Khi nhận PENDING thì hỏi lại không gửi hành động. Hai lượt kết thúc mới xuất nhật ký. Không trao quyền đọc thư mục bộ chấm cho thí sinh.
