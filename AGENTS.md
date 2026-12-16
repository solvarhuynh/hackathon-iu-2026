# SeamNest | ShipCODE

Hướng dẫn cho trợ lý làm việc trong repo IT Hackathon IU. Trao đổi với nhóm bằng tiếng Việt. Khi người dùng chỉ yêu cầu lập kế hoạch, hãy đọc mã, phân tích dữ liệu sẵn có và trả kế hoạch trong hội thoại. Để việc sửa mã, chạy thử nghiệm tốn phí và xuất bản cho giai đoạn triển khai.

## Mục tiêu và điều kiện hợp lệ

- Đọc [README](README.md), [mục B5 của thuyết minh S1](docs/DE-CUONG-S1.md) và [nhật ký nghiên cứu](docs/NGHIEN-CUU.md). Đối chiếu đề gốc nếu có điểm mâu thuẫn. Phân biệt quy định cuộc thi với giới hạn do nhóm chọn khi đo.
- Trên mỗi tấm 6.000 × 1.500 mm, tối đa hóa số bộ **hoàn chỉnh** `n`. Với `A` là tổng diện tích các mảnh của một bộ, tính cả `quantity`, diện tích thừa `WA = L × W − n × A`. So sánh tổng WA trên cùng danh sách tệp, sau đó xét thời gian. Thêm một bộ ở hai mã hàng khác nhau có thể tiết kiệm lượng vải khác nhau.
- Chỉ xoay và tịnh tiến. Giữ nguyên hình dạng, thứ tự đỉnh, mã, số lượng từng loại trong mỗi bộ và vị trí đã khóa. Mảnh được chạm mép vải. Khe Euclid giữa hai mảnh ít nhất 1 mm trên bài IU. Tôn trọng khe cấu hình cho đầu vào khác.
- Kết quả JSON chỉ có khóa `placements`. Mỗi phần tử có `piece_id`, `set_id` và `vertices` hoặc `center`. Giữ phương án hợp lệ tốt nhất khi hết giờ. Kiểm tra lại sau khi ghi và đọc JSON. Không giảm khe, nới dung sai hay loại mẫu khó để tăng điểm.
- Khi giải phải chạy ngoại tuyến, kể cả với tệp lạ. Không tra cứu nghiệm theo tên tệp, mã mẫu, bảng đánh giá hoặc lịch sử chạy. Chừa thời gian đọc, kiểm tra và ghi kết quả trong hạn 120 giây. Chế độ `viewer` chỉ để trình diễn trên trang IU.

## Đọc mã theo luồng giải

| Vị trí | Điều cần kiểm tra |
|---|---|
| [engine/cli.py](engine/cli.py), [engine/core.py](engine/core.py) | `solve` phân thời gian giữa các lượt, `trial` gọi C++, `accept` kiểm tra và giữ nghiệm. Theo dõi mục tiêu `bestn + 1`, mảnh khóa và thời gian còn lại. |
| [engine/nest.cpp](engine/nest.cpp) | `Solver::attempt` xếp theo dải và lấp khe. `improve` thay thứ tự, trọng số. `search` ở chế độ 5 và 7 đã có thao tác tháo một dải dọc và phần cuối tấm rồi xếp lại. Chế độ 21 giữ nhiều cách xếp sau mỗi loại mảnh, rồi nén về chiều dài thật. |
| [engine/compact.hpp](engine/compact.hpp) | Chế độ 20 trong `Solver::compact` dựng thử trên tấm dài hơn 5%, giữ tối đa 6 phương án. `compaction::squeeze` dùng L-BFGS dịch và xoay nhiều mảnh để đưa về khổ gốc. Phân biệt thất bại khi dựng đủ bộ với thất bại khi nén. |
| [engine/geometry.py](engine/geometry.py), [tests/audit_polygons.py](tests/audit_polygons.py) | `Problem.bound` cho cận trên. `check` kiểm tra hình học gốc, kể cả hình tròn. Chương trình NumPy độc lập chỉ kiểm tra trường hợp toàn đa giác. |
| [engine/predict.py](engine/predict.py), [engine/train.py](engine/train.py) | XGBoost ưu tiên thứ tự ba cách khởi tạo. Đánh giá ảnh hưởng tới WA cuối cùng trong cùng thời gian. |
| [engine/evaluate.py](engine/evaluate.py) | `evaluate` đo toàn bộ chế độ Cân bằng. `comparison` ghép theo tên tệp. `target_90` tính các cận và kịch bản giả định. |

## Mốc đối chứng

Tại commit `6d49d73`, [kết quả lưu trước khi thêm beam search](models/benchmarks/before-beam.csv) ghi nhận 200/200 sơ đồ hợp lệ, 3.769 bộ, trung bình **81,42%**, tổng WA **334,421 m²**. Chế độ `auto` có 15 giây mỗi tệp, chạy bốn tác vụ đồng thời trên Apple M1, trung bình 4,84 giây và lâu nhất 11,52 giây. Mốc 80,71% trong [before-compaction.csv](models/benchmarks/before-compaction.csv) dùng để đo tác động của bước nén.

