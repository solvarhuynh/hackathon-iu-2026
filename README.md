# SeamNest | ShipCODE

Ứng dụng xếp mẫu cắt vải cho IT Hackathon 2026 của Trường Đại học Quốc tế. Mục tiêu là tăng số **bộ rập hoàn chỉnh** trên tấm 6.000 × 1.500 mm, giữ khe giữa hai mảnh ít nhất 1 mm và cho phép chạm mép vải.

[Mở ứng dụng khi máy chủ đang chạy](http://127.0.0.1:8786) · [Thuyết minh S1](docs/DE-CUONG-S1.md) · [Nghiên cứu thuật toán](docs/NGHIEN-CUU.md) · [Số liệu 200 mẫu](models/benchmarks/evaluation.csv) · [Giao diện sáng](docs/dashboard.png) · [Bản di động](docs/mobile.png)

![SeamNest với mẫu set_000000](docs/dark.png)

## Chạy trên máy của đội

Cài Node.js 22, npm, Git, [uv](https://docs.astral.sh/uv/) và trình biên dịch C++17. Trong thư mục dự án, chạy lệnh sau rồi mở [127.0.0.1:8786](http://127.0.0.1:8786). Dùng Ctrl+C để dừng.

```sh
npm run demo
```

Đã thử trên macOS Apple Silicon với Node.js 22, npm, uv, Python 3.13 và trình biên dịch C++17 của Xcode Command Line Tools. Trình khởi động tải và xác minh [1.000 mẫu IU](data/README.md), tạo môi trường Python, cài thư viện web nếu cần, biên dịch bộ xếp và dựng giao diện. Cần kết nối khi tải các gói lần đầu. Có thể đổi cổng bằng `SEAMNEST_PORT=8790 npm run demo`.

Muốn dùng riêng tệp JSON của bạn, chạy `SEAMNEST_SKIP_DATA=1 npm run demo`. Lệnh này bỏ qua tải thư viện mẫu.

Lần đầu mở với thư viện, hệ thống tính mẫu đầu tiên trong thư viện. Những lần sau, hệ thống mở lại lượt gần nhất. Nhấn **Tối ưu** để tính lại từ đầu vào. Chỉ một lượt chạy đồng thời trên máy. Khi dừng sớm, các phương án hợp lệ đã hoàn tất vẫn còn trong Lịch sử.

## Demo trong 90 giây

1. Vào **Thư viện mẫu**, tìm `000000`, dùng mẫu với chế độ **Cân bằng**, khe 1 mm và giới hạn 15 giây. Mở **So sánh** để chỉ ra sự khác nhau giữa **Xếp theo khung** và **Bám mép vải**.
2. Trên lần chạy tham chiếu, số bộ tăng từ 25 lên 30. Nhập 280 bộ và giá giả định 85.000 đ/m² ở **Hiệu quả sản xuất**. Số tấm mua nguyên giảm từ 12 xuống 10, tương đương 18 m² và 1.530.000 đ. Đổi thành 100 bộ, cả hai phương án cần 4 tấm. Đây là minh họa cách tính tiền khi làm tròn số tấm, chưa tính vải dư tái dùng.
3. Bấm **Khoảng cách nhỏ nhất** để tô cặp gần nhất. Vào **Sơ đồ cắt**, chọn một mảnh, khóa rồi xếp lại. Có thể phóng to, kéo khung, xem từng bộ, lọc theo mã hoặc phát lại các mảnh theo thứ tự lưu trong kết quả.
4. Bấm **Kiểm tra** để kiểm tra phương án theo tệp đầu vào hiện tại, hoặc mở một JSON kết quả khác. Xem lỗi theo chỉ số mảnh. Bấm **Xuất JSON** để lấy tọa độ đang chọn. SVG dùng xem/in và CSV dùng phân tích. Hai định dạng này không dùng chấm bài.
5. Mở mẫu `000248`. Trong **So sánh**, đối chiếu lượt đầu 9 bộ với lượt **Xếp nhiều phương án** đạt 10 bộ ở lần đo tham chiếu. Tỷ lệ dùng vải tăng từ 76,91% lên 85,45%. Với đơn giả định 90 bộ, số tấm nguyên cần mua giảm từ 10 xuống 9. Kiểm tra khe và xuất JSON để đối chiếu. Khi máy bận, dùng chế độ Chuyên sâu để có thêm thời gian.
6. Với mẫu `000846`, một lượt chạy riêng có thể tăng từ 33 lên 34 bộ khi căn dải và 35 bộ sau khi nén. Giới hạn thời gian có thể khiến bước nén chưa hoàn tất. Mở **Mô hình AI** để so sánh số bộ thực tế với cận trên và số bộ cần cho mốc 90%.

## Chọn chế độ

| Tên | CLI | Thời gian mặc định trên web | Cách dùng |
| --- | --- | ---: | --- |
| Nhanh | quick | 5 s | Ba cách khởi tạo, hộp bao và hai lượt tìm thêm bộ nếu còn thời gian |
| Cân bằng | auto | 15 s | Căn dải, ghép ngược đầu, lấp khe, giữ nhiều cách xếp rồi nén và xoay |
| Chuyên sâu | deep | 90 s | Thử dải hẹp tới 0,8 mm, góc lệch ±1,5° và thêm lượt sửa bố trí |
| Demo IU | viewer | 15 s | Chỉ xoay bội 90°, giữ khoảng trống quanh từng cạnh và giới hạn 400 mảnh đủ bộ để nạp vào trang minh họa |

**Khi trình diễn trên [trang IU](https://it-hackathon-2026.vercel.app/)**, chọn Demo IU rồi nhấn Tối ưu. Nhấn **Chép đầu vào** và dán trực tiếp vào ô JSON đầu vào trên trang. Chọn **Nạp bố trí** với tệp đã xuất từ lượt Demo IU. Chỉ dùng dữ liệu được phép chia sẻ. Giữ nguyên mã mảnh khi đối chiếu. Lệnh mở tệp đầu vào của trang có thể đổi mã sang A, B, C.

Khi đối chiếu ngày 16/12/2026, trang minh họa có giới hạn khi đọc một số góc xoay. Chế độ Demo IU chỉ phục vụ trình diễn. Để đánh giá thuật toán theo đề, dùng Cân bằng hoặc Chuyên sâu và kiểm tra trực tiếp các đỉnh xuất ra. Chưa có kết quả từ bộ chấm chính thức hay dữ liệu ẩn.

## Chạy ngoại tuyến theo đề

Chuẩn bị môi trường và biên dịch trước khi tính giờ. Với máy đã chạy demo, dùng trực tiếp chương trình Python. Mỗi lệnh giải chỉ đọc hình học và mô hình tại máy. Không cần máy chủ, dữ liệu huấn luyện hay mạng khi giải.

```sh
.venv/bin/python -m engine.cli data/iu/train/set_000000.json --quality deep --seconds 100 -o .cache/output.json
.venv/bin/python -m engine.cli data/iu/train/set_000000.json --check .cache/output.json
```

Dùng `-` thay đường dẫn để đọc stdin. Nếu bỏ `-o`, stdout chỉ chứa JSON kết quả. CLI dùng bộ hẹn giờ Unix và nhận 1 đến 110 giây, mặc định 45 giây. Nên chừa thời gian cho khởi động, đọc và ghi tệp trong giới hạn 120 giây. Mã thoát của `--check` là 0 khi hợp lệ, 1 khi có lỗi bố trí, 2 khi lỗi đọc hoặc dữ liệu. Có thể dùng `npm run --silent solve -- <input.json> --quality auto --seconds 15 -o <output.json>` trong môi trường phát triển.

Tệp xuất có duy nhất trường `placements`. Mỗi mảnh có `piece_id`, `set_id` và `vertices` đúng thứ tự hoặc `center` cho hình tròn. Góc tọa độ ở dưới bên trái. Lượt giải không sử dụng tên tệp để tra cứu vị trí. JSON đã lưu trong lịch sử chỉ phục vụ mở lại hoặc giữ mảnh khi người dùng yêu cầu.

## Kết quả kiểm chứng

Mốc đo ngày 16/12/2026 dùng 200 tệp tách khỏi 800 tệp huấn luyện trong [dữ liệu công khai](https://github.com/miqua2308/ITHackathon). Cả 200 đầu vào đều là đa giác. Lấy một tấm 9 m² cho mỗi tệp. WA là diện tích thừa, càng nhỏ càng tốt.

| Phương án | Tổng bộ | Dùng vải trung bình | Tổng WA |
|---|---:|---:|---:|
| Hộp bao | 2.802 | 60,20% | 716,465 m² |
| [Bản đầu](models/benchmarks/baseline.csv) | 3.377 | 73,08% | 484,592 m² |
| [Trước khi căn dải](models/benchmarks/previous.csv) | 3.662 | 79,06% | 377,006 m² |
| Lượt đầu do XGBoost chọn | 3.648 | 78,90% | 379,729 m² |
| Tốt nhất trong ba cách khởi tạo mới | 3.662 | 79,17% | 374,925 m² |
| [Trước khi nén](models/benchmarks/before-compaction.csv) | 3.732 | 80,71% | 347,298 m² |
| [Sau khi nén](models/benchmarks/before-beam.csv) | 3.769 | 81,42% | 334,421 m² |
| **Cân bằng, bản hiện tại** | **3.778** | **81,71%** | **329,306 m²** |

So với bản 81,42%, nhóm xếp thêm **9 bộ** và giảm tổng WA **5,115 m²** (1,53%). Có 11 mẫu tăng số bộ, 187 mẫu giữ nguyên và 2 mẫu giảm. Mỗi bộ có diện tích khác nhau tùy mã hàng.

**Mốc 90%.** Có 1/200 mẫu đạt ít nhất 90%. Cận trên trung bình 95,92% chỉ là giới hạn lý thuyết. Để đạt trung bình 90% còn phải tiết kiệm 149,306 m² trên 200 tấm.

**Phạm vi đo.** Dùng 48 mẫu đầu để thử tham số, đạt 82,14%. Trên 152 mẫu còn lại, tỷ lệ dùng vải từ 81,25% thành 81,57%, tổng WA giảm 4,338 m². Cả 200 mẫu đều thuộc dữ liệu công khai đã dùng so sánh phiên bản. Chưa có điểm trên tập ẩn.

**Kiểm tra hình học.** Cả 200 sơ đồ hợp lệ sau khi ghi và đọc lại JSON. Bộ kiểm tra độc lập bằng NumPy đã đối chiếu 87.473 mảnh, khe nhỏ nhất 1,010000 mm. Đặt ngân sách tìm kiếm 15 giây mỗi mẫu. Tính cả kiểm tra phương án, thời gian trung bình là 10,12 giây, trung vị 10,19 giây, p95 14,87 giây và lâu nhất 15,02 giây. Đề cho phép 120 giây mỗi mẫu. Đo trong hàm giải trên Apple M1 với bốn tác vụ đồng thời. Bản mới tách các tác vụ Python thành bốn tiến trình thay cho bốn luồng. Thời gian và số bộ có thể thay đổi theo tải máy. [Kết quả từng mẫu](models/benchmarks/evaluation.csv) · [Tổng hợp](models/benchmarks/evaluation.json).

**Đóng góp của AI.** XGBoost xếp thứ tự thử giữa cân bằng biên, căn dải theo biên cong và ưu tiên chiều dài. Chọn cấu hình bằng kiểm định chéo 5 phần trên 800 mẫu huấn luyện. Lượt đầu theo mô hình đạt 78,9039%, thấp hơn 0,0277 điểm phần trăm so với dùng cố định cách căn dải theo biên cong. Mô hình chọn đúng hoặc đồng hạng tốt nhất 186/200 lần. Phần cải thiện chủ yếu đến từ cách đặt mảnh và tìm thêm bộ. [Đối chứng 16 đặc trưng](models/benchmarks/first-pass.json) · [Sáu cấu hình và mô hình đã chọn](models/benchmarks/metrics.json).

Trong [thử nghiệm 12 cách khởi tạo](models/benchmarks/portfolio.json), ExtraTrees đạt 78,9370%, cách cố định tốt nhất trên tập huấn luyện đạt 78,9500% trên cùng 200 mẫu. Đây là kết quả lượt đầu. Kết quả Cân bằng ở trên dùng XGBoost và các bước tìm kiếm hình học.

## Kiểm thử và huấn luyện lại

| Lệnh | Thực hiện |
|---|---|
| `npm run dev` | Giao diện Vite 5186 và API 8786 |
| `npm test` | Kiểm tra kiểu, dựng web, Ruff, pytest cho hình học, API và CLI |
| `npm run test:ui` | Playwright dùng Chrome cài trên máy, thư mục lịch sử tạm, ảnh trong `.cache/screens` |
| `npm run train` | Tạo lại 3.000 nhãn đã kiểm tra rồi huấn luyện XGBoost trên CPU |
| `npm run train -- --fit-only` | Giữ bảng nhãn hiện có, chạy lại phần thăm dò và huấn luyện |
| `npm run portfolio` | So sánh ExtraTrees, Random Forest và XGBoost trên 12 cách khởi tạo, không thay mô hình ứng dụng |
| `npm run portfolio -- --refresh` | Dựng lại 9.600 nhãn huấn luyện của thử nghiệm trên rồi đo lại |
| `npm run evaluate -- --pilot` | So sánh riêng từng cách tìm thêm bộ trên 48 mẫu, ghi `pilot.csv` |
| `npm run evaluate -- 5` | Chạy nhanh 5 mẫu đầu của tập đánh giá, ghi CSV tạm |
| `npm run evaluate` | Đo lại đủ 200 mẫu và thay bảng tổng hợp, CSV trong `models/benchmarks/` |
| `npm run evaluate -- --report-only` | Tính lại thống kê từ hai bảng CSV đã lưu |
| `npm run data` | Tải nếu thiếu và xác minh phiên bản thư viện IU |

Chỉ cần XGBoost và OpenMP khi huấn luyện. Trên macOS có thể cài OpenMP bằng `brew install libomp` nếu thiếu. Dùng seed 20261216 để tách mẫu. Sao lưu thư mục models trước nếu cần lưu số liệu cũ và khởi động lại máy chủ sau khi thay mô hình. Mô hình dự đoán dùng cây JSON, không cần Modal.

## Cách tìm thêm một bộ

[Tổng quan tài liệu, công thức cận trên và kết quả từng cấu hình](docs/NGHIEN-CUU.md)

1. **Giữ phương án tốt nhất.** Mỗi lần thử có mục tiêu rõ ràng là xếp trọn bộ thứ n + 1. Nếu thiếu một mảnh, lượt đó chỉ dùng để chọn hướng tìm kiếm tiếp theo.
2. **Giảm khe khó dùng.** Bộ giải tính biên phải trên mỗi dải ngang, xét cả phần đệm tròn quanh đỉnh và phần đệm song song với cạnh. Ưu tiên bám mép hoặc căn thẳng các rập cùng loại. Khi chọn vị trí mới, nó xét cả diện tích trống bị kẹt và độ chênh giữa biên mới với hai dải bên cạnh. Một mảnh đặt hơi xa hơn có thể để lại khoảng trống liền mạch vừa cho mảnh lớn tiếp theo.
3. **Đổi thứ tự và góc.** Bắt đầu bằng bốn thứ tự theo kích thước và số lượng. Thử đổi cặp trong thứ tự tốt, thay đổi trọng số tính điểm và khởi động lại khi chững. Ở chế độ Chuyên sâu, bổ sung các góc gần hướng hình bao.
4. **Nén và xoay đồng thời.** Dựng thử bộ tiếp theo trên một dải tạm dài hơn 5%. Chọn tối đa sáu sơ đồ ngắn nhất và dịch chuyển, xoay các mảnh tự do bằng L-BFGS. Kết quả phải nằm trong tấm gốc và giữ nguyên mọi mảnh khóa.
5. **Giữ nhiều cách xếp.** Khi không có mảnh khóa, sau mỗi loại rập, giữ tối đa sáu phương án có biên ngắn và ít khe sâu. Xếp đủ bộ rồi mới nén các phương án ngắn nhất. Trên tấm thật, kiểm tra lại tọa độ, khe và số lượng trước khi thay kết quả.
6. **Bỏ qua vị trí chắc chắn kém.** Dùng một số dải làm cận dưới cho tọa độ ngang. Lưu vị trí đã loại trong cùng lượt xếp và tính lại khi bắt đầu lượt mới. Kết quả cuối phải qua kiểm tra trên hình gốc.

## Cấu trúc và giới hạn

- `engine/nest.cpp` tạo biên từng dải, ghép cặp, duyệt khoảng trống và tháo một vùng để tìm chỗ cho trọn bộ kế tiếp. Góc xoay được lấy theo hình bao, cạnh dài và các góc lân cận. Đây là tìm kiếm heuristic, có thể bỏ sót góc tốt và khoảng lõm.
- `engine/compact.hpp` tính tiếp xúc và nén liên tục, được biên dịch cùng `engine/nest.cpp`.
- `engine/core.py` phân thời gian, xử lý mảnh khóa và giữ kết quả hợp lệ có số bộ cao nhất. Khi bằng số bộ, hệ thống ưu tiên phần nguyên khổ cuối tấm dài hơn. Theo đề, thời gian là tiêu chí xếp hạng khi tổng WA bằng nhau.
- `engine/geometry.py` dùng Shapely và NumPy kiểm tra lại phép quay, thứ tự đỉnh, biên, số lượng theo bộ và khoảng cách. Hình tròn được tính bằng tâm và bán kính. Dung sai 0,000001 mm. Thuật toán dải thường cộng thêm 0,01 mm. Lưới đều có thể đạt đúng khe.
- `engine/predict.py` dùng mô hình khi kích thước, loại hình, số mảnh và khe phù hợp tập huấn luyện. Với hình tròn, mảnh khóa hoặc cấu hình ngoài miền, hệ thống dùng các cách hình học. `engine/train.py` và `engine/evaluate.py` chỉ phục vụ thí nghiệm.
- `engine/api.py` phục vụ trên máy cục bộ. Dữ liệu và các phương án lưu trong `.cache/history` cho tới khi xóa ở **Lịch sử**. Có thể đặt `SEAMNEST_HISTORY` sang thư mục riêng. Tùy chọn sáng tối và đơn giá ở bộ nhớ trình duyệt. Cần tách dữ liệu doanh nghiệp khỏi thư mục được công khai.
- `web/src/` chứa React, TypeScript, SVG và Motion. Logo được lấy từ dự án ShipCODE tại UTE, màu và chuyển động tham khảo UTE và AWS TTS, bố cục tham khảo [Climate Lab](https://climatelab-shipcode.vercel.app/). Phông Be Vietnam Pro được đóng gói tại máy.
- Bộ xếp thông thường giới hạn 28.000 mảnh và khoảng 1,2 triệu đỉnh trong mỗi phương án để tránh quá tải. Bộ kiểm tra nhận tối đa 100.000 mảnh. Chưa có xác nhận của xưởng về canh sợi, lỗi vải, định mức sử dụng thực tế hay điều khiển máy cắt.

Xem thêm [nguồn nghiên cứu, giấy phép và phạm vi AI](docs/DE-CUONG-S1.md). Bản này phục vụ nghiên cứu và trình diễn vòng loại. Việc kế thừa ở chung kết phải theo [thể lệ cuộc thi](https://drive.google.com/file/d/1jIezSsPTNhp5ivj2uzhcDu2BRN-9w39J/view).

## Đối chiếu hình học độc lập

Để tái lập phép đo trong bảng trên, chạy hai lệnh sau. Mỗi kết quả được ghi vào `.cache/placements/`. Công cụ thứ hai đọc lại tọa độ, đối chiếu số bộ và khe nhỏ nhất với từng dòng trong CSV.

```sh
npm run evaluate -- --workers 4 --save
.venv/bin/python tests/audit_polygons.py --all
```

Với tệp chỉ gồm đa giác, sau khi xuất JSON có thể đo lại bằng NumPy. Công cụ thứ hai dùng phân rã SVD cho phép quay, kiểm tra giao đoạn, chứa nhau và khoảng cách từ đỉnh tới đoạn thẳng. Công cụ này chạy trực tiếp trên các đỉnh đã in, độc lập với GEOS. Chạy Python bình thường để bật các phép kiểm tra.

```sh
.venv/bin/python tests/audit_polygons.py data/iu/train/set_000000.json .cache/output.json
```

| Mã mẫu | Cân bằng, số bộ / số mảnh | Khe nhỏ nhất đo lại (mm) | Demo IU, số bộ / số mảnh | Vi phạm hiển thị trên trang IU đối với Demo IU |
|---|---:|---:|---:|---:|
| 000000 | 30 / 360 | 1,010000 | 24 / 288 | 0 |
| 000422 | 13 / 481 | 1,010000 | 10 / 370 | 0 |
| 000589 | 29 / 841 | 1,010000 | 13 / 377 | 0 |
| 000846 | 35 / 840 | 1,018954 | 16 / 384 | 0 |

Cả tám sơ đồ minh họa qua kiểm tra độc lập. Bốn sơ đồ Demo IU trùng tọa độ với phiên bản đã đối chiếu trên trang IU. Dữ liệu trên trang IU được nạp sau khi trình duyệt đã ngắt mạng. Việc đối chiếu dừng ở chỉ báo vi phạm trên màn hình, không gửi bài.
