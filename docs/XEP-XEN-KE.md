# Xếp xen kẽ hai loại mảnh trên cùng một dãy

Trên tấm 846, cách xếp theo từng loại để lại một khoảng dài giữa các hàng màu cam. Đổi thứ tự cột giúp các mảnh xanh lọt vào chỗ hẹp dọc cạnh mảnh cam. Khi xếp lại cả tấm, bộ giải đặt được thêm 24 mảnh, vừa đủ bộ thứ 36. Hai hình dưới đây dùng cùng tỷ lệ và cùng màu cho mỗi loại mảnh.

![Tấm 846 từ 840 lên 864 mảnh](so-sanh-846.svg)

## Cách chạy

Dùng `SEAMNEST_MIXED=1 npm run demo`, chọn **Cân bằng**, khe **1 mm** và **90 giây** hoặc **110 giây**. Cờ này đã bao gồm các bước xếp hạng, dời mảnh và xếp lệch cột. Lịch mặc định 15 giây giữ nguyên. Các trường hợp có mảnh khóa, hình tròn hoặc không thuộc phạm vi của bộ chọn IU vẫn dùng các cách xếp phù hợp trước đây.

Sau khi đã cài phụ thuộc và biên dịch bằng `npm test`, có thể chạy ngoại tuyến từ thư mục gốc. Ví dụ sau đọc dữ liệu từ đầu vào chuẩn và ghi tệp mới trong thư mục tạm.

```sh
out=$(mktemp -d .cache/mixed-XXXXXX)
SEAMNEST_MIXED=1 .venv/bin/python -m engine.cli - --quality auto --seconds 110 \
  -o "$out/result.json" < data/iu/train/set_000674.json
.venv/bin/python -m engine.cli data/iu/train/set_000674.json --check "$out/result.json"
.venv/bin/python tests/audit_polygons.py data/iu/train/set_000674.json "$out/result.json"
```

## Cách đặt mảnh

1. Xét các loại mảnh theo thứ tự của bộ dựng. Lấy hai loại đầu có diện tích mỗi mảnh trên 14.000 mm², chiều cao ít nhất 1,25 lần chiều rộng, xếp được 2 đến 20 bản sao theo chiều dọc và đủ số lượng cho ít nhất hai cột. Nếu không đủ hai loại thì bỏ qua lượt này.
2. Với hai cột liên tiếp A và B, đặt `sA` và `sB` là số dải còn trống theo chiều dọc. Độ lệch dọc khả dĩ của B so với A nằm trong `[-sA, sB]`. Với từng độ lệch và từng cặp hướng xoay, lấy giá trị lớn nhất của biên phải A trừ biên trái B trên các dải chung. Lập bảng riêng cho A→A, A→B, B→A và B→B.
3. Ở lượt 34, thử tối đa tám thứ tự. Có thể dồn cột dư về đầu hoặc cuối dãy, rải theo tỷ lệ số cột, hoặc giữ lại vài bản sao để xếp riêng. Với mỗi thứ tự, quy hoạch động tìm tọa độ ngang nhỏ nhất cho từng cặp hướng xoay và độ lệch dọc của cột hiện tại. Truy ngược từ cột cuối để đặt cả dãy.
4. Xếp nốt các bản sao của cả hai loại trước khi chấm điểm nhánh. Giữ tối đa sáu cách xếp, đặt các loại còn lại rồi dời và xoay các mảnh để đưa về khổ thật. Biên theo dải chỉ dùng để sinh phương án. Vẫn phải kiểm tra toàn bộ đa giác gốc, kể cả các mảnh thuộc cột không kề nhau.
5. Bộ giải luôn nhắm tới `n + 1` bộ từ phương án hợp lệ đang giữ. Nếu mục tiêu cần từ 88% diện tích tấm, thử xen kẽ trước các lượt dời mảnh dài. Với mục tiêu thấp hơn, thử sau xếp lệch cột. Mỗi lần thử dùng dải 2,50 mm và tối đa 20 giây trong ngân sách chung.

