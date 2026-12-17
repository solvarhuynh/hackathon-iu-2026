# Dời mảnh và xếp lại trên khổ vải thật

## Kết quả trên 200 tấm công khai

Ngày 17/12/2026, chạy Cân bằng, khe 1 mm, bốn tiến trình trên Apple M1. So với [lịch xếp hạng 15 giây](../models/benchmarks/ranked.csv) ở 3.801 bộ, 82,1995% và WA 320,4089 m². Mỗi lịch mới giải từ dữ liệu hình học gốc. Chọn cấu hình trên 48 tệp đầu của [holdout.csv](../models/benchmarks/holdout.csv), chốt mã rồi chạy 152 tệp còn lại. Cả hai nhóm đều đã dùng để so phiên bản. Chưa có điểm trên tập ẩn.

| Giới hạn | Nhóm | Bộ trước → sau | Tăng / giữ / giảm | Dùng vải | WA (m²) | TB / trung vị / p95 / tối đa (giây) |
|---|---|---:|---:|---:|---:|---:|
| 15 s | 48 đầu | 937 → 941 | 4 / 44 / 0 | 83,0795% | 73,0964 | 10,435 / 10,507 / 14,856 / 14,857 |
| 15 s | 152 sau | 2.864 → 2.876 | 14 / 136 / 2 | 82,3539% | 241,3984 | 11,460 / 12,051 / 14,858 / 14,894 |
| 15 s | **200 tấm** | 3.801 → 3.817 | 18 / 180 / 2 | 82,5281% | 314,4948 | 11,214 / 11,379 / 14,857 / 14,894 |
| 45 s | 48 đầu | 937 → 941 | 4 / 44 / 0 | 83,0795% | 73,0964 | 14,540 / 11,563 / 37,978 / 39,793 |
| 45 s | 152 sau | 2.864 → 2.889 | 25 / 127 / 0 | 82,7884% | 235,4543 | 15,892 / 13,579 / 32,836 / 44,861 |
| 45 s | **200 tấm** | 3.801 → 3.830 | 29 / 171 / 0 | 82,8583% | 308,5507 | 15,567 / 13,181 / 33,106 / 44,861 |
| 90 s | 48 đầu | 937 → 943 | 6 / 42 / 0 | 83,2693% | 72,2766 | 22,092 / 15,739 / 67,585 / 83,767 |
| 90 s | 152 sau | 2.864 → 2.895 | 31 / 121 / 0 | 82,9218% | 233,6299 | 22,262 / 17,311 / 52,561 / 86,665 |
| 90 s | **200 tấm** | 3.801 → 3.838 | 37 / 163 / 0 | 83,0052% | 305,9066 | 22,221 / 17,192 / 58,747 / 86,665 |

### [Giới hạn 15 giây](../models/benchmarks/relocate-15.csv)

Dùng cùng ngân sách với bản đối chứng, giảm WA **5,914094 m²** và tăng **0,3286 điểm phần trăm**. Cả 200 JSON hợp lệ, không có đề xuất sai hình học bị từ chối. NumPy kiểm tra độc lập 20.783 mảnh ở nhóm đầu và 67.578 ở nhóm sau, tổng 88.361. Khe nhỏ nhất 1,010000 mm. Số tấm đạt ít nhất 85% tăng từ 34 lên 42.

Lịch đầu tiên trên 48 tệp đạt 940 bộ. `set_000640` mất một bộ khi lượt mới dùng hết thời gian dành cho tìm kiếm bốn nhánh. Đưa bốn nhánh lên trước giúp giữ được bộ này. Với lịch đã chốt, lượt 32 chạy ngay sau bốn nhánh, tối đa 9,5 giây. Nếu các mảnh dưới 5.000 mm² chiếm trên 8% diện tích bộ thì dùng mức dịch 0,4 mm, còn lại dùng 1,2 mm.

Lượt 32 trực tiếp thêm 29 bộ so với thời điểm nó bắt đầu. Trong đó có 12 bộ mà lịch cũ đã tìm thấy ở các lượt khác. So kết quả cuối cùng giữa hai lần chạy, 17 tệp tăng nhờ lượt 32 và một tệp tăng từ trước lượt này (`set_000020`). Tổng diện tích tăng là 6,426739 m². Hai tệp giảm một bộ là `set_000429` (27 xuống 26) và `set_000335` (34 xuống 33), mất 0,512645 m². Bên trong mỗi lần chạy, số bộ của phương án được giữ không bao giờ giảm.

