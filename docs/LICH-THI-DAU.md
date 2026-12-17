# Tìm thêm một bộ trong giới hạn 110 giây

Trên 200 tấm công khai, chương trình đạt 3.873 bộ, tỷ lệ sử dụng vải trung bình 83,7274% và tổng WA 292,9064 m². So với mốc 3.869 bộ của ALNS, nhóm xếp thêm 4 bộ, giảm 1,3966 m² vải thừa và tăng 0,0776 điểm phần trăm. Thời gian giải trung bình tăng từ 42,17 lên 56,55 giây mỗi mẫu. Để đạt 85%, tổng diện tích thừa cần giảm thêm 22,9064 m². Nhóm chưa có kết quả trên tập ẩn.

## Đối chiếu từng tệp

Nhóm chạy toàn bộ chương trình từ tệp đầu vào trên Apple M1, bốn tiến trình, khe 1 mm. Mỗi tấm có diện tích 9 m². Nhóm giữ đúng thứ tự của [200 mẫu](../models/benchmarks/holdout.csv), thử các cấu hình trên 48 mẫu đầu rồi giữ nguyên cấu hình cho 152 mẫu sau. Nhóm đã dùng cả hai phần để so sánh các phiên bản trước đây. Các cột tăng, giữ và giảm đếm số tệp theo số bộ so với [mốc ALNS](../models/benchmarks/alns-110.csv).

| Nhóm | Bộ | Dùng vải | WA (m²) | Tăng | Giữ | Giảm | TB (s) | Trung vị (s) | p95 (s) | Max (s) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 48 mẫu đầu | 954 | 84,0876% | 68,7415 | 1 | 47 | 0 | 53,34 | 45,75 | 106,34 | 109,86 |
| 152 mẫu sau | 2.919 | 83,6137% | 224,1649 | 3 | 149 | 0 | 57,57 | 50,05 | 109,86 | 109,86 |
| Tổng | 3.873 | 83,7274% | 292,9064 | 4 | 196 | 0 | 56,55 | 49,16 | 109,86 | 109,86 |

Trong [bảng kết quả](../models/benchmarks/adaptive-110.csv), `seconds` tính riêng hàm giải. Cột `wall` tính từ khi đọc dữ liệu tới khi ghi, đọc và kiểm tra lại JSON. Giá trị lớn nhất là 110,036 giây, chưa tính khởi động trình thông dịch. Sau mỗi nhóm, [chương trình NumPy độc lập](../tests/audit_polygons.py) kiểm tra lại các đa giác. Tổng cộng có 89.664 mảnh. Khe nhỏ nhất là 1,010000 mm.

## Phần đóng góp của từng bước

Cột `archived` là số bộ ở lần đo ALNS trước. Cột `before_alns` ghi số bộ trước khi bắt đầu ALNS trong lượt mới và `before_tail` ghi số bộ trước các lượt thử thêm cuối lịch. Nếu không đủ giờ để bắt đầu một bước, cột tương ứng nhận số bộ cuối cùng. Các lượt sau khi hoàn tất ALNS và thử thứ tự cột trực tiếp xếp thêm 2 bộ, tương ứng 0,5027 m². Chênh lệch giữa hai lần chạy có thể gồm cả ảnh hưởng của tải máy. Lịch cũ tắt thử thứ tự theo khung bao, trong khi bản demo đã có lựa chọn này từ trước.

| Mẫu | ALNS cũ | Trước ALNS | Trước các lượt cuối | Kết quả | WA giảm (m²) | Lượt tăng bộ sau khi bắt đầu ALNS |
|---|---:|---:|---:|---:|---:|---|
| set_000249 | 14 | 14 | 15 | 15 | 0,515281 | Ưu tiên mảnh chiếm khung lớn · 2,5 mm |
| set_000325 | 19 | 19 | 20 | 20 | 0,378610 | Xếp lại từng nhóm rập |
| set_000836 | 32 | 32 | 32 | 33 | 0,238821 | Tìm thứ tự cột · 2,15 mm |
| set_000857 | 29 | 29 | 29 | 30 | 0,263914 | Xếp lại từng nhóm rập · 3,15 mm |

## Vì sao đổi thứ tự tìm kiếm?

Ở mẫu 325, lịch cũ chỉ còn 5,80 giây cho ALNS. Nhóm giới hạn thời gian tìm thứ tự cột để dành khoảng 10 giây cho ALNS trước khi xét các lượt bổ sung. Mẫu này tăng từ 19 lên 20 bộ. Với mẫu 249, bước [ưu tiên khung bao lớn](THU-TU-MANH.md) đã có từ bản demo giúp tăng từ 14 lên 15 bộ.