Ở mức **110 giây**, bộ giải dành 90 giây đầu cho lịch trên. Trong tối đa 20 giây cuối, nó tự tìm thứ tự cột. Trạng thái gồm số cột A và B đã dùng, loại cột cuối, hướng xoay và một trong 13 vị trí dọc lấy mẫu. Một lần tìm ưu tiên chiều dài ngắn nhất, lần thứ hai cộng chi phí bằng 3,8% chiều rộng cột nếu hai cột kề nhau cùng loại. Mỗi lần lấy tối đa ba thứ tự ứng với ba cặp số lượng, loại bỏ thứ tự trùng, rồi tính lại vị trí trên toàn bộ dải. Nếu tích hai số cột vượt 2.500 thì bỏ qua để giới hạn bộ nhớ. Khi hết giờ hoặc không tìm được mục tiêu, giữ nghiệm đã kiểm tra.

Mã chính nằm trong [columns.hpp](../engine/columns.hpp), [nest.cpp](../engine/nest.cpp), [relocate.hpp](../engine/relocate.hpp) và [core.py](../engine/core.py). Bộ giải nhận hình học và số bộ cần tìm. Nó không đọc tên mẫu, lịch sử hay bảng kết quả.

## Kết quả 90 giây ngày 17/12/2026

Cùng Apple M1, bốn tiến trình, khe 1 mm, [200 tấm công khai](../models/benchmarks/holdout.csv) theo đúng thứ tự. Kiểm tra mã băm của chương trình, mô hình và dữ liệu đối chứng trước khi chuyển từ 48 tấm đầu sang 152 tấm sau. Cả hai nhóm đã được dùng so sánh các phiên bản. Chưa có điểm tập ẩn.

| Nhóm | Số bộ trước → sau | Tăng / giữ / giảm | Tận dụng trước → sau | WA trước → sau (m²) |
|---|---:|---:|---:|---:|
| 48 đầu | 947 → 949 | 2 / 46 / 0 | 83,5817% → 83,7102% | 70,9269 → 70,3719 |
| 152 sau | 2.899 → 2.907 | 7 / 145 / 0 | 83,0610% → 83,3018% | 231,7256 → 228,4310 |
| **200** | **3.846 → 3.856** | **9 / 191 / 0** | **83,1860% → 83,3998%** | **302,6525 → 298,8029** |

| Nhóm | Trung bình (s) | Trung vị (s) | p95 (s) | Tối đa (s) | Mảnh kiểm tra |
|---|---:|---:|---:|---:|---:|
| 48 đầu | 33,490 | 27,313 | 80,275 | 89,857 | 20.973 |
| 152 sau | 39,750 | 31,604 | 89,857 | 89,861 | 68.318 |
| **200** | **38,248** | **30,421** | **89,857** | **89,861** | **89.291** |

Từ [xếp lệch cột](../models/benchmarks/columns-90.csv) sang [xếp xen kẽ](../models/benchmarks/mixed-90.csv), tổng WA giảm **3,8496 m²**, tỷ lệ tăng **0,2139 điểm phần trăm**. Số tấm đạt từ 85% tăng từ 61 lên 66. Một tấm đạt từ 90%. Cả 200 tệp hợp lệ sau khi ghi, đọc lại và kiểm tra độc lập bằng NumPy. Khe nhỏ nhất 1,010000 mm. Không có đề xuất sai hình học bị loại. Thời gian trong bảng đo từ khi gọi hàm giải đến lúc trả kết quả. Có 17 tấm dùng trên 89 giây.

### Phần tăng trực tiếp

Lượt xen kẽ chạy trên 188 tấm, dùng trung bình 1,469 giây tính trên cả 200 tấm. Ba lần thành công đặt trước tổng cộng 255 mảnh theo cột rồi hoàn tất cả sơ đồ, giảm 0,925884 m² vải thừa.