### [Giới hạn 45 giây](../models/benchmarks/relocate-45.csv)

Khi đặt Cân bằng từ 30 giây trở lên, chạy lịch xếp hạng và các lượt sửa trước. Sau đó thử cả hai mức dịch theo thứ tự 0,4 rồi 1,2 mm, mỗi mức tối đa 14 giây trong thời gian còn lại. Nếu lần đầu thành công thì tăng mục tiêu thêm một bộ ở lần sau. Không thể quy toàn bộ chênh lệch với lịch 15 giây cho riêng thuật toán vì thời gian và thứ tự thử cùng thay đổi.

Cả 200 kết quả hợp lệ, 0 đề xuất sai bị từ chối. NumPy đã kiểm tra 20.783 và 67.903 mảnh, tổng **88.686**, khe nhỏ nhất 1,010000 mm. Số tấm đạt từ 85% tăng từ 34 lên 49. Có một tấm đạt 90%.

So với mốc 3.801 bộ, tiết kiệm **11,858230 m²**. Riêng hai lượt dời mảnh tăng từ 3.802 lên 3.830 bộ, giảm WA 11,646444 m². Phần còn lại do `set_000020` đã tăng một bộ trước hai lượt này. So với bản dời mảnh 15 giây, lịch 45 giây tăng 13 tệp, giữ 187, không tệp nào giảm. Lấy lại hai bộ của `set_000429` và `set_000335`, thêm 11 bộ ở tệp khác, tiết kiệm tổng cộng 5,944137 m². Chỉ `set_000247` dùng trên 44,8 giây. Tăng riêng trần thời gian sẽ không tạo thêm cách xếp khi lịch đã chạy hết.

### [Giới hạn 90 giây, Cân bằng](../models/benchmarks/relocate-90.csv)

**3.838 bộ, 83,0052%, giảm 14,502310 m² so với bản xếp hạng.** Trong 37 tấm tăng có 31 tấm thuộc nhóm 152 tấm sau. Lượt 32 trực tiếp tăng 36 bộ, tiết kiệm 14,290523 m². Một bộ còn lại đến từ các lượt trước đó trên `set_000020`. Trước các lượt đổi độ rộng dải, số bộ trùng bản 45 giây ở cả 200 tệp. Các dải bổ sung đem lại **8 bộ, tương đương 2,644079 m²**, gồm 0,819762 m² trên 48 tệp đầu và 1,824317 m² trên 152 tệp còn lại. Riêng thời gian dành cho các dải này trung bình 7,475 giây, trung vị 4,021 giây. Dải 3,15 mm đóng góp 4 bộ, dải 4,25 mm thêm 2 bộ, hai dải còn lại mỗi dải thêm 1 bộ.

Tất cả JSON hợp lệ. NumPy kiểm tra độc lập 20.822 và 68.039 mảnh, tổng **88.861 mảnh**, khe nhỏ nhất 1,010000 mm. Có 56 tấm đạt từ 85% và một tấm đạt 90%. Lượng vải đã dùng chỉ cao hơn mức cần để đạt trung bình 83% khoảng 0,0934 m² trên tổng 1.800 m². Chênh lệch một bộ hoặc thay đổi tải máy có thể làm tỷ lệ xuống dưới 83% trong lần chạy khác.

**Còn thiếu 35,906575 m² để đạt 85%.** Tổng WA cần giảm còn 270 m². Nếu mọi cơ hội tới cận trên trong [bảng đánh giá](../models/benchmarks/evaluation.csv) đều xếp được, sắp các bộ còn thiếu theo diện tích giảm dần cho cận ít nhất 44 bộ mới. Sắp tổng diện tích còn có thể tăng trên từng tệp cho cận riêng ít nhất 22 tệp. Nếu mỗi tệp chỉ tăng một bộ thì cần cải thiện ít nhất 47 tệp. Đây là các cận riêng theo diện tích.

### Tấm có thêm 39 mảnh

![So sánh lịch 15 và 45 giây trên tấm set_000512](so-sanh-512.svg)

