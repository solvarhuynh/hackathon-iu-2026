# Các hướng đưa SeamNest lên 90% tận dụng vải

Ngày 23/12/2026. Nguồn gồm đề thi (`local/02 - Đề thi…docx`), mã và nhật ký của repo (`docs/NGHIEN-CUU.md`, `docs/DOI-MANH.md`, `models/benchmarks/*.csv`), cùng khoảng 50 lượt tra cứu paper và repo. Báo cáo chia ba loại thông tin: **[Đo]** là số tính từ CSV của nhóm, **[Nguồn]** có URL kiểm chứng, **[Ước lượng]** là suy luận chưa đo.

---

## 0. Cập nhật 23/12/2026: kết quả đo thật

Phần này là số đo, thay cho các ước lượng ở mục 4. Máy đo: 8 nhân, 16 luồng, WSL. Mốc so sánh từng tệp là `grid-110.csv` (Apple M1). Chỉ tính bộ tăng khi JSON ghi ra, đọc lại và qua `check`.

### 0.1. Đã thử và không tăng

| Hướng | Phạm vi | Kết quả |
|---|---|---|
| A. Ô k bộ bằng Sparrow rồi ghép (chưa có biên tuần hoàn) | 2 tệp 10 giây, 1 tệp 60 giây | Kém bản hiện tại 3,7 đến 4,9 điểm. Mẫu quá ít để kết luận, biên tuần hoàn chưa thử |
| B. Sparrow khởi động từ n bộ, thêm 1 bộ ở cuối | 48 tệp, 60 giây | 0/48 |
| B2. Sparrow khởi động từ sơ đồ n+1 bộ dài hơn khổ | 4 tệp, 50 giây | 0/4, không rút được mm nào |
| F. PackingSolver | 1 tệp | 36 bộ cần 6.524 mm, bản hiện tại xếp trong 6.000 mm. Mẫu quá ít để kết luận |
| Đổi bề rộng dải ×0,93 | 48 tệp | 944 bộ so với 946 ở cùng máy |

### 0.2. Vì sao tấm thấp lại thấp

- Tấm thấp thường có bộ lớn (tương quan −0,59 giữa diện tích một bộ và tỷ lệ tận dụng). Mất một bộ là mất 7 đến 12% tấm.
- Bản hiện tại dồn mỗi loại mảnh vào một vùng dọc. Tổng chiều cao các hàng không khít 1.500 mm, và chỗ chuyển giữa hai loại bị rối.
- Khi ghép làn theo lưới đảo đầu và trộn loại theo bề ngang, trần tính bằng quy hoạch tuyến tính trên 48 tấm là khoảng 89% nếu mọi mảnh nằm trong làn. Con số này chưa trừ hao hụt chỗ nối. Mức cần để thêm một bộ cũng khoảng 89%.

### 0.3. Nhận xét từ chuyến tham quan (32 ảnh)

- Ảnh chụp buổi giới thiệu tại nhà máy dùng phần mềm sơ đồ thương mại. Không có ảnh nào ghi thuật toán của ban tổ chức hoặc sơ đồ của đội khác.
- Sơ đồ nhà máy đạt 83 đến 90%. Các mức cao đi cùng chiều dài sơ đồ tự do, trộn nhiều cỡ và thời gian chạy khoảng 10 đến 27 phút. Sơ đồ ngắn dưới 1,6 m chỉ khoảng 84%.
- Đề thi cố định 6 m, chỉ tính bộ trọn và giới hạn 2 phút. Vì vậy 90% của nhà máy không so trực tiếp được với tỷ lệ của đề.
- Điều áp dụng được: họ xếp ống quần nằm dọc theo chiều dài vải, so le như gạch xây, trộn loại theo bề ngang cho khít khổ, rồi cho mảnh nhỏ vào khe. Đây là ý chính của cách ghép làn.

<!-- LANE-RESULT -->

---

## 1. Tóm tắt

