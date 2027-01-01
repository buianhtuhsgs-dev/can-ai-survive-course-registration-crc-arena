# Nếu cả lớp đều có AI, ai được học Giải tích 2?

*CRC Arena · Góc nhìn của tác giả · [English](PERSPECTIVE.md) · [Về dự án](../README.vi.md)*

> Trân trọng giới thiệu sản phẩm sau một buổi đăng ký học phần mệt mỏi.

Trước 8 giờ, tôi muốn có một ngày trống trong tuần, ít tiết đầu buổi sáng và được về nhà sớm.

Đến 8 giờ, tôi muốn được học.

Một lát sau, tôi muốn nhìn thấy cái CAPTCHA.

Trong lúc đợi, tôi tưởng tượng mình đang đứng ngoài một kho lương thực giữa trời đông. Bên trong, người ta ăn. Thỉnh thoảng tiếng nhai ngừng lại, lòng tôi khấp khởi. À, họ chỉ đang ngắm nghía xem nên ăn món nào tiếp.

Tôi khẽ vuốt ve thời gian, để nó bung ra vô vàn giả thuyết.

*Chắc họ nói chuyện là chính.*

*Chắc họ chỉ ăn vài món mình không thích.*

*Chắc vài phút nữa.*

Rồi tôi cũng vào được.

Tôi đăng ký đủ môn. Tôi ngừng nhai.

Tôi ngồi ngắm xem còn lớp nào đẹp hơn không.

Có lẽ bạn đang đứng ngoài sẽ muốn biết tôi đã làm gì để chuộc lỗi. Tôi đã viết một bộ mô phỏng để chuyện này có thể xảy ra hàng nghìn lần nữa.

## 1. Năm điểm vừa tăng nằm ở đâu?

Giả sử một mô hình làm đúng 80 câu trong một bài kiểm tra 100 câu. Phiên bản mới làm đúng cả 80 câu cũ và thêm năm câu khó nhất. Đó là một tiến bộ mà tôi muốn người làm benchmark đo được chính xác.

Giờ tôi mở điện thoại. Tôi nhờ nó đọc một email, lọc ra các lớp không trùng lịch, rồi soạn tin nhắn hỏi bạn xem có muốn đổi ca thực hành không. Nếu suốt học kỳ những việc tôi giao đều nằm trong phần cả hai phiên bản đã làm tốt như nhau, tôi sẽ phải nhìn vào đâu để nhận ra năm điểm vừa tăng ấy?

**Người ra đề có lý do để tìm những câu mà hai mô hình trả lời khác nhau. Còn tôi thì có việc gì, tôi hỏi việc ấy.**

Tôi nghĩ đây là một lý do khiến người dùng phổ thông đôi khi khó cảm nhận bước tiến rất thật ở những việc khó nhất mà AI làm được. Một đề thi tốt để phân hạng những mô hình mạnh nhất có thể chủ động dành nhiều chỗ cho những tình huống hiếm gặp trong một ngày bình thường của tôi. Càng nhiều mô hình cùng vượt qua những việc tôi thường giao, người ra đề càng có lý do để đi xa hơn những việc ấy.