| Tấm | Bộ | Tận dụng | Mảnh đặt theo cột | Thời gian lượt mới (s) | Khe nhỏ nhất (mm) |
|---|---:|---:|---:|---:|---:|
| 846 | 35 → 36 | 85,91% → 88,37% | 111 | 5,586 | 1,017613 |
| 820 | 23 → 24 | 85,37% → 89,08% | 72 | 5,513 | 1,018556 |
| 611 | 20 → 21 | 82,42% → 86,55% | 72 | 1,967 | 1,032275 |

Bảy bộ chênh lệch còn lại xuất hiện trên các tấm 247, 133, 873, 788, 251 và 191. Riêng 251 tăng hai bộ. Các tấm này đã có số bộ cao hơn ở những lượt khác. Thời gian của từng lượt và số lượt hoàn thành thay đổi theo tải máy, nên không thể quy toàn bộ mức tăng cho xếp xen kẽ.

### Đối chứng cùng mục tiêu

[Bảng đối chứng](../models/benchmarks/mixed-controls.csv) gồm 96 dòng thử hai cách trên 48 tấm đầu, sau đó hai dòng thử lại tấm 611 đã biết có cải thiện. Từng cặp cùng số bộ mục tiêu, cùng dải 2,50 mm, tối đa sáu nhánh, seed 841, biến thể 2 và giới hạn 20 giây. Chạy riêng từng lượt, không truyền tọa độ đã có. Các kết quả thành công đều qua kiểm tra sau khi đọc lại JSON.

- Trên 48 tấm đầu, lấy số bộ của bản xếp lệch cột cộng một. Lượt 33 đạt mục tiêu trên 820 và hết giờ trên 846. Lượt 34 đạt trên 820 và 846, không lượt nào hết giờ.
- Trên tấm 611, lượt 33 dừng sau 1,543 giây và chưa xếp được 21 bộ. Lượt 34 đạt 21 bộ sau 1,585 giây. Tấm này được chọn sau khi đo, chỉ dùng để kiểm tra khả năng lặp lại.
- Ba JSON thành công của lượt 34 trùng từng byte với kết quả lần chạy 90 giây. Tấm 820 cũng có nghiệm bằng cách cũ nếu còn đủ giờ. Chưa thể kết luận cách cũ không giải được tấm 846 khi có thêm thời gian.

### Những cách đã thử riêng

Trên 48 mục tiêu đầu, bốn cách trộn hai loại ngay trong cùng cột đều không thêm bộ. Thử bỏ qua một loại, dùng hai cặp liên tiếp hoặc bắt đầu từ cặp sau cũng không thêm bộ. Các thử nghiệm này có lượt hết giờ sau 10 giây. Sau khi có mốc 90 giây mới, thử lại năm cấu hình với dải 2,20 và 3,25 mm, cùng các dải 4,10, 2,85 và 2,70 mm có xét thêm góc nghiêng ở các loại còn lại. Cả năm không cải thiện trên 48 mục tiêu mới.

Khi thử riêng cách tự chọn thứ tự cột trong 20 giây ở mục tiêu cao hơn mốc 90 giây một bộ, có một tấm tăng trên 48 tấm đầu và bốn tấm tăng trên 152 tấm sau. Tấm 020 hết giờ ở lượt thử này. Các phép thử riêng không được cộng vào kết quả chạy trọn lịch.

## Kết quả 110 giây ngày 17/12/2026

Chạy lại từ đầu cả 200 tệp với cùng máy, bốn tiến trình, thứ tự và khe như lần đo 90 giây. [Kết quả từng tấm](../models/benchmarks/mixed-110.csv) bao gồm cả hai tấm giảm. Không ghép các nghiệm tốt nhất từ nhiều lần chạy.

