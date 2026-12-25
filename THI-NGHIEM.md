# Nhật ký thí nghiệm SeamNest

Cập nhật 25/12/2026. Tệp này dành cho nhóm đọc.

Danh mục mọi thư mục và tệp thí nghiệm, kèm việc giữ hay xóa: `local/research/MANIFEST.md`.

## Cách đọc

- Mỗi kết quả "200 tấm" là tổng trên cùng [200 tệp](models/benchmarks/holdout.csv), mỗi tệp một tấm 9 m². Tổng cộng 1.800 m² vải.
- **WA** là diện tích vải thừa. Đề xếp hạng theo tổng WA nhỏ nhất, sau đó mới tới thời gian.
- Khi thử ý tưởng, nhóm dùng 48 tấm đầu. Khi đã chốt cấu hình mới đo 152 tấm còn lại.
- Cả 200 tấm đều là dữ liệu công khai và đã được dùng nhiều lần để so phiên bản. **Chưa có điểm trên tập ẩn.**
- Các mốc cũ đo trên Apple M1. Phần ghép làn đo trên máy Windows/WSL 16 luồng.

---

## Phần 1. Các thí nghiệm làm tăng %

### 1.1. Đường đi từ 73% lên 87,03%

| # | Ngày | Người làm | Thay đổi | Thời gian/tấm | Bộ | Dùng vải | WA (m²) | So với dòng trước |
|---:|---|---|---|---:|---:|---:|---:|---:|
| 0 | 16/12 | Khang | Hộp bao (mốc đơn giản nhất) | | 2.802 | 60,20% | 716,46 | |
| 1 | 16/12 | Khang | [Bản đầu](models/benchmarks/baseline.csv), xếp theo biên dạng thật | | 3.377 | 73,08% | 484,59 | +575 bộ |
| 2 | 16/12 | Khang | [Bản trước khi căn dải](models/benchmarks/previous.csv) | | 3.662 | 79,06% | 377,01 | +285 |
| 3 | 16/12 | Khang | [Căn dải theo biên cong, đổi thứ tự](models/benchmarks/before-compaction.csv) | 15 s | 3.732 | 80,71% | 347,30 | +70 |
| 4 | 16/12 | Khang | [Nén và xoay đồng thời](models/benchmarks/before-beam.csv) (chế độ 20) | 15 s | 3.769 | 81,42% | 334,42 | +37 |
| 5 | 16/12 | Khang | Giữ nhiều phương án, beam search (chế độ 21) | 15 s | 3.778 | 81,71% | 329,31 | +9 |
| 6 | 17/12 | Khang | [Cho phép nháp dài hơn tấm 15% thay vì 5%](models/benchmarks/evaluation.csv) | 15 s | 3.787 | 81,88% | 326,18 | +9 |
| 7 | 17/12 | Khang | [Nén hai chiều](models/benchmarks/biaxial.csv) (chế độ 23) | 15 s | 3.793 | 82,04% | 323,33 | +6 |
| 8 | 17/12 | Khang | [Thêm một lượt beam 4 nhánh](models/benchmarks/extra-beam.csv) | 15 s | 3.797 | 82,12% | 321,82 | +4 |
| 9 | 17/12 | Khang | [Xếp hạng bản nháp nên nén](models/benchmarks/ranked.csv) (chế độ 31) | 15 s | 3.801 | 82,20% | 320,41 | +4 |
| 10 | 17/12 | Khang | [Dời mảnh bị kẹt rồi xếp lại](models/benchmarks/relocate-90.csv) (chế độ 32) | 90 s | 3.838 | 83,01% | 305,91 | +37 |
| 11 | 17/12 | Khang | [Xếp lệch cột](models/benchmarks/columns-90.csv) (chế độ 33) | 90 s | 3.846 | 83,19% | 302,65 | +8 |
| 12 | 17/12 | Khang | [Xen kẽ hai loại mảnh](models/benchmarks/mixed-90.csv) (chế độ 34) | 90 s | 3.856 | 83,40% | 298,80 | +10 |
| 13 | 17/12 | Khang | [Tự tìm thứ tự cột](models/benchmarks/mixed-110.csv) | 110 s | 3.859 | 83,45% | 297,82 | +3 |
| 14 | 18/12 | Khang | [ALNS](models/benchmarks/alns-110.csv) (chế độ 35) | 110 s | 3.869 | 83,65% | 294,30 | +10 |
| 15 | 18/12 | Khang | [Lịch thích nghi](models/benchmarks/adaptive-110.csv) | 110 s | 3.873 | 83,73% | 292,91 | +4 |
| 16 | 18/12 | Khang | [Thử thêm hai độ rộng dải](models/benchmarks/grid-110.csv) | 110 s | 3.876 | 83,80% | 291,58 | +3 |
| 17 | 23/12 | Nghĩa | Ghép làn chạy song song (chế độ 40), máy nhà | 110 s | 3.922 | 84,68% | 275,69 | +46 |
| 17b | 24/12 | Nghĩa | Cùng mã với dòng 17, đo trên Modal 4 nhân | 110 s | 3.927 | 84,77% | 274,08 | +5, do đổi máy |
| 18 | 24/12 | Khang | [Ghép làn v2: lập kế hoạch bằng C++, 360 góc, một đến bốn đoạn](local/research/results/lan-v2/holdout-200.csv) | 110 s | 3.955 | 85,32% | 264,22 | +28 |
| 19 | 24/12 | Khang | [Khóa nhịp hai hàng, Newton, mặt bằng tự do](docs/GHEP-LAN.md) (v3 và v4) | 116 s | 3.980 | 85,88% | 254,09 | +25 |
| 20 | 24/12 | Nghĩa | [Khớp đầu làn ở mối nối](local/research/results/2026-12-24-khop-moi-noi/holdout-200.csv) | 116 s | 3.985 | 86,04% | 251,35 | +5 |
| 21 | 25/12 | Nghĩa | [Thêm kiểu mép cho làn có số hàng chẵn](local/research/results/2026-12-25-mep-lan/holdout-200.csv) | 116 s | 3.996 | 86,27% | 247,08 | +11 |
| 22 | 25/12 | Nghĩa | [Sửa cục bộ bản nháp](local/research/results/2026-12-25-sua-cuc-bo/holdout-200.csv) | 116 s | 4.001 | 86,37% | 245,38 | +5 |
| 23 | 25/12 | Nghĩa | [Chia dải độc lập](local/research/results/2026-12-25-xep-thang/holdout-200.csv), thay mặt bằng tự do | 116 s | 4.009 | 86,60% | 241,17 | +8 |
| **24** | 25/12 | Nghĩa | [**Xếp nháp trên khổ cao hơn, ép sớm, gỡ từng nhóm mảnh**](local/research/results/2026-12-25-xep-thang/holdout-200-kho-cao-hon.csv) | 116 s | **4.028** | **87,03%** | **233,51** | **+19** |

