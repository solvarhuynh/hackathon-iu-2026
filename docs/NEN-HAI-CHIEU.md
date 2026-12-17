# Có thể xếp thêm một bộ vào phần vải dư không?

**Kết quả ngày 17/12/2026.** Trên 200 mẫu công khai, không tấm nào còn một hình chữ nhật trống đủ diện tích cho trọn bộ mới nếu giữ nguyên các mảnh cũ. Khi cho phép xếp lại cả tấm và nén cả hai chiều, 6 tệp tăng bộ, tiết kiệm 2,850 m². Lượt này tắt mặc định. Bản gốc và kết quả thử nghiệm đều dùng giới hạn 15 giây mỗi tệp.

[Bảng từng tệp](../models/benchmarks/biaxial.csv) · [Đối chứng mặc định](../models/benchmarks/evaluation.csv) · [Nhật ký nghiên cứu](NGHIEN-CUU.md)

## Phần vải dư trên bản 81,8789%

Mỗi tệp dùng một tấm 6.000 × 1.500 mm. Diện tích một bộ A tính đủ số lượng của từng loại. Một bộ mới giảm WA đúng A. Cột cuối ghi diện tích có thể tiết kiệm nếu mỗi tấm thêm đúng một bộ, chưa xét hình học.

| Tỷ lệ dùng vải | Tấm | Tổng WA (m²) | Tỷ trọng WA | Nếu mỗi tấm thêm một bộ (m²) |
|---|---:|---:|---:|---:|
| Dưới 80% | 45 | 90,119 | 27,63% | 29,151 |
| Từ 80% đến dưới 85% | 127 | 201,051 | 61,64% | 53,932 |
| Từ 85% | 28 | 35,009 | 10,73% | 10,520 |

Số lượng 47 và 131 thuộc bản 81,7052% ở `b056c8f`. Trên bản mới, giả sử toàn bộ 45 tấm dưới 80% đều tăng một bộ thì trung bình chung tăng 1,62 điểm phần trăm, lên 83,50%. Để đạt 85% từ bản 81,8789% cần giảm 56,180 m². Vì vậy nhóm dưới 80% chưa đủ nếu mỗi tấm chỉ thêm một bộ.

### Kiểm tra hình chữ nhật trống

Với `set_000659`, 5 bộ chiếm 67,98% tấm. Tổng phần dư là 2,882 m². Dải cuối tấm còn nguyên khổ dài 803,10 mm, tương ứng 1,205 m². Bộ thứ sáu cần 1,224 m² ngay cả khi bỏ qua khe. Một vùng trống có thể kéo dài qua nhiều khe nhỏ giữa những mảnh đã đặt.

[Chương trình kiểm tra](../scripts/check_tail.py) xét cả hình chữ nhật xoay tự do. Phép kiểm tra chỉ dùng khi phân tích các sơ đồ đã lưu và cho phép hình chữ nhật chạm các mảnh cũ.

1. Giả sử có thể đặt một hình chữ nhật diện tích ít nhất A. Thu nhỏ đến diện tích A và gọi cạnh dài là a. Hai cạnh là a và A/a. Lúc đầu, lấy đường chéo tấm làm cận trên D cho a.
2. Chọn bán kính r nhỏ hơn A/(2D). Co mỗi cạnh vào trong r mm. Hình chữ nhật còn lại phải nằm trọn trong một vùng liên thông mà tâm đĩa bán kính r có thể đi qua mà không đè lên mảnh cũ.
3. Diện tích sau khi co là `(a − 2r)(A/a − 2r)`. Biểu thức giảm khi a tăng từ √A đến D. Vì thế có thể loại các vùng nhỏ hơn `(D − 2r)(A/D − 2r)`. Từ đường chéo lớn nhất của các hộp bao vùng còn lại, cộng 2r để siết D rồi thử bán kính kế tiếp.
4. Khi không còn vùng nào, giả thiết ban đầu bị loại. Nếu còn vùng, phép kiểm tra chưa kết luận được. Mã dùng Shapely, giảm phần đệm chướng ngại đi 0,05 mm và chừa sai số khi so diện tích để thiên về giữ ứng viên. Các khoảng nới này chỉ dùng để tính cận, không tham gia kiểm tra nghiệm.

Cả 200 tấm đều bị loại theo điều kiện trên. Kết quả chỉ giới hạn chiến lược đặt trọn bộ trong một hình chữ nhật với toàn bộ mảnh cũ cố định.

