# Nhật ký thí nghiệm SeamNest

Cập nhật 24/12/2026. Tệp này dành cho nhóm đọc.

Danh mục mọi thư mục và tệp thí nghiệm, kèm việc giữ hay xóa: `local/research/MANIFEST.md`.

## Cách đọc

- Mỗi kết quả "200 tấm" là tổng trên cùng [200 tệp](models/benchmarks/holdout.csv), mỗi tệp một tấm 9 m². Tổng cộng 1.800 m² vải.
- **WA** là diện tích vải thừa. Đề xếp hạng theo tổng WA nhỏ nhất, sau đó mới tới thời gian.
- Khi thử ý tưởng, nhóm dùng 48 tấm đầu. Khi đã chốt cấu hình mới đo 152 tấm còn lại.
- Cả 200 tấm đều là dữ liệu công khai và đã được dùng nhiều lần để so phiên bản. **Chưa có điểm trên tập ẩn.**
- Các mốc cũ đo trên Apple M1. Phần ghép làn đo trên máy Windows/WSL 16 luồng.

---

## Phần 1. Các thí nghiệm làm tăng %

### 1.1. Đường đi từ 73% lên 84,68%

| # | Thay đổi | Thời gian/tấm | Bộ | Dùng vải | WA (m²) | So với dòng trước |
|---:|---|---:|---:|---:|---:|---:|
| 0 | Hộp bao (mốc đơn giản nhất) | | 2.802 | 60,20% | 716,47 | |
| 1 | [Bản đầu](models/benchmarks/baseline.csv), xếp theo biên dạng thật | | 3.377 | 73,08% | 484,59 | +575 bộ |
| 2 | [Bản trước khi căn dải](models/benchmarks/previous.csv) | | 3.662 | 79,06% | 377,01 | +285 |
| 3 | [Căn dải theo biên cong, đổi thứ tự](models/benchmarks/before-compaction.csv) | 15 s | 3.732 | 80,71% | 347,30 | +70 |
| 4 | [Nén và xoay đồng thời](models/benchmarks/before-beam.csv) (chế độ 20) | 15 s | 3.769 | 81,42% | 334,42 | +37 |
| 5 | Giữ nhiều phương án, beam search (chế độ 21) | 15 s | 3.778 | 81,71% | 329,31 | +9 |
| 6 | [Cho phép nháp dài hơn tấm 15% thay vì 5%](models/benchmarks/evaluation.csv) | 15 s | 3.787 | 81,88% | 326,18 | +9 |
| 7 | [Nén hai chiều](models/benchmarks/biaxial.csv) (chế độ 23) | 15 s | 3.793 | 82,04% | 323,33 | +6 |
| 8 | [Thêm một lượt beam 4 nhánh](models/benchmarks/extra-beam.csv) | 15 s | 3.797 | 82,12% | 321,82 | +4 |
| 9 | [Xếp hạng bản nháp nên nén](models/benchmarks/ranked.csv) (chế độ 31) | 15 s | 3.801 | 82,20% | 320,41 | +4 |
| 10 | [Dời mảnh bị kẹt rồi xếp lại](models/benchmarks/relocate-90.csv) (chế độ 32) | 90 s | 3.838 | 83,01% | 305,91 | +37 |
| 11 | [Xếp lệch cột](models/benchmarks/columns-90.csv) (chế độ 33) | 90 s | 3.846 | 83,19% | 302,65 | +8 |
| 12 | [Xen kẽ hai loại mảnh](models/benchmarks/mixed-90.csv) (chế độ 34) | 90 s | 3.856 | 83,40% | 298,80 | +10 |
| 13 | [Tự tìm thứ tự cột](models/benchmarks/mixed-110.csv) | 110 s | 3.859 | 83,45% | 297,82 | +3 |
| 14 | [ALNS](models/benchmarks/alns-110.csv) (chế độ 35) | 110 s | 3.869 | 83,65% | 294,30 | +10 |
| 15 | [Lịch thích nghi](models/benchmarks/adaptive-110.csv) | 110 s | 3.873 | 83,73% | 292,91 | +4 |
| 16 | [Thử thêm hai độ rộng dải](models/benchmarks/grid-110.csv) | 110 s | 3.876 | 83,80% | 291,58 | +3 |
| **17** | **Ghép làn chạy song song (chế độ 40)** | 110 s | **3.922** | **84,68%** | **275,69** | **+46** |

