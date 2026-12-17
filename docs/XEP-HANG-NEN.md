# Học cách chọn bố cục dễ nén trên khổ vải thật

Bài toán của mô hình là quyết định nên dành thời gian nén sơ đồ nào trước. C++ vẫn tự dựng, xoay và dịch mảnh trên hình học gốc. Bộ giải chỉ thay phương án đang giữ sau khi xếp thêm trọn bộ và qua `geometry.check`.

## Kết quả đo từ đầu

Ngày 17/12/2026, chạy từ dữ liệu gốc theo thứ tự trong `holdout.csv` trên Apple M1 với 4 tiến trình, chế độ Cân bằng, 15 giây mỗi tệp và khe 1 mm. Chọn lịch trên 48 mẫu đầu, cố định cấu hình rồi đo 152 mẫu còn lại. So [từng tệp trong lần đo mới](../models/benchmarks/ranked.csv) với [mốc có lượt giữ bốn nhánh](../models/benchmarks/extra-beam.csv) trên cùng máy. Hai lần chạy độc lập, thời gian có thể dao động theo tải máy. Cả 200 mẫu đều thuộc dữ liệu công khai đã dùng so sánh các phiên bản.

| Tập | Bộ trước → sau | Tăng / giữ / giảm | Tận dụng sau | WA sau (m²) | Trung vị / p95 / tối đa (s) |
|---|---:|---:|---:|---:|---:|
| 48 mẫu đầu | 936 → 937 | 1 / 47 / 0 | 82,7653% | 74,4540 | 9,455 / 14,858 / 14,910 |
| 152 mẫu còn lại | 2.861 → 2.864 | 3 / 149 / 0 | 82,0208% | 245,9549 | 10,019 / 14,876 / 14,965 |
| 200 mẫu | 3.797 → 3.801 | 4 / 196 / 0 | **82,1995%** | **320,4089** | **9,930 / 14,862 / 14,965** |

**Mức tăng thực tế** là 0,0785 điểm phần trăm, tiết kiệm 1,413509 m². Thời gian giải trung bình tăng từ 9,073 lên 10,549 giây. Thời gian đo trong hàm giải, bao gồm kiểm tra các phương án. Các bước ghi tệp đo, đọc lại và kiểm tra độc lập được thực hiện sau đó. Cả 200 JSON đều hợp lệ. NumPy kiểm tra 20.694 mảnh ở nhóm đầu và 67.318 ở nhóm sau, tổng cộng 88.012 mảnh. Khe nhỏ nhất 1,010000 mm. Để đạt 83% trên cùng 200 tấm còn phải giảm WA 14,409 m². Mốc 90% cần giảm 140,409 m². Chưa có điểm trên tập ẩn.

| Mã tăng bộ | Số bộ | Giảm WA (m²) |
|---|---:|---:|
| `set_000125` | 23 → 24 | 0,328199 |
| `set_000373` | 34 → 35 | 0,224637 |
| `set_000695` | 13 → 14 | 0,544969 |
| `set_000345` | 23 → 24 | 0,315703 |

So với [bản mặc định](../models/benchmarks/evaluation.csv) ở 3.787 bộ, lịch mới thêm 14 bộ trên 14 tệp, 186 tệp giữ nguyên, tiết kiệm 5,771 m². Mức này bao gồm cả các cải tiến trước lượt 31.

**Cách đọc bảng đo.** `prior_n` và `prior_wa` lấy từ lần đo trước theo tên tệp sau khi giải. Trong lần đo mới, `before` và `old_wa` ghi nhận ngay trước lượt 31, hoặc ở cuối nếu bỏ qua lượt này. `n` và `WA` là kết quả cuối. Các cột diện tích dùng mm². `ranked_sets` và `ranked_seconds` đo riêng lượt 31. `added` và `extra` bao gồm cả các lượt sau đó. Lượt 31 chạy trên 196 tệp và trực tiếp tìm thêm một bộ trên 7 tệp. Ba tệp `set_000506`, `set_000659` và `set_000836` đã đạt mức này ở cuối lịch cũ.

**Cách bật.** Chạy `SEAMNEST_RANK=1 npm run demo` rồi chọn Cân bằng, 15 giây. Để giải ngoại tuyến một mẫu và kiểm tra độc lập, cài môi trường và biên dịch bằng `npm test` rồi chạy hai lệnh dưới đây.