1. **[Đo]** Mức hiện tại là bản Thi đấu 110 giây (`grid-110.csv`): 83,80% trung bình trên 200 mẫu holdout. Cận trên trung bình là 95,92%.
2. **[Đo]** Mỗi bộ chiếm trung bình 5,2% diện tích tấm. Vì số bộ phải là số nguyên, mỗi tấm mất trung bình khoảng 2,6 điểm. Muốn **trung bình 90%**, mật độ xếp thực tế phải đạt **khoảng 92,5–93% trên mọi tấm**. Hiện mật độ tương đương chỉ khoảng 86,3%.
3. **[Nguồn]** Kết quả tốt nhất thế giới trên bộ chuẩn TROUSERS (ESICUP, 64 mảnh) là Sparrow 2025: **91,73% trung bình, 92,62% tốt nhất**, sau 20 phút với 3 luồng. Ngành may coi marker quần 85–91% là tốt đến xuất sắc.
4. **Kết luận thẳng thắn.** 90% trung bình tương đương vượt mức tốt nhất của học thuật, trong 120 giây và với 300–800 mảnh mỗi tấm. Nên coi đây là mục tiêu kéo dài. **[Ước lượng]** Mức thực tế nếu làm tốt các hướng dưới đây là **86–88,5%**. Mỗi điểm phần trăm vẫn có giá trị, vì xếp hạng dựa trên tổng WA.
5. Ba hướng có kỳ vọng lớn nhất:
   - (A) Xếp chặt **ô k bộ rồi lặp tuần hoàn** theo chiều dài.
   - (B) **Bộ tách chồng lấn kiểu Sparrow, khởi động nóng** từ nghiệm n bộ để cứu bộ n+1.
   - (C) **LNS theo cửa sổ.**
6. Fine-tune mô hình lớn, RL và diffusion: **không có bằng chứng giúp ích** ở quy mô này. Chi tiết ở mục 5.

---

## 2. Khoảng cách tới 90%, tính trên số liệu thật

Bảng `models/benchmarks/grid-110.csv` ghép với cột `upper` trong `evaluation.csv`, 200 mẫu.

| Chỉ số | Giá trị |
|---|---|
| Trung bình hiện tại | 83,80% |
| Cận trên trung bình | 95,92% |
| Số tấm đã ≥ 90% | 1 |
| Số tấm có cận trên < 90% | 1 |
| Số bộ phải thêm để **từng tấm** đạt 90% | +1: 63 tấm · +2: 120 tấm · +3: 15 tấm · +4: 1 tấm |
| Chênh giữa cận trên và n hiện tại | 1 bộ: 23 tấm · 2: 71 · 3: 61 · 4: 32 · 5: 11 · 6: 2 |
| Nếu mọi tấm thêm đúng 1 / 2 / 3 bộ (không vượt cận) | 89,00% / 93,15% / 95,08% |

**Mô phỏng phần mất do số bộ nguyên.** Giả sử mọi tấm đều đạt cùng mật độ liên tục d, tức n = ⌊d·S/A⌋, và không vượt cận trên:

| d (mật độ liên tục) | 86% | 88% | 90% | 92% | 93% | 94% |
|---|---|---|---|---|---|---|
| Trung bình thực nhận | 83,5% | 85,4% | 87,3% | 89,5% | **90,5%** | 91,3% |

**Theo nhóm mẫu [Đo]:**
- Bộ có diện tích lớn (0,58–1,22 m² mỗi bộ, mỗi bộ chiếm khoảng 8,4% tấm) chỉ đạt trung bình 81,6%.
- Bộ nhỏ (0,20–0,30 m²) đạt 85,6%.
- Số mảnh mỗi bộ ảnh hưởng ít (83–84%).
- Như vậy phần mất do số bộ nguyên tập trung ở bộ lớn. Riêng nhóm bộ nhỏ chỉ cần mật độ khoảng 90–91%.

**Hệ quả cho chiến lược:**
- Mỗi bộ thêm được giảm WA đúng bằng diện tích bộ đó. Một bộ thêm ở mẫu có bộ lớn đáng giá gấp 3–4 lần một bộ thêm ở mẫu có bộ nhỏ, nên chia thời gian theo **diện tích kỳ vọng thu được**, không theo số bộ.
- Tấm nào còn thiếu ít (chỉ cần +1 bộ, phần dư sẵn có lớn) nên được ưu tiên đầu tư thời gian.