Dòng 9 sang dòng 10 đổi cả thuật toán lẫn ngân sách, từ 15 lên 90 giây. Cùng 15 giây, dời mảnh đạt 3.817 bộ, tức 82,53%.

Chế độ Cân bằng 15 giây trên web được tinh chỉnh riêng, đạt [3.833 bộ, 82,98%](models/benchmarks/balanced-15.csv).

### 1.2. Ghép làn, bước tăng lớn nhất gần đây

**Trạng thái:** mã sạch nằm trong `local/research/port/`, **chưa vào mã chính của repo**. Repo hiện vẫn là bản 83,80%.

| Nhóm | Bản cũ (M1) | Ghép làn (máy này) | Tăng / giữ / giảm |
|---|---:|---:|---:|
| 48 tấm tinh chỉnh | 954 bộ, 84,09% | 962 bộ, 84,76% | 8 / 40 / 0 |
| 152 tấm xác nhận | 2.922 bộ, 83,71% | 2.960 bộ, 84,66% | 37 / 115 / 0 |
| **200 tấm** | **3.876 bộ, 83,80%** | **3.922 bộ, 84,68%** | **45 / 155 / 0** |

- Cả 200 sơ đồ hợp lệ khi kiểm tra bằng `check` và bằng chương trình NumPy độc lập. Tổng 90.710 mảnh, khe nhỏ nhất 1,010 mm.
- WA giảm 15,88 m². `set_000020` tăng 2 bộ, 44 tấm còn lại mỗi tấm tăng 1 bộ.
- Thời gian trung vị tăng từ 48,2 lên 109,3 giây, lâu nhất 109,91 giây.

**Chưa công bằng hoàn toàn:**
- Hai cột đo trên hai máy khác nhau.
- Bản mới dùng thêm 3 tiến trình cho mỗi tấm, nên tốn nhiều CPU hơn.
- 48 tấm đầu đo trước khi sửa lỗi ngắt nhầm ở mục 3, 152 tấm sau đo sau khi sửa.

**Đối chứng cùng máy:**

| Nhóm | Lịch cũ, cùng máy | Ghép làn | Chênh |
|---|---:|---:|---:|
| 48 tấm | 946 bộ, 83,53% | 962 bộ, 84,76% | +16 bộ |
| 152 tấm | 2.913 bộ, 83,53% | 2.960 bộ, 84,66% | +47 bộ (44 tăng, 107 giữ, 1 giảm) |
| **200 tấm** | **3.859 bộ** | **3.922 bộ** | **+63 bộ** |

Lịch cũ trên máy này đạt 2.913 bộ, ít hơn 2.922 bộ đo trên M1. Lý do: 15 tấm lệch một bộ so với M1, 12 tấm giảm và 3 tấm tăng. Điều này cho thấy **kết quả dao động theo máy và tải**, khoảng vài bộ trên 152 tấm. Tấm duy nhất mà ghép làn kém lịch cũ là `set_000062` (30 → 29). Lượt đối chứng 152 tấm chạy 8 tệp song song và không có tiến trình làn, còn lượt ghép làn chạy 4 tệp × 3 tiến trình. Kết quả: `local/research/results/base-152.jsonl`.

**Chạy đủ 1.000 tấm công khai trên Modal (24/12/2026):**