| Nhóm | Bộ ở 90 → 110 giây | Tăng / giữ / giảm | Tận dụng ở 110 giây | WA ở 110 giây (m²) | WA giảm (m²) |
|---|---:|---:|---:|---:|---:|
| 48 đầu | 949 → 949 | 1 / 46 / 1 | 83,7125% | 70,3622 | 0,0097 |
| 152 sau | 2.907 → 2.910 | 4 / 147 / 1 | 83,3732% | 227,4546 | 0,9764 |
| **200** | **3.856 → 3.859** | **5 / 193 / 2** | **83,4546%** | **297,8168** | **0,9862** |

| Nhóm | Trung bình (s) | Trung vị (s) | p95 (s) | Tối đa (s) | Mảnh kiểm tra |
|---|---:|---:|---:|---:|---:|
| 48 đầu | 39,910 | 31,256 | 92,460 | 107,233 | 20.952 |
| 152 sau | 44,589 | 36,041 | 96,764 | 109,859 | 68.377 |
| **200** | **43,466** | **34,846** | **95,485** | **109,859** | **89.329** |

Trước lượt tự chọn thứ tự, bộ giải có 3.854 bộ với WA 299,5706 m². Lượt này dùng trung bình 2,333 giây trên 200 tệp và trực tiếp thêm 5 bộ, giảm 1,7539 m². So với lần đo 90 giây riêng biệt, hai tấm 511 và 788 đã thiếu một bộ mỗi tấm khi bắt đầu lượt cuối. Cả hai đã dùng hơn 89,85 giây cho phần đầu và đều chưa tìm lại bộ thiếu ở lượt cuối. Chênh lệch này làm tăng WA 0,7677 m².

| Tấm | Bộ | Tận dụng | Mảnh đặt theo cột | Thời gian lượt cuối (s) | Khe nhỏ nhất (mm) |
|---|---:|---:|---:|---:|---:|
| 674 | 28 → 29 | 84,63% → 87,65% | 126 | 2,605 | 1,015354 |
| 734 | 16 → 17 | 80,42% → 85,44% | 80 | 9,009 | 1,018537 |
| 351 | 26 → 27 | 80,21% → 83,30% | 78 | 1,791 | 1,031385 |
| 766 | 14 → 15 | 79,61% → 85,30% | 68 | 4,391 | 1,022912 |
| 647 | 31 → 32 | 82,69% → 85,36% | 94 | 9,552 | 1,017860 |

![Tấm 674 từ 420 lên 435 mảnh](so-sanh-674.svg)

Cả 200 JSON qua kiểm tra độc lập sau khi xuất. Khe nhỏ nhất 1,010000 mm, không có đề xuất sai hình học bị loại. Có 20 tệp dùng hơn 90 giây trong hàm giải. So với mốc xếp lệch cột ban đầu, tăng 13 bộ, tiết kiệm 4,8357 m² và tăng 0,2687 điểm phần trăm. So sánh này bao gồm cả thay đổi ngân sách.

## Điều kiện để chạm 85%

Tổng WA cần giảm thêm **27,8168 m²** để còn 270 m². Có 69 tấm đạt ít nhất 85% và một tấm đạt ít nhất 90%. Xét diện tích bộ theo thứ tự giảm dần, giới hạn số bộ thêm theo cận trên từng tệp, cần ít nhất 33 bộ nữa. Nếu mỗi tấm chỉ thêm được một bộ thì cần ít nhất 34 tấm cải thiện. Các cận này chưa xét khả năng đặt vừa theo hình học.

| Chỉ thử các bộ mới tới mức | Số tấm có thể tăng | Bộ thêm theo diện tích | Trung bình nếu đạt hết |
|---|---:|---:|---:|
| 85% | 10 | 10 | 83,6940% |
| 86% | 31 | 31 | 84,2381% |
| 87% | 52 | 53 | 84,7037% |
| 88% | 83 | 87 | 85,4815% |

