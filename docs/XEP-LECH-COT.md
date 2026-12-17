# Xếp lệch cột trên tấm 6.000 × 1.500 mm

## Kết quả ngày 17/12/2026

**3.846 bộ, tận dụng 83,1860% vải, tổng diện tích thừa 302,6525 m².** So với [bản dời mảnh 90 giây](../models/benchmarks/relocate-90.csv), xếp thêm 8 bộ, giảm 3,2541 m² vải thừa và tăng 0,1808 điểm phần trăm. Số tấm đạt từ 85% tăng từ 56 lên 61. Vẫn chỉ có một tấm đạt từ 90%.

Cùng Apple M1, bốn tiến trình, Cân bằng 90 giây mỗi tệp, khe 1 mm và cùng thứ tự [200 mẫu công khai](../models/benchmarks/holdout.csv). Chọn cấu hình trên 48 mẫu đầu, giữ nguyên mã và kiểm tra mã băm trước khi chạy 152 mẫu còn lại. Cả hai nhóm đã được dùng so sánh các phiên bản. Chưa có điểm tập ẩn.

| Nhóm | Số bộ trước → sau | Tăng / giữ / giảm | Tận dụng trước → sau | WA trước → sau (m²) |
|---|---:|---:|---:|---:|
| 48 đầu | 943 → 947 | 4 / 44 / 0 | 83,2693% → 83,5817% | 72,2766 → 70,9269 |
| 152 sau | 2.895 → 2.899 | 8 / 140 / 4 | 82,9218% → 83,0610% | 233,6299 → 231,7256 |
| **200** | **3.838 → 3.846** | **12 / 184 / 4** | **83,0052% → 83,1860%** | **305,9066 → 302,6525** |

| Nhóm | Trung bình (s) | Trung vị (s) | p95 (s) | Tối đa (s) | Mảnh đã kiểm tra |
|---|---:|---:|---:|---:|---:|
| 48 đầu | 34,560 | 24,910 | 89,856 | 89,857 | 20.917 |
| 152 sau | 46,518 | 37,672 | 89,859 | 89,863 | 68.090 |
| **200** | **43,648** | **35,612** | **89,859** | **89,863** | **89.007** |

[Chi tiết từng tấm](../models/benchmarks/columns-90.csv). Cả 200 JSON hợp lệ sau khi ghi và đọc lại. Không có đề xuất sai hình học bị từ chối. Chương trình NumPy độc lập kiểm tra cả các sơ đồ trước và sau lượt mới. Khe nhỏ nhất ở kết quả cuối là 1,010000 mm.

### Đóng góp trong cùng lần chạy

Ngay trước khi thử xếp lệch cột ở lượt 33, bộ giải có 3.834 bộ, WA 307,1771 m². Lượt mới chạy trên 195 tấm và thêm 12 bộ, giảm 4,5246 m². Năm tấm đã hết thời gian trước lượt mới. Bốn trong năm tấm đó giảm một bộ so với lần đo cũ, gồm `set_000247`, `set_000133`, `set_000584` và `set_000788`. Chênh lệch này làm tăng WA 1,2705 m². Trên từng tấm, bộ giải luôn giữ phương án hợp lệ tốt nhất trong lần chạy hiện tại.

Thời gian trung bình toàn bộ lần đo cũ là 22,221 giây. Trong lần mới, các lượt trước khi xếp cột dùng trung bình 30,449 giây. Riêng các lượt xếp cột dùng thêm trung bình 13,199 giây trên 200 tệp. Có 28 tệp dùng trên 89 giây. Số bộ có thể thay đổi theo tải máy. Giới hạn thời gian giữ nguyên trong cả hai lần đo.

| Dải yêu cầu | Loại lượt | Mẫu tăng, theo ba số cuối | Số bộ tăng | WA giảm (m²) |
|---|---|---|---:|---:|
| 2,50 mm | Thường | 371, 624 | 2 | 0,689049 |
| 2,20 mm | Thường | 511 | 1 | 0,262277 |
| 4,10 mm | Thử thêm góc nghiêng | 721, 045, 777, 492 | 4 | 1,827003 |
| 2,85 mm | Thử thêm góc nghiêng | 687, 246 | 2 | 0,721331 |
| 3,25 mm | Thường | 168, 562 | 2 | 0,794662 |
| 2,70 mm | Thử thêm góc nghiêng | 870 | 1 | 0,230275 |

Các lượt chạy tuần tự. Một thành công được tính cho lượt tìm thấy trước tiên. Cột cuối cho thấy phần tiết kiệm thực tế của lượt đó trong lịch đã chọn.

### Một tấm thêm đủ 20 mảnh

![So sánh hai phương án trên tấm 371](so-sanh-371.svg)