Hai nhóm nghiên cứu đã dùng dữ liệu hội thoại theo hai cách rất khác nhau. Khi phân loại tin nhắn trên ChatGPT, [Chatterji và cộng sự (2025)](https://www.nber.org/papers/w34255) thấy ba nhóm phổ biến nhất là xin hướng dẫn thực tế, tìm thông tin và viết. Trong khi đó, nhóm làm [WildBench (Lin và cộng sự, 2024)](https://arxiv.org/abs/2406.04770) chọn 1.024 nhiệm vụ khó từ hơn một triệu cuộc trò chuyện thật. Cả hai đều bắt đầu từ người dùng thật. Một bên muốn biết người ta thường làm gì. Bên kia muốn tìm những yêu cầu đủ sức phân biệt các mô hình.

Chủ đề của một tin nhắn chưa cho ta biết độ khó của nó. Một email có thể chứa đúng một dòng ngoại lệ quyết định tôi có được miễn môn hay không. Và nếu một trong năm câu mới làm được chính là câu ấy, tôi có thể chỉ hỏi nó một lần trong đời mà vẫn thấy bản nâng cấp đáng tiền.

Vì thế, khi đọc một mức tăng điểm, tôi muốn biết **việc gì đã đổi kết quả, tôi gặp việc đó bao lâu một lần, và lần trước tôi đã phải trả giá bao nhiêu khi AI làm sai**. Ngay cả khi đáp án giữ nguyên, việc bớt ba lượt giải thích hay nhận được câu trả lời trước lúc đóng cổng cũng có giá trị. [Kapoor và cộng sự (2024)](https://arxiv.org/abs/2407.01502) đi đến một lo ngại gần với điều này từ phía người xây dựng ứng dụng. Nếu bảng xếp hạng chỉ thưởng độ chính xác, ta dễ bỏ qua chi phí để đạt được nó.

Có một cách kiểm tra phỏng đoán này. Lấy ngẫu nhiên các việc một nhóm người thực sự giao trong tháng, có sự đồng ý của họ. Cho hai phiên bản làm cùng từng việc, giấu tên và đảo thứ tự khi chấm. Ghi lại việc nào dùng được ngay, thời gian sửa và lỗi nào đủ nghiêm trọng để người dùng bỏ cuộc. Giữ riêng một bộ câu khó để đo biên năng lực. Nếu mô hình mới cũng giúp họ hoàn tất nhiều việc hơn hẳn, ít phải sửa hơn và họ thường xuyên nhận ra sự khác biệt khi chấm mù, phỏng đoán của tôi yếu đi, ít nhất với nhóm người ấy.

## 2. Hai đứa đều giải đúng. Một đứa được học.

Nếu tôi gửi cho AI một bảng thời khóa biểu và yêu cầu tìm một tổ hợp không trùng tiết, ta có một bài kiểm tra rất sạch. Có thể lưu bảng, cho nhiều mô hình cùng làm, rồi viết một chương trình kiểm tra từng đáp án. Đó là ưu điểm của nhiều bài kiểm tra đơn tác nhân. Ta dễ chuẩn hóa điều kiện thi và chấm lại từng lời giải. Khi một mô hình thất bại, ta còn có cơ hội xác định nó đọc nhầm tiết, quên điều kiện hay tính sai.

Độ khó của đề và số người được quyền hành động là hai chuyện khác nhau. Ta có thể viết một bài đơn tác nhân rất sát đời sống, cũng có thể bày ra một cuộc thi giữa hàng trăm AI mà chẳng người dùng nào thấy liên quan. Có một thay đổi nhỏ khiến chính bài xếp lịch này đáng để tôi thử theo cả hai cách.

Bây giờ cho phép nó bấm nút đăng ký hộ tôi.

Trong khi trợ lý của tôi đang kiểm tra điều kiện cuối cùng, trợ lý của bạn lấy chỗ cuối cùng. Hai đứa có thể đưa ra cùng một lời giải đúng trên cùng một ảnh chụp màn hình. Chỉ một đứa mang về được lớp học.

Ở ví dụ năm điểm, sự khác biệt giữa hai mô hình có thể chẳng đi vào ngày của tôi. Ở đây, **chỉ cần đổi trợ lý của bạn là ngày của tôi đã có thể khác đi**, dù tôi vẫn dùng đúng phiên bản hôm qua.

Trong bài giới thiệu [Melting Pot, Leibo và cộng sự (2021)](https://proceedings.mlr.press/v139/leibo21a.html), các tác giả viết rằng “one agent’s behavior constitutes (part of) another agent’s environment.” Tức là hành vi của một tác nhân tạo nên một phần môi trường của tác nhân khác. Lúc tôi ngồi cân nhắc xem có nên bỏ lớp thứ Năm hay không, tôi đã trở thành một phần của đề thi mà bạn bên ngoài phải giải.

Chữ *đa tác nhân* ở đây cũng bao gồm cả những lúc ta cần nhau. Tôi sẵn lòng đổi ca với bạn. Hai đứa cùng có lợi nếu đổi được. Nhưng nếu hệ thống bắt tôi trả chỗ trước rồi bạn mới được bấm lấy, sinh viên thứ ba có thể lấy mất nó. Chính cách cổng xử lý hai cú bấm quyết định liệu một thỏa thuận đôi bên cùng có lợi có thực hiện được hay không.

### Nếu đưa AI vào thi, ta nên nhìn lúc nào?

Tôi thích cách nhóm [MultiAgentBench (Zhu và cộng sự, 2025)](https://aclanthology.org/2025.acl-long.421/) chấm cả những mốc trung gian khi các tác nhân dùng mô hình ngôn ngữ hợp tác hoặc cạnh tranh. Áp vào vụ đổi lớp, tôi muốn phân biệt ba trường hợp. Hai trợ lý có tìm ra phương án cùng có lợi không? Chúng có thống nhất được với nhau không? Và khi cùng đồng ý, hệ thống có thực hiện được cuộc đổi chỗ không? Nếu chỉ biết kết quả cuối cùng là đổi thất bại, tôi chẳng biết nên sửa khả năng lập kế hoạch, cách hai bên giao tiếp hay chính nút đổi lớp. CRC hiện mới mô phỏng các lệnh trả và lấy chỗ riêng rẽ. Muốn kiểm tra hai bước đầu, ta phải cho các tác nhân một kênh trao đổi.

Một cách nhìn khác đến từ [Market-Bench (Zheng và cộng sự, 2026)](https://aclanthology.org/2026.acl-long.1853/). Các tác nhân đóng vai nhà bán lẻ, đấu giá mua hàng trong giới hạn ngân sách rồi định giá và bán lại. Trong mô phỏng với 20 tác nhân dùng mô hình ngôn ngữ, chỉ một nhóm nhỏ tăng vốn đều đặn, dù nhiều bên có điểm tương đồng ngữ nghĩa gần nhau. Tôi muốn mang cách theo dõi ấy về cổng trường. Bài thi có thể tiếp tục sau khi một AI vừa báo với chủ nhân rằng nó đã hoàn thành nhiệm vụ. Lúc ấy còn những ai đang đợi?

## 3. Một chỗ ngồi có thể giúp được mấy người?

Tôi cho rằng khi AI ngày càng giỏi và được giao quyền hành động nhiều hơn, cách các tác nhân tương tác sẽ có ảnh hưởng lớn đến việc phân bổ cơ hội trong xã hội. Tôi đi đến dự đoán ấy từ một giới hạn khá tầm thường.

Một ngày nào đó, trợ lý của mọi sinh viên đều có thể xếp lịch giỏi hơn tôi. Phòng thực hành vẫn chỉ có từng ấy kính hiển vi cho ca sáng. Và hai sinh viên giỏi xếp lịch như nhau vẫn có thể cùng muốn ca sáng vì hai lý do hoàn toàn khác nhau.

Tuy vậy, đếm kính hiển vi chưa đủ để biết bao nhiêu người sẽ được học. Giả sử còn một chỗ sáng, một chỗ chiều. An học được cả hai ca nhưng thích buổi sáng. Bình đi làm buổi chiều.

| Cách xếp | Ca sáng | Ca chiều | Số người học được |
|---|---|---|---:|
| An chọn trước, lấy ca mình thích | An | Trống | 1 |
| An đồng ý chuyển sang ca chiều | Bình | An | 2 |

Không cần mua thêm kính. Một thay đổi trong cách ghép người với chỗ đã giúp cả hai cùng học được. Đổi giả thiết một chút, nếu An cũng bận buổi chiều thì dù tính giỏi đến mấy ta cũng chỉ xếp được một người vào ca sáng. Muốn cả hai được học, ta phải thay đổi một điều kiện thật, chẳng hạn mở thêm ca.

Sự phân biệt ấy quan trọng khi nói về AI. Trong [*Generative AI at Work*, Brynjolfsson, Li và Raymond (2025)](https://doi.org/10.1093/qje/qjae044), việc triển khai trợ lý AI tại một doanh nghiệp với 5.172 nhân viên hỗ trợ khách hàng đi kèm mức tăng trung bình 15% số vấn đề giải quyết được mỗi giờ. Nhân viên ít kinh nghiệm hưởng lợi nhiều hơn. Khi kỹ năng và thời gian xử lý đang giới hạn năng suất, giúp mọi người làm tốt hơn có thể làm tăng lượng dịch vụ thật mà cả hệ thống cung cấp.

Còn khi một nhóm được hỗ trợ để tranh những cơ hội hữu hạn, ta có lý do để đi hỏi cả nhóm còn lại. Trong một thí nghiệm ngẫu nhiên tại 235 thị trường lao động địa phương ở Pháp, [Crépon và cộng sự (2013)](https://doi.org/10.1093/qje/qjt001) nhận thấy sau tám tháng, một phần lợi thế tìm được việc ổn định của nhóm được hỗ trợ dường như đến từ việc những người đủ điều kiện khác mất cơ hội. Thí nghiệm này nghiên cứu dịch vụ hỗ trợ tìm việc. Điều tôi mượn ở họ là cách chọn người cần quan sát.

**Nếu chỉ phỏng vấn những người đã vào được kho, ta sẽ viết được một bản báo cáo rất lạc quan về bữa sáng.**

## 4. Đổi thuật toán của một người, rồi điểm danh cả lớp

CRC Arena cho phép làm một việc mà sáng hôm ấy tôi rất muốn làm. Tua lại từ 8 giờ, giữ nguyên điều kiện ban đầu và thử một chiến lược khác.

Trong mô phỏng, 36 sinh viên cùng đăng ký chín môn. Hai vị trí dành cho các tác nhân dự thi, 34 vị trí còn lại chạy theo các quy tắc lập trình sẵn. Mỗi thí sinh chỉ thấy thông tin của mình và bản cập nhật chỗ trống gần nhất. Yêu cầu phải xếp hàng. Máy chủ có thể đã ghi nhận đăng ký trước khi mất kết nối. Một lớp thiếu sĩ số còn có thể bị hủy lúc đóng cổng. Tôi điểm danh sau bước hủy lớp ấy.

Tôi lấy lại bộ đề công khai từng dùng để so các thuật toán với cùng một đối thủ, Planner. Ở vị trí A, tôi lần lượt cho chạy hai chiến lược.

- **Anchor** gần với cách tôi làm sáng hôm ấy. Ba môn đầu danh sách ưu tiên lần lượt là Động vật không xương sống, Giải tích 2 và Hóa hữu cơ. Mỗi lượt, nó xét môn đầu tiên còn lớp đăng ký được, rồi chọn lớp hợp lịch nhất lúc đó.
- **Hybrid** xét các tổ hợp đủ chín môn, theo dõi chỗ trống thay đổi và cân nhắc cả chất lượng lịch khi quyết định giữ lớp nào trước.

Tôi giữ nguyên quy tắc của 35 người kia và cách tạo các biến cố ngẫu nhiên. Việc họ thật sự bấm vào đâu vẫn có thể thay đổi khi những chỗ trước mặt họ thay đổi. Đó chính là thứ tôi muốn quan sát.

### Vẫn là 15 người. Nhưng có còn là 15 người ấy?

Ở đề số 3 thuộc nhóm khan hiếm, A là sinh viên 00. A lấy đủ chín môn trong cả hai lần. Tổng số sinh viên đủ môn của cả lớp cũng y nguyên, **15 trên 36**. Nếu chỉ lưu hai con số đó, tôi đã đóng tệp ở đây.

| Sinh viên | A dùng Anchor | A dùng Hybrid |
|---|---|---|
| 09 | Thiếu Giải tích 2 | Đủ 9 môn |
| 32 | Thiếu Kỹ năng bổ trợ | Đủ 9 môn |
| 10 | Đủ 9 môn | Thiếu Hóa phân tích |
| 14 | Đủ 9 môn | Thiếu Kinh tế chính trị |

Mười ba người có mặt trong cả hai danh sách đủ môn. Bốn người đổi trạng thái. Các môn xuất hiện trong bốn dòng còn khác nhau. Sẽ rất dễ kể một câu chuyện rằng bạn 09 vừa giành chỗ của bạn 10. Bảng này không cho phép kể câu chuyện đó. Muốn tìm đường đi của từng chỗ, phải lần lại các giao dịch.

Thậm chí còn có một người mà cả hai danh sách đều bỏ quên. Bạn 01 thiếu bốn môn khi A dùng Anchor và chỉ thiếu hai môn khi A dùng Hybrid. Cột “đủ môn” ghi nhận bạn ấy hai lần bằng cùng một số 0.

### Ván này có gì đặc biệt?

Tôi chọn nó sau khi xem kết quả vì có thể kể lại bằng bốn dòng. Dưới đây là toàn bộ 90 đề, mỗi đề đổi ghế một lần, thành 180 cặp so sánh. Cả hai tác nhân dự thi đều chịu chi phí 300 mili giây mô phỏng cho mỗi quyết định.

| Lượt sinh viên đủ chín môn | A dùng Anchor | A dùng Hybrid | Chênh lệch |
|---|---:|---:|---:|
| Riêng A, trên 180 lượt | 121 | 163 | +42 |
| 35 người còn lại, trên 6.300 lượt | 2.629 | 2.618 | −11 |
| Cả lớp, trên 6.480 lượt | 2.750 | 2.781 | +31 |

Con số **−11** giấu gần hết diễn biến. Trong 6.300 lượt của những người còn lại, có 134 lượt từ thiếu thành đủ và 145 lượt từ đủ thành thiếu. Trong 126 trên 180 cặp so sánh, ít nhất một người khác đổi trạng thái. Có **38 cặp** mà tổng số người đủ môn giữ nguyên trong khi danh sách thay đổi.

Với A, tỷ lệ đủ môn tăng 23,3 điểm phần trăm, từ 67,2% lên 90,6%. Với cả lớp, chênh lệch trung bình là thêm 0,17 người đủ môn mỗi lượt, khoảng bootstrap 95% từ −0,03 đến +0,36. Dữ liệu này còn tương thích với cả mức giảm nhẹ lẫn mức tăng. Tôi có thể chỉ ra chính xác những ai đổi trạng thái trong mô phỏng và vẫn chưa biết chắc chiều thay đổi trung bình của cả lớp trên những đề mới.

Đây là phân tích thăm dò trên các thuật toán viết sẵn và những đề đã công khai. Hai lượt đổi ghế dùng chung đề. 6.480 lượt sinh viên không đại diện cho 6.480 người độc lập. Thí nghiệm này cũng chưa cho biết chuyện gì sẽ xảy ra nếu cả 36 người cùng chuyển sang Hybrid. Câu hỏi trong nhan đề vẫn còn mở.

## 5. Thắng cuộc, được việc và công bằng

Nếu chỉ nhìn vào cột chiến thắng, tôi có thể chọn nhầm trợ lý cho chính mình.

Trong một phép thử khác, Hybrid đấu trực tiếp với Repair trên 300 lượt. Hybrid thắng 225, hòa 18, thua 57. Nếu giao cho tôi một tờ phiếu để chọn trợ lý đăng ký hộ, tôi vẫn muốn nhìn thêm một dòng.

**Hybrid lấy đủ môn 263 lần. Repair lấy đủ môn 277 lần.**

Luật chấm luôn ưu tiên đủ môn trong từng trận. Nhưng có tới 243 trận cả hai cùng đủ. Trong số ấy, Hybrid thắng 205 lần nhờ xếp được lịch đẹp hơn. Như vậy, lợi thế làm đẹp lịch có rất nhiều dịp để biến thành điểm thắng. Còn tôi có thể sẵn sàng đi học tiết một suốt học kỳ để giảm nguy cơ thiếu một môn bắt buộc.

Đến đây đã có ba người với ba câu hỏi hợp lý. Người tổ chức giải muốn biết ai thắng. Tôi muốn biết mình có đủ môn. Người xếp lớp muốn biết có bao nhiêu sinh viên được học và ai thường xuyên phải chịu thiệt. Một bảng điểm có thể trả lời rất tốt câu đầu mà vẫn bỏ sót hai câu sau.

Ngay cả khi biết đủ tên những người phải đứng ngoài, ta vẫn còn phải tranh luận về công bằng. Nếu chỉ còn một chỗ, bạn học đúng tiến độ cần nó để theo kịp khóa. Bạn chậm tiến độ có thể cần nó để tốt nghiệp ngay kỳ này. Cho mỗi người một nửa cơ hội, ưu tiên người sắp tốt nghiệp và ưu tiên người đi đúng lộ trình là ba lựa chọn mang ba phán đoán khác nhau về điều đáng được bảo vệ. Bộ chấm hiện tại chẳng biết ai sắp tốt nghiệp.

## 6. Có nhất thiết phải thi bấm chuột không?

Một phản biện mà tôi rất thích đối với chính dự án này là nếu đã đủ công sức viết AI đi giành chỗ, sao không dành công ấy để thiết kế lại cổng đăng ký?

Ở Wharton, hệ thống [Course Match, Budish và cộng sự (2017), bảng 7](https://ericbudish.org/files/Course-Match-A-Large-Scale-Implementation_Article.pdf#page=20) cho sinh viên khai sở thích và dùng ngân sách giả định để phân bổ các tổ hợp môn trong giới hạn sức chứa. Tỷ lệ người trả lời khảo sát chấm mức 6 hoặc 7 trên 7 cho tính công bằng tăng từ 28% dưới cơ chế đấu giá cũ lên 65% với Course Match. Đây là khảo sát trước và sau khi thay cơ chế. Nó đo cảm nhận công bằng, đối chiếu với đấu giá, và không cho biết một trường khác sẽ thu được kết quả nào nếu thay cổng ai đến trước được phục vụ trước.

Tôi vẫn thấy ví dụ ấy rất đáng giá. Nó cho phép hỏi vì sao, ngay từ đầu, tốc độ gửi yêu cầu lại được trao quyền quyết định ai được học.

Trong bài quan điểm [*Agentic inequality*, Sharp và cộng sự (2026)](https://doi.org/10.1038/s42256-026-01318-5), các tác giả phân biệt ba nguồn chênh lệch khi con người ủy quyền cho AI. Ai tiếp cận được tác nhân, tác nhân của họ giỏi đến đâu và họ có thể huy động bao nhiêu tác nhân. Tôi nghĩ ngay đến một câu hỏi nhỏ hơn. Nếu trường chỉ nhận một bản nguyện vọng của mỗi người cho đến hết ngày, liệu việc có mười trợ lý cùng túc trực lúc 8 giờ còn đáng tiền đến thế không?

Cách thu nguyện vọng ấy vẫn có thể ưu ái người diễn đạt sở thích tốt, người hiểu luật hay người có thời gian thử nhiều phương án. Một lợi thế biến mất có thể để lộ một lợi thế khác. Đó cũng là lý do tôi muốn so cả luật chơi lẫn người chơi.

## 7. Bài thi tiếp theo tôi muốn được xem

Nếu có người muốn mở rộng CRC Arena, tôi muốn bắt đầu bằng ba thí nghiệm. Cả ba đều cần đề mới, khóa trước cách chấm và công bố cả những kết quả không thuận với dự đoán.

1. **Lần lượt đưa AI vào lớp.** Trên các bản sao của cùng một đề, chọn ngẫu nhiên 0, 9, 18, 27 rồi 36 người được dùng chiến lược mới. Giữ một quy tắc đối chứng cho số còn lại. Đo riêng lợi ích cho người chuyển, thay đổi ở người chưa chuyển và tổng số người đủ môn. Khi cả 36 cùng chuyển, so với lớp ban đầu. Nếu lợi thế cá nhân tan đi trong lúc tổng số người được học vẫn tăng, đó là một kết quả rất đáng mừng.
2. **Đổi luật trong khi giữ nguyên nhu cầu.** So hàng đợi hiện tại với bốc thăm thứ tự và phân bổ theo nguyện vọng. Dùng cùng sức chứa, cùng lịch bận và cùng sở thích riêng của từng sinh viên. Đo số lịch đủ môn, số chỗ bỏ trống và mức thiệt của nhóm ít lựa chọn nhất. Muốn làm được bước này, cần bổ sung hồ sơ cá nhân. Hai ghế dự thi hiện dùng chung trọng số sở thích trong mỗi đề.
3. **Theo cùng một sinh viên qua nhiều học kỳ.** Nếu hôm nay thiếu một môn tiên quyết, đến kỳ sau sinh viên có thể chưa được phép học môn tiếp theo. Đếm số kỳ phải chờ và xem người chờ lâu có lặp đi lặp lại hay không. Hai cơ chế có thể cùng để 10% sinh viên đứng ngoài mỗi kỳ. Tôi muốn biết có phải lúc nào cũng là 10% ấy.

Điều có thể khiến tôi đổi ý là nếu qua nhiều mức khan hiếm và nhiều luật phân bổ, kết quả của một tác nhân khi làm việc một mình đã dự đoán tốt cả kết quả cá nhân lẫn hệ quả với người khác. Khi đó, tôi sẽ rất vui được dùng bài kiểm tra rẻ hơn. Còn hiện tại, tôi muốn giữ cả một bản sao của thế giới trong đó người khác cũng được bấm nút.

Sáng hôm ấy, khi đứng ngoài, tôi đã tự hỏi vì sao những người bên trong ăn lâu thế.

Đến lượt mình, tôi hiểu ra rất nhanh.

Có lẽ một trong những người cảm nhận rõ nhất lần nâng cấp AI tiếp theo sẽ là một người chưa bao giờ dùng nó.

**Bạn ấy vừa mất chỗ vào tay tôi.**

---

### Ghi chú để chạy lại

Phần 4 dùng lại [bộ đối chiếu công khai](BASELINES.md), gồm 15 đề ở mỗi nhóm trong sáu nhóm Core, seed 271828. Đề minh họa có `board=3`, `seatA=0`, nhóm `scarce`, đánh số từ 0. [Mã phân tích](../tools/spillovers.py) đối chiếu điểm của cả hai thí sinh với bản ghi gốc và tính lại kết quả cho toàn bộ lớp. [Tệp số liệu](../examples/spillovers.json) lưu các cặp so sánh. Khoảng ước lượng dùng 4.000 lần lấy mẫu lại theo đề trong từng nhóm, giữ hai lượt đổi ghế cùng nhau. Khoảng này phản ánh biến thiên giữa các đề mô phỏng, chưa bao gồm sai số do chọn mô hình hành vi.

Phần 5 dùng [nghiên cứu riêng giữa Hybrid và Repair](RESULTS.md) trên 150 đề Core khác. [Quy tắc chấm](PROTOCOL.md) và [hướng dẫn thêm bài thi](../CONTRIBUTING.vi.md) đi kèm kho mã. Để kiểm tra lại phần 4, chạy từ thư mục gốc với Python 3.12.

```bash
python3 -m tools.spillovers --jobs 4 --check examples/spillovers.json
```