Chạy một job duy nhất: 100 máy CPU, mỗi tấm 4 lõi (không dùng GPU vì bộ giải là C++ chạy trên CPU), ngân sách 110 giây mỗi tấm, ghi checkpoint sau mỗi 100 tấm. Mã chạy nằm ở `local/research/exp/modal_1k.py`, kết quả ở `local/research/results/modal-1k/`.

| Nhóm | Số bộ | Tỷ lệ TB | WA | Lỗi |
|---|---:|---:|---:|---:|
| 200 tấm holdout | 3.928 | 84,79% | 273,76 m² | 0 |
| 800 tấm huấn luyện | 15.769 | 84,88% | 1.088,53 m² | 0 |
| **1.000 tấm** | **19.697** | **84,86%** | **1.362,29 m²** | **0** |

- So với bản M1 trên 200 tấm holdout: 51 tấm tăng, 149 tấm giữ, 0 tấm giảm. So với lượt ghép làn trên máy nhà: hơn 6 bộ (6 tấm tăng, 0 giảm). Mã hai lượt giống nhau, nên phần chênh nhiều khả năng là dao động do máy và tải (xem đối chứng cùng máy ở trên).
- Trên 800 tấm huấn luyện chưa có số của bản cũ để so. Đây cũng không phải tập ẩn, vì mô hình XGBoost đã học trên chính 800 tấm này.
- Chế độ 40 (ghép làn) tìm ra ít nhất một bộ trên 613/1.000 tấm.
- Bộ cuối cùng được tìm thấy ở giây thứ 7,0 (trung vị). Có 916 tấm xong trước giây 30, 960 tấm trước giây 60, 991 tấm trước giây 90. Thời gian chạy vẫn dài (trung vị 109,3 giây) vì bộ giải dùng hết ngân sách để tìm thêm.
- Có 15 tấm đạt từ 90% trở lên và 66 tấm dưới 80%. Khe nhỏ nhất 1,01 mm, tổng cộng 465.026 mảnh.
- Kiểm tra lại cả 1.000 sơ đồ trên máy nhà bằng `check`: 1.000 hợp lệ, 19.697 bộ, khe nhỏ nhất 1,01 mm. Sơ đồ gốc nằm ở `local/research/results/modal-1k/plans/` (mỗi tấm một tệp `.json.gz`).

**Những điều chỉnh có ích bên trong ghép làn:**

| Điều chỉnh | Tác dụng đo được |
|---|---|
| Di chuyển cả làn như một khối cứng, thay vì trượt từng mảnh | Giữ được lưới lồng nhau. Trượt từng mảnh làm vỡ lưới |
| Lưới mịn hơn, góc cách 1° và ô 1,25 mm | Bản nháp ngắn hơn trung bình 26 mm |
| Xếp mảnh rất nhỏ sau cùng | Tránh mảnh nhỏ tràn qua mép phải |
| Đo chồng lấn cả trên cạnh dài | Phát hiện được dải mảnh nằm vắt qua mảnh khác |

### 1.3. Thay đổi nhỏ có ích trên vài tấm

| Thay đổi | Kết quả |
|---|---|
| Đặt trước mảnh có khung bao lớn (`SPAN`) | `set_000249` từ 14 lên 15 bộ |
| Đưa beam 4 nhánh lên trước lượt dời mảnh | Giữ lại một bộ ở `set_000640` |
| Nhân độ rộng dải với 1,05 trên 19 tấm khó | `679` từ 8 lên 9, `446` từ 13 lên 14. Ghép làn sau này cũng đạt cả hai |

---

## Phần 2. Các thí nghiệm không tăng hoặc làm giảm

### 2.1. Làm giảm