Khang là ngkhang310 và nguyenkhang310 trên Git, Nghĩa là solvarhuynh, Hoàng là Le Minh Hoang. Ngày lấy từ tài liệu của lần đo. Lần nào tài liệu không ghi ngày thì lấy ngày commit. Dòng 20 đến 24 lấy ngày trong thư mục kết quả.

Từ dòng 17b trở đi đều đo trên Modal, mỗi tấm 4 nhân. Dòng 19 và 20 chạy cạnh nhau trong cùng một lượt. Trước đó nhóm ghi 85,77% cho dòng 19, vì khi ấy chỉ ghép được 99 tấm đo bằng v3 với 101 tấm đo bằng v4.

Dòng 9 sang dòng 10 đổi cả thuật toán lẫn ngân sách, từ 15 lên 90 giây. Cùng 15 giây, dời mảnh đạt 3.817 bộ, tức 82,53%.

Chế độ Cân bằng 15 giây trên web được tinh chỉnh riêng, đạt [3.833 bộ, 82,98%](models/benchmarks/balanced-15.csv).

**Kiểm lại dòng 21, ngày 25/12/2026.** Tính lại từ CSV gốc: 3.996 bộ, 86,2734%, 200 sơ đồ hợp lệ, khe nhỏ nhất 1,01 mm. Sau đó dựng mã hiện tại trên máy nhà và giải ba tấm mà chỉ bản mới nhất đạt được, chạy ba tấm cùng lúc:

| Tấm | Mốc cần đạt | Kết quả | Thời gian |
|---|---:|---:|---:|
| `set_000682` | 13 | 13 | 27 s |
| `set_000277` | 23 | 23 | 71 s |
| `set_000708` | 11 | 10, chạy bốn lần đều vậy | 116 s |

Trên Modal, tấm 708 chỉ tìm ra bộ thứ 11 ở giây 92 trên 116. Máy chậm hơn thì dễ hụt những tấm như vậy, nên các mốc này là số đo trên Modal với 4 nhân mỗi tấm, không phải mức bảo đảm trên mọi máy.

**Kiểm lại dòng 22 trên máy nhà, ngày 25/12/2026.** Giải lại sáu tấm kiểm chứng mà bản này tăng một bộ trên Modal, chạy ba tấm cùng lúc: 3 trên 6 tấm đạt lại số bộ mới (468, 143, 584), ba tấm còn lại (125, 262, 251) dừng ở số cũ. Các bộ thêm được đều tìm thấy muộn, từ giây 57 đến 102. Sơ đồ nào cũng hợp lệ và xong trong 115,4 giây.

**Kiểm lại dòng 23, ngày 25/12/2026.** Tính lại từ nhật ký gốc: 4.009 bộ, 86,6015%, WA 241,173 m², 200 sơ đồ được ghi là hợp lệ, khe nhỏ nhất 1,010 mm. So với dòng 22 có 9 tấm tăng, 1 tấm giảm (`set_000125`, 25 → 24). Sau đó giải lại 9 tấm tăng trên máy nhà, ba tấm cùng lúc: chỉ 2 trên 9 tấm đạt lại số bộ mới (341, 844), bảy tấm còn lại (657, 683, 511, 045, 388, 437, 461) dừng ở số cũ. Tấm 511 chạy riêng một mình cũng vậy. Mọi sơ đồ hợp lệ. Ngay sau lượt này, CPU Windows vẫn tải khoảng 71% vì việc khác, nên chưa tách được phần do máy chậm và phần do may rủi. Mốc 86,60% là một lượt đo trên Modal với 4 nhân mỗi tấm.