Với `set_000512`, bản 15 giây xếp 7 bộ, còn một vùng trống ở đuôi. Ở lịch 45 giây, các dải hẹp màu tím chuyển một phần vào giữa tấm. Các mảnh lớn thay đổi tư thế và cả 312 mảnh của 8 bộ cùng nằm gọn trong khổ thật. Tỷ lệ trên tấm tăng từ 74,96% lên 85,67%. Thời gian đo 13,4875 giây, khe nhỏ nhất 1,017981 mm. Phần tăng đến từ việc đổi cách dựng và lịch thử. Cả hai lần đều dùng dưới 15 giây.

### Tấm có thêm 22 mảnh

![Hai sơ đồ trước và sau khi dời mảnh ở set_000628](so-sanh-628.svg)

Trên `set_000628`, bản trước đã xếp 10 bộ. Giữ nguyên 220 mảnh đó thì khó tìm được chỗ cho 22 mảnh mới. Lượt 32 dựng lại cả tấm với 242 mảnh. Các mảnh màu xanh ngọc chuyển từ hai dãy đứng và một nhóm nằm ngang sang các hàng nằm ngang xen kẽ. Một số mảnh nhỏ được chuyển vào hốc ở nhiều nơi. Lần đo 15 giây đạt 11 bộ trong 5,7561 giây, giảm WA 0,667657 m², khe nhỏ nhất 1,015549 mm. Hình dùng cùng tỷ lệ, màu theo mã và tọa độ sau kiểm tra. Nét viền chỉ để phân biệt chi tiết. Tỷ lệ 81,60% là của riêng tấm này.

## Vì sao cần thay đổi cách dựng

Ở [phép đối chứng trước](XEP-HANG-NEN.md), chỉ 8 trong 674 bố cục ở 200 mục tiêu có thể nén thành công. Hai cách xếp hạng đều tìm đủ 7 tệp có nghiệm sau tối đa ba lượt. Chọn thứ tự khác trong cùng nhóm ứng viên ít có khả năng cải thiện thêm.

Xếp thêm một bộ làm giảm WA đúng bằng diện tích A của bộ đó. Với mốc [3.801 bộ](../models/benchmarks/ranked.csv), WA 320,408884 m², để đạt trung bình 85% cần giảm 50,408884 m². Có thể ước lượng độ khó bằng cách đếm số bộ theo diện tích. Giả sử nâng số bộ mỗi tấm đến `max(n, floor(t × 9.000.000 / A))`, kể cả khi hình học không cho phép. Giữ nguyên các tấm đã vượt t.

| Mức t ở mỗi tấm | Số tệp tăng | Số bộ thêm | Giảm WA theo giả định (m²) |
|---|---:|---:|---:|
| 85% | 29 | 30 | 12,72 |
| 86% | 67 | 69 | 29,04 |
| 87% | 92 | 98 | 39,92 |
| 88% | 126 | 142 | 58,25 |

Ngay cả kịch bản 87% ở bảng này cũng thiếu hơn 10 m². Muốn trung bình đạt 85%, một số tệp phải được cải thiện vượt 87%. Các mức trên chỉ là kịch bản đếm bộ, chưa có tọa độ chứng minh.

### Những tấm nào còn khó xếp thêm bộ

Tính mức tận dụng cần thiết để thêm trọn một bộ từ số bộ n ở bản 3.801. Phân nhóm theo `(n + 1) × A / 9.000.000` rồi đối chiếu với kết quả 90 giây. Tính cả các tấm có mục tiêu cao hơn cận hình học của chúng.

| Mức cần cho bộ kế tiếp | Số tấm | Tấm đã tăng | WA giảm (m²) |
|---|---:|---:|---:|
| Đến 85% | 29 | 14 | 6,0939 |
| Trên 85% đến 86% | 38 | 13 | 4,6881 |
| Trên 86% đến 87% | 25 | 1 | 0,2683 |
| Trên 87% đến 88% | 34 | 8 | 3,1787 |
| Trên 88% đến 90% | 41 | 1 | 0,2733 |
| Trên 90% | 33 | 0 | 0,0000 |