Với từng tệp, giữ mọi bộ đã xếp và cộng tối đa `max(0, min(upper, floor(tỷ_lệ × 9.000.000 / A)) − n)`. Lấy `upper` từ [bảng đánh giá](../models/benchmarks/evaluation.csv). Muốn đạt trung bình 85%, bắt buộc phải giải được cả những mục tiêu vượt 87%. Trên tấm 674, tìm thứ tự cột đã đưa tỷ lệ lên 87,65%. Một hướng cần thử tiếp là thay bước chọn hai loại đầu tiên bằng so sánh nhiều cặp theo bề rộng tiết kiệm được trên toàn dãy, rồi chỉ nén những phương án có khả năng đạt mục tiêu.

## Thử chọn cặp và thay đổi cách nén sau mốc 110 giây

Nhóm lấy số bộ n của từng mẫu trong [lần đo 110 giây](../models/benchmarks/mixed-110.csv) để đặt mục tiêu n + 1. Mỗi lượt thử riêng dùng chế độ 34, cấu hình 5, dải 2,50 mm, tối đa sáu nhánh, hạt giống 841 và giới hạn 20 giây. Nhóm dùng bốn tiến trình trên Apple M1 với C++17 và `-O3 -ffast-math`. Các lượt này dựng lại từ đầu và không cộng thời gian hoặc kết quả vào lần đo 110 giây.

Trong 200 mẫu, 8 mẫu không có cặp đủ điều kiện, 34 mẫu chỉ có một cặp và 158 mẫu có từ hai cặp trở lên. Nhóm đếm từng cặp loại rập một lần, yêu cầu lập được bảng độ dịch theo cả hai hướng và tích số cột không vượt 2.500. Trong số 158 mẫu có nhiều lựa chọn, 114 mẫu cần sử dụng trên 87% diện tích vải cho mục tiêu mới.

Với hai loại cột X và Y, gọi p(X,Y) là một nửa tổng độ dịch nhỏ nhất của chu kỳ X → Y → X, trong đó cột cuối trở về cùng hướng và cùng độ cao với cột đầu. Gọi k(X) và k(Y) là số cột đầy có thể dựng. Nhóm bỏ qua cặp ban đầu rồi chọn cặp khác có giá trị lớn nhất của biểu thức sau.

```text
min(k(X), k(Y)) × [p(X,X) + p(Y,Y) − 2p(X,Y)]
```

Trong [48 mẫu thử](../models/benchmarks/pairs-48.csv), 37 mẫu thực sự đổi cặp, 9 mẫu chỉ có một cặp và 2 mẫu không có cặp phù hợp. Trên 37 mẫu đổi cặp, cách ban đầu dựng được 179 sơ đồ nháp đủ mảnh, cách mới dựng được 176. Cả hai đều không đạt mục tiêu ở mẫu nào. Việc chuyển hai loại được chọn lên trước cũng có thể làm thay đổi thứ tự của các loại còn lại.

Với cặp ban đầu ở 46 mẫu có thể dựng cột, nhóm thu được 226 sơ đồ nháp. Trên 41 mẫu, ngay cả sơ đồ có chiều dài ước tính nhỏ nhất cũng vượt khổ. Năm mẫu còn lại có ít nhất một sơ đồ đủ ngắn nhưng vẫn chưa đạt yêu cầu hình học. Khi giữ nguyên cặp và thay bước giảm 0,9% chiều dài bằng 14 bước chia đều phần vượt khổ trong tối đa 17 vòng điều chỉnh đầu tiên, nhóm vẫn không xếp thêm được bộ nào. Nhóm dừng hai phép thử ở 48 mẫu và giữ nguyên bộ giải. Hướng tiếp theo là xác định các cụm mảnh chưa đủ khe, giữ nguyên các mảnh bên ngoài cụm rồi thử xếp lại cả cụm.