**Kiểm lại dòng 24, ngày 25/12/2026.** Tính lại từ nhật ký gốc: 4.028 bộ, 87,0273%, WA 233,509 m². So với dòng 23 có 19 tấm tăng, 181 tấm giữ, không tấm nào giảm. Mức tăng 0,43 điểm có sai số chuẩn 0,11. 48 tấm đầu: 985 → 989 bộ, 86,78% → 87,13%. 152 tấm còn lại: 3.024 → 3.039 bộ, 86,54% → 87,00%. Cả 200 sơ đồ (93.180 mảnh) được kiểm lại trên máy nhà bằng một chương trình NumPy viết riêng theo mục 3 của đề, không sơ đồ nào sai luật. Đo lại lần hai với cùng mã và cùng cấu hình máy: 4.024 bộ, 86,95%, WA 234,967 m², 15 tấm tăng so với dòng 23 và cũng không tấm nào giảm. Trong 19 tấm tăng ở lượt đầu, 14 tấm tăng lại ở lượt hai. Vậy mức của bản này là **khoảng 87,0%**, hai lượt nằm hai bên mốc 87%. Bảng ghi lượt đầu vì đó là lượt đo đã định trước. Trên máy nhà 16 luồng, `SEAMNEST_LANES=auto` mở 8 tiến trình ghép làn. Giải lại sáu tấm đầu trong danh sách tăng, hai tấm cùng lúc: 5 trên 6 tấm đạt lại số bộ mới (721, 125, 577, 136, 325), tấm 843 dừng ở 37 trên 38. Mỗi tấm xong trong 116 giây, tính cả lúc khởi động. Trước khi đẩy lên `main`, nhóm giải thêm ba tấm bằng đúng mã được đẩy, chạy ba tấm cùng lúc, mỗi tấm chỉ mở 3 tiến trình ghép làn: 577 đạt lại 12 bộ sau 25 giây, còn 721 và 022 dừng ở số cũ (26 và 25 bộ). Cả ba sơ đồ hợp lệ.

**Khe dự phòng của bản 24 nhỏ hơn các bản trước.** Khe nhỏ nhất đo được là 1,0005 mm, trước đây là 1,010 mm. Đề yêu cầu 1 mm và cho sai số 0,000001 mm, nên sơ đồ vẫn hợp lệ, phần dư gấp khoảng 500 lần sai số đó. Đây là phần nhóm tự chừa thêm, khe của đề không đổi. Đo riêng trên tấm huấn luyện, việc giảm phần chừa gần như không thêm được bộ: 123 lượt so với 124 trên 172, và 191 so với 186 trên 258. Muốn chừa nhiều hơn thì sửa `aim`, `wall`, `miss` trong [relocate.hpp](engine/relocate.hpp).

**Muốn có 87,03% phải bật ghép làn.** `npm run demo` tự bật. `npm run solve` thì **không**: thiếu các cờ dưới đây, nó chạy chế độ Chuyên sâu 45 giây và không ghép làn.

```sh
SEAMNEST_LANES=auto SEAMNEST_ALNS=1 SEAMNEST_MIXED=1 SEAMNEST_SPAN=1 SEAMNEST_ADAPTIVE=1 SEAMNEST_GRID_RETRY=1 npm run --silent solve -- <tệp>.json --quality auto --seconds 116 -o .cache/output.json
```

Chế độ Cân bằng 15 giây trên web đạt 82,98%.

### 1.2. Ghép làn, bước tăng lớn nhất gần đây

**Trạng thái:** đã vào mã chính trên nhánh `research/alns-iu`. Mục này ghi lần đo của bản đầu (v1). Các bản sau nằm ở mục 1.4 và [docs/GHEP-LAN.md](docs/GHEP-LAN.md).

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

**1.000 tấm công khai với bản mới nhất (25/12/2026):**

Bản sửa cục bộ đạt **20.045 bộ, 86,44%**, WA 1.220,37 m². Cả 1.000 tấm đều đo mới trên Modal, mỗi tấm 4 nhân và 116 giây. Mọi sơ đồ hợp lệ, khe nhỏ nhất 1,010 mm, lâu nhất 115,75 giây.

| Nhóm | Thêm kiểu mép | Sửa cục bộ | Tăng / giữ / giảm |
|---|---:|---:|---:|
| 200 tấm kiểm chứng | 3.996 bộ, 86,27% | 4.001 bộ, 86,37% | 6 / 193 / 1 |
| 800 tấm huấn luyện | 16.000 bộ, 86,21% | 16.044 bộ, 86,46% | 53 / 738 / 9 |
| **1.000 tấm** | **19.996 bộ, 86,22%** | **20.045 bộ, 86,44%** | **59 / 931 / 10** |

Nhóm chỉnh thuật toán trên một phần của 800 tấm huấn luyện, nên mức tăng ở nhóm đó có thể hơi đẹp hơn thực tế. Kết quả từng tấm: [eval-1000.csv](local/research/results/2026-12-25-sua-cuc-bo/eval-1000.csv).