### Thử đặt rải rác và xếp lại phần đuôi

Trên 45 mẫu dưới 80%, thử riêng từng cách từ cùng [mốc đã lưu](../models/benchmarks/evaluation.csv), đặt mục tiêu n + 1 và giữ khe 1 mm.

| Cách thử | Cấu hình | Tăng bộ | Thời gian trung bình mỗi tấm |
|---|---|---:|---:|
| Giữ tất cả mảnh cũ, tìm chỗ ở nhiều vùng | Chế độ 17, 13, 20 | 0/45 | 1,31 s |
| Giữ mảnh nằm trọn bên trái vạch cắt rồi xếp lại các mảnh khác | Cắt ở 90%, 78%, 60% chiều dài, chế độ 20 | 0/45 | 4,63 s |

Đây là kết quả của các lượt tìm kiếm có giới hạn. Chưa thể loại mọi cách xếp lại đuôi hoặc ghép mảnh ở nhiều vùng.

## Lượt nén hai chiều

[Chế độ 23](../engine/nest.cpp) chạy sau lịch Cân bằng khi bật `SEAMNEST_BIAXIAL=1`, còn ít nhất 0,5 giây, đã có bộ hoàn chỉnh, có nhiều loại mảnh và không có mảnh khóa. Với Chuyên sâu, lượt này đứng trước các bước riêng của Chuyên sâu. Nhanh và Demo IU giữ nguyên.

- Dựng lại n + 1 bộ từ đầu. Thử khổ rộng thêm 1% rồi 2% nếu lần đầu chưa thành công. Việc thay đổi bề rộng cho phép các mảnh cùng loại căn hàng theo một cách khác. Dùng dải 1,8 mm, giữ tối đa 6 nhánh, cho phép vượt chiều dài nội bộ tối đa 8%.
- [Bước nén](../engine/compact.hpp) đo chiều rộng theo đỉnh thật hoặc bán kính. Giảm đồng thời giới hạn theo hai trục, dùng L-BFGS để dịch và xoay. Phải kiểm tra chiều rộng ngay cả khi chiều dài đã vừa. Giới hạn thử là 7 giây trong ngân sách 15 giây chung và vẫn chừa thời gian cho bộ kiểm tra.
- [Bộ giải](../engine/core.py) chỉ thay kết quả khi thêm trọn bộ và qua kiểm tra trên khổ gốc. Hết giờ hoặc thất bại thì giữ nguyên phương án cũ. Lượt giải không đọc nhãn đánh giá, bản ghi trước hay tên tệp để quyết định cách xếp.

Khi thăm dò riêng 12 mẫu, cùng dải 1,8 mm và cùng giới hạn chiều dài tạm, không nới chiều rộng thì không mẫu nào tăng bộ. Nới 1% giúp ba mẫu, 2% giúp một mẫu khác. Các mức 3% và 4% không tăng bộ. Mẫu `000659` do nhóm đề xuất được xem trước và thuộc phần 152 mẫu. Cả hai nhóm đều là dữ liệu công khai đã dùng đánh giá phiên bản. Chưa có điểm trên tập ẩn.

## Đo từ đầu với 4 tiến trình trên Apple M1

Trong mỗi lần giải, lưu phương án ngay trước lượt 23 và sau khi kết thúc. Nếu không đủ thời gian để chạy lượt 23, dùng cùng phương án ở hai mốc. Các số thời gian dưới đây đo trong hàm giải. Việc lưu hai tệp và kiểm định độc lập diễn ra sau khi bấm giờ.

| Mẫu | Lượt | Bộ | Dùng vải | WA (m²) | TB (s) | Trung vị (s) | p95 (s) | Max (s) |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| 48 | Trước | 932 | 82,2650% | 76,615 | 7,266 | 6,814 | 12,881 | 14,860 |
| 48 | Sau | 935 | 82,5269% | 75,484 | 9,664 | 9,608 | 14,857 | 14,860 |
| 152 | Trước | 2.855 | 81,7570% | 249,564 | 8,542 | 8,162 | 14,842 | 14,916 |
| 152 | Sau | 2.858 | 81,8827% | 247,845 | 11,009 | 11,043 | 14,861 | 14,916 |
| 200 | Trước | 3.787 | 81,8789% | 326,180 | 8,236 | 7,737 | 14,342 | 14,916 |
| 200 | Sau | 3.793 | 82,0373% | 323,329 | 10,686 | 10,369 | 14,861 | 14,916 |