Trong CSV, `first` và `alternative` là hai chỉ số loại rập tính từ 0 theo thứ tự đầu vào, ghép bằng dấu cộng. Cột `min_excess_mm` là chiều dài ước tính của sơ đồ ngắn nhất trừ chiều dài tấm ở cách chọn ban đầu, để trống nếu không dựng được. Các cột `plans_*` đếm sơ đồ nháp trong lần chạy lại có ghi số lượng. Các cột `*_s` đo thời gian gọi C++ bằng giây trong từng phép thử. Giá trị `miss` cho biết lượt thử không tìm được sơ đồ hợp lệ cho n + 1 bộ.

## Kiểm tra ngoại tuyến

[Đo từ đầu vào chuẩn qua CLI](../models/benchmarks/mixed-cli.csv) trên tám tấm đã có cải thiện ở các lượt mới, bốn tiến trình đồng thời, 110 giây, gồm khởi động và ghi kết quả. Cả tám tái hiện đúng tọa độ đã thấy trong các lượt thử. Tấm lâu nhất trong nhóm là 734 với 99,703 giây. Đây là các ví dụ được chọn sau khi đo.

Chạy lại riêng hai tấm giảm với lịch 110 giây và ghi thời điểm từng lượt. Các số dưới đây chỉ dùng để phân tích, không thay đổi bảng 200 tấm.

- Tấm 511 bắt đầu xếp lệch cột 2,50 mm ở giây 80,131 và chuyển sang tìm thứ tự ở giây 89,858. Lượt 2,20 mm chưa kịp chạy. Kết quả cuối vẫn là 29 bộ. Chạy riêng lượt 33 với dải 2,20 mm, biến thể 2, mục tiêu 30 bộ và giới hạn 12 giây cho đúng 1.080 mảnh như bản 90 giây trong 8,053 giây.
- Tấm 788 tìm lại bộ thứ 15 ở bước dời mảnh đầu tiên sau 37,033 giây, kết thúc sau 77,822 giây. JSON trùng bản 90 giây. Thời điểm tìm thấy nghiệm thay đổi theo tải máy.

`npm test` dùng C++17, `-O3 -ffast-math`. Trên tấm 611, một bản kiểm tra lỗi bộ nhớ dùng `-O2` không tìm được bộ thứ 21. Khi bật cùng bộ kiểm tra với cờ biên dịch của ứng dụng, lượt 34 tìm được 21 bộ. Cần giữ cờ biên dịch khi so sánh. Máy, trình biên dịch và thời hạn từng lượt đều có thể làm thay đổi nghiệm.

## Đo lại đủ 200 tấm

Mỗi ngân sách dùng một thư mục mới. Chạy từ thư mục gốc sau `npm test`. Đặt `seconds=110` để đo thêm bước tìm thứ tự.

```sh
seconds=90
out=$(mktemp -d .cache/mixed-XXXXXX)
.venv/bin/python scripts/benchmark_biaxial.py pilot --ranked mixed --seconds "$seconds" --workers 4 --output "$out"
.venv/bin/python scripts/benchmark_biaxial.py rest --ranked mixed --seconds "$seconds" --workers 4 --output "$out"
.venv/bin/python scripts/benchmark_biaxial.py report --output "$out"
```

Trong `mixed.csv`, `prior_n` và `prior_wa` lấy từ mốc trước để so sánh sau khi giải xong. Ở 90 giây, `before` là số bộ trước lượt xen kẽ. Ở 110 giây, đó là số bộ ngay trước lượt tự chọn thứ tự cột. Nếu hết giờ trước lượt cần đo thì `ran=0` và `before` bằng kết quả cuối. `mixed_sets` chỉ tính bộ của lượt đang đo, `added` tính cả các lượt sau. `mixed_pieces` đếm số mảnh xếp trong dãy hai loại trước khi nén. `WA` trong CSV tính bằng mm².
