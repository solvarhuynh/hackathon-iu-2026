# Thay đổi thứ tự đặt các loại mảnh

## Câu hỏi

Một mảnh dài và lõm có thể chiếm ít diện tích nhưng cần một khoảng trống lớn để đặt. Liệu ưu tiên mảnh đó trước có giúp hoàn thành thêm một bộ trên tấm 6.000 × 1.500 mm?

Nghiên cứu của [Roberto và cộng sự về cách chọn thứ tự và quy tắc đặt](https://optimization-online.org/wp-content/uploads/2026/07/Int-Trans-Operational-Res-2026-Roberto-Random%E2%80%90key-optimization-for-2D-irregular-packing-with-reusable-area-evaluation.pdf#page=5) gợi ý tách thứ tự dựng khỏi cách đặt mảnh. [Sparrow](https://github.com/JeroenGar/sparrow) cũng là một tham khảo cho bước tìm và nén bố cục. Thí nghiệm này chỉ thay thứ tự các loại mảnh trong bộ dựng cột hiện có của SeamNest. Điểm và thời gian dưới đây được đo trên dữ liệu IU.

## Phương pháp

Trong [relocate.hpp](../engine/relocate.hpp), cấu hình 12 của chế độ 33 lấy cạnh dài nhất và cạnh ngắn nhất trên tất cả các hướng đã tạo cho từng loại mảnh. Tích hai giá trị này dùng để xếp thứ tự giảm dần. Hai cạnh có thể thuộc hai hướng khác nhau, do đó tích chỉ là tiêu chí xếp hạng. Các loại bằng điểm giữ thứ tự cũ. Nếu thứ tự không thay đổi thì dừng ngay lượt này. Mục tiêu vẫn là thêm một bộ hoàn chỉnh.

[Lịch giải](../engine/core.py) thử cách mới sau bước tìm thứ tự cột trong chế độ `auto` 110 giây với `SEAMNEST_MIXED=1 SEAMNEST_SPAN=1`. Lượt bổ sung dùng tối đa 20 giây trong ngân sách còn lại. Chỉ thử lại cấu hình 2 nếu lượt cũ bị ngắt, mục tiêu chưa thay đổi và còn ít nhất 13 giây. Nhánh này bỏ qua hình tròn và mảnh khóa. Mọi nghiệm đều qua kiểm tra trên hình gốc. Tắt bằng `SEAMNEST_SPAN=0`.

## Thử riêng hai cách xếp

Mốc đối chứng lấy từ [mixed-110.csv](../models/benchmarks/mixed-110.csv) trong thư mục làm việc tại `b056c8f` có các thay đổi chưa ghi vào Git. [Chương trình đo](../scripts/probe_span.py) đọc số bộ của mốc này để đặt cùng mục tiêu thêm một bộ cho hai lượt độc lập. Mỗi lượt dùng tối đa 20 giây và không quá phần thời gian còn lại ước tính từ lần đo cũ, trừ 0,15 giây. Bộ giải trong ứng dụng không đọc bảng này để chọn nghiệm.

Giữ nguyên thứ tự [200 mã hàng](../models/benchmarks/holdout.csv), bốn tiến trình, khe 1 mm và bước 2,5 mm. Chọn cấu hình trên 48 mẫu đầu. Ghi riêng 152 mẫu tiếp theo. Thời gian tính bằng giây cho từng lượt thử, kể cả lượt bỏ qua ghi 0. p95 lấy giá trị ở thứ hạng làm tròn lên.

| Nhóm | Cấu hình | Thêm bộ | Không thêm | Hết giờ lượt | Thiếu giờ để thử | Trung vị | p95 | Lớn nhất |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| 48 | 2, gốc | 0 | 46 | 2 | 0 | 3,10 | 11,50 | 13,55 |
| 48 | 12, mới | 1 | 46 | 1 | 0 | 1,86 | 12,44 | 20,01 |
| 152 | 2, gốc | 1 | 140 | 10 | 1 | 3,58 | 16,51 | 20,03 |
| 152 | 12, mới | 0 | 145 | 6 | 1 | 2,54 | 12,46 | 20,02 |
| 200 | 2, gốc | 1 | 186 | 12 | 1 | 3,49 | 14,64 | 20,03 |
| 200 | 12, mới | 1 | 191 | 7 | 1 | 2,15 | 12,44 | 20,02 |

Trong [400 bản ghi](../models/benchmarks/span-probes.csv), cấu hình 12 thêm được một bộ ở mẫu 249, tiết kiệm 0,515281 m². Cấu hình 2 thêm được một bộ ở mẫu 992, tiết kiệm 0,509842 m². Chênh lệch giữa hai lượt riêng chỉ 0,005439 m². Mỗi cấu hình có một mẫu thành công riêng. Điều này ủng hộ giữ cách gốc và dùng thời gian còn dư để thử thứ tự khác.

## Kiểm tra cả lịch giải trên hai mẫu có thay đổi

Chạy song song bốn lệnh CLI, mỗi mẫu một lần tắt và một lần bật. Đọc lại JSON rồi kiểm bằng cả [hình học gốc](../engine/geometry.py) và [chương trình NumPy độc lập](../tests/audit_polygons.py). Bốn kết quả hợp lệ và dưới 120 giây, tính cả thời gian khởi động và ghi tệp.

| Mẫu | Thử thêm | Bộ | Mảnh | Tận dụng | WA (m²) | Khe nhỏ nhất (mm) | Giây |
|---|---|---:|---:|---:|---:|---:|---:|
| 249 | Tắt | 14 | 448 | 80,1548% | 1,786070 | 1,010000 | 62,14 |
| 249 | Bật | 15 | 480 | 85,8801% | 1,270789 | 1,017664 | 67,13 |
| 992 | Tắt | 15 | 390 | 84,9737% | 1,352367 | 1,018424 | 57,05 |
| 992 | Bật | 15 | 390 | 84,9737% | 1,352367 | 1,018424 | 57,08 |

Ở mẫu 992, lịch gốc cũng đạt 15 bộ khi đo lại. Tải máy có thể làm thay đổi những lượt kịp chạy. Mốc toàn lịch trên 200 mẫu vẫn là **3.859 bộ, 83,4546%, WA 297,8168 m²** ở phiên bản trước. Muốn công bố mức mới phải chạy lại đủ lịch 200 mẫu cùng điều kiện. Chưa có kết quả tập ẩn.

## Đo lại

Sau khi dựng bộ giải và cài nhóm thư viện kiểm tra bằng `npm test`, chạy từ thư mục gốc. Các tệp sinh ra nằm trong thư mục mới dưới `.cache`.

```sh
out=$(mktemp -d .cache/span-XXXXXX)
.venv/bin/python scripts/probe_span.py "$out/pilot"
.venv/bin/python scripts/probe_span.py "$out/rest" --rest
for sample in 249 992
do
  for flag in 0 1
  do
    SEAMNEST_MIXED=1 SEAMNEST_SPAN="$flag" .venv/bin/python -m engine.cli \
      "data/iu/train/set_000$sample.json" --quality auto --seconds 110 \
      -o "$out/$sample-$flag.json" &
  done
done
wait
```