**1.000 tấm với bản thêm kiểu mép làn (25/12/2026):**

Bản này đạt **19.996 bộ, 86,22%**, WA 1.239,84 m². So với lần chạy ngày 24/12 bên dưới: thêm 299 bộ, 297 tấm tăng, 703 tấm giữ, 0 tấm giảm. 800 tấm huấn luyện đạt 86,21%, 200 tấm kiểm chứng đạt 86,27%.

Lần này đo mới 849 tấm trên Modal. 151 tấm còn lại giữ số cũ, vì bộ kế tiếp cần trên 92% vải. Trong 31 tấm cùng nhóm đã đo lại, không tấm nào đổi. Cột `nguon` trong [eval-1000.csv](local/research/results/2026-12-25-mep-lan/eval-1000.csv) ghi rõ từng tấm.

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

### 1.4. Từ 84,77% lên 87,03%: các bản ghép làn sau

| Bản | Ý chính | Bằng chứng |
|---|---|---|
| v2 | Lập kế hoạch bằng C++ với 360 góc. Phạt đầu làn 25% đến 40% thay cho 70% | 28 tăng, 0 giảm trên 200 tấm |
| v3 | Giãn nhẹ một hàng để hai hàng khác loại cùng nhịp. Gỡ chồng lấn bằng Newton | 11 tăng, 1 giảm trên 99 tấm |
| v4 | Làn đặt ở bất kỳ đâu trên tấm, không cần chia đoạn hết khổ | 11 tăng, 0 giảm trên 101 tấm, gồm cả thay đổi của v3 |
| Khớp đầu làn | Chấm khoảng 100.000 cách ghép mỗi giây bằng đường viền hai đầu làn, rồi mới dựng nháp | 14 tăng, 2 giảm trên 86 tấm huấn luyện chưa dùng để chỉnh. 6 tăng, 1 giảm trên 200 tấm kiểm chứng |
| Thêm kiểu mép | Làn có số hàng chẵn được thử cả hai cách chọn hàng ngoài cùng. Trước đây một nửa số làn này bị bỏ sót | 12 tăng, 3 giảm trên cùng 86 tấm huấn luyện. 12 tăng, 1 giảm trên 200 tấm kiểm chứng |
| Sửa cục bộ | Lấy một nhóm nhỏ mảnh ra khỏi bản nháp rồi xếp lại, hàng nghìn lần. Mười bản nháp cùng chạy đua, bản nào ngắn nhanh hơn được thêm thời gian | 59 tăng, 10 giảm trên 1.000 tấm. Trong đó 200 tấm kiểm chứng có 6 tăng, 1 giảm |
| Chia dải độc lập | Cắt khổ vải thành hai đến bốn dải, mỗi dải có chuỗi làn riêng ([bands.hpp](engine/bands.hpp)). Đổi loại rập chỉ mất một mối nối rộng bằng dải đó, không phải mối nối ngang cả tấm. Thay cho mặt bằng tự do của v4 | 9 tăng, 1 giảm trên 200 tấm kiểm chứng. Chưa đo đủ 1.000 tấm |
| Khổ cao hơn, ép sớm, gỡ từng nhóm mảnh | Xếp nháp trên tấm cao hơn 8, 12 hoặc 16 mm, sau đó ép cả chiều cao lẫn chiều dài về đúng khổ. Ép thử từ những giây đầu, xếp hạng theo mức còn chồng lấn thay cho chiều dài. Sơ đồ gần xong thì nhấc tối đa chín mảnh đang kẹt, xếp lại theo cách khác ([polish.hpp](engine/polish.hpp)) | 8 tăng, 0 giảm trên 100 tấm huấn luyện chưa dùng để chỉnh. 19 tăng, 0 giảm trên 200 tấm kiểm chứng. Chưa đo đủ 1.000 tấm |

Chi tiết từng thay đổi và cách đo: [docs/GHEP-LAN.md](docs/GHEP-LAN.md).

### 1.5. Nhánh riêng của Hoàng: vải một chiều (25/12/2026)

Nhánh `origin/option-1-mot-chieu`, commit `fb0d482`. Vải nhung hay vải in hình không được xoay mảnh, nên mọi mảnh giữ ở 0°. Luật xếp khác, vì vậy số ở đây **không so được** với các mốc ở bảng 1.1 và chưa gộp vào mã chính.

| Bản | Thời gian/tấm | 200 tấm | Bộ (200 tấm) | 1.000 tấm |
|---|---:|---:|---:|---:|
| Bản đầu | 298 s | 71,49% | 3.323 | 71,20% |
| Thêm bước tách chồng, chỉ dời không xoay | 90 s | 75,51% | 3.508 | 75,45% |
| **Hai kiểu cột so le chạy luân phiên** | 285 s | **75,98%** | **3.530** | **75,88%** |

Hoàng cũng đã thử nhưng không giúp nhiều: tăng thời gian từ 90 lên 285 giây với cùng mã (thêm 12 bộ), xếp từ hai đầu tấm vào giữa (0 bộ trên 18 tấm khó), trộn hai loại rập lớn (1 bộ trên 18 tấm khó), quét vị trí bằng GPU (cùng số bộ, chậm hơn).