Trên tấm 371, mỗi bộ cần bốn mảnh lớn màu cam. Trước lượt 33, một phần các mảnh này nằm ngang. Sau lượt 33, các mảnh cam tạo dãy cột lệch nhau, các mảnh nhỏ lấp hai đầu dãy. Số bộ tăng từ 17 lên 18, tỷ lệ dùng vải tăng từ 82,00% lên 86,82%. Khi chạy lại ngoại tuyến qua đầu vào chuẩn, CLI trả 360 mảnh trong 12,256 giây tính cả khởi động và ghi tệp. Khe nhỏ nhất đo độc lập là 1,016782 mm.

## Mốc 85% còn cách bao xa

Tổng WA phải giảm thêm **32,6525 m²** để còn 270 m². Dùng diện tích bộ và cận trên từng tệp trong [bảng đánh giá](../models/benchmarks/evaluation.csv), sắp cơ hội thêm bộ theo diện tích giảm dần cho cận ít nhất 39 bộ nữa. Nếu mỗi tệp chỉ tăng một bộ, phải cải thiện ít nhất 42 tệp. Các cận chỉ xét diện tích và số bộ nguyên.

| Trần tỷ lệ của các bộ mới trong kịch bản | Tấm có thể tăng theo diện tích | Số bộ thêm tối đa theo kịch bản | Trung bình nếu xếp được tất cả |
|---|---:|---:|---:|
| 85% | 13 | 13 | 83,4829% |
| 86% | 38 | 38 | 84,1087% |
| 87% | 59 | 62 | 84,6109% |
| 88% | 92 | 98 | 85,4507% |

Tính cho từng tệp bằng cách giữ mọi bộ hiện có, cộng tối đa `max(0, min(upper, floor(trần × 9.000.000 / A)) − n)`, với trần viết dưới dạng tỷ lệ. Không có giả định rằng các bộ mới sẽ vừa về hình học. Ngay cả khi giải được mọi mục tiêu tới 87%, trung bình vẫn dưới 85%. Trong 12 tấm tăng, chỉ tấm 511 vượt 87% với 30 bộ và 87,4255%. Hướng tiếp theo cần kiểm chứng là cho hai loại mảnh lớn khác nhau dùng chung một dãy cột. Cách hiện tại chỉ tối ưu các bản sao cùng loại trong dãy.

## Thử riêng ảnh hưởng của cách xếp cột

[Bảng đối chứng](../models/benchmarks/column-controls.csv) gồm hai nhóm. Mỗi cặp thử dùng cùng mục tiêu, số nhánh tối đa 6, seed 841, dải, mức dịch biên và giới hạn 12 giây. Thống kê cả các lượt hết giờ. Không truyền tọa độ nghiệm cũ. Mọi phương án thành công đều được ghi ra tệp, đọc lại và qua hai bộ kiểm tra.

| Phép thử | Tắt xếp cột | Bật xếp cột |
|---|---:|---:|
| 48 mục tiêu, cùng dải 2,50 mm | 0 thành công, 3 hết giờ | 2 thành công, 3 hết giờ |
| Thử lại đúng 12 lượt đã tăng bộ, cùng dải của từng lượt | 0 thành công, 0 hết giờ | 12 thành công, 0 hết giờ |

Nhóm `pilot` lấy số bộ trong bản dời mảnh cũ cộng một cho mỗi tệp. Hai tệp thành công là 371 và 820, giảm WA 0,768152 m² nếu tính riêng hai đích này. Trong phép đo trọn lịch 90 giây, tệp 820 chỉ còn 8,790 giây cho phần mới và giữ ở 23 bộ. Kết quả riêng 24 bộ của tệp này không được cộng vào tổng 3.846.

Nhóm `effects` chọn sau khi biết 12 tệp đã tăng bộ. Mục đích là tái hiện nguyên nhân tăng trên chính các tệp này. Cả 12 JSON của bản bật trùng từng byte với 12 tệp của lần đo đầy đủ. Mười sơ đồ có tổng cộng 760 mảnh do bước xếp cột đặt trước khi nén. Hai sơ đồ 721 và 870 đi qua nhánh xếp từng mảnh. Việc cho các nhánh xếp cột cùng cạnh tranh thay đổi những nhánh được giữ ở các bước sau. Vì vậy không thể quy cả 12 bộ tăng cho việc trực tiếp đặt theo cột hay suy ra tỷ lệ thành công trên tệp mới từ nhóm này.

Để đối chứng, dùng hai bản biên dịch tạm của `engine/nest.cpp`. Bản `control` bỏ dòng gán `runs = columnRuns(id, target, tiltSpan)` và để trống danh sách các cách xếp cột. Bản `trace` cộng số mảnh `placed` vào `child.plan.pairs` sau `runs[index].place`. Trường ghép đôi này vốn bằng 0 ở lượt 33 và không tham gia xếp hạng. Gọi `trial` với `mode=33`, `seconds=12`, `target` và `step` trong CSV, dùng `variant` làm `rounds`. Đây là phép đo riêng ngoài lịch thi. Bộ giải chạy thực tế không đọc CSV.

