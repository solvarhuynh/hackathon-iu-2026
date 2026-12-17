# Thêm bộ trong 15 giây trên web

Mỗi mẫu được xếp trên một tấm 6.000 × 1.500 mm. Thứ hạng phụ thuộc vào **tổng diện tích vải thừa**. Một bộ tăng thêm ở mẫu 701 dùng 0,429799 m², còn một bộ ở mẫu 061 dùng 0,536713 m². Vì vậy cần đối chiếu cùng danh sách đầu vào và cộng theo diện tích thực của từng bộ.

## Kết quả

So với [mốc Cân bằng trước](../models/benchmarks/evaluation.csv), [lịch mới](../models/benchmarks/balanced-15.csv) xếp thêm **46 bộ**, tận dụng thêm **19,752 m²** trên 1.800 m² vải. Tỷ lệ dùng vải tăng 1,0973 điểm phần trăm. Phần vải thừa giảm 6,06%. Cùng ngân sách tối đa 15 giây, thời gian giải trung bình tăng từ 7,37 lên 13,16 giây.

| Nhóm | Bộ cũ | Bộ mới | Tăng / giữ / giảm | Tỷ lệ mới | WA mới (m²) | WA giảm (m²) |
|---|---:|---:|---:|---:|---:|---:|
| 48 mẫu thử tham số | 932 | 942 | 10 / 38 / 0 | 83,2395% | 72,4052 | 4,2101 |
| 152 mẫu tiếp theo | 2.855 | 2.891 | 38 / 112 / 2 | 82,8931% | 234,0227 | 15,5415 |
| Cả 200 mẫu | 3.787 | 3.833 | 48 / 150 / 2 | 82,9762% | 306,4279 | 19,7516 |

### Chạy lại đối chứng

Tắt lịch mới rồi chạy lại từ đầu trên cùng máy, bốn tiến trình và cùng hạn 15 giây. [Số bộ từng tệp](../models/benchmarks/balanced-control-15.csv) khớp mốc lưu trên 200/200 đầu vào. Chênh lệch về số bộ và WA vẫn giữ nguyên. Thời gian thực tế phụ thuộc tải máy.

| Bản cũ chạy lại | Số mảnh | Trung bình (s) | Trung vị (s) | p95 (s) | Lâu nhất (s) |
|---|---:|---:|---:|---:|---:|
| 48 mẫu | 20.566 | 6,1858 | 5,5266 | 10,1382 | 14,8587 |
| 152 mẫu | 67.140 | 7,3358 | 6,9767 | 13,1219 | 14,9129 |
| 200 mẫu | 87.706 | 7,0598 | 6,6171 | 12,5047 | 14,9129 |

So với [thử nghiệm dời mảnh 15 giây](../models/benchmarks/relocate-15.csv) đạt 82,5281%, lịch mới tăng 16 bộ và giảm 8,0669 m². Trong 200 mẫu, 21 mẫu tăng, 174 giữ nguyên, 5 giảm. Kết quả tính trên toàn bộ lượt chạy của từng phiên bản. Không chọn nghiệm tốt hơn giữa các phiên bản để báo cáo.

### Kiểm tra bản mới

| Nhóm | Mảnh kiểm tra | Trung vị (s) | p95 (s) | Lâu nhất (s) | Khe nhỏ nhất (mm) | Lỗi |
|---|---:|---:|---:|---:|---:|---:|
| 48 | 20.795 | 14,1116 | 14,8574 | 14,8578 | 1,010 | 0 |
| 152 | 67.932 | 14,8555 | 14,8602 | 14,9066 | 1,010 | 0 |
| 200 | 88.727 | 14,8552 | 14,8587 | 14,9066 | 1,010 | 0 |