### 1.6. Trang tiến trình

<https://seamnest-timeline.vercel.app> vẽ lại sơ đồ của bộ giải sau từng cải tiến. Mỗi khi có thí nghiệm làm tăng %:

1. Thêm một dòng vào bảng 1.1, đủ ngày và người làm. Kéo mã của ai về thì ghi tên người đó và ngày của họ.
2. Thêm một mục vào `STEPS` và khối mới vào `NODES` trong [timeline/src/data.ts](timeline/src/data.ts).
3. Tấm vải mô phỏng dùng mẫu `set_000573`. Nếu thí nghiệm thêm được bộ trên mẫu này, chép JSON kết quả thành `<số mục>.json` vào một thư mục rồi chạy `python timeline/pack.py <thư mục>`. Không thêm bộ thì trang tự dùng lại sơ đồ gần nhất. Sơ đồ là kết quả thật của bộ giải ở từng phiên bản, còn thứ tự đặt mảnh và bước ép là mô phỏng.
4. Từ mục 17 trở đi có hai hướng chạy cùng lúc: hướng 1 dựng nháp rồi nén, hướng 2 ghép làn. Điền `race` cho mục mới để trang ghi mỗi hướng tìm ra bao nhiêu bộ. Lệnh kiểm tra đếm lại từ nhật ký, chế độ 40 là hướng 2. Ở bản 87,03%, hướng 1 tìm ra 3.819 bộ, hướng 2 tìm thêm 209 bộ.
5. Trong thư mục `timeline/`, chạy `npm run deploy`. Lệnh này tính lại mọi con số từ CSV gốc, lệch thì dừng. Vercel chỉ nhận khi commit mới nhất là của người trong team Vercel (solvarhuynh).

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

### 2.5. Không tăng: ghép làn, đợt khớp đầu làn

Đo trên tấm huấn luyện, mỗi tấm ba lượt, mỗi lượt một nhân 40 giây.

| Thử | Kết quả |
|---|---|
| Dựng nháp rộng hơn khổ vải 8, 16, 28 mm rồi nén lại | 4, 1 và 0 lượt trên 29. Cách cũ được 3 đến 4. **Dòng 24 đảo kết luận này**, xem mục 2.9 |
| Mỗi loại rập một khối chiếm hết khổ vải | Riêng các khối đã cần khoảng 6.000 mm |
| Chia tới năm đoạn | 84 lượt trên 258, so với 89 |
| Chấm 30 thay đổi mỗi bước | 56 lượt, so với 61 đến 66 khi chấm tám |
| Chỉ sửa bản nháp đã rất ngắn | 55 đến 58 lượt, so với 61 đến 66 |
| Chuyển nhân cho các làn từ giây thứ 20 | 1.734 bộ, so với 1.736 trên 86 tấm |
| Dùng 8 hoặc 15 tiến trình ghép làn trên 8 nhân, thay cho 3 trên 4 nhân | 1.736 và 1.737 bộ, so với 1.736 trên 86 tấm |

### 2.6. Không tăng: ghép làn, đợt thêm kiểu mép

Chiều dài là mức thay đổi trung bình so với cách cũ, số dương là dài hơn, tức là kém hơn.

| Thử | Kết quả |
|---|---|
| Tháo một vùng bản nháp rồi lấp lại | −9 mm sau 12 giây, không đáng thời gian |
| Cắt làn ở cả hai đầu | −1,4 mm |
| Góc 0,25°, dải 0,4 mm, giữ nhiều chu kỳ hơn | −2 đến −6 mm |
| Giữ thêm làn có đầu phẳng | 124 lượt trên 258, so với 127 |
| Hai hàng cùng hướng cài vào nhau | 128 lượt, so với 122, còn trong nhiễu |
| Cài sẵn mảnh còn thiếu vào mối nối khi lập kế hoạch | Kế hoạch −141 mm, nhưng bản nháp thật +13 đến +22 mm |
| Giảm giá mảnh nhỏ khi lập kế hoạch | +13 mm |
| Khóa nhịp hai hàng ở mọi tiến trình | +31 mm (±8) |
| Năm đoạn thay cho bốn | +6 mm (±5) |
| Mức phạt đầu làn 20%/35% hoặc 30%/45% | −6 đến −7 mm (±7 đến 9), trong nhiễu |
| Thêm thời gian đặt mặt bằng tự do cho 51 tấm có bộ to | +5 và +10 mm (±9), 0/51 tấm thêm được bộ |

### 2.7. Không tăng: ghép làn, đợt sửa cục bộ

Đo trên tấm huấn luyện. Chiều dài là mức thay đổi trung bình của bản nháp, số dương là dài hơn, tức là kém hơn.