---

## 3. Những hướng nhóm đã thử (không đề xuất lại nguyên dạng)

Nguồn: `docs/NGHIEN-CUU.md` mục "Các hướng đã thử và loại", `docs/DOI-MANH.md`.
- Nén trong lúc dựng (chế độ 22). Bộ tách GLS lấy mẫu (`separate.hpp`) trong 15 giây. Ghép cụm **hai loại mảnh khác nhau**. Thêm góc cho chế độ 17 và 18. Lặp các lượt cuối. Dựng thử ở tỉ lệ 4/10/16%.
- Sáu hướng D1–D6: vá đuôi, ghép cụm trọn bộ, tinh chỉnh tiếp xúc, đổi trục, tháo cụm kẹt, ExtraTrees. Ở 4 giây mỗi hướng, gần như không thêm bộ.
- **Sparrow v0.3.0 chạy nguội 45 giây, 1 luồng, trên cả tấm n+1 bộ:** vượt khổ 446–720 mm trên 5 tệp. Chạy ở chế độ strip packing nguyên bản thì Sparrow thua SeamNest.

Điểm chung của các thất bại: **ngân sách ngắn**, **chạy trên cả tấm hàng trăm mảnh**, hoặc **chèn một bước vào bộ dựng theo dải**. Các đề xuất dưới đây cố ý đổi ít nhất một trong ba yếu tố đó.

---

## 4. Các hướng tăng %, xếp theo kỳ vọng

Tác động tính bằng điểm phần trăm trung bình trên 200 mẫu, đều là **[Ước lượng]**. Các tác động chồng nhau, không cộng thẳng được.

| # | Hướng | Tác động | Công sức | Rủi ro chính |
|---|---|---|---|---|
| A | Ô k bộ lặp tuần hoàn | +1,5 … +4 | Trung bình–cao | Mảnh dài (ống quần) làm ô dài; phần đuôi lãng phí |
| B | Bộ tách GLS kiểu Sparrow, khởi động nóng trên tấm cố định | +1 … +3 | Trung bình (Rust driver) / cao (port C++) | Đã thất bại khi chạy nguội 15–45 giây |
| C | LNS cửa sổ: gỡ, nới, đặt lại, siết | +0,5 … +2 | Trung bình | Chồng với B |
| D | Đa nhân / portfolio song song | +0,3 … +1 | Thấp | Phụ thuộc máy chấm, cần hỏi BTC |
| E | Ghép cặp mảnh **cùng loại** xoay 180° | 0 … +1 | Thấp–trung bình | Có thể mất vị trí tốt cho mảnh đơn |
| F | PackingSolver làm thêm một nguồn khởi tạo | 0 … +1 | Thấp–trung bình | Chưa rõ tốc độ với 300–800 mảnh |
| G | Chia thời gian theo diện tích kỳ vọng thu được | +0,2 … +0,8 | Thấp | Cần mô hình dự đoán khả năng thêm bộ |
| H | Chọn góc từ cạnh, bao lồi và ô tuần hoàn | 0 … +0,5 | Thấp | Nhóm đã thử thêm góc mà không tăng |
| I | Học máy / LLM tiến hóa heuristic offline | 0 … +0,5 | Cao | Overfit 48 mẫu |
| J | Fine-tune LLM, RL, diffusion đặt mảnh trực tiếp | Âm / không áp dụng | Rất cao | Xem mục 5 |

### A. Ô k bộ lặp tuần hoàn (ưu tiên số 1)