Đo từ lúc gọi hàm giải đến khi trả về phương án, gồm kiểm tra ứng viên. Đọc đầu vào, ghi kết quả, kiểm toán độc lập, thời gian chờ máy chủ và truyền dữ liệu được tính riêng khỏi đồng hồ này. Mỗi JSON sau khi đọc lại đều qua [bộ kiểm hình học](../engine/geometry.py) và [kiểm tra độc lập bằng NumPy](../tests/audit_polygons.py). Cả 200 mẫu đều là đa giác. Mốc 110 giây [83,4546%](../models/benchmarks/mixed-110.csv) được đo riêng. Cả hai mốc đều dùng dữ liệu công khai đã dùng nhiều lần khi nghiên cứu. Chưa có điểm tập ẩn.

## Vì sao thay thứ tự tìm kiếm?

Khi còn thiếu một bộ, thay đổi các mảnh tiếp xúc với nhau có thể giúp giải bài toán nén dễ hơn. Hai lần dựng với cùng hướng, độ mịn, mục tiêu và hạt giống thường gặp đúng một nút thắt. [Lịch 15 giây](../engine/core.py) dành thời gian sớm cho các cách tiếp xúc khác nhau.

1. Sau ba lượt khởi tạo do XGBoost sắp thứ tự và các bước căn dải, giữ đồng thời bốn cách xếp. Ước tính số mảnh khi dùng kín tấm bằng diện tích tấm nhân số mảnh mỗi bộ, chia diện tích một bộ. Nếu kết quả trên 590, thử thêm sáu nhánh ở dải 2,2 mm.
2. Tính phần diện tích của các mảnh nhỏ hơn 5.000 mm², có tính số bản sao. Nếu phần này vượt 8%, thử dựng với dây cung lùi 0,4 mm trước, sau đó 1,2 mm. Nếu không, đảo thứ tự. Hai độ lùi chỉ dùng khi tạo phương án thử. Bước xác nhận đo khoảng cách trên đường biên gốc với khe 1 mm.
3. Tìm thứ tự cột cho hai loại mảnh, thử xếp lệch cột, thử cột nghiêng, sau đó đổi độ mịn nếu còn giờ. Mỗi lần thêm được một bộ hoàn chỉnh, tăng mục tiêu thêm một. Khi hết giờ giữ phương án hợp lệ tốt nhất đã tìm được trong lượt này.
4. Chỉ bật cho đầu vào thuộc miền dự đoán của mô hình, chế độ `auto`, 15 giây, khe 1 mm, không khóa mảnh. Các đầu vào khác giữ lịch tương ứng. Trình giải ngoại tuyến chỉ nhận hình học và cấu hình.

Ở 48 mẫu được cải thiện, lần đầu đạt số bộ cuối cùng đến từ dời mảnh ở 33 mẫu, xếp xen kẽ ở 7 mẫu, giữ nhiều phương án ở 5 mẫu và xếp cột ở 3 mẫu. Đây là thống kê lượt tìm thấy nghiệm, chưa tách riêng đóng góp nhân quả của từng bước.

Hai mẫu giảm là **613** từ 15 xuống 14 bộ và **221** từ 30 xuống 29 bộ. Lịch trước tìm được bộ cuối ở bước nén và xoay đồng thời. Trong nhật ký bản mới, cả hai đều hết thời gian trước bước này. Hướng thử tiếp theo là ước lượng mức độ khó của việc nén từ hình học ban đầu và giữ một phần thời gian cho bước đó. Cần chọn tham số trên dữ liệu huấn luyện và kiểm tra trên đầu vào mới.

## Kiểm tra trên web

Chọn sáu mẫu để thử đường đi từ giao diện hoặc API tới tệp xuất trên máy chủ Modal. Mẫu 000 mở đầu phần trình diễn. Ba mẫu 061, 371 và 701 kiểm tra các phương án thêm bộ. Hai mẫu 221 và 613 kiểm tra các trường hợp giảm trên máy đo. Cả hai lần đều dùng chế độ Cân bằng 15 giây và khe 1 mm. Đọc lại 12 JSON tải từ máy chủ và đối chiếu bằng cả hai bộ kiểm tra. Chỉ dùng sáu trường hợp này để kiểm tra triển khai.

