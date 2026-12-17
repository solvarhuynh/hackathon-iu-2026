# Xếp lại từng nhóm rập bằng ALNS

## Vì sao nhóm thay đổi cách tháo mảnh?

Trong [thử nghiệm D5](NGHIEN-CUU.md#thử-riêng-trên-48-mẫu), nhóm tháo tối đa 4, 8 hoặc 16 mảnh xung quanh vị trí thiếu khe cắt. Với 4 giây cho mỗi mẫu, D5 không xếp thêm được bộ nào trên 48 mẫu đầu. Một khó khăn là thứ tự đặt các chi tiết lớn đã quyết định hình dạng phần vải còn lại trước khi xuất hiện vị trí thiếu khe.

Nhóm áp dụng phương pháp tìm kiếm lân cận lớn thích nghi (Adaptive Large Neighborhood Search, ALNS) của [Pisinger và Ropke](https://old.math.nsc.ru/LBRT/k5/OR-MMF/2019_Book_HandbookOfMetaheuristics.pdf#page=121). Trong SeamNest, một bước xếp gồm tất cả bản sao của một loại rập. Việc thay đổi thứ tự hai loại rập có thể làm thay đổi vị trí của hàng chục mảnh cùng lúc.

## Cách tìm thêm một bộ

1. Khi các lượt trước đã xếp được *n* bộ, nhóm xây dựng một sơ đồ nháp cho *n + 1* bộ. Hai lượt đầu lần lượt ưu tiên diện tích và cạnh dài của khung bao. Chương trình lưu các khoảng trống trên từng dải sau mỗi loại rập.
2. Chương trình chọn một bước trong quá trình xếp, giữ nguyên các bước trước đó rồi tháo phần còn lại của sơ đồ nháp. Việc chọn bước có thể dựa vào phần vải trống phát sinh, mức thiếu khe sau nén, tổng diện tích của loại rập, vị trí các mảnh ở gần nhau hoặc lấy mẫu ngẫu nhiên.
3. Chương trình thử đưa một loại rập lên trước, hoán đổi một số loại hoặc xếp theo diện tích giảm dần. Từ lượt 37, chương trình có thể giữ đồng thời hai phương án hoặc so sánh tối đa ba loại rập tại bước đầu tiên cần xếp lại. Với cách so sánh thứ hai, chương trình ưu tiên loại có chi phí tăng nhiều nhất nếu mất vị trí tốt nhất (regret-2).
4. Sau mỗi lượt, chương trình cập nhật riêng trọng số của cách tháo và cách xếp lại. Trọng số mới bằng 78% trọng số cũ cộng 22% điểm của lượt vừa thử. Chương trình có thể giữ tạm sơ đồ dài hơn để thay đổi vị trí tiếp xúc. Các trọng số chỉ tồn tại trong lần giải hiện tại.
5. Khi đã xếp đủ mảnh và chiều dài ước tính gần với khổ thật, chương trình dịch chuyển và xoay các mảnh để giảm phần vượt mép và phần thiếu khe. Nếu còn ít vi phạm, chương trình thử chuyển mảnh sang vùng trống khác. Các phương án nháp trùng toàn bộ tọa độ chỉ được nén một lần.
6. [Bộ giải C++](../engine/alns.hpp) kiểm tra lại đường biên gốc. [Bộ kiểm tra Python](../engine/geometry.py) đối chiếu phép xoay, thứ tự đỉnh, số mảnh, khe và mép vải. Khi hết thời gian, [bộ điều phối](../engine/core.py) giữ sơ đồ hợp lệ tốt nhất đã có.

Lượt 35 dùng dải khoảng 2,5 mm, tối đa 96 lần thử và tối đa 10 giây còn dư trong chế độ Cân bằng 110 giây. Các giá trị này là lựa chọn của nhóm. Giới hạn của đề là 120 giây. Phần xếp lại chỉ chạy với các mẫu đa giác phù hợp với điều kiện của bộ giải IU. Hình tròn, mảnh khóa và dữ liệu ngoài phạm vi này tiếp tục dùng các thuật toán hiện có.

## Cách đối chiếu

Nhóm giữ nguyên thứ tự trong [holdout.csv](../models/benchmarks/holdout.csv), thử trên 48 mẫu đầu rồi giữ cố định cấu hình trên 152 mẫu tiếp theo. Cả 200 mẫu đều thuộc dữ liệu công khai và đã được dùng để so sánh các phiên bản. Mỗi mẫu ứng với một tấm 6.000 × 1.500 mm, khe tối thiểu 1 mm. Nhóm chạy bốn tiến trình trên Apple M1.

### Thử riêng lượt ALNS

Chương trình đo lấy số bộ trong [mốc 110 giây](../models/benchmarks/mixed-110.csv) cộng một làm mục tiêu. Thời gian được cấp tối đa bằng phần còn dư ước tính từ lần đo trước, trừ 0,15 giây và giới hạn ở 10 giây. Bộ giải chỉ nhận hình học và mục tiêu. Mã mẫu, bảng kết quả và tọa độ đã lưu không tham gia tìm kiếm.

| Mẫu | Thêm bộ | Không thêm | Hết giờ lượt | Thiếu giờ để thử | WA giảm (m²) | Trung vị (s) | p95 (s) |
|---|---:|---:|---:|---:|---:|---:|---:|
| 48 mẫu đầu | 3 | 44 | 1 | 0 | 0,8432 | 2,1167 | 4,9457 |
| 152 mẫu sau | 5 | 138 | 8 | 1 | 2,0132 | 2,4844 | 8,3354 |
| 200 mẫu | 8 | 182 | 9 | 1 | 2,8563 | 2,4014 | 7,8537 |

Nhóm ghi và đọc lại JSON của cả tám phương án có thêm bộ. [Chương trình NumPy độc lập](../tests/audit_polygons.py) kiểm tra 4.066 mảnh và ghi nhận khe nhỏ nhất 1,015486 mm. Các lượt hết giờ và lượt không còn đủ thời gian vẫn được tính trên tổng số 200 mẫu. Thời gian trong bảng chỉ tính riêng lượt ALNS, kể cả khởi động tiến trình. Số liệu này không thể cộng thẳng vào mốc cũ vì thời gian dành cho ALNS thay đổi theo từng lần giải.

### Đối chứng khi tắt cập nhật trọng số

Trên 48 mẫu đầu, nhóm biên dịch một bản C++ riêng từ cùng mã nguồn, chỉ bỏ hai lời gọi `destroy.update` và `repair.update` trong bản sao của `alns.hpp`. Mỗi cách tháo hoặc xếp lại đang hoạt động có cùng xác suất được chọn. Hai bản dùng cùng hạt giống, số lượt tối đa và giới hạn thời gian.

| Cách chọn | Mẫu tăng bộ | WA giảm (m²) | Trung vị (s) | p95 (s) |
|---|---|---:|---:|---:|
| [Xác suất bằng nhau](../models/benchmarks/alns-uniform-48.csv) | 710 | 0,3083 | 2,4671 | 6,2140 |
| [Trọng số thích nghi](../models/benchmarks/alns-probes.csv) | 445, 843, 710 | 0,8432 | 2,1167 | 4,9457 |

Cách thích nghi tiết kiệm thêm 0,5348 m² trong phép thử này. Riêng mẫu 710, bản xác suất bằng nhau thành công ở lượt 18, sớm hơn lượt 57 của bản thích nghi. Phép đối chứng chỉ dùng một hạt giống trên nhóm thử ban đầu nên chưa đủ để kết luận cách chọn nào luôn tốt hơn.

### Chạy lại toàn bộ chương trình

Trong lần đo này, [chương trình đo](../scripts/benchmark_alns.py) gọi bộ giải từ dữ liệu đầu vào. Bộ giải tự xác định số bộ tốt nhất trước ALNS. Bảng [kết quả 200 mẫu](../models/benchmarks/alns-110.csv) lưu ba giá trị theo từng tệp. Cột `archived` là số bộ của lần đo cũ, `before` là số bộ ngay trước ALNS trong lần chạy mới và `n` là số bộ cuối cùng.

| Nhóm | Bộ ở lần đo cũ | Trước ALNS | Sau ALNS | WA sau (m²) | Tận dụng | WA giảm trực tiếp nhờ ALNS (m²) |
|---|---:|---:|---:|---:|---:|---:|
| 48 mẫu đầu | 949 | 950 | 953 | 69,2567 | 83,9683% | 0,8432 |
| 152 mẫu sau | 2.910 | 2.912 | 2.916 | 225,0463 | 83,5492% | 1,6346 |
| 200 mẫu | 3.859 | 3.862 | 3.869 | 294,3030 | 83,6498% | 2,4777 |

So với lần đo cũ, 10 mẫu tăng một bộ, 190 mẫu giữ nguyên và không có mẫu giảm. Ba mẫu 511, 584 và 788 tăng trước khi bắt đầu ALNS. Vì các lượt trước cũng chịu giới hạn thời gian, nhóm chỉ quy cho ALNS phần tăng từ 3.862 lên 3.869 bộ. Mức tận dụng tăng từ 83,5122% lên 83,6498%, tương đương 0,1377 điểm phần trăm.

| Mẫu | Số bộ trước và sau ALNS | WA giảm (m²) | Lượt tìm thấy | Thời gian tăng thêm (s) | Khe nhỏ nhất (mm) |
|---|---:|---:|---:|---:|---:|
| 445 | 23 → 24 | 0,320098 | 32 | 3,085 | 1,018082 |
| 843 | 35 → 36 | 0,214723 | 87 | 4,651 | 1,031048 |
| 710 | 24 → 25 | 0,308332 | 57 | 9,404 | 1,018705 |
| 262 | 22 → 23 | 0,335256 | 2 | 2,037 | 1,021862 |
| 824 | 36 → 37 | 0,209529 | 69 | 5,082 | 1,034345 |
| 953 | 9 → 10 | 0,763219 | 48 | 4,813 | 1,015486 |
| 203 | 22 → 23 | 0,326550 | 33 | 3,404 | 1,034954 |

Mẫu 262 tăng ở lượt thứ hai, khi chương trình ưu tiên cạnh dài. Trọng số chưa thay đổi tại thời điểm này. Vì vậy, bảng trên đo đóng góp của toàn bộ lượt 35, bao gồm cả hai cách khởi tạo. Đối với mẫu 325, [lượt thử riêng](../models/benchmarks/alns-probes.csv) tìm được bộ thứ 20 nhưng lần chạy đầy đủ chỉ còn 5,7984 giây cho ALNS. Khi lượt này hết giờ, chương trình xuất 19 bộ như trước.

| Thời gian trong hàm giải | Trung bình (s) | Trung vị (s) | p95 (s) | Lớn nhất (s) |
|---|---:|---:|---:|---:|
| Trước ALNS, 200 mẫu | 39,2334 | 31,2092 | 92,7207 | 109,8615 |
| Phần tăng thêm của ALNS, 200 mẫu | 2,9335 | 2,2649 | 8,0501 | 10,0078 |
| Toàn bộ 48 mẫu đầu | 41,8907 | 34,0558 | 95,8940 | 106,6861 |
| Toàn bộ 152 mẫu sau | 42,2541 | 34,1234 | 98,2680 | 109,8635 |
| Toàn bộ 200 mẫu | 42,1669 | 34,1234 | 97,9207 | 109,8635 |

Chương trình gọi ALNS ở 199 mẫu. Trong đó, 187 mẫu không thêm được bộ và 5 mẫu dùng hết thời gian của riêng lượt này. Mẫu 020 không còn đủ thời gian để thử. Chi phí khởi động và nhận kết quả của tiến trình con có thể khiến thời gian đo cho một lượt cao hơn 10 giây vài phần nghìn giây. Thời gian trong bảng tính từ lúc gọi hàm giải đến khi hàm trả kết quả. Bước đọc tệp, ghi kết quả ra đĩa và kiểm tra độc lập được thực hiện riêng.

Cả 200 JSON đều hợp lệ qua bộ kiểm tra của nhóm. Chương trình NumPy đối chiếu 21.047 mảnh ở nhóm đầu và 68.529 mảnh ở nhóm sau, tổng cộng 89.576 mảnh, khe nhỏ nhất 1,010000 mm. Trong số 200 tấm có 76 tấm đạt từ 85%. Để đạt trung bình 85% trên cả tập, nhóm cần giảm thêm 24,3030 m² vải thừa. Kết quả trên tập ẩn còn phụ thuộc vào hình dạng rập và máy chấm.

### Độ lặp lại khi chạy bằng dòng lệnh

Nhóm chạy lại bảy mẫu mà ALNS đã thêm được bộ, mỗi lần khởi động một tiến trình Python mới và đo từ trước khi gọi chương trình đến khi tệp JSON được ghi xong. Cả bảy kết quả đều hợp lệ. [Sáu mẫu giữ nguyên số bộ](../models/benchmarks/alns-cli.csv), trong đó năm mẫu có tọa độ trùng khớp. Mẫu 262 vẫn xếp được 23 bộ với cách đặt khác. Mẫu 710 xếp được 24 bộ thay vì 25 trong 110,0444 giây. Ở lần đo đầy đủ, mẫu này cần 9,4041 giây cho riêng lượt ALNS. Nhóm giữ nguyên số liệu của từng lần đo để phản ánh ảnh hưởng của giới hạn thời gian.

Khi kiểm tra riêng mẫu 710 qua API của bản web với cấu hình mặc định, chương trình bắt đầu lượt ALNS ở giây 97,410 và hoàn tất ở giây 105,936. Nhóm tải JSON từ API và kiểm tra độc lập đủ 25 bộ gồm 650 mảnh. Khe nhỏ nhất đạt 1,018705 mm. Sự khác biệt giữa hai lần chạy cho thấy kết quả của các lượt gần hết giờ có thể thay đổi.

Nhóm cũng so sánh đầu ra của hai bản C++ trước và sau khi thêm mã ALNS ở các chế độ 17, 20, 21, 32, 33 và 34 trên năm mẫu. Cả 30 cặp kết quả đều trùng từng byte. Đây là phép kiểm tra hồi quy cho các chế độ cũ.

## Cách chạy lại

Từ thư mục gốc, biên dịch bằng `npm test` trước khi đo. Cấu hình đối chứng dùng `SEAMNEST_MIXED=1` và tắt cả `SEAMNEST_ALNS` lẫn `SEAMNEST_SPAN`. Để tái hiện cấu hình ALNS đã đo, dùng các lệnh dưới đây. Khi đo lại, chọn một thư mục kết quả chưa tồn tại để giữ nguyên dữ liệu của lần trước.

```sh
SEAMNEST_ALNS=1 SEAMNEST_SPAN=0 .venv/bin/python -m engine.cli data/iu/train/set_000445.json --quality auto --seconds 110 -o .cache/445-alns.json
.venv/bin/python -m engine.cli data/iu/train/set_000445.json --check .cache/445-alns.json
.venv/bin/python tests/audit_polygons.py data/iu/train/set_000445.json .cache/445-alns.json
.venv/bin/python scripts/benchmark_alns.py .cache/alns-probe --probe
.venv/bin/python scripts/benchmark_alns.py .cache/alns-full
```

Thêm `--part pilot` hoặc `--part rest` để chạy riêng từng nhóm. Lần đo đầy đủ lưu cả hai sơ đồ trước và sau ALNS để đối chiếu. Trên web, chế độ Thi đấu còn thử thứ tự mảnh theo kích thước khi `SEAMNEST_SPAN=1`. Lượt này chạy trước ALNS và có thể thay đổi thời gian còn lại.
