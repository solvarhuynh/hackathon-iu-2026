# Chọn cặp rập, góc xoay và thời điểm xếp cột

## Kết luận cho bản thi

Giữ nguyên lịch 110 giây. Mốc trọn lịch trên 200 tấm vẫn là [3.859 bộ, 83,4546% và WA 297,8168 m²](../models/benchmarks/mixed-110.csv). Để đạt 85% còn phải giảm 27,8168 m². Kết quả dưới đây đo riêng phần tìm thêm một bộ, trừ phần ghi rõ chạy cả lịch. Không cộng các lượt thử riêng vào điểm 200 tấm.

## Có nên đổi cặp cột?

[Phương pháp gom cặp trong bài toán xếp tấm](https://www.sciencedirect.com/science/article/pii/S0377221713005080) sử dụng các cặp đa giác đồng dạng. Với SeamNest, hai cột có thể thuộc hai loại rập khác nhau. Để chọn cặp, thử tính độ dài của hai dãy riêng rẽ rồi trừ độ dài ước tính khi ghép. Chi phí nối giữa hai cột được tính ở hai hướng và 13 độ lệch dọc cho mỗi hướng, trên mô hình [xếp xen kẽ](XEP-XEN-KE.md).

Trên 48 mẫu đầu, ba biến thể đều không thêm bộ. Biến thể thứ nhất so sánh các cặp còn lại sau cặp đầu. Biến thể thứ hai cho phép xét cả cột có tỷ lệ chiều cao trên chiều rộng từ 0,4. Biến thể thứ ba cộng thêm ước lượng diện tích khoảng trống trong từng cột. Mỗi lượt có tối đa 16 giây, dải 2,5 mm, bốn tiến trình. Việc rút ngắn một dãy có thể khiến các bản sao còn lẻ và các loại mảnh khác khó xếp hơn. Đây là giả thuyết giải thích, chưa đo được quan hệ nhân quả. Không đưa các biến thể này vào lịch.

## Có nên thêm góc xoay theo khổ vải?

Với mỗi loại có diện tích từ 13.500 mm², xét hai trục chính và 37 góc quanh mỗi trục, cách nhau 0,0075 radian. Mỗi ứng viên có hộp bao rộng `w`, cao `h`. Từ chiều cao và bước dải, ước lượng số bản sao vừa một cột. Gọi `u` là tỷ lệ dải còn dư sau khi đặt các bản sao đó. Chọn góc có chi phí `w × h × (1 + 0,68 × u)` thấp nhất. Các hằng số là lựa chọn của nhóm cho thí nghiệm. Nếu góc mới cách trục gốc ít nhất 0,012 radian thì bổ sung nó và góc đối diện cho cả bước dựng lẫn các lượt lấp khe.

[addRowAngles](../engine/relocate.hpp) chỉ dùng hình học đầu vào, số bộ mục tiêu và khổ vải. Bước nén và kiểm tra cuối dùng đa giác gốc cùng khe gốc. Bỏ qua mảnh khóa và hình tròn. Với dải 2,5 mm, cách mới thêm một bộ ở mẫu 249 trên 48 mẫu, trùng kết quả đã biết của [cách đổi thứ tự mảnh](THU-TU-MANH.md). Khi giới hạn thời gian theo phần dư của lần đo trước, 152 mẫu tiếp theo có 149 lượt không thành công, 2 lượt hết giờ, 1 lượt thiếu thời gian để bắt đầu và 0 lượt thêm bộ.

## So sánh hai cách ở cùng dải 2,2 mm

Sau khi thử độ mịn trên tám mẫu thuộc nhóm 48, cố định bước 2,2 mm và ngân sách **15 giây riêng cho một lượt**. Cả hai cấu hình đều nhận mục tiêu cao hơn mốc 110 giây một bộ. Mỗi tệp chạy cả cấu hình gốc 2 và cấu hình mới 21 ở chế độ 33. Không dùng nghiệm có sẵn làm vị trí khởi đầu. Đây là đo khả năng xếp, không phải thời gian của chế độ Cân bằng 15 giây. Bốn tiến trình chạy theo thứ tự holdout. [400 lượt thử](../models/benchmarks/row-angles.csv) ghi thời gian bằng giây. p95 theo thứ hạng làm tròn lên.

| Nhóm | Góc | Thêm bộ | Không thêm | Hết giờ | Trung vị | p95 | Lớn nhất | Vải tận dụng thêm (m²) |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| 48 | Gốc | 1 | 47 | 0 | 1,573 | 7,185 | 9,184 | 0,262277 |
| 48 | Bổ sung | 1 | 47 | 0 | 1,563 | 6,435 | 14,217 | 0,262277 |
| 152 | Gốc | 1 | 148 | 3 | 1,454 | 11,493 | 15,013 | 0,505425 |
| 152 | Bổ sung | 0 | 147 | 5 | 1,657 | 10,889 | 15,012 | 0 |
| 200 | Gốc | 2 | 195 | 3 | 1,508 | 8,081 | 15,013 | 0,767702 |
| 200 | Bổ sung | 1 | 194 | 5 | 1,634 | 7,639 | 15,012 | 0,262277 |

So từng tệp, cấu hình mới tăng 0, giữ 199 và giảm 1 so với cấu hình gốc. Cả hai đạt 30 bộ ở mẫu 511. Mẫu 788 chỉ đạt bộ thứ 15 ở cấu hình gốc, sau 14,9674 giây. Cả ba JSON có thêm bộ đều qua kiểm tra khi đọc lại bằng bộ kiểm hình học và NumPy. Khe nhỏ nhất trong ba tệp là 1,019149 mm. Một lượt có thể hết giờ ở 15 giây và vẫn kịp với ngân sách khác. Kết quả chưa chứng minh lợi ích khi thay góc trên toàn bộ dữ liệu.

## Kiểm tra lịch chạy trên mẫu 511

Mốc cũ đạt 29 bộ ở 110 giây nhưng có lần đạt 30 ở 90 giây. Vì vậy, chọn riêng mẫu 511 để kiểm tra ảnh hưởng của thời điểm xếp cột. Chạy ba tiến trình CLI đồng thời, cùng đầu vào, khe 1 mm, chất lượng `auto` và giới hạn 110 giây. Hai lịch thử chuyển lượt 2,2 mm lên trước bốn lượt dời mảnh bổ sung. Số lượt và giới hạn từng lượt giữ nguyên. Ghi thời điểm trả về phương án hợp lệ đầu tiên đạt 30 bộ và đo riêng thời gian chạy đến khi tiến trình thoát.

| Cấu hình | Gặp bộ thứ 30 (s) | Cả lệnh (s) | Khe nhỏ nhất (mm) |
|---|---:|---:|---:|
| Hiện hành | 87,171 | 94,322 | 1,019149 |
| Xếp sớm, góc gốc | 50,551 | 84,961 | 1,019149 |
| Xếp sớm, thêm góc | 49,798 | 84,184 | 1,034928 |

Cả ba kết quả có 30 bộ, 1.080 mảnh, tận dụng 87,4255% và WA 1,131703 m². Cả ba JSON đọc lại đều qua hai bộ kiểm. So với lịch hiện hành, lịch xếp sớm dùng góc gốc đạt cùng số bộ sớm hơn 36,620 giây. Bổ sung góc chỉ rút thêm 0,753 giây ở mốc này. Chênh lệch thời gian được ghi nhận trong một lần thử trên một mẫu đã chọn, có các tác vụ khác chạy cùng máy. Chưa dùng kết quả đó để đổi lịch sản phẩm. Một bước xếp sớm có thể lấy thời gian của các lượt khác trên tệp lạ.

## Tái lập

Từ thư mục gốc sau `npm test`, chạy các lệnh dưới đây. Đầu ra nằm dưới `.cache` trong thư mục mới. Chỉ [chương trình đo](../scripts/probe_span.py) đọc số bộ tham chiếu từ CSV.

```sh
out=$(mktemp -d .cache/angles-XXXXXX)
.venv/bin/python scripts/probe_span.py "$out/pilot" --angles
.venv/bin/python scripts/probe_span.py "$out/rest" --angles --rest
```

Đo riêng ba lịch cho mẫu 511 bằng cách chạy tiếp các lệnh dưới đây. Hai cờ đầu kích hoạt cấu hình của bản trình diễn. `SEAMNEST_EARLY_COLUMNS` chỉ tác động ở 110 giây khi đủ điều kiện chạy các lượt xếp xen kẽ. Để đo thời điểm đạt số bộ theo từng giai đoạn, dùng đối số `emit` của `engine.core.solve` và sự kiện `result`.

```sh
for variant in off base angles
do
  SEAMNEST_MIXED=1 SEAMNEST_SPAN=1 SEAMNEST_EARLY_COLUMNS="$variant" \
    .venv/bin/python -m engine.cli data/iu/train/set_000511.json \
    --quality auto --seconds 110 -o "$out/$variant.json" &
done
wait
for variant in off base angles
do
  .venv/bin/python -m engine.cli data/iu/train/set_000511.json --check "$out/$variant.json"
  .venv/bin/python tests/audit_polygons.py data/iu/train/set_000511.json "$out/$variant.json"
done
```