**Ý tưởng.** n bộ trên tấm giống hệt nhau và tấm có tỉ lệ 4:1. Thay vì xếp 300–800 mảnh cùng lúc:
1. Với k = 1, 2, 3, 4, tìm cách xếp chặt nhất **k bộ** (10–160 mảnh) trong dải 1500 × ℓ_k.
2. Đặt **biên tuần hoàn theo trục x**: khi kiểm va chạm, mảnh còn va chạm với bản sao của chính ô dịch ±ℓ_k. Nhờ vậy ô sau khớp vào chỗ lõm của ô trước, không mất phần hở ở mép ô.
3. Lặp ô m = ⌊(6000 − phần đuôi)/ℓ_k⌋ lần. Xếp phần đuôi bằng bộ dựng và bộ nén hiện có, nhắm thêm 1 bộ hoặc vài bộ lẻ.
4. Thử nhiều (k, ℓ_k) và giữ nghiệm có n lớn nhất. Hướng này chạy song song với lịch hiện tại.

**Vì sao có thể thắng:**
- Bài toán con có 10–160 mảnh, đúng vùng Sparrow đạt khoảng 92% **[Nguồn: arXiv 2509.13329]**.
- Chính tác giả Sparrow viết rằng thuật toán "không có cơ chế lặp cụm" trên instance đồng nhất và "vastly superior solutions are attainable".
- Ba lời giải đứng đầu Kaggle Santa 2025 (đa giác giống nhau, xoay tự do) đều dựa vào cấu trúc tuần hoàn **[Nguồn: github.com/jcottaar/packing, github.com/terry-u16/santa2025]**.
- Có tài liệu nền về xếp mạng: Costa, Gomes, Oliveira 2009 (EJOR 192:29–40), Milenkovic 2002. PackingSolver mới thêm "periodic packing" (PR #830).

**Khác những gì nhóm đã làm.** Xếp cột, xếp xen kẽ và ghép cụm D2 lặp **từng loại mảnh** hoặc cụm theo DP trái-phải, không có biên tuần hoàn. Ở đây đơn vị lặp là **cả bộ** và ô được nén có biên tuần hoàn.

**Thí nghiệm rẻ (khoảng 1 ngày).**
- Dùng `scripts/probe_sparrow.py` sẵn có, sửa `demand = quantity × k`, chạy strip packing 20–40 giây cho k = 1, 2, 3 trên 48 mẫu đầu. Đo ℓ_k và mật độ ô.
- Ước tính n_A = k·⌊6000/ℓ_k⌋ cộng số bộ phần đuôi (ước bằng diện tích còn lại × 85%), rồi so với n hiện tại.
- **Ngưỡng đi tiếp:** mật độ ô ≥ 90% trên phần lớn mẫu, hoặc n_A > n trên ≥ 10/48 mẫu. Nếu không đạt, bỏ hướng A. Lưu ý thí nghiệm này chưa có biên tuần hoàn, nên là ước lượng bi quan.

**Rủi ro.** Bộ chứa mảnh dài (ống quần khoảng 1.000–1.100 mm) có ℓ_1 lớn, nên ít lần lặp và phần đuôi lớn. Khi đó thử ô xoay 90° hoặc k lớn hơn.

### B. Bộ tách GLS kiểu Sparrow, khởi động nóng trên tấm cố định

**Ý tưởng.** Lấy sơ đồ n bộ tốt nhất và chèn bộ n+1 vào chỗ trống lớn nhất, cho phép chồng. Sau đó chạy bộ tách trên **tấm cố định 6.000 × 1.500**, không phải strip.

**Các thành phần còn thiếu so với `separate.hpp` [Nguồn: bài báo Sparrow]:**
- Đại diện chồng lấn bằng vòng tròn nội tiếp ("poles of inaccessibility") để chấm nhanh.
- Trọng số GLS theo **cặp**: nhân 1,2–2,0 khi còn va chạm, giảm 0,95 khi hết.
- Lấy mẫu vị trí toàn cục và quanh vị trí cũ, rồi coordinate descent thích nghi.
- Kiểm va chạm của jagua-rs, đạt khoảng 2,4 triệu lượt đánh giá mỗi giây.

**Hai cách làm:**
1. **Driver Rust** gọi trực tiếp separator của Sparrow (MIT) và jagua-rs (MPL-2.0), chạy như tiến trình con ngoại tuyến. Có sẵn mẫu: Nestbolt (MIT, tấm cố định, port bộ tách của Sparrow, khe 1 mm, `--fill`) **[Nguồn: github.com/skulitom/Nestbolt]** và Dunnock (C++, tất định theo ngân sách công việc) **[Nguồn: arXiv 2612.29492]**.
2. **Port sang C++** vào `separate.hpp`, nhanh hơn khi chạy nhưng tốn công hơn.

**Chú ý khi dùng jagua-rs:**
- Dùng f32 nội bộ, nên đặt `min_item_separation` = 1,01 mm hoặc hơn.
- Hành vi khe ở biên đổi theo phiên bản: nhóm đã khai báo 1.501,01 mm ở v0.3.0, còn spyrrow PR #30 ghi bản mới giữ nguyên khe tới biên. Phải nới container rồi dịch sơ đồ về, và kiểm lại bằng `check` cộng audit NumPy.
- Issue #130: lỗi import ở rãnh hẹp đúng bằng 2 lần offset.
- Hình tròn phải xấp xỉ bằng đa giác **ngoại tiếp**.

**Đo:** trên 48 mẫu đầu, ngân sách 30–60 giây cho riêng bước này, đếm số bộ cứu được. Đây là phép đo khác với lần thử chạy nguội 45 giây đã thất bại.

### C. LNS theo cửa sổ: gỡ, nới, đặt lại, siết

- Chỉ giải phóng các mảnh trong một cửa sổ [x0, x0+Δ] cộng các mảnh của bộ mới (50–120 mảnh). Giữ cố định phần còn lại rồi chạy bộ tách B.
- Chọn cửa sổ theo "túi trống và mảnh chặn" như GeoNest **[Nguồn: arXiv 2609.38863, +0,6–0,9 điểm]**. Chế độ 5 và 7 đã có thao tác tháo dải, chỉ cần thay bộ đặt lại bằng bộ tách.
- Lời giải hạng 2 Santa 2025 dùng đúng vòng "gỡ k mảnh → nới → đặt lại → siết bằng SA" trong beam search.

### D. Đa nhân và portfolio song song

- **[Đo]** Bộ giải hiện chỉ chạy **một tiến trình C++** mỗi tệp (`engine/core.py`, `trial` gọi `subprocess.Popen` tuần tự).
- Nếu máy chấm có nhiều nhân: chạy 3–4 chiến lược hoặc seed song song (lịch hiện tại, hướng A, hướng B), giữ JSON hợp lệ tốt nhất. Sparrow dùng 3 worker; Gerber AccuNest MC ghi "+1–2%" so với đơn nhân.
- **Cần hỏi BTC:** cấu hình máy chấm và cách đo thời gian ("Cách đo thời gian chạy sẽ được công bố sau"). Nếu đo CPU time thay vì wall time, song song không giúp gì.

### E. Ghép cặp mảnh cùng loại xoay 180°

- Tính trước cặp hai mảnh **cùng loại** lồng ngược nhau với hộp bao hoặc bao lồi nhỏ nhất (dùng NFP hoặc quét góc), rồi đưa vào bộ dựng như một mảnh lớn. Giữ cả lựa chọn đơn lẻ.
- **[Nguồn]** Elkeran 2013 (GCS) và MergeDJD (arXiv 2603.00484) báo cáo hiệu quả.
- Chế độ 3, 5 và 16 đã có `paired`, nhưng cần kiểm tra lại có tối ưu góc và độ lệch của cặp hay không.

### F. PackingSolver làm thêm một nguồn khởi tạo

- C++, MIT. Hỗ trợ xoay liên tục, spacing item–item, các mục tiêu knapsack/feasibility, và `--time-limit`. Đạt 89,30% trên TROUSERS trong một lượt tất định.
- Thử ở mục tiêu feasibility với n+1 bộ, 20–30 giây, trên 48 mẫu. Nếu chậm với 800 mảnh, chỉ dùng cho ô k bộ của hướng A.

### G. Chia thời gian theo diện tích kỳ vọng thu được

- Một bộ thêm ở mẫu có bộ lớn giảm WA gấp 3–4 lần một bộ thêm ở mẫu bộ nhỏ (mục 2).
- Học P(thêm được bộ | đặc trưng, phần dư, độ tràn của lượt dựng) rồi cấp thời gian theo P × A. Nhãn nên lấy **sau nén và kiểm tra**, như `NGHIEN-CUU.md` đã gợi ý.
- Cận chặt hơn giúp dừng sớm ở tấm đã chạm cận. Ví dụ cận một chiều: các mảnh dài không đặt được quá ⌊1500/bề rộng nhỏ nhất⌋ mảnh cạnh nhau theo bề ngang.

### H. Góc xoay

- Lấy góc làm cạnh dài của mảnh hoặc bao lồi song song trục (như PackingSolver), góc nghiêng nhỏ 2–5° (nghiên cứu Ege trên marker quần: +0,6 điểm), và góc sinh ra từ ô tuần hoàn của hướng A.
- Nhóm đã thử thêm góc mà không tăng, nên chỉ nên đi kèm A hoặc B.

### I và J. Học máy, LLM, fine-tune

Xem mục 5.

---

## 5. AI và mô hình lớn: có nên làm không?

| Hướng | Bằng chứng | Đánh giá |
|---|---|---|
| **Fine-tune LLM để sinh tọa độ** | Không tìm thấy công trình nào. LLM không bảo đảm khe 1 mm và ε = 10⁻⁶ | Không nên |
| **RL đặt mảnh trực tiếp** (PoT, arXiv 2606.10611) | 4 mảnh: 81,18% so với Sparrow 81,07%. **8 mảnh: 81,79% so với Sparrow 85,19%.** Huấn luyện 240 giờ × 8 GPU | Không mở rộng được tới 300–800 mảnh |
| **Diffusion / gradient field** (GFPack++, ICCV 2025) | Tập Garment trung bình **77,04%** trên 4× RTX 4090 | Thấp hơn mức 84% hiện có |
| **RL chọn bài toán con cho LNS** (GeoNest) | +0,6–0,9 điểm so với solver đứng riêng | Hợp lý nhưng tăng nhỏ; chỉ làm sau C |
| **LLM tiến hóa heuristic offline** (FunSearch, EoH, OpenEvolve) | Chưa áp cho nesting 2D. Sim et al. 2025 (arXiv 2501.11411): heuristic LLM cho bin packing "do not generalise well" | Thử được nếu có ngân sách API: tiến hóa hàm chấm điểm của chế độ 17/18, chấm trên 48 mẫu, xác nhận trên 152. Kỳ vọng ≤ +0,5 |
| **Dự đoán efficiency từ dữ liệu Lectra** (Zenodo 7030786, 100.000 task, CC BY 4.0) | Có bài GNN, J. Intell. Manuf. 2024 | Dùng cho hướng G (chia thời gian), không trực tiếp tăng mật độ |

**Kết luận về AI.** Phần lớn mức tăng phải đến từ thuật toán hình học (A, B, C). AI chỉ nên ở vai trò điều phối: chọn chiến lược, chia thời gian, chọn cửa sổ LNS. Đây cũng là kết luận nhóm đã rút ra trong `NGHIEN-CUU.md`, nay có thêm bằng chứng bên ngoài.

---

## 6. Lộ trình đề xuất

| Tuần | Việc | Tiêu chí đi tiếp |
|---|---|---|
| 1 | Thí nghiệm rẻ cho A bằng Sparrow CLI (k = 1, 2, 3) trên 48 mẫu. Hỏi BTC về số nhân và cách đo giờ | Mật độ ô ≥ 90% hoặc n_A > n trên ≥ 10/48 mẫu |
| 1–2 | Driver Rust cho B dựa trên Nestbolt hoặc Sparrow separator, chạy trên tấm cố định với warm start | Cứu được ≥ 5/48 bộ n+1 trong 30–60 giây |
| 2–3 | Ghép A (ô tuần hoàn bằng bộ tách B) và C (cửa sổ LNS). Chạy song song (D) nếu được phép | 48 mẫu: > 954 bộ (mốc 110 giây trong `grid-110.csv`, Apple M1) |
| 3 | Chốt cấu hình, đo 152 và 200 mẫu, audit NumPy | Báo cáo số tăng/giữ/giảm, WA, p95 thời gian |
| Sau | G (chia thời gian), E, F, H; I nếu còn tài nguyên | — |

Giữ quy trình trong AGENTS.md: sao lưu CSV mốc, đo cùng máy, chỉ tính JSON hợp lệ, không giảm khe, không tra cứu theo tên tệp.

---

## 7. Lưu ý về luật thi khi dùng thư viện ngoài

- Đề cấm truy cập mạng khi chạy và cấm nhận diện bộ test. Binary Rust hay C++ biên dịch sẵn chạy cục bộ thì không vi phạm, nhưng nên hỏi BTC xem môi trường chấm có cho phép tiến trình con và binary ngoài không.
- Giấy phép: Sparrow MIT, Nestbolt MIT, PackingSolver MIT. jagua-rs MPL-2.0: nếu sửa tệp của nó và phân phối thì phải công bố các tệp đã sửa.
- Có một repo công khai của đội khác cùng cuộc thi (`ctuowngfvnct-blip/leastWA`) dùng Sparrow nguyên bản. Theo ghi chép của họ, trên `set_000450` họ chỉ ngang SeamNest (27 bộ). Đây là dấu hiệu Sparrow nguyên bản chưa đủ.

---

## 8. Nguồn chính

- Sparrow: https://github.com/JeroenGar/sparrow · https://arxiv.org/html/2509.13329
- jagua-rs: https://github.com/JeroenGar/jagua-rs · https://arxiv.org/abs/2508.08341
- spyrrow (Python wrapper): https://github.com/PaulDL-RS/spyrrow
- Nestbolt (tấm cố định): https://github.com/skulitom/Nestbolt
- Dunnock: https://arxiv.org/abs/2612.29492 · https://github.com/Polhem-AB/dunnock
- PackingSolver: https://github.com/fontanf/packingsolver · https://fontanf.github.io/packingsolver/internals/irregular/tree_search.html
- GeoNest (LNS failure-aware): https://arxiv.org/abs/2609.38863
- Kaggle Santa 2025: https://github.com/jcottaar/packing · https://github.com/terry-u16/santa2025
- Costa, Gomes, Oliveira 2009 (lattice packing): https://repositorio-aberto.up.pt/handle/10216/91984
- Elkeran 2013 (GCS, ghép cặp): https://doi.org/10.1016/j.ejor.2013.06.020 · MergeDJD: https://arxiv.org/abs/2603.00484
- Imamichi et al. (ILS-QN, multi-sphere): https://link.springer.com/chapter/10.1007/978-3-540-74446-7_19
- Stoyan, Pankratov, Romanova (phi-function, xoay tự do có khe): https://www.researchgate.net/publication/287390596
- Wang, Chang, Man 2022 (có khe, xoay tự do): https://www.growingscience.com/ijiec/Vol13/IJIEC_2022_21.pdf
- CG:SHOP 2024 (knapsack đa giác): https://arxiv.org/pdf/2403.16203
- GFPack++: https://arxiv.org/html/2406.07579 · PoT (RL): https://arxiv.org/html/2606.10611
- LLM heuristic không tổng quát hóa: https://arxiv.org/abs/2501.11411
- Dữ liệu Lectra: https://zenodo.org/records/7030786 · ESICUP: https://github.com/ESICUP/datasets
- Mức marker quần trong ngành: https://www.apexfashionlab.com/glossary/marker-making · https://www.serkonmakina.com/en/marker-making/

**Giới hạn của báo cáo.**
- Chưa chạy thí nghiệm nào. Các mức tác động trong mục 4 là ước lượng.
- Bài báo Sparrow không có số liệu ở 1–2 phút.
- Số của Nestbolt và Dunnock do tác giả tự báo cáo.
- Con số 85–91% cho marker quần của Harvard HCTAR chỉ lấy từ đoạn trích tìm kiếm vì trang không truy cập được.