Khi còn giờ, [bộ điều phối](../engine/core.py) tính lại tỷ lệ diện tích của bộ tiếp theo và số mảnh cần xếp. Nếu mục tiêu vượt 89% diện tích, chương trình thử ba lượt bổ sung, ưu tiên đường biên tiếp xúc. Trường hợp khác, chương trình có thể thử tới tám lượt. Nếu tổng số mảnh từ 480 trở lên, chương trình thử dải thô trước dải mịn. Các ngưỡng này là tham số thử nghiệm của nhóm. Khi kết quả được cải thiện, mục tiêu tăng lên một bộ. Mỗi lần thử đều có hạn riêng và phải dừng trong ngân sách chung.

Ở mẫu 836, nhóm đổi tên tất cả các loại rập rồi đo riêng lượt 34, cấu hình 5 với mục tiêu 33 bộ. Với dải 2,50 mm, chương trình không đạt mục tiêu. Với dải 2,15 mm, chương trình đặt đủ 495 mảnh, khe nhỏ nhất 1,020491 mm. Lượt kiểm tra riêng có hạn 20 giây. Lịch đầy đủ dùng giới hạn 10 giây cho bước này, nên mức tăng có thể thay đổi khi tải máy khác nhau.

## Các phương pháp thử nghiệm

- [Chia nhỏ nhóm rập](../engine/weave.hpp) cho phép đưa một phần bản sao của A vào trước B rồi đặt nốt A. Chương trình lưu số lượng còn lại và chỉ so sánh các nhánh đã đặt cùng số lượng từng loại. Một số lượt giữ hai phương án ở mỗi bước.
- Với cụm lặp, nhóm ghép hai mảnh, so sánh cả hai phía tiếp xúc, rồi thử nhiều độ lệch, khoảng cách giữa các hàng và số lần lặp theo cả hai chiều. Độ lệch tối đa bằng một bước hàng để phép xét hàng kề bao quát mọi tiếp xúc. Phần còn lẻ tiếp tục được xếp bằng các dải.
- Cách chọn thích nghi trong lượt 38 dùng điểm trung bình của từng cách chia hoặc lặp cụm, cộng phần thưởng ưu tiên cách ít được thử. Nhóm vận dụng ý tưởng [cận tin cậy trên](https://doi.org/10.1023/A:1013689704352) với điểm thưởng dựa trên chiều dài sơ đồ nháp. Trạng thái được khởi tạo lại ở từng lượt, độc lập với lịch sử mẫu. Điểm này không được dùng thay kiểm tra hình học.
- Lượt 39 thử góc xoay theo khoảng dịch cần thiết giữa hai mảnh quay ngược đầu. Nhóm dùng đường biên của mảnh để ước lượng độ khít, rồi đưa các hướng xoay đã chọn vào [ALNS](ALNS.md). Tất cả các cách xếp đều phải kiểm tra trên tọa độ gốc.
- Trên 48 mẫu đầu, khi thử riêng từng cách với mục tiêu cao hơn mốc ALNS một bộ, phép chia nhóm (80 vòng), lặp cụm (48 vòng), kết hợp thích nghi (110 vòng) và chọn góc tiếp xúc (88 vòng) đều không xếp thêm bộ. Các lượt hết giờ vẫn được tính. Nhóm cũng thử để các mảnh lẻ đến sau các cột đầy và khởi động lại theo cạnh dài. Cả hai biến thể này không tạo thêm bộ trên nhóm thử nên nằm ngoài lịch thi.

## Đo lại

Dùng `npm run data` và `npm test` trước khi thực hiện hai lệnh dưới đây. Chương trình đo dùng thư mục mới để bảo toàn báo cáo cũ.

```sh
.venv/bin/python scripts/benchmark_adaptive.py .cache/adaptive-new
SEAMNEST_ALNS=1 SEAMNEST_MIXED=1 SEAMNEST_SPAN=1 SEAMNEST_ADAPTIVE=1 npm run --silent solve -- data/iu/train/set_000325.json --quality auto --seconds 110 -o .cache/output.json
```

Khi đo, chỉ chương trình đối chiếu đọc bảng kết quả cũ. Bộ giải nhận dữ liệu hình học và mục tiêu. Các chế độ nhanh, 15 giây, 90 giây, có vị trí khóa hoặc có hình tròn vẫn dùng lịch cũ.