| Thử | Kết quả |
|---|---|
| Kế hoạch mặt bằng chỉ dùng số chu kỳ nguyên | Đánh giá 60 triệu lần, vẫn dài hơn mức lý tưởng 400 đến 600 mm |
| Nén rồi sửa luân phiên nhiều vòng | Khoảng 1 lần thành công trong 14 vòng |
| Dịch cả phần bên phải một đường cắt sang trái | Đường cắt ngẫu nhiên không thành công lần nào. Đường cắt tối ưu dài hơn 3 đến 15 mm |
| Ép chèn mảnh còn thiếu | +3 đến +7 mm |
| Xếp lại cả một hàng ngang | −1 đến +16 mm |
| Cho các mảnh chồng nhẹ trong lúc dựng | Kém hơn khi đo đúng |
| Dải rộng 2, 3, 5, 6, 8 mm thay cho 4 mm | Khác biệt nằm trong sai số |
| Gỡ chồng lấn 100 bước thay cho 24 | −10 mm nhưng tốn gấp 2,6 lần thời gian |
| Dựng nháp trên khổ vải rộng thêm 3, 6, 10, 15 mm rồi nén về 1.500 mm | −3, +3, +11, +37 mm (±3 đến 4). **Dòng 24 đảo kết luận này**, xem mục 2.9 |
| Tìm mặt bằng lâu hơn: 25 và 90 giây thay cho 5 giây | +3 và +3 mm (±4) |
| Một lượt 160 giây thay cho bốn lượt 40 giây | 56 đến 60 tấm, so với 61 |

**Tăng thời gian tính không đủ để lên 87%.** Trên 100 tấm huấn luyện lấy ngẫu nhiên trong số các tấm còn cơ hội, số tấm thêm được bộ như sau:

| Số lượt 40 giây, một nhân | 1 | 2 | 4 | 8 | 16 |
|---|---:|---:|---:|---:|---:|
| Số tấm thêm được bộ | 2,5 | 3,8 | 5,3 | 6,9 | 9,0 |

Mỗi lần nhân đôi lượng tính chỉ thêm khoảng 0,06 điểm phần trăm. Gộp mọi lượt thử của đợt này trên 231 tấm, trung vị khoảng 2.300 giây nhân mỗi tấm, tức gấp năm lần một lượt thi: tỷ lệ của nhóm tấm đó chỉ từ 85,77% lên 86,01%.

**Trộn hai loại rập trong cùng một ô lặp cũng không khít hơn.** Trên 48 cặp loại rập lớn của 8 tấm, ô lặp chứa cả hai loại kém khít hơn để riêng ở 47 cặp, thường kém khoảng 2,4 điểm phần trăm. Cặp tốt nhất chỉ hơn 0,7 điểm. Đây là phép ước lượng trên ô lặp vô hạn, chưa phải thử trong bộ giải. [Số liệu](local/research/results/2026-12-25-xep-thang/tron-hai-loai.txt).

### 2.8. Ghép nhánh của Hoàng và tìm nút thắt gốc (25/12/2026, Nghĩa)

**Đưa cách nhét rập nhỏ của Hoàng vào ghép làn.** Nén rập lớn trước, nhét rập nhỏ vào hốc thật, cho chồng nhẹ rồi tách ra. Mã ghép được ngay vì hai nhánh chung nền. Đo trên 86 tấm huấn luyện, mỗi tấm hai lượt 40 giây, một nhân:

| Rập được để lại nhét sau | Lượt thêm được bộ | Số tấm thêm được bộ |
|---|---:|---:|
| Bản hiện tại | **100/172** | **58** |
| Dưới 4% rập lớn nhất | 96 | 52 |
| Dưới 6% | 98 | 53 |
| Dưới 6%, cho chồng sâu hơn | 101 | 57 |
| Dưới 10% | 87 | 53 |

Không hơn. Lý do đo được: ở bản hiện tại, rập dưới 10% rập lớn nhất chỉ làm bản nháp dài thêm khoảng 20% diện tích của chúng, nên gần như không còn gì để lấy.

**Năm giả định cả nhóm chưa từng kiểm tra:**

| Giả định | Kết quả |
|---|---|
| Một cặp xuôi ngược là ô lặp khít nhất | Đúng. Ô 3 và 4 mảnh không hơn trên 48 loại rập, nhiều nhất hơn 0,6 điểm |
| Chỉ cần khóa nhịp từng cặp làn | Đúng. Khóa chuỗi ba, bốn làn rút kế hoạch nới lỏng 4 mm. Khóa từng cặp đã rút 58 mm |
| Bỏ sớm các làn mép lồi lõm không sao | Đúng. Giữ lại chúng chỉ rút 2 mm |
| Bước gỡ chồng cuối cùng không phải nút thắt | Đúng với gần hết các tấm. Ngoại lệ là `set_000114` có 888 mảnh, hết giờ khi gần gỡ xong ở mức 91,3% |
| Các kiểu lập kế hoạch bù được cho nhau | Không đáng kể. Ghép hai kiểu khác nhau chỉ hơn hai hạt giống của cùng một kiểu 0,1 tấm trên 86 |

**Trần của cả cách ghép làn.** Nghiệm nới lỏng cho phép số đoạn tùy ý và mối nối hoàn hảo. Tính trên 100 tấm ngẫu nhiên trong 601 tấm còn cơ hội, rồi suy ra cho 1.000 tấm:

| Mỗi tấm mất ở mối nối | Trung bình cao nhất có thể |
|---:|---:|
| 0 mm | 88,0% |
| 50 mm | 87,3% |
| 100 mm | 86,8% |
| 150 mm | 86,6% |