| Mẫu | Bộ trước | Bộ sau | Dùng vải trước | Dùng vải sau | Khe nhỏ nhất sau (mm) |
|---|---:|---:|---:|---:|---:|
| 000 | 30 | 31 | 83,6428% | 86,4309% | 1,017284 |
| 061 | 13 | 14 | 77,5251% | 83,4886% | 1,020652 |
| 371 | 17 | 18 | 81,9958% | 86,8190% | 1,034934 |
| 701 | 17 | 18 | 81,1842% | 85,9597% | 1,022508 |
| 221 | 30 | 29 | 85,8492% | 82,9875% | 1,010000 |
| 613 | 15 | 14 | 82,4595% | 76,9622% | 1,010000 |

[Mở mẫu 701](https://buinguyennguyenkhang03102006--seamnest.us-east.modal.run/?sample=701). Phần So sánh cho phép xem hai phương án của cùng lần giải. Trên tấm này, thêm 16 mảnh đủ một bộ giúp giảm phần thừa 0,429799 m². Với đơn 280 bộ, nếu chỉ mua tấm nguyên, số tấm giảm từ 17 còn 16. Tại giá giả định 85.000 đ/m², một tấm 9 m² trị giá 765.000 đ. Hai con số đo hai việc khác nhau, một bên là phần vải tận dụng thêm trên mỗi tấm, một bên là chi phí mua nguyên tấm cho cả đơn.

Phiếu QR trên điện thoại nhận đúng 288 mảnh đã xuất từ phương án được chọn trên web. [Kiểm thử chuyển phiếu](../tests/handoff.py) đối chiếu trực tiếp toàn bộ danh sách tọa độ, mã mảnh và số bộ, thử báo lỗi từng mảnh, kết nối lại và thu hồi phiếu. Camera trong phép thử dùng luồng video giả lập trên Chrome. Trang Thực hành dùng dữ liệu được giải riêng tại bước đóng gói.

## Tái lập

Đã sao lưu mã và các mốc trước khi thử ở thư mục làm việc có HEAD `b056c8f` cùng những thay đổi chưa ghi vào Git. Đo trên Apple M1, bốn tiến trình, đúng thứ tự [holdout.csv](../models/benchmarks/holdout.csv). Tham số cố định trước khi chạy 152 mẫu tiếp theo. [Chương trình đo](../scripts/benchmark_sprint.py) lưu JSON riêng cho từng mẫu, sau đó kiểm tra lại số bộ, số mảnh, khe và WA trước khi tạo [báo cáo](../models/benchmarks/balanced-15.json). Cột `winner` ghi mã phương pháp đầu tiên đạt số bộ cuối cùng. Cột `found_s` là thời điểm đạt được số bộ đó. Cột `seconds` đo cả lượt giải.

```sh
npm test
out=$(mktemp -d .cache/balanced-XXXXXX)
for part in pilot rest combine
do
  .venv/bin/python scripts/benchmark_sprint.py "$out" "$part"
done
```

Để chạy bản đối chứng, tạo thư mục mới và thêm `--control` vào cuối lệnh Python ở cả ba bước. Trên web, `npm run demo` tự bật lịch mới ở chế độ Cân bằng 15 giây. Dùng `SEAMNEST_SPRINT=0 npm run demo` để tắt. CLI ngoại tuyến nhận cờ tường minh.

```sh
out=$(mktemp -d .cache/case-XXXXXX)
SEAMNEST_SPRINT=1 .venv/bin/python -m engine.cli data/iu/train/set_000701.json --quality auto --seconds 15 -o "$out/701.json"
.venv/bin/python -m engine.cli data/iu/train/set_000701.json --check "$out/701.json"
.venv/bin/python tests/audit_polygons.py data/iu/train/set_000701.json "$out/701.json"
```