### Những lựa chọn đã loại

Trên 48 mục tiêu đầu, thử tạm đổi chiều rộng khổ dựng thêm 1,8%, bớt 1,8%, thêm 3,4% hoặc bớt 2,9%, rồi trả về khổ thật trước khi nén. Cả bốn lượt không thêm bộ. Ép mọi loại đủ điều kiện phải xếp cột cũng không thêm bộ. Khi chỉ bắt buộc loại đầu, một tệp tăng. Thử cho phép chọn thứ tự đặt giữa những loại gần nhau về diện tích chỉ tìm thêm được tệp 820 trong các lượt thử. Hai biến thể dịch và xoay nhóm lân cận trên năm ca gần đạt cũng không thêm bộ. Các thử nghiệm thăm dò dùng thời gian khác nhau và chỉ dùng để chọn cơ chế đưa vào lịch đo.

### Chạy riêng năm tấm sát hạn

Chạy lại từ dữ liệu gốc qua CLI, đầu vào chuẩn, Cân bằng 110 giây, tối đa hai tiến trình đồng thời. Đo cả thời gian khởi động và ghi JSON. Tất cả đều qua kiểm tra bằng hình gốc và NumPy.

| Tấm | Mốc cũ 90 s | Lịch mới 90 s | Chạy riêng 110 s | Giây thực tế | Khe nhỏ nhất (mm) |
|---|---:|---:|---:|---:|---:|
| 820 | 23 | 23 | 24 | 91,0545 | 1,016210 |
| 247 | 34 | 33 | 34 | 78,6752 | 1,020917 |
| 133 | 29 | 28 | 29 | 76,3503 | 1,017349 |
| 584 | 29 | 28 | 29 | 99,6313 | 1,015214 |
| 788 | 15 | 14 | 15 | 50,0869 | 1,024264 |

Nhóm này được chọn vì có bốn tấm giảm và một tấm đã thêm được bộ khi thử riêng. Đổi cả số tiến trình và giới hạn nên chưa thể tách riêng tác động của thời gian. Bảng 200 tệp vẫn dùng nguyên kết quả 90 giây. Chưa đo đủ 200 tệp ở 110 giây.

## Vì sao xếp theo cột

Trên tấm 025, bốn bản sao của một loại mảnh dài chiếm khoảng 48% diện tích mỗi bộ. Nếu mỗi lần đặt để lại một khe hẹp, khe ấy lặp lại ở nhiều vị trí. Dời một mảnh nhỏ ở cuối thường không thu hồi được phần diện tích này. Lượt mới thử quyết định cùng lúc hướng và độ cao của cả dãy cột, sau đó dùng lại bộ giải liên tục để đưa tất cả các mảnh về đúng kích thước vải.

### Cách tìm dãy cột

- Với một loại mảnh, lấy hai hướng cách nhau 180°. Mỗi cột gồm các bản sao cùng hướng, lặp dọc theo chiều 1.500 mm. Xét loại có diện tích từng mảnh trên 14.000 mm², chiều cao ít nhất 1,25 lần chiều rộng ở hướng đang thử, đủ 2 đến 20 bản sao trong một cột và đủ số lượng cho ít nhất hai cột. Nếu không có cột phù hợp, vẫn có các nhánh xếp từng mảnh.
- Chia khổ vải thành H dải. Chiều cao dải thực tính từ khổ vải gồm phần đệm và H nguyên. Một trạng thái gồm hướng và dải bắt đầu. Với cột cao h dải có 2 × (H − h + 1) trạng thái. Cột đầu tiên bám biên của các loại đã đặt. Với hai cột liền nhau, tính bước dịch ngang từ hiệu lớn nhất giữa biên phải cột trước và biên trái cột sau trên các dải chung.
- Gọi D(a, b) là bước dịch giữa hai trạng thái và xⱼ(b) là vị trí ngang nhỏ nhất của cột j khi chọn trạng thái b. Quy hoạch động tính xⱼ(b) = minₐ [xⱼ₋₁(a) + D(a, b)]. Truy ngược từ trạng thái có x nhỏ nhất để dựng cả dãy. Dùng chung bảng cho nhiều độ dài dãy. Một số nhánh giữ lại các bản sao để xếp ngang hoặc lấp khoảng trống ở đầu cột.
- Lượt nghiêng thử thêm các góc ±0,03, ±0,06 và ±0,09 radian quanh hướng ban đầu. Giữa hai bản sao cùng cột có thể chừa thêm 0, 3 hoặc 6 dải. Xét bước dịch bình quân của một cặp lặp lại, phần chiều rộng còn thừa và bề rộng cột để chọn hai phương án thử. Mảnh ngoài dãy vẫn được chọn hướng như trước.
- Với S trạng thái và C cột, phần quy hoạch động tốn thời gian O(CS²) và bộ nhớ O(CS) cho mỗi tiền tố, sau khi tính bảng bước dịch. Chỉ tạo bảng khi H ≤ 1.000 và tổng mục tiêu ≤ 1.800 mảnh. Lượt 33 giữ tối đa sáu nhánh, gồm cả các nhánh tạo bằng cách đặt từng mảnh thông thường.