Bản hiện tại đạt 86,44%, ứng với mức mất khoảng 200 mm hoặc hơn. Vì vậy 87% cần mối nối gần như hoàn hảo, còn trên 88% phải có một cách xếp khác hẳn ghép làn. Đây là ước tính từ kế hoạch, chưa phải sơ đồ thật.

**Cập nhật cuối ngày 25/12.** Câu trên quá bi quan. Bảng này tính cho các làn chồng vừa đúng 1.500 mm. Dòng 24 cho phép chồng cao hơn 8 đến 16 mm rồi ép lại, nên không bị bảng này chặn, và đã đạt 87,03% trên 200 tấm kiểm chứng. Trần của cách mới chưa được tính.

### 2.9. Không tăng: đợt lên 87% (25/12/2026, Nghĩa)

Mỗi lượt một nhân, 40 giây nếu không ghi khác. **Nhóm A** là 86 tấm huấn luyện hay dùng để chọn cấu hình. **Nhóm B** là 75 tấm huấn luyện khó, nơi bản chia dải chỉ thêm được bộ ở 19 trên 225 lượt. Mỗi dòng so với đối chứng chạy cùng nhóm tấm. Chênh dưới khoảng 10 đến 15 lượt chưa đủ để kết luận. Mọi lệnh đã chạy và kết quả đếm lại nằm trong [lenh-modal.md](local/research/results/2026-12-25-xep-thang/lenh-modal.md).

| Thử | Nhóm | Kết quả | Đối chứng |
|---|---|---:|---:|
| Các tiến trình chia sẻ bản nháp cho nhau, tính theo số tấm | A | 67/86 | 66/86 |
| Học giá của từng kiểu làn từ các bản nháp đầu, 2 và 3 vòng | A | 111 và 113/172 | 114/172 |
| Thu nhỏ mảnh 0,5, 1, 1,5, 2 mm khi sửa nháp | A | 120, 116, 118, 101/172 | 120/172 |
| Vách riêng cho từng hàng, chỉ hàng còn chồng phải ngắn lại, năm kiểu | A | 112 đến 119/172 | 126/172 |
| Ép thêm hai lượt với nhịp khác | A | 116/172 | 124/172 |
| Tháo một phần của sơ đồ gần đạt nhất rồi xếp lại, ba kiểu | B | 31 đến 35/225 | 33/225 |
| Mảnh lấp dùng cùng độ nới của dải ngay từ đầu lượt sửa | B | 36/225 | 33/225 |
| Bỏ kế hoạch chia đoạn, chỉ giữ chia dải | B | 17/150 | 22/150 |
| Như trên, chỉnh lâu hơn và cho đổi loại rập giữa các dải | B | 14 đến 23/150 | 22/150 |
| Như trên, cho dời ranh giới giữa các dải, 60 giây | B | 10/75 | 19/75 |
| Chỉnh cỡ lưới cho vừa chiều cao các làn | B | 20/150 | 23/150 |
| Chồng làn cao hơn khổ 14, 20, 28 mm | B | 24, 20, 17/150 | 28/150 khi cao hơn 9 mm |
| Khổ cao hơn 5 hoặc 15 mm thay cho 9 mm | B | 38 và 38/150 | 39/150 |
| Bỏ sớm các lượt sửa không hứa hẹn | B | 32/150 | 38/150 |
| Mỗi lần gỡ 4 giây thay cho 1,5 giây | B | 30/150 | 40/150 |
| Đua từ 20% thời gian thay cho 35%, phần lập kế hoạch giữ nguyên | B | 37/150 | 40/150 |
| Một lượt 92 giây thay cho hai lượt 46 giây, tính theo cặp | B | 57/150 | 59/150 |

Thử trên các sơ đồ gần xong đã lưu sẵn: 14 biến thể của bước ép không hơn nhau, còn sửa nháp và ép luân phiên trên cùng một sơ đồ chỉ giải được 1 trên 534. Vài cách khác chỉ thử trên ít tấm và cũng không hơn: Sparrow chạy tiếp từ bản nháp, ủ nhiệt cả bản nháp cùng lúc, chèn mảnh rồi đẩy phần bên phải, sửa theo chuỗi mảnh quyết định chiều dài.

**Vì sao khổ cao hơn từng bị loại hai lần mà nay lại thắng?** Mục 2.5 và 2.7 đo nó bằng bước nén cũ, và mục 2.7 chỉ nhìn chiều dài bản nháp. Bản nháp trên khổ cao hơn được giữ lại các cách chồng vượt khổ vài mm, thứ mà bước ép mới xử lý được. Khi đếm số lượt thêm được bộ trên nhóm B, cao hơn 9 mm được 39/150 lượt, đúng khổ được 23/150.

### 2.10. Chưa thử

Các mục này **chưa có kết quả**, không được nói là "đã thử và thất bại".