~~~sh
SEAMNEST_RANK=1 .venv/bin/python -m engine.cli data/iu/train/set_000125.json --quality auto --seconds 15 -o .cache/ranked-125.json
.venv/bin/python tests/audit_polygons.py data/iu/train/set_000125.json .cache/ranked-125.json
~~~

## Chọn mô hình trên Hugging Face

| Nguồn đã kiểm tra | Quyết định |
|---|---|
| [TabICLv2](https://huggingface.co/jingang/TabICL) và [bài báo](https://arxiv.org/abs/2602.11139) | Dùng bản phân loại làm mô hình hướng dẫn. Đầu vào là 20 đặc trưng của từng bố cục trước nén, nhãn là kết quả nén thật. Chỉ dùng PyTorch khi tạo mô hình. |
| [NestFlow H6](https://huggingface.co/itecgo/nestflow-weights/blob/5f00d77a4d291cfaa8ed89ddbe4fdf76f6df35f1/README.md) | Đúng hướng đặt chi tiết bất quy tắc. Tại phiên bản đã đọc, tác giả giới hạn việc dùng tệp để tái lập và kiểm tra nghiên cứu. Không đưa trọng số vào SeamNest. |
| [Nesting Solver LightGBM](https://huggingface.co/MihuCoding/nesting-solver-lightgbm/blob/e9177611e3e8eeab364c965d40b926296aaa9b05/README.md) | Cùng đề IU. Tác giả chia tập theo mã tệp, có thể trùng dữ liệu đánh giá của nhóm. Không nhập cây hoặc nhãn của đội khác. |
| [Nesting Placement Policy](https://huggingface.co/alirezaaminzadeh/nesting-placement-policy) | Mô tả mảnh bằng hình chữ nhật. Không trực tiếp đánh giá được khe và vùng lõm thực của phương án cần nén. |
| [GFPack++](https://github.com/TimHsue/GFPack-pp) và [RL Nester](https://github.com/alehuger/rl_nester) | Xem xét hai cách học vị trí và thứ tự dịch chuyển. Các bản tham chiếu có quy trình dùng GPU và phần mở rộng riêng. Chưa chạy hai mạng này trên dữ liệu IU. |

## Từ 800 mẫu đến bộ xếp hạng 18 KB

[Chương trình tạo nhãn và huấn luyện](../scripts/train_ranker.py) kiểm tra 800 mã duy nhất trong `portfolio.csv` không trùng 200 mã trong `holdout.csv`. Tên tệp dùng cho chia nhóm và đối chiếu. Bộ dự đoán chỉ nhận số liệu hình học.

1. Trên mỗi mẫu học, lấy số bộ tốt nhất trong 12 lượt dựng rồi cộng một bộ, giới hạn bởi cận diện tích có khe. Dùng khổ thật và ba mức nới ngang tạm 0,9%, 2,1%, 3,3%. Với mỗi mức, thử bốn cách dựng dải 2,25 mm rồi lấy phương án ngắn nhất.
2. Tính độ tràn theo hai trục, mật độ, số mảnh, kích thước hộp bao trung bình, tỷ lệ mảnh lấp khe và số bộ. Trong một bản sao của mô hình tiếp xúc, dịch các tâm về khổ thật, giữ nguyên hình mảnh. Lấy thêm sáu đại lượng trước và sau 14 bước L-BFGS, gồm số tiếp xúc, số vi phạm, độ thiếu khe lớn nhất, căn trung bình tổng bình phương vi phạm theo mảnh và tỷ trọng vi phạm theo trục dọc và ở mép. Bỏ bản sao sau khi tính đặc trưng.
3. Nén thật từng phương án gốc. Xác thực mọi thành công bằng Python sau khi chuyển qua JSON. Trong 3.200 bố cục có 406 lần thành công. Có 271 mẫu chứa ít nhất một thành công, đồng thời có cả phương án thất bại.
4. Chia 5 phần theo tệp. Cả bốn phương án của mỗi tệp luôn ở cùng một phần. Dùng [trọng số phân loại TabICLv2](https://huggingface.co/jingang/TabICL/blob/4dcd344ece2c00be9e831fdd35bed57b5ad83e19/tabicl-classifier-v2-20260212.ckpt) với `n_estimators=2`. Mỗi dự đoán ngoài phần học được tạo mà không đưa nhãn cùng tệp vào ngữ cảnh.
5. Lấy trung bình giữa nhãn 0 hoặc 1 và dự đoán ngoài phần học. Huấn luyện 48 cây hồi quy tăng cường, độ sâu tối đa 3. Xuất [các nút cây](../models/compaction-rank.txt) cho C++ đọc. Điểm chỉ dùng để sắp thứ tự, không diễn giải thành xác suất.

### Chọn trong bốn phương án trên 800 tệp học

Mỗi mẫu chỉ tính một lần khi có ít nhất một thành công trong k lựa chọn. Diện tích là tổng diện tích của một bộ trên các mẫu đó. Các mốc ở đây dùng mục tiêu từ `portfolio.csv`, không thể cộng vào điểm của lịch đầy đủ.

| Kiểm định chéo trên 800 mẫu | ROC AUC | Thành công khi chọn 1 | Diện tích khi chọn 1 (m²) | Thành công khi chọn 2 |
|---|---:|---:|---:|---:|
| Tổng độ tràn hai chiều | 0,9234 | 211 | 80,323 | 263 |
| Vi phạm tiếp xúc sau nén thử | 0,9394 | 213 | 81,232 | 263 |
| Cây tăng cường học nhãn thật | 0,9733 | 247 | 94,511 | 269 |
| ExtraTrees | 0,9780 | 248 | 94,603 | 270 |
| TabICLv2 | 0,9810 | 254 | 97,072 | 271 |

**Đánh giá riêng bộ nhỏ.** Giữ 160 mẫu của phần thứ nhất để kiểm tra. Tạo dự đoán ngoài phần học bằng ba nhóm khác trên 640 mẫu còn lại, tránh dùng nhãn của 160 mẫu qua mô hình hướng dẫn. Với một lựa chọn, mô hình nhỏ học nhãn trộn đạt 44/160, tương ứng 15,101 m². Cây chỉ học nhãn thật đạt 44/160 và 15,197 m². TabICLv2 trực tiếp đạt 43/160 và 14,843 m². Khi chọn hai, cả ba đạt đủ 47 mẫu có thể nén thành công trong nhóm. Kết quả chưa chứng minh nhãn trộn hơn nhãn thật. [Số liệu từng phương pháp](../models/benchmarks/rank-metrics.json).

## Tích hợp và đối chứng

[Chế độ 31](../engine/ranked.hpp) chỉ hoạt động khi bật `SEAMNEST_RANK=1` và bộ đề xuất nhận diện đầu vào thuộc miền IU, không khóa mảnh. Cờ này bao gồm các lượt nén hai chiều và giới hạn bốn nhánh của phiên bản trước. Khi dùng 15 giây, lịch mới chạy sau hai lượt giữ sáu nhánh, trước nén hai chiều, rồi để các lượt sửa cục bộ ở cuối. Thời gian cho riêng chế độ 31 tối đa 2,5 giây. Nếu còn dưới 0,5 giây, bỏ qua lượt này. Chế độ Nhanh và Demo IU giữ nguyên.

- Dựng lại n + 1 bộ trên khổ thật và khổ nới tạm 0,9%. Giữ ba nhánh, trừ một phần chiều rộng khe còn đủ rộng cho loại mảnh nhỏ khi tính điểm nhánh. Lấy tối đa hai phương án hoàn chỉnh ở mỗi khổ. Mô hình chọn thứ tự cho tối đa ba lần nén. Mọi lần nén phải quay về khổ gốc và dùng đúng khe.
- Mục tiêu huấn luyện dùng phương án dựng nhanh. Khi giải, đầu vào của mô hình là các phương án đã qua tìm kiếm nhiều nhánh, thường khó hơn vì lịch trước đó đã tìm được nhiều bộ.
- Ngân sách từ 30 giây cho phép bước mới dùng tới 12 giây, tối đa bốn vòng, đổi độ mịn và khổ thử. Chưa đo toàn bộ 200 mẫu với ngân sách dài.
- Trong lần thử đầu trên 48 mẫu, đặt bước mới sau cùng chỉ giữ được 936 bộ. Khi đo riêng 4 giây, cả hai cách xếp hạng đều thêm được một bộ trên `set_000125`. Thay đổi thứ tự chạy và giới hạn số khổ thử giúp thử được phương án này trong 15 giây.

### Tác động riêng của thứ tự nén

[Phép đối chứng trên cùng bố cục](../models/benchmarks/rank-replay.csv) đặt mục tiêu `before + 1` của từng tệp trong lần đo mới. Dựng đủ các phương án của hai khổ rồi thử nén từng phương án, kể cả khi đã thành công trước đó. Giới hạn an toàn 20 giây mỗi tệp cho phép đo riêng này. Cả hai cách chọn đều dùng đúng các phương án đó. Đối chiếu JSON thành công bằng cả hai bộ kiểm tra. Trong 200 tệp có 185 tệp dựng được ứng viên, 15 tệp không có ứng viên. Chỉ 8 trong 674 ứng viên nén thành công, thuộc 7 tệp.

| Cách xếp thứ tự | Thành công với 1 lượt | Diện tích (m²) | Thành công với tối đa 3 lượt | Diện tích (m²) |
|---|---:|---:|---:|---:|
| Tổng độ tràn | 6 | 2,875955 | 7 | 3,139339 |
| Cây học từ nhãn thật và TabICLv2 | 6 | 2,875955 | 7 | 3,139339 |

Hai cách thành công trên cùng các tệp ở cả hai mức. Diện tích trong bảng tính từ mốc ngay trước lượt 31, có thể trùng phần mà lịch cũ đã tìm được. Kết quả 3.801 bộ thuộc về toàn bộ lịch mới. Chưa có bằng chứng mô hình tự làm giảm WA so với sắp theo độ tràn. Với 193 tệp còn lại, đổi thứ tự trong nhóm ứng viên hiện có cũng không thêm được bộ. Hướng có tiềm năng hơn là tạo các bố cục khác hoặc thay cơ chế nén.

### Nếu tăng riêng ngân sách của lượt 31

Trên [48 mẫu đầu](../models/benchmarks/rank-long-48.csv), lấy số bộ cuối của bản 15 giây rồi yêu cầu thêm một bộ. Gọi riêng `trial(p, RANKED, step=2.25, rounds=3, seconds=12, target=n+1)` với `SEAMNEST_RANK=1` trên bốn tiến trình. Không truyền tọa độ từ lần đo trước. Chế độ dài thử tối đa bốn vòng với các độ mịn và khổ khác nhau. Tổng cộng 546 lượt thử nén, trung vị 5,304 giây mỗi tệp, 2 tệp dừng vì hết giờ. Không tệp nào thêm được bộ. Đây là phép thử độc lập từ mốc 937 bộ, chưa đo cả lịch Chuyên sâu 90 giây.

## Tái lập

Từ thư mục dự án, chạy các lệnh sau để kiểm tra mã và đo hai nhóm theo đúng thứ tự. Mỗi lần đo dùng thư mục mới. Lệnh `rest` lấy đúng 152 dòng cuối. Có thể thay `--ranked model` bằng `--ranked length` để chạy lịch tương tự, sắp theo tổng độ tràn hai chiều. Dùng hai thư mục riêng cho hai lần chạy.

~~~sh
npm test
.venv/bin/python scripts/benchmark_biaxial.py pilot --ranked model --workers 4 --output .cache/ranked-run
.venv/bin/python scripts/benchmark_biaxial.py rest --ranked model --workers 4 --output .cache/ranked-run
.venv/bin/python scripts/train_ranker.py replay --reference models/benchmarks/ranked.csv --workers 4 --output .cache/replay-run
~~~

Huấn luyện lại là tùy chọn. Lệnh tải checkpoint chỉ dùng khi huấn luyện. Chương trình đối chiếu SHA-256 và tắt tải tự động khi nạp mô hình. Môi trường học tách khỏi môi trường thi. Các tệp trong `.cache/refit` không tự thay trọng số đang dùng. Trong lần kiểm tra này, huấn luyện lại từ cùng bảng nhãn cho tệp cây giống từng byte.

~~~sh
.venv/bin/python scripts/train_ranker.py collect --workers 4 --output .cache/rank-labels
uv venv .cache/tabicl --python 3.12
uv pip install --python .cache/tabicl/bin/python tabicl==2.2.1 torch==2.15.0 numpy==2.5.5 scikit-learn==1.10.0
curl -fL 'https://huggingface.co/jingang/TabICL/resolve/4dcd344ece2c00be9e831fdd35bed57b5ad83e19/tabicl-classifier-v2-20260212.ckpt' -o .cache/tabicl.ckpt
.cache/tabicl/bin/python scripts/train_ranker.py fit --labels .cache/rank-labels/labels.csv --checkpoint .cache/tabicl.ckpt --output .cache/refit
cmp models/compaction-rank.txt .cache/refit/compaction-rank.txt
~~~