**Phạm vi bảo đảm.** Công thức tối ưu vị trí cột cuối trên mô hình tiếp xúc giữa hai cột liền nhau. Các mặt cắt lấy mẫu có thể bỏ sót va chạm, kể cả với cột xa hơn. Sau khi dựng phải kiểm tra toàn bộ đa giác. [Bộ dời mảnh](DOI-MANH.md) dùng L-BFGS, dịch, xoay và tìm vùng trống khác nếu cần. C++ kiểm tra lại cạnh và giao cắt. Python chỉ nhận đủ bộ hợp lệ với khe theo cấu hình. Lần đo còn ghi và đọc lại JSON rồi kiểm tra độc lập bằng NumPy. Không thay đổi khoảng cách tối thiểu, mép, hình dạng hay thứ tự đỉnh.

## Lịch chạy

Bật bằng `SEAMNEST_COLUMNS=1`, chọn **Cân bằng**, khe **1 mm**, thời gian **90 giây**. Cờ áp dụng trên đầu vào thuộc miền IU mà bộ chọn nhận diện, không có mảnh khóa, ngân sách từ 90 giây. Các điều kiện cụ thể nằm trong [predict.py](../engine/predict.py) và [core.py](../engine/core.py). Tùy chọn này tự bật lịch dời mảnh trước. Trên đầu vào khác hoặc thời gian ngắn hơn, cờ riêng này không thay đổi lịch. Mặc định 15 giây và Demo IU giữ nguyên.

Sau khi chạy các lượt cũ, thử các dải theo thứ tự 2,50 và 2,20 mm, nghiêng 4,10 và 2,85 mm, thường 3,25 mm, nghiêng 2,70 mm. Từng lượt có tối đa 12 giây trong thời gian còn lại, khởi tạo từ hình học gốc và lấy số bộ hợp lệ tốt nhất vừa tìm được cộng một làm mục tiêu. Mỗi lần thành công sẽ nâng mục tiêu kế tiếp. Bộ giải không tra cứu theo tên tệp, mã mảnh hoặc bảng điểm. Giới hạn 90 giây là ngân sách đo của nhóm. Đề cho 120 giây tính cả đọc và ghi.

### Chạy lại

Sau khi cài môi trường và biên dịch với `npm test`, có thể giải ngoại tuyến. Ví dụ dùng trực tiếp lệnh sau từ thư mục gốc.

```sh
SEAMNEST_COLUMNS=1 .venv/bin/python -m engine.cli data/iu/train/set_000371.json --quality auto --seconds 90 -o .cache/columns-371.json
.venv/bin/python -m engine.cli data/iu/train/set_000371.json --check .cache/columns-371.json
.venv/bin/python tests/audit_polygons.py data/iu/train/set_000371.json .cache/columns-371.json
```

Đo lại vào một thư mục mới. Kiểm tra 48 mẫu, sau đó giữ nguyên mã và cấu hình cho 152 mẫu còn lại.

```sh
out=$(mktemp -d .cache/columns-XXXXXX)
.venv/bin/python scripts/benchmark_biaxial.py pilot --ranked columns --seconds 90 --workers 4 --output "$out"
.venv/bin/python scripts/benchmark_biaxial.py rest --ranked columns --seconds 90 --workers 4 --output "$out"
.venv/bin/python scripts/benchmark_biaxial.py report --output "$out"
```

Mỗi nhóm có `before/`, `after/` và `results.csv`. Báo cáo cuối ghi `columns.csv` trong thư mục vừa tạo. `prior_n` và `prior_wa` lấy từ mốc 90 giây lần trước sau khi giải. `before` và `old_wa` lấy ngay trước lượt 33 trong lần đo mới. `column_steps` ghi dải của từng lượt thêm bộ. Tất cả cột diện tích trong CSV dùng mm². Thời gian `seconds` tính trong hàm giải với cả bước kiểm tra ứng viên. Phần xuất tệp đo và kiểm tra NumPy diễn ra riêng.

[Mã xếp cột](../engine/columns.hpp) · [Tạo và chọn nhánh](../engine/nest.cpp) · [Dời mảnh và kiểm tra](../engine/relocate.hpp) · [Lịch tìm kiếm](../engine/core.py) · [Kiểm thử](../tests/test_columns.py)