| Hướng | Tình trạng |
|---|---|
| Đưa ghép làn sang chế độ vải một chiều của Hoàng | Mới ước lượng: ô lặp một chiều khít khoảng 84% trên 36 tấm |
| Ô k bộ lặp với biên tuần hoàn thật | Chưa viết. Mới thử bản không có biên tuần hoàn |
| Ghép vài làn thành một bó rồi chồng các bó | Chưa thử |
| Dùng cả làn ngắn làm mảnh lấp | Chưa thử |
| Cửa sổ lớn hơn cho mảnh to khi gỡ từng nhóm mảnh | Chưa thử. Bản hiện tại lấy ra tối đa chín mảnh |
| Chia thời gian theo diện tích có thể thu được | Chưa thử |
| Đo chồng lấn trên cạnh cho các chế độ cũ | Đã có mã thử, chưa đo |
| LLM viết và tiến hóa hàm chấm điểm | Chưa thử |
| Fine-tune mô hình lớn, QLoRA, học tăng cường, diffusion | Chưa chạy. Chỉ khảo sát tài liệu, chưa thấy bằng chứng có ích ở quy mô hàng trăm mảnh |

---

## Phần 3. Lỗi đã gặp và bài học

| Lỗi | Hậu quả | Bài học |
|---|---|---|
| Lưới lồng nhau báo mật độ 92,9% | Sai. Khoảng cách thật chỉ 0 đến 0,77 mm | Luôn kiểm tra bằng khoảng cách trên đa giác gốc |
| Chồng lấn chỉ đo tại đỉnh | Dải 14 × 360 mm nằm vắt qua mảnh khác mà điểm chồng lấn gần bằng 0 | Bước kiểm tra cuối đã chặn, nhưng thời gian sửa bị phí |
| Tiến trình làn thoát sớm ngắt nhầm lượt đang chạy | Có thể mất một lượt tìm | Chỉ ngắt khi tiến trình thật sự có nghiệm. Đã có test |
| Mặt bằng tự do dựng làn khóa nhịp bằng hàm của làn thường | Kế hoạch có làn khóa nhịp không khớp với bản nháp. Có từ dòng 19, hết khi dòng 23 thay cả phần này | Mỗi kiểu làn cần một test dựng lại từ kế hoạch |
| `test_alns.py` có một test lỗi trên Linux | Lỗi cả trên mã gốc, 3/3 lần | Có thể do trình biên dịch khác đi nhánh khác. Chưa kiểm chứng |

**Năm nhận xét chung**

1. Chèn thêm một bộ vào sơ đồ cũ gần như không được. Cần dựng lại cả tấm cho n+1 bộ, chấp nhận hơi dài rồi nén về.
2. Bước tăng lớn đến từ **cấu trúc xếp mới**. Chỉnh tham số chỉ cho thêm vài bộ.
3. Các bản nháp dài hơn tấm khoảng 70 đến 85 mm trở xuống mới thường nén được. Nhiều tấm đang kẹt ở mức 100 đến 170 mm.
4. Học máy ở đây chỉ chọn thứ tự thử. Phần lớn mức tăng đến từ thuật toán hình học.
5. Một cách từng không giúp có thể thắng khi bước sau nó thay đổi, và phải đo bằng số tấm giải được. Khổ cao hơn bị loại hai lần rồi mới thành phần chính của dòng 24.

---

## Phần 4. Còn thiếu bao nhiêu?

| Mục tiêu trung bình | WA tối đa (m²) | Còn phải giảm từ 233,51 m² |
|---:|---:|---:|
| 87% | 234 | Đã đạt ở lượt đo chính, chỉ dư 0,49 m². Lượt đo lại còn thiếu 0,97 m², khoảng hai bộ |
| 88% | 216 | 17,51 m² |
| 90% | 180 | 53,51 m² |

Mỗi bộ trung bình chiếm khoảng 0,47 m². Vì vậy 88% cần thêm khoảng 37 bộ trên 200 tấm, còn 90% cần khoảng 114 bộ. Đây là phép chia trung bình, chưa xét hình học có cho phép hay không. Chỉ còn 1 tấm mà bộ kế tiếp cần từ 88% vải trở xuống, 22 tấm cần từ 90% trở xuống và 60 tấm cần từ 91% trở xuống. Nếu giải hết 37 tấm dễ nhất thì được 88,1%, nhưng tấm thứ 37 đã cần 90,6% vải.

**Vì sao trung bình 90% khó xảy ra với luật này?** Tấm vải chỉ nhận trọn bộ. Một bộ chiếm trung bình 4,8% tấm vải, nên phần lẻ cuối tấm mất khoảng 2,4 điểm dù xếp khít đến đâu. Trung bình 87,0% nghĩa là các sơ đồ đang khít khoảng 89,4%. Trung bình 90% đòi độ khít khoảng 92,4%, trong khi lặp vô hạn từng loại rập theo cách khít nhất tìm được, không tính mép vải hay mối nối, chỉ đạt trung bình 92,0%. Đội nào báo 90% thì nên hỏi họ đo trên những tấm nào, và chia cho cả tấm 6 m hay chỉ phần vải đã dùng. Với 200 sơ đồ của nhóm, chia cho chiều dài thật sự dùng được 87,44%, nên riêng cách chia này chưa giải thích được 90%. Nhóm chưa kiểm chứng số của đội khác.