Lượt 23 chạy trên 190 tệp. Có 6 tệp tăng một bộ, 194 tệp giữ nguyên và không tệp nào giảm so với phương án ngay trước lượt này. Thời gian tăng trung bình 2,45 giây trên 200 tệp. Toàn bộ 200 JSON trước lượt 23 trùng từng byte với mốc 81,8789%. Cả 200 JSON sau khi xuất và đọc lại đều hợp lệ. Bộ kiểm tra NumPy độc lập xác nhận đủ 87.829 mảnh, khe nhỏ nhất 1,010000 mm. Bản biên dịch tại thư mục dự án tái tạo đúng các tọa độ của cả 6 mẫu tăng bộ.

| Mẫu | Bộ trước → sau | Dùng vải trước → sau | Tiết kiệm (m²) | Khe nhỏ nhất (mm) |
|---|---:|---:|---:|---:|
| `set_000659` | 5 → 6 | 67,98% → 81,57% | 1,223625 | 1,033058 |
| `set_000701` | 17 → 18 | 81,18% → 85,96% | 0,429799 | 1,021732 |
| `set_000155` | 20 → 21 | 78,95% → 82,90% | 0,355291 | 1,034878 |
| `set_000532` | 21 → 22 | 80,82% → 84,67% | 0,346373 | 1,019606 |
| `set_000136` | 28 → 29 | 79,77% → 82,62% | 0,256408 | 1,021598 |
| `set_000836` | 31 → 32 | 82,26% → 84,91% | 0,238821 | 1,025027 |

Các cột `before` và `n` ghi số bộ trước và sau lượt 23. Các cột `area`, `old_wa`, `WA` tính bằng mm². `ran` ghi nhận lượt 23 có được gọi, `extra` tính bằng giây. `rectangle_possible` ghi kết quả phép sàng lọc trên mốc 81,8789%. Các cột `insert_gain`, `repack_gain` để trống nếu chưa chạy hai phép thử riêng vì mẫu dùng từ 80% vải trở lên.

## Quyết định

Mức tăng trực tiếp là 0,1584 điểm phần trăm. Riêng mẫu `000659` đóng góp 42,93% diện tích tiết kiệm. Khi bỏ riêng mẫu này để xem độ nhạy, 199 mẫu còn lại tiết kiệm tổng cộng 1,627 m². Kết quả chính vẫn tính đủ 200 tấm. Sau khi áp dụng, còn thiếu 53,329 m² để đạt trung bình 85% và 143,329 m² để đạt 90%. Giữ lượt này dưới cờ thử nghiệm. Nếu cần thử tiếp, ưu tiên thay đổi cách căn hàng cho các cụm lặp nhiều lần, chọn độ rộng tạm theo kích thước thực của cụm và tính chi phí theo phần WA tiết kiệm được. Đây là giả thuyết cho lần thử mới.

[Bài báo Sparrow, mục 11](https://arxiv.org/html/2509.13329v1) dùng cấu hình thường gặp là 20 phút và 3 luồng. Tác giả cũng nêu khó khăn khi lặp cụm trên các bộ nhiều mảnh giống nhau. Các số đo đó thuộc bài kiểm tra khác với IU. Nên dùng chúng để chọn giả thuyết cần thử, tránh suy ra mức tăng cho lịch 15 giây.

## Chạy lại

Dùng thư mục đầu ra mới để giữ nguyên kết quả cũ. Phép kiểm tra phần dư cần các tệp trong `.cache/placements/` khớp với `evaluation.csv`. Hai lệnh đo từ đầu chỉ cần dữ liệu đầu vào, mô hình và danh sách mẫu. Mỗi nhóm được kiểm định lại bằng NumPy sau khi chạy.

~~~sh
npm test
.venv/bin/python scripts/check_tail.py --probe > .cache/tail-results.csv
.venv/bin/python scripts/benchmark_biaxial.py pilot --output .cache/paired
.venv/bin/python scripts/benchmark_biaxial.py rest --output .cache/paired
SEAMNEST_BIAXIAL=1 .venv/bin/python -m engine.cli data/iu/train/set_000659.json --quality auto --seconds 15 -o .cache/extra-set.json
.venv/bin/python tests/audit_polygons.py data/iu/train/set_000659.json .cache/extra-set.json
~~~