| Thử | Phạm vi | Kết quả | Vì sao, theo suy luận của nhóm |
|---|---|---|---|
| Nén ngay trong lúc xếp (chế độ 22) | 48 tấm, 15 s | 929 → 925 bộ | Mảnh bị xoay lệch khỏi dải, mảnh sau khó khít, lại tốn thời gian |
| Đặt lượt sửa cục bộ trước bước nén | 200 tấm, 15 s | 81,51%, thấp hơn 81,71% của lịch đã chọn | Bước nén không kịp chạy |
| Nhân độ rộng dải với 0,93 | 48 tấm, 110 s | 946 → 944 bộ | Đổi cách rời rạc hóa chỉ làm kết quả dao động |
| Chọn góc theo khổ vải ở dải 2,2 mm | 200 tấm | 199 tấm bằng, 1 tấm mất một bộ | Góc mới có lợi cho một cột nhưng hại phần còn lại |
| Dùng XGBoost chọn lượt đầu, thay cho cách cố định | 200 tấm, riêng lượt đầu | 78,90% so với 78,93% | Ba cách khởi tạo quá giống nhau. Các bước sau đã bù phần chênh |
| Dùng ExtraTrees chọn trong 12 cấu hình | 200 tấm, riêng lượt đầu | 78,937% so với 78,950% | Như trên |

### 2.2. Không tăng: sửa trên sơ đồ có sẵn

| Thử | Phạm vi | Kết quả |
|---|---|---|
| Tìm một hình chữ nhật trống đủ cho cả bộ mới | 200 tấm | Không tấm nào có |
| G0: giữ nguyên mảnh cũ, chèn thêm một bộ | 48 tấm | 0/48. Chỉ 2/288 lượt dựng đủ bộ, đều tràn trên 2,7% |
| D1: vá, tháo phần đuôi rồi nén | 48 tấm, 4 s | 0 bộ |
| D2: ghép cụm chứa trọn bộ | 48 tấm, 4 s | 0 bộ |
| D3: tinh chỉnh liên tục theo tiếp xúc | 48 tấm, 4 s | 0 bộ |
| D4: đổi trục dựng, thêm góc | 48 tấm, 4 s | 0 bộ |
| D5: tháo cụm đang kẹt | 48 tấm, 4 s | 0 bộ, 29 lượt hết giờ |
| D6: ExtraTrees chọn cấu hình | 48 tấm, 4 s | +1 bộ, bằng đối chứng thứ tự cố định |
| Tách chồng lấn bằng lấy mẫu (`separate.hpp`) | 15 s | Không cứu được bản nháp nào |
| Tăng số bước L-BFGS, giới hạn mỗi bước dịch | 19 tấm, 8 s | 0 bộ |
| Cho mảnh lấp khe thông ra ngoài | 48 tấm | 0 bộ |

### 2.3. Không tăng: đổi cách xếp

| Thử | Phạm vi | Kết quả |
|---|---|---|
| Ghép cụm hai loại mảnh khác nhau | 48 tấm | 0 bộ |
| Thêm góc cho chế độ 17 và 18 | 48 tấm | 0 bộ |
| Lặp các lượt cuối tới hết giờ | 48 tấm | 0 bộ |
| Dựng nháp dài hơn 4%, 10%, 16% xen kẽ | 48 tấm | 0 bộ |
| Chia nhóm, lặp cụm, thích nghi, góc tiếp xúc (36–39), thử riêng | 48 tấm | 0 bộ |
| Ba cách chọn cặp cột khác | 48 tấm, 16 s | 0 bộ |
| **Làn ghép xen kẽ hai loại** (v14) | 20 tấm | Chiều dài lý thuyết không đổi ở cả 20 tấm |
| **Đổi loại mảnh giữa làn** (v15) | 27 tấm gần đạt, 25 s | Nháp trung bình 6.111,9 mm so với 6.108,2 mm. Đều 5 tấm tăng |

### 2.4. Không tăng: công cụ bên ngoài