Trong 67 tấm chỉ cần tới 86% để có bộ kế tiếp, 27 tấm đã tăng. Trong 133 tấm đòi hỏi cao hơn, chỉ 10 tấm tăng. Nếu bắt đầu từ 3.838 bộ và giả sử tận dụng được mọi cơ hội thêm bộ đến mức 87% trên từng tấm, tổng diện tích tăng tối đa theo kịch bản đó là 28,8716 m², đưa trung bình lên 84,6092%. Muốn đạt trung bình 85% phải tìm được những cách xếp mới vượt 87% trên một số tấm. Việc đổi thứ tự thử ở các tấm có mật độ mục tiêu thấp chỉ giải quyết được một phần.

## Phương pháp

[Chế độ 32](../engine/relocate.hpp) dùng lại cách giải bài toán khả thi và các tiếp xúc của [bộ nén](../engine/compact.hpp). Nhóm tham khảo [tìm kiếm lặp kết hợp tối ưu phi tuyến](https://www.sciencedirect.com/science/article/pii/S1572528609000218), [Sparrow](https://arxiv.org/abs/2509.13329) và cách dùng hình đại diện trong [jagua-rs](https://arxiv.org/abs/2508.08341). Việc tạo ứng viên, dựng bản đồ và tối ưu dưới đây chạy bằng C++17 trong SeamNest. Không gọi dịch vụ hay trình giải ngoài.

1. **Tìm cách xếp cả tấm.** Đặt mục tiêu n + 1 dựa trên phương án tốt nhất vừa được kiểm tra. Dùng giao tuyến qua giữa mỗi dải để đề xuất vị trí. Thử dải 2,4 mm trước. Giữ tối đa 5 nhánh. Thử hai mức dịch biên của hình đại diện là 0,4 và 1,2 mm, giảm theo kích thước của mảnh nhỏ. Chỉ mô hình tìm kiếm được phép có giao nhau. Khi kiểm tra, áp dụng phép xoay và tịnh tiến lên các đỉnh gốc.
2. **Đo chỗ kẹt.** Trên hình thật, tìm điểm gần nhất trên các cạnh lân cận cho từng đỉnh, kết hợp khoảng cách đến mép tấm. Lưu độ dốc và nghịch đảo bình phương chiều dài cạnh cho đến khi mảnh đổi tư thế. Tối thiểu hóa tổng bình phương phần thiếu khe bằng L-BFGS. Cho phép tịnh tiến và xoay. Sau bước nhỏ, thử dịch tiếp theo cùng hướng rồi tính lại tiếp xúc. Giữ trạng thái có tổng vi phạm thấp nhất trên đúng kích thước tấm.
3. **Tìm vị trí ở xa.** Chọn các bản sao gây thiếu khe nhiều nhất. Quét vùng bị chiếm trên lưới cách 5 mm, rồi quét xuôi và ngược để xấp xỉ khoảng cách tới vùng bị chiếm hoặc mép. Dùng các cực đại làm tâm thử. Đại diện mỗi mảnh bằng tối đa 16 đĩa nội tiếp. Thử 24 hướng cho mỗi tâm rồi tinh chỉnh vị trí và góc liên tục. So điểm theo khả năng giải tỏa tiếp xúc và mức vừa vặn. Tạm bỏ qua mảnh vừa thử trong 5 lượt chọn tiếp theo.
4. **Dịch cả nhóm.** Khi việc chuyển mảnh không cải thiện đủ, lấy một mảnh với xác suất theo tổng bình phương vi phạm, dịch và xoay các mảnh xung quanh trong bán kính 450 mm, sau đó tối ưu lại. Chỉ thay trạng thái tìm kiếm khi mức vi phạm giảm. Giới hạn số vòng, số vòng không tiến triển và thời gian.
5. **Chứng nhận kết quả.** Dùng lại phép đo hình học trên các cạnh gốc và kiểm tra cắt nhau. Sau đó Python kiểm tra mã, số lượng, thứ tự đỉnh, hình dạng, khe và mép. Phương án mới phải tăng trọn bộ. Thất bại, hết giờ hoặc dừng sớm đều giữ nghiệm hợp lệ đã có. Đo trên tệp công khai còn ghi và đọc lại JSON, sau đó kiểm tra độc lập bằng NumPy.

Bản đồ chỉ gợi ý vị trí và có thể bỏ sót khe. Bộ nén dùng mục tiêu khoảng cách `2R + 0,025` mm, với `2R = khe yêu cầu + 0,01`, chừa mép trong 0,035 mm và yêu cầu vi phạm tối đa dưới 0,02 mm trước kiểm tra cuối. Cờ mới chỉ áp dụng khi mô hình khởi tạo nhận đầu vào đa giác đúng miền IU, khe 1 mm, không có mảnh khóa. Lượt 32 bỏ qua mục tiêu trên 1.800 mảnh. Bảng chỉ đo chế độ Cân bằng. Chế độ Chuyên sâu có thứ tự thử khác. Các đầu vào khác dùng lịch hiện có. Không đổi chế độ Nhanh hoặc Demo IU.

## Những cách đã thử trên 48 mẫu đầu

**Thử riêng từng cơ chế.** Với mỗi tệp trong 48 tệp đầu, lấy số bộ ở bản xếp hạng cũ cộng một làm mục tiêu cố định. Đây là phép thử khả năng dựng đủ bộ ở một mật độ cho trước, tách khỏi lịch giải từ đầu. Không đưa tọa độ cũ vào. [Dữ liệu chi tiết từng lượt](../models/benchmarks/relocate-probes-48.csv) ghi thời gian, cờ dừng khi hết giờ và diện tích tiết kiệm theo mm². Mọi thành công phải qua cả hai cách kiểm tra sau khi ghi và đọc lại JSON.

| Mã | Cách thử | Hạn (s) | Bộ tăng | Giảm WA (m²) | Hết giờ | Ba số cuối của tệp tăng |
|---|---|---:|---:|---:|---:|---|
| `field0` | Nén trực tiếp trên biên gốc | 4 | 0 | 0,000000 | 0 | Không có |
| `soft1` | Biên thử 0,4 mm | 5 | 0 | 0,000000 | 0 | Không có |
| `soft3` | Biên thử 1,2 mm | 5 | 0 | 0,000000 | 0 | Không có |
| `soft11` | Thêm hướng cạnh dài nhất | 5 | 0 | 0,000000 | 0 | Không có |
| `soft21` | Thêm hai góc lệch 0,065 radian | 5 | 0 | 0,000000 | 0 | Không có |
| `paired2` | Ghép cặp xoay 180°, chọn độ lệch | 10 | 0 | 0,000000 | 0 | Không có |
| `paired3` | Ghép cặp, thêm góc nghiêng từ −8° đến 8° | 10 | 0 | 0,000000 | 0 | Không có |
| `chain2` | Dời liên tiếp 2 đến 5 mảnh, tạm chấp nhận phương án xấu hơn | 10 | 3 | 1,085130 | 6 | 589, 805, 061 |
| `mix6` | Sáu cách dựng và đổi thứ tự mảnh | 12 | 1 | 0,536713 | 5 | 061 |
| `f2` | Dời từng mảnh, mức cố định 0,4 mm | 5 | 2 | 0,799291 | 25 | 589, 061 |
| `swaps` | Đổi chỗ hai mảnh gần bằng nhau | 9 | 2 | 0,799291 | 15 | 589, 061 |
| `pulse` | Tăng khe tạm thời theo vùng rồi trả về khe thật | 9 | 2 | 0,822551 | 13 | 805, 061 |
| `adapt` | Chọn mức theo diện tích mảnh nhỏ, dời mảnh và dịch nhóm | 10 | 4 | 1,357574 | 0 | 709, 589, 805, 061 |

Các mức thời gian khác nhau nên bảng này chỉ cho biết những tệp mà từng cách đã giải được trong lần thử đó. Không cộng số bộ giữa các dòng. Các lượt hết giờ tính là không tìm thấy bộ mới. Khi phần dựng đã bị dừng, tổng thời gian vẫn có thể cao hơn hạn một chút do khởi động và thu hồi tiến trình. Các bản thử được đo trong thư mục riêng. Chỉ thuật toán đã chốt được ghép vào luồng giải chính qua cờ tùy chọn.

Ở các lượt ghép cặp, tính khoảng dịch dọc nhỏ nhất để ghép một mảnh với bản sao xoay 180°. Tính thêm khoảng cách sang cặp kế tiếp, thử nhiều mức lệch ngang và tính chi phí của phần chiều cao tăng thêm. Bản cho phép nghiêng xét thêm các góc cách nhau 1°. Chỉ kiểm tra các bố cục có dùng cặp. Ở lượt dời liên tiếp, tính lại bản đồ sau từng lần di chuyển để mảnh sau có thể dùng chỗ mảnh trước vừa rời. Tạm giữ một số bước làm tăng vi phạm rồi quay lại trạng thái tốt nhất sau mỗi chuỗi không tiến triển.

Không cách ghép cặp nào tìm thêm bộ trên 48 tệp. Các mẫu tăng khi đổi chỗ, tăng khe tạm hoặc dời liên tiếp đều thuộc bốn mẫu mà cách tự chọn mức dịch đã giải được. Giữ cách tự chọn làm lượt tìm kiếm ngắn.

### Thay độ rộng dải sau lịch 45 giây

Thử sáu độ rộng dải độc lập trên 48 mẫu đầu. Mỗi lần yêu cầu thêm một bộ so với lịch 45 giây, giữ năm nhánh và giới hạn 12 giây, cùng quy tắc chọn mức dịch theo tỷ lệ mảnh nhỏ. Dải thay đổi cách lấy mẫu khi dựng. Khe thật vẫn là 1 mm. Mọi tệp có thêm bộ đều được đọc lại và kiểm tra bằng NumPy.

| Dải yêu cầu (mm) | Hết giờ | Tệp tăng | Bộ | WA giảm (m²) | Thời gian trên tệp tăng (s) |
|---|---:|---|---:|---:|---:|
| 1,85 | 1 | Không có | 0 | 0 | |
| 2,10 | 0 | `set_000540` | 12 → 13 | 0,585715 | 3,0025 |
| 2,75 | 0 | Không có | 0 | 0 | |
| 3,15 | 1 | `set_000395` | 32 → 33 | 0,234047 | 0,9873 |
| 3,65 | 1 | `set_000540` | 12 → 13 | 0,585715 | 5,0076 |
| 4,25 | 3 | `set_000395` | 32 → 33 | 0,234047 | 5,4692 |

Các dải 3,15 và 2,10 mm tìm được cả hai mẫu nhanh hơn nên ứng dụng ưu tiên hai dải này khi đặt thời gian từ 60 giây trong chế độ Cân bằng. Từ 90 giây, thử thêm dải 3,65 và 4,25 mm. Mỗi lượt sau dùng số bộ vừa kiểm tra cộng một làm mục tiêu. Mỗi mẫu chỉ được tính theo kết quả cuối cùng. Các lượt chạy thật luôn bắt đầu từ tệp hình học.

### Thử trên trình giải ngoài

Đo riêng [Sparrow v0.3.0](https://github.com/JeroenGar/sparrow/tree/c5e64b3b7a0e102de851f44c1f8dd2520a30633b) và [jagua-rs 1.0.0](https://github.com/JeroenGar/jagua-rs/tree/v1.0.0). Trong 48 tệp đầu, chọn trước 5 tệp có mật độ mục tiêu `(n + 1) A / (L × W)` nhỏ nhất theo số bộ của bản xếp hạng. Bắt đầu từ các đa giác gốc, không có sơ đồ khởi tạo. Mỗi lượt cho phép xoay liên tục, cấm lật, dùng một luồng phân tách, hạt giống 731, hạn tối ưu 45 giây. Chạy tối đa bốn tệp đồng thời.

Sparrow giải bài toán chiều dài biến đổi. Để tôn trọng khoảng cách 1 mm, đặt `min_item_separation` bằng 1,01 mm. Thư viện dành nửa khe ở hai biên nên chiều cao khai báo là 1.501,01 mm. Sau khi xoay và dịch từng đa giác gốc theo nghiệm, trừ cùng một tọa độ gốc cho mọi mảnh để bỏ lề ngoài. Kiểm tra trên **đúng 6.000 × 1.500 mm**. Không co, kéo, lật hoặc loại mảnh. Cột chiều dài đo theo hai đỉnh biên trái và phải của sơ đồ đã xuất. Tổng thời gian chạy tiến trình có thể gồm cả khởi tạo và xuất kết quả ngoài giới hạn tối ưu.

| Tệp | Mục tiêu (bộ) | Sparrow cần (mm) | Vượt khổ (mm) | Thời gian tiến trình (s) | SeamNest 45 giây (bộ) |
|---|---:|---:|---:|---:|---:|
| `set_000061` | 14 | 6.446,62 | 446,62 | 46,75 | 14 |
| `set_000540` | 13 | 6.685,66 | 685,66 | 47,46 | 12 |
| `set_000607` | 15 | 6.715,86 | 715,86 | 47,52 | 14 |
| `set_000025` | 15 | 6.719,79 | 719,79 | 46,41 | 14 |
| `set_000844` | 30 | 6.504,82 | 504,82 | 46,85 | 29 |

Cả năm kết quả Sparrow đều vượt chiều dài cho phép. SeamNest đạt mục tiêu trên `set_000061`, còn bốn tệp chưa đạt ở lịch 45 giây. Khi đổi độ rộng dải ở lịch 90 giây, SeamNest xếp được thêm một bộ trên `set_000540` (13 bộ). Kết quả chỉ áp dụng cho năm tệp này với cùng một hạt giống, không suy ra hiệu quả của Sparrow khi có thêm thời gian hoặc có sơ đồ khởi tạo.

[Chương trình đo](../scripts/probe_sparrow.py) chỉ phục vụ đối chứng. Bộ giải SeamNest không cần Rust hoặc Sparrow. Để chạy lại, biên dịch phiên bản ở liên kết trên trong thư mục riêng bằng `cargo build --release --features only_final_svg --bin sparrow`, sau đó từ gốc SeamNest chạy lệnh sau với đường dẫn đến tệp thực thi.

~~~sh
.venv/bin/python scripts/probe_sparrow.py --binary /path/to/sparrow/target/release/sparrow --output .cache/compare-sparrow
~~~

## Cách chạy

Cài môi trường và biên dịch một lần bằng `npm test`. Bật riêng bằng biến môi trường `SEAMNEST_RELOCATE=1`. Cờ này bao gồm các lượt xếp hạng, nén hai chiều và tìm kiếm bốn nhánh. Để mở ứng dụng, chạy `SEAMNEST_RELOCATE=1 npm run demo`, chọn Cân bằng, khe 1 mm và 90 giây. Lệnh giải trực tiếp sau đó vẫn hoạt động khi không có kết nối mạng.

~~~sh
SEAMNEST_RELOCATE=1 .venv/bin/python -m engine.cli data/iu/train/set_000540.json --quality auto --seconds 90 -o .cache/relocate-540.json
.venv/bin/python -m engine.cli data/iu/train/set_000540.json --check .cache/relocate-540.json
.venv/bin/python tests/audit_polygons.py data/iu/train/set_000540.json .cache/relocate-540.json
~~~

Để đo lại, dùng thư mục mới cho mỗi lần chạy. Lệnh đầu dùng 48 dòng đầu của `holdout.csv`. Chỉ chạy 152 dòng sau khi đã chốt cấu hình. Lệnh cuối ghi `relocate.csv` trong thư mục đo. Thay 15 bằng 45 hoặc 90 và chọn thư mục khác để đo các lịch dài hơn.

~~~sh
.venv/bin/python scripts/benchmark_biaxial.py pilot --ranked relocate --seconds 15 --workers 4 --output .cache/relocate-15
.venv/bin/python scripts/benchmark_biaxial.py rest --ranked relocate --seconds 15 --workers 4 --output .cache/relocate-15
.venv/bin/python scripts/benchmark_biaxial.py report --output .cache/relocate-15
~~~

Các cột `prior_n`, `prior_wa` lấy từ bản 82,1995% sau khi đã giải. `before` và `old_wa` ghi nhận tại thời điểm ngay trước lượt dời mảnh đầu tiên, hoặc cuối lịch nếu bỏ qua. `relocate_sets` và `relocate_seconds` đo riêng phần dời mảnh. `added` và `extra` tính từ thời điểm đó tới cuối lịch, gồm cả các lượt khác nếu có. `n` và `WA` là kết quả cuối. Trong bảng 90 giây, `extra_strip_sets` đếm số bộ tăng nhờ các dải bổ sung, `extra_strip_steps` ghi dải đã tìm được mỗi bộ mới và `extra_strip_seconds` đo thời gian cho cả nhóm dải này. Các diện tích trong CSV dùng mm². Cột `seconds` đo thời gian trong hàm giải, bao gồm kiểm tra phương án. Đọc dữ liệu, lưu kết quả, đọc lại và kiểm tra NumPy nằm ngoài thời gian này.