[Lần đo mới](models/benchmarks/evaluation.json) dùng 4 tiến trình, 15 giây mỗi tệp, đạt 3.778 bộ, 81,71%, WA 329,306 m². Trung vị 10,19 giây, p95 14,87 giây, tối đa 15,02 giây. Bảng `evaluation.csv` ghi cả thời gian và số bộ tăng trực tiếp trong lượt giữ nhiều phương án. Khi so bản tiếp theo, sao lưu CSV hiện tại làm mốc trước khi chạy.

- Để đạt trung bình 90% trên 200 tấm, tổng WA phải còn tối đa 180 m². Theo `target90`, phải tận dụng thêm 149,306 m². Hai cận riêng là ít nhất 262 bộ mới và ít nhất 101 mẫu cải thiện. Cả hai đều giả sử có thể tận dụng các chỗ tới cận trên. Khả năng xếp thực tế còn phụ thuộc hình học.
- Để xét riêng một mẫu, so sánh `ceil(0.9 × L × W / A)` với `upper`. Ví dụ, `set_000846` có 34 bộ trong lần đo mới, cần 37 và cận trên là 39. `set_000493` cần 8 nhưng cận trên chỉ là 7. Không dùng một mẫu tốt nhất để đại diện cho trung bình.
- Các thử nghiệm lấp khe thông ra ngoài, tăng số bước L-BFGS và hạn chế dịch chuyển mỗi bước chưa thêm được bộ trong các lượt thử đã ghi. Nếu thử lại, nêu cơ chế mới và cách đo riêng tác động. Đọc phần “Thử nghiệm sau khi nén” trong nhật ký.

## Quy trình thử nghiệm khi triển khai

1. Kiểm tra `git status`. Lưu riêng CSV, JSON đối chứng và ghi lại commit trước khi đo. Giữ nguyên dữ liệu của người dùng trong `.local/`, `.cache/history/` và các sơ đồ đã lưu. Xem [nguồn dữ liệu](data/README.md) nếu thiếu `data/iu/train/`.
2. Trong 1.000 mẫu công khai, 800 dùng huấn luyện và 200 nằm trong [holdout.csv](models/benchmarks/holdout.csv). Dùng 48 dòng dữ liệu đầu theo đúng thứ tự để thử ý tưởng. Mốc mới của nhóm này là 930 bộ, 82,14%, WA 77,157 m². Chốt cấu hình rồi báo cáo riêng 152 dòng còn lại (2.848 bộ, 81,57%, WA 252,149 m²) và toàn bộ 200. Các mẫu này đã dùng so sánh phiên bản. Chưa có điểm tập ẩn.
3. Đo cùng máy, số tác vụ, khe, thứ tự mẫu và ngân sách. Tách `auto` 15 giây khỏi `deep` 90 giây. Đối chiếu từng tệp với bản gốc, ghi số mẫu tăng, giữ, giảm, tổng WA, tỷ lệ trung bình, thời gian trung vị, p95, tối đa và lỗi. Kiểm tra cả hình tròn, đa giác lõm, mảnh khóa và dừng sớm.
4. Chỉ ghi nhận cải thiện từ JSON hợp lệ. Nếu cập nhật báo cáo, giữ số đo, ước tính và giả thuyết ở các mục riêng. Không đưa dữ liệu riêng, tệp tạm hay khóa dịch vụ vào Git.

| Lệnh từ thư mục gốc | Phạm vi và tác động |
|---|---|
| `npm test` | Dựng web, kiểm tra kiểu, Ruff và pytest. Chạy thêm `npm run test:ui` khi thay đổi giao diện. |
| `npm run portfolio` | Kiểm định chéo ba mô hình trên 800 mẫu, kiểm tra lựa chọn thắng trên 200 mẫu khác. Thêm `-- --refresh` để dựng lại nhãn trên tập huấn luyện. |
| `npm run evaluate -- 48 --workers 4` | Đo toàn bộ luồng `auto` trên 48 mẫu đầu, ghi `.cache/evaluation.csv`. Sao lưu tệp này giữa các lần chạy. |
| `npm run evaluate -- --workers 4 --save` | Đo đủ 200, thay `evaluation.csv`, `evaluation.json` trong `models/benchmarks/` và ghi sơ đồ vào `.cache/placements/`. |
| `.venv/bin/python tests/audit_polygons.py --all` | Kiểm tra độc lập các sơ đồ vừa lưu so với CSV của cùng lần chạy. |

**Lưu ý về lệnh đo.** `--pilot` dùng `previous.csv`, chỉ thử các chế độ 11 và 14 đến 19, ghi lại `pilot.csv` và bỏ qua chế độ 20. Dùng lệnh 48 mẫu ở trên để so với đúng 48 dòng tương ứng của `evaluation.csv`. `--report-only` cũng ghi lại `evaluation.json`. Khi chỉ lập kế hoạch, đọc trực tiếp CSV và JSON hiện có.