| Thử | Phạm vi | Kết quả |
|---|---|---|
| Sparrow chạy từ đầu | 5 tấm, 45 s | 0/5, vượt chiều dài 446 đến 720 mm |
| Sparrow bắt đầu từ sơ đồ n bộ, thêm một bộ | 48 tấm, 60 s | 0/48 |
| Sparrow bắt đầu từ nháp n+1 bộ dài hơn tấm | 4 tấm, 50 s | 0/4 |
| Xếp ô k bộ bằng Sparrow rồi lặp | 3 lượt | Kém 3,7 đến 4,9 điểm. Mẫu quá ít để kết luận |
| PackingSolver | 1 tấm | Cần 6.524 mm. Mẫu quá ít để kết luận |

### 2.5. Chưa thử

Các mục này **chưa có kết quả**, không được nói là "đã thử và thất bại".

| Hướng | Tình trạng |
|---|---|
| Ô k bộ lặp với biên tuần hoàn thật | Chưa viết. Mới thử bản không có biên tuần hoàn |
| Tháo một cửa sổ, nới rồi siết lại bằng bộ tách riêng | Chưa viết đúng dạng. D5 và ALNS chỉ gần giống |
| Chia thời gian theo diện tích có thể thu được | Chưa thử |
| Đo chồng lấn trên cạnh cho các chế độ cũ | Đã có mã thử, chưa đo |
| Dùng 8 đến 14 tiến trình ghép làn cho mỗi tấm | Chưa đo |
| LLM viết và tiến hóa hàm chấm điểm | Chưa thử |
| Fine-tune mô hình lớn, QLoRA, học tăng cường, diffusion | Chưa chạy. Chỉ khảo sát tài liệu, chưa thấy bằng chứng có ích ở quy mô hàng trăm mảnh |

---

## Phần 3. Lỗi đã gặp và bài học

| Lỗi | Hậu quả | Bài học |
|---|---|---|
| Lưới lồng nhau báo mật độ 92,9% | Sai. Khoảng cách thật chỉ 0 đến 0,77 mm | Luôn kiểm tra bằng khoảng cách trên đa giác gốc |
| Chồng lấn chỉ đo tại đỉnh | Dải 14 × 360 mm nằm vắt qua mảnh khác mà điểm chồng lấn gần bằng 0 | Bước kiểm tra cuối đã chặn, nhưng thời gian sửa bị phí |
| Tiến trình làn thoát sớm ngắt nhầm lượt đang chạy | Có thể mất một lượt tìm | Chỉ ngắt khi tiến trình thật sự có nghiệm. Đã có test |
| `test_alns.py` có một test lỗi trên Linux | Lỗi cả trên mã gốc, 3/3 lần | Có thể do trình biên dịch khác đi nhánh khác. Chưa kiểm chứng |

**Bốn nhận xét chung**

1. Chèn thêm một bộ vào sơ đồ cũ gần như không được. Cần dựng lại cả tấm cho n+1 bộ, chấp nhận hơi dài rồi nén về.
2. Bước tăng lớn đến từ **cấu trúc xếp mới**. Chỉnh tham số chỉ cho thêm vài bộ.
3. Các bản nháp dài hơn tấm khoảng 70 đến 85 mm trở xuống mới thường nén được. Nhiều tấm đang kẹt ở mức 100 đến 170 mm.
4. Học máy ở đây chỉ chọn thứ tự thử. Phần lớn mức tăng đến từ thuật toán hình học.

---

## Phần 4. Còn thiếu bao nhiêu?

| Mục tiêu trung bình | WA tối đa (m²) | Còn phải giảm từ 275,69 m² |
|---:|---:|---:|
| 85% | 270 | 5,69 m² |
| 86% | 252 | 23,69 m² |
| 90% | 180 | 95,69 m² |

Mỗi bộ trung bình chiếm khoảng 0,46 m². Vì vậy 86% cần thêm khoảng 50 bộ trên 200 tấm, còn 90% cần khoảng 200 bộ, tức trung bình mỗi tấm thêm một bộ. Đây là phép chia trung bình, chưa xét hình học có cho phép hay không.
