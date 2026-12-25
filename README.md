# SeamNest | ShipCODE

Ứng dụng xếp mẫu cắt vải cho IT Hackathon 2026 của Trường Đại học Quốc tế. Mục tiêu là tăng số **bộ rập hoàn chỉnh** trên tấm 6.000 × 1.500 mm, giữ khe giữa hai mảnh ít nhất 1 mm và cho phép chạm mép vải.

[Mở ứng dụng khi máy chủ đang chạy](http://127.0.0.1:8786) · [Thuyết minh S1](docs/DE-CUONG-S1.md) · [Nghiên cứu thuật toán](docs/NGHIEN-CUU.md) · [Cân bằng 15 giây](models/benchmarks/balanced-15.csv) · [Mốc 90 giây](models/benchmarks/mixed-90.csv) · [Thi đấu 110 giây](docs/LICH-THI-DAU.md) · [Giao diện sáng](docs/dashboard.png) · [Web trên màn hình hẹp](docs/mobile.png)

[**Mở SeamNest trên web**](https://buinguyennguyenkhang03102006--seamnest.us-east.modal.run) · [**Mở SeamNest Mobile**](https://buinguyennguyenkhang03102006--seamnest.us-east.modal.run/mobile/)

![SeamNest với mẫu set_000000](docs/dark.png)

## Trình diễn trên web

Khi mở lần đầu, SeamNest xếp mẫu 000 với ngân sách 15 giây. Mở **So sánh** để xem từng phương án, rồi chọn **Kiểm tra** và **Xuất JSON**. Trong **Tổng quan**, có thể chọn **Thi đấu** rồi vào **Thư viện mẫu** → **Mẫu 674** → **Dùng mẫu**. Chế độ này đặt khe 1 mm và ngân sách 110 giây. Với các mẫu đủ điều kiện, bộ giải thử thêm cách xếp xen kẽ và tìm thứ tự cột. Khi còn thời gian, ALNS thử xếp lại từng nhóm rập để tìm thêm một bộ. **Demo IU** là chế độ riêng cho trình xem giới hạn 400 mảnh.

Để so sánh hai cách xếp cùng một mẫu, [mở mẫu 701](https://buinguyennguyenkhang03102006--seamnest.us-east.modal.run/?sample=701) hoặc chọn **Cân bằng → 15 giây → 1 mm** rồi **Thư viện mẫu → Mẫu 701 → Dùng mẫu**. Khi xếp thêm được bộ, phần **So sánh phương án** cho phép chuyển giữa **Xem bản trước** và **Xem bản tốt nhất**. Các số đo và tệp xuất thay đổi theo sơ đồ đang xem. Hai phương án đều lấy từ lượt vừa chạy. Biểu đồ trong **Mô hình AI** dùng số liệu kiểm chứng trên 200 mẫu. Nút liên kết trong Thư viện chỉ chia sẻ mã mẫu công khai. Người nhận chạy lại từ đầu, với cùng cấu hình 15 giây.

Web gửi dữ liệu tới máy chủ của đội để giải. Dùng các mẫu công khai khi thuyết trình. Mỗi trình duyệt có lịch sử riêng, lưu tạm tối đa 12 lượt và có thể mất khi máy chủ nghỉ hoặc được cập nhật. Hãy tải JSON trước khi đóng trang. Với mẫu sản xuất cần giữ kín, dùng bản chạy trên máy của đội.

## Giao phiếu từ máy tính sang điện thoại

<p>
  <img src="docs/field-dark.png" width="260" alt="Phiếu cắt trên nền đen">
  <img src="docs/field-light.png" width="260" alt="Phiếu cắt trên nền sáng">
</p>

1. Trên [web](https://buinguyennguyenkhang03102006--seamnest.us-east.modal.run), mở kết quả cần dùng. Chọn **Giao việc → Tạo mã QR**. Máy chủ kiểm tra lại tọa độ trước khi phát phiếu.
2. Trên [điện thoại](https://buinguyennguyenkhang03102006--seamnest.us-east.modal.run/mobile/), chọn **Quét QR → Mở camera** hoặc dán liên kết. Kiểm tra tên mẫu và số bộ. Màn hình **Thực hành** dùng riêng mẫu 000 được [tạo trước bằng chế độ Cân bằng 15 giây](scripts/mobile_sample.py). Mẫu này có thể khác phương án vừa chạy trên máy tính.
3. Trong **Sơ đồ**, chạm một mảnh để xem các mảnh cùng bộ. Dùng hai ngón tay để phóng to. Vào **Tiến độ** để xác nhận, hoàn tác hoặc báo lỗi. Máy tính nhận thay đổi khi mở **Theo dõi phiếu**. Nếu mất mạng, giữ ứng dụng mở và chọn **Thử lại** khi có mạng. Nếu có người khác vừa sửa, tải lại tiến độ rồi đối chiếu trước khi cập nhật tiếp.
4. Để báo vị trí, chạm mảnh trên sơ đồ rồi nhấn biểu tượng cờ. Viết mô tả và nhấn **Gửi báo lỗi**. Trên máy tính, chọn **Theo dõi phiếu → Xem mảnh báo lỗi** để phóng to và tô đỏ đúng bản sao. Điện thoại cũng mở lại được vị trí từ **Tiến độ**. Mỗi phiếu có một báo lỗi hiện hành. Khi đã xử lý, xóa nội dung và chọn **Xóa báo lỗi**.
5. Giữ thẻ trình duyệt đã tạo phiếu để có thể chọn **Thu hồi phiếu**. Ai giữ mã đều có thể xem sơ đồ và cập nhật tiến độ của phiếu đó trong 24 giờ. Thu hồi sẽ chặn các lần truy cập tiếp theo. Bản sao đã tải xuống vẫn có thể tồn tại trên thiết bị.

Máy chủ Modal lưu phiếu trên ổ đĩa riêng để dùng lại sau khi máy chủ nghỉ. Phiếu hết hạn bị từ chối ngay và được dọn khi có lượt đọc phiếu đó hoặc phát phiếu mới. Ứng dụng Expo lưu phiếu hiện tại trên máy và mã truy cập trong SecureStore. Bản trình duyệt lưu phiếu trong phiên của thẻ đang mở.

### Chạy Expo

Từ thư mục gốc, dùng `npm run mobile` rồi mở mã trong Expo Go trên cùng mạng. Ứng dụng trên điện thoại dùng API HTTPS của đội theo mặc định. Muốn đổi máy chủ, đặt `EXPO_PUBLIC_API_URL` trước khi khởi động. Máy chủ này phải truy cập được từ điện thoại. Nếu đang ở thư mục `mobile/`, dùng `npm ci` lần đầu rồi `npm start`.

Lệnh `npm start` ở thư mục gốc chạy web, API và bản trình duyệt của Expo ở đường dẫn `/mobile/`. Dùng `npm run bundle` để dựng cả hai giao diện. Khi thử camera trên trình duyệt, dùng HTTPS hoặc localhost.

### Cập nhật bản web

Sau khi cài Node.js và đăng nhập Modal CLI của đội, chạy `npm ci` ở lần đầu rồi `npm run deploy`. Lệnh này xác minh 1.000 mẫu, dựng giao diện React và Expo rồi triển khai [ứng dụng Modal](deploy/modal_app.py). FastAPI phục vụ giao diện và API cùng địa chỉ. Bộ giải C++ được biên dịch trong ảnh Linux. Hồ sơ đăng ký và lịch sử trên máy không nằm trong gói triển khai.

Kiểm tra `/api/health` tại địa chỉ do Modal trả về. Khi sẵn sàng, máy chủ trả về `{"ready":true,"samples":1000}`. Bản web dùng tối đa một máy chủ, chạy hai lượt đồng thời, nhận tổng cộng tối đa tám lượt kể cả hàng chờ. Mỗi phiên chỉ giữ một lượt đang chạy hoặc chờ. Máy chủ tự nghỉ khi không có yêu cầu. Các lượt truy cập có thể tiêu tốn tín dụng Modal. Khi kết thúc đợt trình diễn, có thể dừng ứng dụng bằng `modal app stop seamnest-shipcode`.

## Chạy trên máy của đội

Cài Node.js 22, npm, Git, [uv](https://docs.astral.sh/uv/) và trình biên dịch C++17. Chạy `npm start` hoặc lệnh dưới đây rồi mở địa chỉ in trong terminal. Mặc định là [127.0.0.1:8786](http://127.0.0.1:8786). Nếu cổng đó đang bận, ứng dụng tự chọn cổng trống. Dùng Ctrl+C để dừng.

```sh
npm run demo
```

Đã thử trên macOS Apple Silicon với Node.js 22, npm, uv, Python 3.13 và trình biên dịch C++17 của Xcode Command Line Tools. Trình khởi động tải và xác minh [1.000 mẫu IU](data/README.md), tạo môi trường Python, cài thư viện web nếu cần, biên dịch bộ xếp và dựng giao diện. Cần kết nối khi tải các gói lần đầu. Có thể đổi cổng bằng `SEAMNEST_PORT=8790 npm run demo`.

Muốn dùng riêng tệp JSON của bạn, chạy `SEAMNEST_SKIP_DATA=1 npm run demo`. Lệnh này bỏ qua tải thư viện mẫu.

Lần đầu mở với thư viện, hệ thống tính mẫu đầu tiên trong thư viện. Những lần sau, hệ thống mở lại lượt gần nhất. Nhấn **Tối ưu** để tính lại từ đầu vào. Chỉ một lượt chạy đồng thời trên máy. Khi dừng sớm, các phương án hợp lệ đã hoàn tất vẫn còn trong Lịch sử.

## Demo trong 90 giây

1. Mở mẫu 701 theo liên kết trên. Ở **So sánh phương án**, nhấn **Xem bản trước** để xem 17 bộ, rồi **Xem bản tốt nhất** để xem 18 bộ. Trên cùng một tấm, phần vải thừa giảm 0,430 m². Kết quả có thể thay đổi theo tải máy.
2. Ở **Hiệu quả sản xuất** chọn **So với bản trước · 17 bộ**, nhập 280 bộ và giá giả định 85.000 đ/m². Số tấm nguyên cần mua giảm từ 17 xuống 16, tương đương 9 m² và 765.000 đ. Với đơn 100 bộ, cả hai phương án đều cần 6 tấm. Chi phí minh họa chưa trừ giá trị vải dư tái dùng.
3. Bấm **Khoảng cách nhỏ nhất** để tô cặp gần nhất. Vào **Sơ đồ cắt**, chọn một mảnh, khóa rồi xếp lại. Có thể phóng to, kéo khung, xem từng bộ, lọc theo mã hoặc phát lại các mảnh theo thứ tự lưu trong kết quả.
4. Bấm **Kiểm tra** để kiểm tra phương án theo tệp đầu vào hiện tại, hoặc mở một JSON kết quả khác. Xem lỗi theo chỉ số mảnh. Bấm **Xuất JSON** để lấy tọa độ đang chọn. SVG dùng xem/in và CSV dùng phân tích. Hai định dạng này không dùng chấm bài.
5. Mở mẫu `000248`. Trong **So sánh**, đối chiếu lượt đầu 9 bộ với lượt **Xếp nhiều phương án** đạt 10 bộ ở lần đo tham chiếu. Tỷ lệ dùng vải tăng từ 76,91% lên 85,45%. Với đơn giả định 90 bộ, số tấm nguyên cần mua giảm từ 10 xuống 9. Kiểm tra khe và xuất JSON để đối chiếu. Khi máy bận, dùng chế độ Chuyên sâu để có thêm thời gian.
6. Với mẫu `000846`, một lượt chạy riêng có thể tăng từ 33 lên 34 bộ khi căn dải và 35 bộ sau khi nén. Giới hạn thời gian có thể khiến bước nén chưa hoàn tất. Mở **Mô hình AI** để so sánh số bộ thực tế với cận trên và số bộ cần cho mốc 90%.

## Chọn chế độ

| Tên | CLI | Thời gian mặc định trên web | Cách dùng |
| --- | --- | ---: | --- |
| Nhanh | quick | 5 s | Ba cách khởi tạo, hộp bao và hai lượt tìm thêm bộ nếu còn thời gian |
| Cân bằng | auto | 15 s | Giữ nhiều phương án, dời mảnh, xếp xen kẽ và thử cột nghiêng khi đủ điều kiện |
| Thi đấu | auto | 116 s | Khe 1 mm, thêm nhiều độ mịn, tối ưu thứ tự cột và thử đổi thứ tự mảnh |
| Chuyên sâu | deep | 90 s | Thử dải hẹp tới 0,8 mm, góc lệch ±1,5° và thêm lượt sửa bố trí |
| Demo IU | viewer | 15 s | Chỉ xoay bội 90°, giữ khoảng trống quanh từng cạnh và giới hạn 400 mảnh đủ bộ để nạp vào trang minh họa |

**Khi trình diễn trên [trang IU](https://it-hackathon-2026.vercel.app/)**, chọn Demo IU rồi nhấn Tối ưu. Nhấn **Chép đầu vào** và dán trực tiếp vào ô JSON đầu vào trên trang. Nhấn **Xuất Demo IU** trong SeamNest, sau đó chọn **Nạp bố trí** trên trang IU và mở tệp `seamnest-demo-iu-….json`. Chỉ dùng dữ liệu được phép chia sẻ. Giữ nguyên mã mảnh khi đối chiếu. Lệnh mở tệp đầu vào của trang có thể đổi mã sang A, B, C.

Khi đối chiếu ngày 16/12/2026, trang minh họa có giới hạn khi đọc một số góc xoay. Chế độ Demo IU chỉ phục vụ trình diễn. Để đánh giá thuật toán theo đề, chọn Thi đấu và kiểm tra trực tiếp các đỉnh xuất ra. Chưa có kết quả từ bộ chấm chính thức hay dữ liệu ẩn.

## Chạy ngoại tuyến theo đề

Chuẩn bị môi trường và biên dịch trước khi tính giờ. Với máy đã chạy demo, dùng trực tiếp chương trình Python. Mỗi lệnh giải chỉ đọc hình học và mô hình tại máy. Không cần máy chủ, dữ liệu huấn luyện hay mạng khi giải.

```sh
.venv/bin/python -m engine.cli data/iu/train/set_000000.json --quality deep --seconds 100 -o .cache/output.json
.venv/bin/python -m engine.cli data/iu/train/set_000000.json --check .cache/output.json
```

Dùng `-` thay đường dẫn để đọc stdin. Nếu bỏ `-o`, stdout chỉ chứa JSON kết quả. CLI dùng bộ hẹn giờ Unix và nhận 1 đến 116 giây, mặc định 45 giây. Thời gian khởi động, kể cả lần biên dịch đầu tiên, được trừ vào ngân sách để cả chương trình xong trước 120 giây. Mã thoát của `--check` là 0 khi hợp lệ, 1 khi có lỗi bố trí, 2 khi lỗi đọc hoặc dữ liệu. Có thể dùng `npm run --silent solve -- <input.json> --quality auto --seconds 15 -o <output.json>` trong môi trường phát triển.

Tệp xuất có duy nhất trường `placements`. Mỗi mảnh có `piece_id`, `set_id` và `vertices` đúng thứ tự hoặc `center` cho hình tròn. Lệnh `--check` báo lỗi định dạng (mã 2) nếu có trường thừa, lặp tên trường hoặc khai báo cả hai dạng tọa độ cho cùng một mảnh. Góc tọa độ ở dưới bên trái. Lượt giải không sử dụng tên tệp để tra cứu vị trí. JSON đã lưu trong lịch sử chỉ phục vụ mở lại hoặc giữ mảnh khi người dùng yêu cầu.

Khi mở tệp kết quả ở mục **Kiểm tra**, web gửi nguyên văn JSON đến cùng bộ đọc với `--check` để phát hiện cả khóa trùng. Mã mảnh phải là chuỗi khác rỗng, duy nhất trong dữ liệu đầu vào. Nhãn hiển thị có thể được rút gọn, còn tệp xuất giữ nguyên mã. Web giới hạn mỗi yêu cầu ở 48 MB. Nếu riêng phần mã lặp lại trong kết quả vượt mức này, hãy dùng dòng lệnh để xuất đầy đủ.

Nếu đường kính một hình tròn bắt buộc lớn hơn cạnh ngắn của tấm vải, không có bộ hoàn chỉnh nào xếp vừa. Sau khi kiểm tra toàn bộ dữ liệu, chương trình trả về `{"placements":[]}`, với số bộ bằng 0 và WA bằng diện tích tấm vải. Trên tấm 6.000 × 1.500 mm, nếu mỗi bộ gồm một hình tròn bán kính 750 mm thì xếp được ba bộ với khe 1 mm. Với bán kính 751 mm thì kết quả rỗng.

Để chạy đúng cấu hình Thi đấu đã đo trên 200 mẫu, nhóm dùng `auto` với ngân sách 110 giây và bật cả năm tùy chọn dưới đây. Bộ giải chỉ đọc dữ liệu đầu vào và mô hình có sẵn trên máy.

```sh
SEAMNEST_ALNS=1 SEAMNEST_MIXED=1 SEAMNEST_ADAPTIVE=1 SEAMNEST_SPAN=1 SEAMNEST_GRID_RETRY=1 npm run --silent solve -- data/iu/train/set_000445.json --quality auto --seconds 110 -o .cache/output.json
.venv/bin/python -m engine.cli data/iu/train/set_000445.json --check .cache/output.json
```

## Kết quả kiểm chứng

Các phép đo dùng 200 tệp tách khỏi 800 tệp huấn luyện trong [dữ liệu công khai](https://github.com/miqua2308/ITHackathon). Cả 200 đầu vào đều là đa giác. Lấy một tấm 9 m² cho mỗi tệp. WA là diện tích thừa, càng nhỏ càng tốt.

| Phương án | Tổng bộ | Dùng vải trung bình | Tổng WA |
|---|---:|---:|---:|
| Hộp bao | 2.802 | 60,20% | 716,465 m² |
| [Bản đầu](models/benchmarks/baseline.csv) | 3.377 | 73,08% | 484,592 m² |
| [Trước khi căn dải](models/benchmarks/previous.csv) | 3.662 | 79,06% | 377,006 m² |
| Lượt đầu do XGBoost chọn | 3.648 | 78,90% | 379,729 m² |
| Tốt nhất trong ba cách khởi tạo mới | 3.662 | 79,17% | 374,925 m² |
| [Trước khi nén](models/benchmarks/before-compaction.csv) | 3.732 | 80,71% | 347,298 m² |
| [Sau khi nén](models/benchmarks/before-beam.csv) | 3.769 | 81,42% | 334,421 m² |
| [Cân bằng 15 giây, bản trước](models/benchmarks/evaluation.csv) | 3.787 | 81,88% | 326,180 m² |
| [Thử dời mảnh 15 giây](models/benchmarks/relocate-15.csv) | 3.817 | 82,53% | 314,495 m² |
| [**Cân bằng 15 giây trên web**](models/benchmarks/balanced-15.csv) | **3.833** | **82,98%** | **306,428 m²** |
| [Trước ALNS, 110 giây](models/benchmarks/mixed-110.csv) | 3.859 | 83,45% | 297,817 m² |
| [**Thi đấu có ALNS, 110 giây**](models/benchmarks/alns-110.csv) | **3.869** | **83,65%** | **294,303 m²** |
| [Thi đấu, lượt thử bổ sung](models/benchmarks/adaptive-110.csv) | 3.873 | 83,7274% | 292,906 m² |
| [**Thi đấu, thêm độ rộng dải**](models/benchmarks/grid-110.csv) | **3.876** | **83,8013%** | **291,577 m²** |
| Thi đấu, ghép làn bản đầu, 4 nhân máy chủ | 3.927 | 84,77% | 274,079 m² |
| [Thi đấu, ghép làn mới, 4 nhân máy chủ](local/research/results/lan-v2/holdout-200.csv) | 3.955 | 85,32% | 264,224 m² |
| Thi đấu, thêm khóa nhịp và mặt bằng tự do, 4 nhân máy chủ | 3.980 | 85,88% | 254,087 m² |
| [Thi đấu, khớp đầu làn, 4 nhân máy chủ](local/research/results/2026-12-24-khop-moi-noi/holdout-200.csv) | 3.985 | 86,04% | 251,355 m² |
| [Thi đấu, thêm kiểu mép làn, 4 nhân máy chủ](local/research/results/2026-12-25-mep-lan/holdout-200.csv) | 3.996 | 86,27% | 247,078 m² |
| [Thi đấu, sửa cục bộ bản nháp, 4 nhân máy chủ](local/research/results/2026-12-25-sua-cuc-bo/holdout-200.csv) | 4.001 | 86,37% | 245,377 m² |
| [Thi đấu, chia dải độc lập, 4 nhân máy chủ](local/research/results/2026-12-25-xep-thang/holdout-200.csv) | 4.009 | 86,60% | 241,173 m² |
| [**Thi đấu, xếp nháp trên khổ cao hơn, 4 nhân máy chủ**](local/research/results/2026-12-25-xep-thang/holdout-200-kho-cao-hon.csv) | **4.028** | **87,03%** | **233,509 m²** |

Bản đang có trong mã chồng các làn theo đoạn hoặc theo [dải độc lập](docs/GHEP-LAN.md#chia-dải-độc-lập), [khớp đầu làn ở mối nối](docs/GHEP-LAN.md#khớp-đầu-làn-ở-mối-nối), rồi [xếp nháp trên tấm cao hơn vài mm và ép về đúng khổ](docs/GHEP-LAN.md#khổ-cao-hơn-ép-sớm-và-gỡ-từng-nhóm-mảnh), với ngân sách 116 giây. Trên đủ 200 tấm, bản này đạt **87,03%**, đo lại lần hai được 86,95%. So với bản 86,60% ngay trước đó, có 19 tấm tăng, 181 tấm giữ và không tấm nào giảm. Lần đo đủ 1.000 tấm công khai gần nhất dùng bản sửa cục bộ, đạt [86,44%, 20.045 bộ](docs/GHEP-LAN.md#sửa-cục-bộ-bản-nháp).

**Ghép làn theo khổ vải.** Chương trình lặp mỗi loại rập thành hàng lồng khít rồi chọn cách chồng các hàng vừa khổ 1.500 mm. Trên cùng 200 tấm và cùng loại máy chủ, bản mới xếp thêm **28 bộ** so với bản ghép làn đầu, không tấm nào giảm. [Phương pháp, kết quả và các hướng đã thử](docs/GHEP-LAN.md).

Ở chế độ **Thi đấu 110 giây**, [kết quả đo trên 200 mẫu](docs/LICH-THI-DAU.md) ghi nhận 3.876 bộ, tỷ lệ sử dụng vải trung bình 83,8013% và tổng WA 291,5772 m². So với mốc 3.869 bộ của ALNS, nhóm xếp thêm 7 bộ, giảm 2,7258 m² vải thừa và tăng 0,1514 điểm phần trăm. Sau khi thử ALNS và đổi thứ tự cột, các lượt bổ sung giúp xếp thêm 5 bộ, tương ứng 1,8319 m². Thời gian giải trung bình tăng từ 42,17 lên 55,88 giây mỗi mẫu. Trên điện thoại, phiếu cắt hiển thị cách xếp của phương án đã giao, diện tích thừa và khe nhỏ nhất.

**Cân bằng 15 giây.** Trên cùng 200 tấm, lịch mới xếp thêm **46 bộ**, giảm **19,752 m²** vải thừa so với bản 81,88%. Có 48 mẫu tăng số bộ, 150 mẫu giữ nguyên và 2 mẫu giảm. Mỗi tệp dùng trung bình 13,16 giây, trước đây 7,37 giây. Kiểm tra độc lập 88.727 mảnh từ 200 tệp xuất, khe nhỏ nhất 1,010 mm. [Chi tiết và cách đo lại](docs/CAN-BANG-15.md) · [Kết quả tổng hợp](models/benchmarks/balanced-15.json).

Ở chế độ Cân bằng 15 giây, nhóm đạt 83,24% trên 48 mẫu đầu và 82,89% trên 152 mẫu tiếp theo với cùng cấu hình. Ở chế độ Thi đấu 110 giây, hai nhóm mẫu lần lượt đạt 84,09% và 83,71%. Nhóm đã dùng cả 200 mẫu để so sánh các phiên bản và chưa có điểm trên tập ẩn. Chế độ Thi đấu có ghép làn đạt 87,03% trên cùng 200 tấm. Chế độ Cân bằng còn cần giảm 36,428 m² vải thừa để đạt 85%.

**Thử nén hai chiều.** Đặt `SEAMNEST_BIAXIAL=1` để thử xếp lại trên khổ rộng hơn 1% hoặc 2% rồi nén về kích thước gốc. [Kết quả từng nhóm và cách chạy lại](docs/NEN-HAI-CHIEU.md) được ghi riêng với mốc mặc định.

**Thử chọn sơ đồ để nén.** Chạy `SEAMNEST_RANK=1 npm run demo` và chọn Cân bằng, 15 giây. Tùy chọn này đã gồm nén hai chiều và lượt giữ bốn nhánh. Trên 200 mẫu, lịch mới đạt **3.801 bộ, 82,1995%, WA 320,409 m²**. Kiểm tra độc lập 88.012 mảnh, khe nhỏ nhất 1,010 mm. Khi cùng chọn trong 674 bố cục, mô hình và cách ưu tiên độ tràn thấp thành công trên cùng các tệp. [Kết quả, cách chạy ngoại tuyến và đối chứng](docs/XEP-HANG-NEN.md).

**Dời mảnh và xếp lại.** Dùng `SEAMNEST_RELOCATE=1 npm run demo`, chọn **Cân bằng**, khe **1 mm** và **90 giây**. Trên 200 tấm công khai, lịch này đạt **3.838 bộ, 83,0052%, WA 305,907 m²**. So với lịch xếp hạng 15 giây, 37 tệp tăng và 163 tệp giữ nguyên. Cùng tùy chọn này ở 45 giây đạt 82,8583%, ở 15 giây đạt 82,5281%. Bản web 15 giây đã dùng lịch mô tả ở phần Cân bằng. [So sánh ba ngân sách và cách chạy ngoại tuyến](docs/DOI-MANH.md) · [Kết quả từng tấm](models/benchmarks/relocate-90.csv) · [Hai cách xếp trên cùng một tấm](docs/so-sanh-512.svg).

**Xếp lệch cột.** Dùng `SEAMNEST_COLUMNS=1 npm run demo`, chọn **Cân bằng**, **1 mm** và **90 giây**. Trên 200 tấm công khai đạt **3.846 bộ, 83,1860%, WA 302,6525 m²**. So với bản dời mảnh cùng giới hạn, 12 tấm tăng, 184 giữ nguyên và 4 giảm. Bốn tấm giảm đều hết giờ trước khi tới lượt mới. Thời gian trung bình 43,65 giây, lâu nhất 89,86 giây. Kiểm tra độc lập 89.007 mảnh, khe nhỏ nhất 1,010 mm. [Phương pháp và cách đo lại](docs/XEP-LECH-COT.md) · [Bảng 200 tấm](models/benchmarks/columns-90.csv) · [Tấm 371 thêm 20 mảnh](docs/so-sanh-371.svg).

**Xếp xen kẽ hai loại mảnh.** Dùng `SEAMNEST_MIXED=1 npm run demo`, chọn **Cân bằng**, khe **1 mm** và **90 giây**. Trên 200 tấm công khai đạt **3.856 bộ, 83,3998%, WA 298,8029 m²**. So với lần đo xếp lệch cột, 9 tấm tăng, 191 giữ nguyên. Trong 10 bộ tăng, 3 bộ được tìm thấy ở lượt xếp xen kẽ. Kiểm tra độc lập 89.291 mảnh, khe nhỏ nhất 1,010 mm. [Phương pháp và đối chứng](docs/XEP-XEN-KE.md) · [Bảng 200 tấm](models/benchmarks/mixed-90.csv) · [Tấm 846 thêm 24 mảnh](docs/so-sanh-846.svg).

**Tự tìm thứ tự cột.** Để chạy lại cấu hình trước ALNS, dùng `SEAMNEST_ALNS=0 SEAMNEST_SPAN=0 SEAMNEST_MIXED=1 npm run demo`, chọn **Cân bằng**, **1 mm** và **110 giây**. Đạt **3.859 bộ, 83,4546%, WA 297,8168 m²**. So với bản xen kẽ 90 giây, 5 tấm tăng, 193 giữ nguyên và 2 giảm. Trung bình 43,47 giây, lâu nhất 109,86 giây trong hàm giải. Đã kiểm tra độc lập 89.329 mảnh, khe nhỏ nhất 1,010 mm. Đây là kết quả trên 200 tấm công khai. [Bảng từng tấm](models/benchmarks/mixed-110.csv) · [Tấm 674 thêm 15 mảnh](docs/so-sanh-674.svg).

**Xếp lại từng nhóm rập bằng ALNS.** Cấu hình `SEAMNEST_ALNS=1 SEAMNEST_ADAPTIVE=0 SEAMNEST_SPAN=0 npm run demo` ở chế độ Thi đấu đạt **3.869 bộ, 83,6498%, WA 294,3030 m²**. So với bảng cũ, 10 tệp tăng, 190 giữ nguyên. Trong lần chạy mới, 3 tệp đã tăng trước lượt ALNS. Riêng ALNS giúp thêm 7 bộ, giảm 2,4777 m², tốn thêm trung bình 2,93 giây trong ngân sách 110 giây. Kiểm tra độc lập 89.576 mảnh, khe nhỏ nhất 1,010 mm. Bản web hiện ưu tiên dành thời gian cho ALNS rồi mới thử sắp xếp theo kích thước và thay đổi độ rộng dải. [Phương pháp, kết quả và cách đo](docs/ALNS.md) · [Bảng từng tấm](models/benchmarks/alns-110.csv).

**Thử thứ tự mảnh theo kích thước.** Khi còn giờ sau bước tìm thứ tự cột, bản demo 110 giây có thêm một lượt thử. Mẫu 249 tăng từ 14 lên 15 bộ. Nhóm đã đo lại lịch kết hợp với ALNS trên [200 tấm](docs/LICH-THI-DAU.md). Đặt `SEAMNEST_SPAN=0` để tắt. [Thiết kế thí nghiệm và giới hạn](docs/THU-TU-MANH.md).

**Kiểm tra hình học mốc 81,88%.** Cả 200 sơ đồ hợp lệ sau khi ghi và đọc lại JSON. Bộ kiểm tra độc lập bằng NumPy đã đối chiếu 87.706 mảnh, khe nhỏ nhất 1,010000 mm. Đặt ngân sách tìm kiếm 15 giây mỗi mẫu. Tính cả kiểm tra phương án, thời gian trung bình là 7,37 giây, trung vị 6,96 giây, p95 13,84 giây và lâu nhất 14,94 giây. Đề cho phép 120 giây mỗi mẫu. Đo trong hàm giải trên Apple M1 với bốn tác vụ đồng thời. Bản mới tách các tác vụ Python thành bốn tiến trình thay cho bốn luồng. Thời gian và số bộ có thể thay đổi theo tải máy. [Kết quả từng mẫu](models/benchmarks/evaluation.csv) · [Tổng hợp](models/benchmarks/evaluation.json).

**Đóng góp của AI.** XGBoost xếp thứ tự thử giữa cân bằng biên, căn dải theo biên cong và ưu tiên chiều dài. Chọn cấu hình bằng kiểm định chéo 5 phần trên 800 mẫu huấn luyện. Lượt đầu theo mô hình đạt 78,9039%, thấp hơn 0,0277 điểm phần trăm so với dùng cố định cách căn dải theo biên cong. Mô hình chọn đúng hoặc đồng hạng tốt nhất 186/200 lần. Phần cải thiện chủ yếu đến từ cách đặt mảnh và tìm thêm bộ. [Đối chứng 16 đặc trưng](models/benchmarks/first-pass.json) · [Sáu cấu hình và mô hình đã chọn](models/benchmarks/metrics.json).

Trong [thử nghiệm 12 cách khởi tạo](models/benchmarks/portfolio.json), ExtraTrees đạt 78,9370%, cách cố định tốt nhất trên tập huấn luyện đạt 78,9500% trên cùng 200 mẫu. Đây là kết quả lượt đầu. Kết quả Cân bằng ở trên dùng XGBoost và các bước tìm kiếm hình học.

**Thử góc theo khổ vải và đổi lịch xếp.** Trên mẫu 511, chuyển lượt xếp cột 2,2 mm lên sớm giúp tìm được bộ thứ 30 sớm hơn khoảng 37 giây trong lần đo này. Thay góc riêng lẻ chưa giảm WA trên 200 mẫu nên giữ lịch thi hiện tại. [Kết quả và cách đo lại](docs/GOC-THEO-KHO.md).

## Kiểm thử và huấn luyện lại

| Lệnh | Thực hiện |
|---|---|
| `npm run dev` | Giao diện Vite 5186 và API 8786 |
| `npm test` | Kiểm tra kiểu, dựng web, Ruff, pytest cho hình học, API và CLI |
| `npm --prefix mobile test` | Kiểm tra lời chào, mã phiếu, tọa độ và tiến độ |
| `.venv/bin/python tests/mobile_ui.py http://127.0.0.1:8786` | Chạy khi ứng dụng đang mở, kiểm tra hai giao diện và chuyển qua lại bốn tab |
| `.venv/bin/python tests/handoff.py http://127.0.0.1:8786` | Dùng máy chủ thử riêng, tạo phiếu, quét bằng luồng camera mô phỏng, thử mất mạng và thu hồi |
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
4. **Nén và xoay đồng thời.** Dựng thử bộ tiếp theo trên một dải tạm dài hơn 15% ở chế độ 20. Chọn tối đa sáu sơ đồ ngắn nhất và dịch chuyển, xoay các mảnh tự do bằng L-BFGS. Kết quả phải nằm trong tấm gốc và giữ nguyên mọi mảnh khóa.
5. **Giữ nhiều cách xếp.** Khi không có mảnh khóa, sau mỗi loại rập, giữ tối đa sáu phương án có biên ngắn và ít khe sâu. Xếp đủ bộ rồi mới nén các phương án ngắn nhất. Trên tấm thật, kiểm tra lại tọa độ, khe và số lượng trước khi thay kết quả.
6. **Bỏ qua vị trí chắc chắn kém.** Dùng một số dải làm cận dưới cho tọa độ ngang. Lưu vị trí đã loại trong cùng lượt xếp và tính lại khi bắt đầu lượt mới. Kết quả cuối phải qua kiểm tra trên hình gốc.

## Cấu trúc và giới hạn

- `engine/nest.cpp` tạo biên từng dải, ghép cặp, duyệt khoảng trống và tháo một vùng để tìm chỗ cho trọn bộ kế tiếp. Góc xoay được lấy theo hình bao, cạnh dài và các góc lân cận. Đây là tìm kiếm heuristic, có thể bỏ sót góc tốt và khoảng lõm.
- `engine/compact.hpp` tính tiếp xúc và nén liên tục, được biên dịch cùng `engine/nest.cpp`.
- Chế độ 22 thử nén ngay trong lúc dựng, tắt mặc định. Bật bằng `SEAMNEST_SETTLE=1` để chạy lại phép đối chứng. Trên 48 mẫu, cách này giảm 4 bộ và tốn thêm 1,9 giây, nên không nằm trong lịch chính. Xem mục “Nén trong lúc dựng” trong [nhật ký nghiên cứu](docs/NGHIEN-CUU.md).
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
