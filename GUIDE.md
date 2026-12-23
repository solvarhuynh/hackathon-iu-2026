# Học lại toàn bộ SeamNest

Tệp riêng của nhóm, không đưa lên Git. Mục tiêu: đọc xong bạn tự giải thích được bài toán, thuật toán, mã nguồn và số liệu khi bị phỏng vấn.

Đi kèm: [THI-NGHIEM.md](THI-NGHIEM.md) ghi mọi thí nghiệm, tăng trước, không tăng sau.

**Cách học đề xuất**

| Buổi | Đọc | Tự kiểm tra |
|---|---|---|
| 1 | Mục 1 đến 3 | Giải thích bài toán và WA trong 1 phút |
| 2 | Mục 4 và 5, mở [geometry.py](engine/geometry.py) | Vì sao dùng `R = gap/2`? |
| 3 | Mục 6, mở `attempt` trong [nest.cpp](engine/nest.cpp#L399) | Vẽ tay cách đặt một mảnh |
| 4 | Mục 7 và 8, mở [compact.hpp](engine/compact.hpp) | Vì sao dựng nháp dài hơn tấm rồi nén? |
| 5 | Mục 9 đến 13 | Trả lời hết phần hỏi đáp mà không nhìn |

---

## 1. Tóm tắt 30 giây

> SeamNest xếp các mảnh rập lên tấm vải 6.000 × 1.500 mm sao cho được nhiều **bộ quần hoàn chỉnh** nhất, trong dưới 2 phút mỗi tấm. Phần lõi C++ dựng sơ đồ, thử thêm một bộ, rồi dịch và xoay các mảnh để ép về đúng khổ. Python điều phối thời gian và kiểm tra lại hình học. Kết quả được xem trên web và giao xuống xưởng bằng mã QR.

**Hai con số cần phân biệt**

| Bản | Kết quả trên 200 tấm công khai | Ở đâu |
|---|---|---|
| Bản trong repo | 3.876 bộ, **83,80%** | Mã chính |
| Bản có ghép làn | 3.922 bộ, **84,68%** | `local/research/port/`, chưa đưa vào repo |

---

## 2. Bài toán

**Đầu vào:** kích thước tấm và danh sách loại mảnh. Mỗi loại có mã, số lượng trong một bộ, và hình đa giác hoặc hình tròn.

**Đầu ra:** tọa độ cuối cùng của từng mảnh, kèm số thứ tự bộ.

**Luật:**
- Được xoay góc bất kỳ và dời. **Không được lật.**
- Hai mảnh cách nhau ít nhất 1 mm. Được chạm mép vải.
- Chỉ tính bộ đủ mọi mảnh.
- Tối đa 2 phút mỗi tấm, không dùng mạng, không nhận diện bộ test.
- Sai một khe thì cả tấm tính là 0 bộ.

**Công thức điểm:**

```
WA = L × W − n × A
```

`n` là số bộ, `A` là diện tích một bộ. WA càng nhỏ càng tốt.

**Ví dụ.** Bộ có diện tích 0,5 m², tấm 9 m². Xếp 15 bộ thì dùng 7,5 m², tức 83,3%. Xếp 16 bộ thì được 88,9%. Không có mức ở giữa: đặt thêm một mảnh lẻ không làm đổi điểm.

**Vì sao khó?** Mỗi tấm có vài trăm mảnh, mỗi mảnh có x, y và góc xoay. Bài toán xếp hình loại này thuộc nhóm NP-khó, nên không có cách nhanh nào chắc chắn tìm được lời giải tốt nhất. SeamNest là **heuristic**: tìm lời giải tốt trong thời gian cho phép, không chứng minh là tối ưu.

---

## 3. Bản đồ repo

```
JSON đầu vào
   ↓
geometry.Problem      đọc, kiểm tra dữ liệu, tính diện tích và cận trên
   ↓
predict.recommend     XGBoost xếp thứ tự ba cách khởi tạo
   ↓
core.solve            chia thời gian cho từng lượt
   ↓  (mỗi lượt gọi một tiến trình C++)
nest.cpp + *.hpp      dựng, nén, tìm thêm một bộ
   ↓
geometry.check        kiểm tra lại trên hình gốc. Đạt và tốt hơn mới giữ
   ↓
JSON kết quả → web → phiếu QR → điện thoại
```

| Tệp | Việc chính |
|---|---|
| [engine/cli.py](engine/cli.py) | Chạy bằng dòng lệnh, có hẹn giờ |
| [engine/core.py](engine/core.py) | `solve` lập lịch, `trial` gọi C++, `accept` giữ nghiệm tốt nhất |
| [engine/geometry.py](engine/geometry.py) | `Problem`, `bound`, `fit`, `check` |
| [engine/nest.cpp](engine/nest.cpp) | Mô hình dải, `attempt`, `improve`, `beam`, `search` |
| [engine/compact.hpp](engine/compact.hpp) | Nén và xoay đồng thời bằng L-BFGS |
| [engine/relocate.hpp](engine/relocate.hpp) | Dời mảnh kẹt, sửa chồng lấn, `saveFit` |
| [engine/columns.hpp](engine/columns.hpp) | Xếp lệch cột và xen kẽ bằng quy hoạch động |
| [engine/alns.hpp](engine/alns.hpp) | Tháo và xếp lại theo nhóm rập |
| [engine/weave.hpp](engine/weave.hpp) | Chia nhóm và lặp cụm |
| [engine/ranked.hpp](engine/ranked.hpp) | Chọn bản nháp đáng nén |
| [engine/predict.py](engine/predict.py), [engine/train.py](engine/train.py) | Dùng và huấn luyện XGBoost |
| [engine/api.py](engine/api.py), [engine/tickets.py](engine/tickets.py) | API FastAPI và phiếu cắt |
| [web/src](web/src) | Giao diện React. [Board.tsx](web/src/Board.tsx) vẽ sơ đồ |
| [mobile/src](mobile/src) | Ứng dụng Expo cho xưởng |
| [tests/audit_polygons.py](tests/audit_polygons.py) | Bộ kiểm tra thứ hai, viết riêng bằng NumPy |
| [deploy/modal_app.py](deploy/modal_app.py) | Đưa web lên Modal |

**Vì sao tách C++ và Python?** C++ thử rất nhiều vị trí nên cần tốc độ. Python dễ kiểm tra dữ liệu và điều phối. Hai bên trao đổi bằng văn bản qua stdin và stdout. Nếu C++ lỗi hoặc quá giờ, Python vẫn giữ nghiệm cũ.

---

## 4. Hình học

### 4.1. Đặt một mảnh

Mỗi mảnh đã đặt được mô tả bằng góc `a` và độ dời `T`:

```
Q = Rot(a) · P + T
```

Trong Python, điểm là số phức nên xoay chỉ là một phép nhân: `z · e^(ia) + (x + iy)`. Xem `placed` ở [geometry.py](engine/geometry.py#L234).

### 4.2. Khe 1 mm

Nới mỗi mảnh ra `R = gap / 2`. Khi đó hai mảnh cách nhau đủ khe đúng lúc hai hình đã nới không đè lên nhau. Tấm vải cũng được cộng thêm `gap` để mảnh vẫn chạm được mép.

C++ dùng khe 1,01 mm. Phần dư 0,01 mm để sai số làm tròn không gây lỗi. Vì vậy báo cáo luôn ghi khe nhỏ nhất khoảng 1,010 mm.

### 4.3. Cận trên

[`Problem.bound`](engine/geometry.py#L182) tính số bộ mà chắc chắn không thể vượt. Ý tưởng: tổng diện tích các mảnh sau khi nới không thể lớn hơn diện tích tấm sau khi nới. Khi đạt cận trên, chương trình dừng sớm.

Cận này không xét hình dạng mảnh có khít hay không. Vì vậy cận trung bình là 95,92% nhưng không có nghĩa là xếp được 95,92%.

### 4.4. Kiểm tra

[`check`](engine/geometry.py#L277) làm bốn việc:
1. `fit` tìm phép xoay và dời khớp nhất. Đỉnh nào lệch quá 0,000001 mm thì báo lỗi. Nhờ đó phát hiện mảnh bị lật hoặc đổi cỡ.
2. Kiểm tra nằm trong tấm.
3. Đếm đủ bộ.
4. Đo khoảng cách từng cặp gần nhau, dùng cây không gian STRtree để khỏi so mọi cặp.

`audit_polygons.py` kiểm tra lại lần nữa bằng mã độc lập. Lý do: nếu cả bộ giải và bộ kiểm tra dùng chung một đoạn mã sai, lỗi sẽ không bị phát hiện.

---

## 5. Mô hình dải

Đây là ý tưởng nền của phần dựng sơ đồ.

- Chia khổ 1.500 mm thành các **dải ngang** cao khoảng 2 đến 3 mm.
- Với mỗi mảnh ở một góc, lưu trên từng dải: mép trái `l` và mép phải `r`. Đó là `Profile`.
- Với tấm vải, lưu trên từng dải: đã dùng tới đâu (`end`) và các khoảng trống còn lại (`holes`). Đó là `Row`.

Để đặt mảnh ở một độ cao, vị trí x nhỏ nhất không đè lên mảnh khác là:

```
x = max trên mọi dải của (end của dải − l của mảnh trên dải đó)
```

So trên vài trăm con số thay vì tính giao đa giác, nên rất nhanh.

**Đánh đổi:** dải mịn thì khít hơn nhưng chậm hơn. Dải thô có thể loại nhầm vị trí tốt. Đây là lý do lịch chạy thử nhiều độ rộng dải.

---

## 6. Dựng sơ đồ

### 6.1. `attempt`

Hàm ở [nest.cpp dòng 399](engine/nest.cpp#L399) nhận mục tiêu `n` bộ và cố xếp đủ:

1. Xếp loại mảnh theo diện tích giảm dần, lặp lại đủ số bản.
2. Với từng mảnh, thử từng góc và từng độ cao.
3. Nếu có khoảng trống bên trong vừa mảnh thì lấp luôn.
4. Nếu không, chọn vị trí có **chi phí** thấp nhất.
5. Mảnh nào không đặt được thì cả lượt thất bại.

Chi phí gồm vị trí x, chiều rộng mảnh, diện tích bị kẹt sau lưng mảnh, và độ gồ ghề của mặt trước. Vị trí thẳng hàng với mảnh cùng loại được thưởng.

**Tối ưu tốc độ:** trước khi tính đủ mọi dải, chương trình tính nhanh vài dải để có cận dưới của chi phí. Nếu cận dưới đã tệ hơn phương án tốt nhất thì bỏ qua.

### 6.2. `improve`

Đổi thứ tự loại mảnh và trọng số chi phí, rồi gọi lại `attempt` với mục tiêu `n + 1`.

### 6.3. Beam search

Thay vì giữ một cách xếp, giữ vài cách tốt nhất sau mỗi loại mảnh. Cách này tránh việc một lựa chọn hơi tốt lúc đầu dẫn tới ngõ cụt về sau.

---

## 7. Nén

Đây là bước đưa kết quả từ 80,71% lên 81,42%, và là nền cho các bước sau.

**Ý tưởng:** xếp `n + 1` bộ trên tấm tạm dài hơn, rồi cho mọi mảnh cùng dịch và xoay để co về 6.000 mm.

1. Mỗi mảnh có ba biến: x, y, góc.
2. Tìm các cặp gần nhau, tính mỗi cặp còn thiếu bao nhiêu khe.
3. Cực tiểu tổng bình phương phần thiếu.
4. Co chiều dài một chút, khoảng 0,5% đến 0,7%, rồi lặp lại.

**L-BFGS** là phương pháp dùng độ dốc và vài bước gần nhất để đoán hướng đi tốt, không cần lưu ma trận lớn. Với 800 mảnh có 2.400 biến, nên cách tiết kiệm bộ nhớ này phù hợp.

**Vì sao nén được?** Khe trống nằm rải rác, từng khe quá nhỏ. Dịch tất cả cùng lúc sẽ gom chúng lại.

**Giới hạn:** nén chỉ đi tới lời giải gần nhất. Nó không thể đổi chỗ hai mảnh. Vì vậy cần các bước ở mục 8.

---

## 8. Các cách tìm thêm một bộ

| Chế độ | Tên | Ý tưởng một câu |
|---:|---|---|
| 11, 14–19 | Các kiểu dựng | Cùng `attempt`, khác cách tính chi phí |
| 20 | Nén và xoay | Dựng dài hơn tấm rồi co về |
| 21 | Beam | Giữ nhiều phương án sau mỗi loại mảnh |
| 23 | Nén hai chiều | Nới cả khổ vải rồi co lại |
| 31 | Xếp hạng | Chọn bản nháp nào đáng tốn thời gian nén |
| 32 | Dời mảnh | Đưa mảnh bị kẹt sang vùng trống ở xa rồi sửa quanh đó |
| 33 | Lệch cột | Quy hoạch động chọn hướng và độ lệch cho dãy cột cùng loại |
| 34 | Xen kẽ | Như trên, nhưng trộn hai loại mảnh |
| 35 | ALNS | Tháo một phần, xếp lại, ưu tiên cách tháo đang hiệu quả |
| 36–39 | Chia nhóm, lặp cụm, góc tiếp xúc | Thử thêm khi còn giờ |
| 40 | Ghép làn (bản mới) | Xem mục 9 |

**ALNS** là viết tắt của Adaptive Large Neighborhood Search. "Large" nghĩa là mỗi lần tháo nhiều mảnh. "Adaptive" nghĩa là cách nào hay thành công thì được chọn nhiều hơn.

**Lịch chạy** nằm trong `solve` ở [core.py](engine/core.py#L327). Mỗi lượt có chế độ, độ rộng dải, thời gian tối đa và số vòng. Mục tiêu luôn là số bộ đang có cộng một. Khi thêm được bộ, mục tiêu tăng tiếp.

**Nguyên tắc an toàn:** nghiệm đang giữ chỉ bị thay khi nghiệm mới qua `check` và tốt hơn. Hết giờ lúc nào cũng có kết quả hợp lệ.

---

## 9. Ghép làn (bản mới)

**Nhận xét ban đầu.** Tấm có % thấp thường có bộ lớn, mất một bộ là mất 7 đến 12%. Cách xếp cũ dồn mỗi loại mảnh vào một vùng, nên tổng chiều cao các hàng không khít 1.500 mm.

**Ý tưởng.** Mảnh cùng loại quay ngược đầu nhau thì lồng rất khít. Lặp lại theo chiều dài vải sẽ thành một **làn**. Sau đó chọn các làn sao cho tổng chiều cao vừa khổ.

1. **Tạo làn.** Mỗi loại mảnh thử 180 góc, tính mọi kiểu lặp, giữ kiểu chặt nhất cho từng chiều cao.
2. **Chọn làn theo khổ.** Đây là **bài toán cái túi**: sức chứa 1.500 mm, mỗi làn chiếm một chiều cao và cho một lượng mảnh.
3. **Sinh cột.** Không liệt kê hết mọi cách chồng làn. Mỗi vòng, loại mảnh nào đang thiếu thì có "giá" cao hơn, rồi giải lại bài toán cái túi theo giá mới.
4. **Chia đoạn.** Quy hoạch tuyến tính tính chiều dài của một đến bốn đoạn để đủ số mảnh.
5. **Tìm kiếm.** Mô phỏng luyện kim đổi thứ tự làn, thêm bớt mảnh, quay làn. Lúc đầu có 8 phương án, giảm dần còn 1.
6. **Lấp và sửa.** Mảnh còn thiếu được lấp vào khe, sau đó nén về đúng khổ và kiểm tra.

Vài tiến trình chạy song song với lịch cũ, mỗi tiến trình một số ngẫu nhiên. Tiến trình nào tìm được trước thì nghiệm của nó được kiểm tra và nhận.

**So sánh dễ nhớ:** giống bài toán cắt ống thép. Có các đoạn dài khác nhau, cần chọn cách cắt mỗi ống sao cho ít thừa nhất.

---

## 10. Vai trò của AI

Nói đúng mức, vì giám khảo sẽ hỏi kỹ phần này.

- **XGBoost** nhìn 16 đặc trưng hình học và xếp thứ tự ba cách khởi tạo.
- Huấn luyện trên 800 mẫu, đánh giá trên 200 mẫu khác. Dữ liệu nhãn là 3.000 lần dựng thật.
- Riêng lượt đầu, mô hình đạt 78,90%, **thấp hơn** cách cố định 78,93%. Nó chọn đúng hoặc đồng hạng 186/200 lần.
- **Phần lớn mức tăng đến từ thuật toán hình học, không phải từ mô hình.**
- Một mô hình cây nhỏ khác (chế độ 31) giúp chọn bản nháp đáng nén.

**Vì sao không fine-tune mô hình lớn?** Kết quả cần đúng tới 0,000001 mm cho hàng trăm mảnh, sai một khe là mất cả tấm. Tài liệu nhóm tìm được chưa có bằng chứng LLM làm tốt việc này. Bài báo học tăng cường tìm được cho kết quả ngang Sparrow ở 4 mảnh nhưng kém hơn ở 8 mảnh, trong khi mỗi tấm IU có hàng trăm mảnh. Nhóm **chưa tự chạy thử** fine-tune.

---

## 11. Web và điện thoại

- **Web** gọi API để chạy bộ giải, xem từng phương án, khóa mảnh rồi xếp lại, kiểm tra và xuất JSON.
- **Phiếu cắt:** máy chủ kiểm tra lại tọa độ rồi mới tạo mã QR. Phiếu có hạn 24 giờ và thu hồi được.
- **Điện thoại:** quét QR, xem sơ đồ, cập nhật tiến độ, báo lỗi tại đúng mảnh.
- **An toàn:** mã phiếu là chuỗi ngẫu nhiên. Máy chủ chỉ lưu bản băm SHA-256 của mã, không lưu mã gốc.

---

## 12. Tự chạy thử

Trên Windows, chạy trong WSL. Lệnh `npm run ...` cần môi trường Linux hoặc macOS vì dùng `.venv/bin/python`.

```sh
cd ~/seam-base
PY=~/seamnest/.venv/bin/python

# Giải một tấm trong 15 giây
$PY -m engine.cli data/iu/train/set_000701.json --quality auto --seconds 15 -o /tmp/a.json

# Kiểm tra bằng hai cách độc lập
$PY -m engine.cli data/iu/train/set_000701.json --check /tmp/a.json
$PY tests/audit_polygons.py data/iu/train/set_000701.json /tmp/a.json
```

**Bài tập nên làm**

1. Mở `/tmp/a.json`, dời một mảnh 5 mm rồi chạy `--check`. Đọc thông báo lỗi.
2. Đổi dấu tọa độ x của cả một mảnh, tức là lật mảnh. Vì sao `fit` phát hiện được?
3. Tính tay WA của tấm đó rồi so với kết quả chương trình.
4. Giải cùng tấm với 5, 15 và 60 giây. Số bộ có đổi không?
5. Trong `attempt`, tìm chỗ tính `x`, `cost` và chỗ gọi `mark`.

---

## 13. Hỏi đáp phỏng vấn

**Bài toán**

**Vì sao chỉ đếm bộ đủ?** Đề quy định vậy, và xưởng không bán được chiếc quần thiếu mảnh.

**Vì sao không dùng lời giải chính xác?** Không gian quá lớn: vài trăm mảnh, mỗi mảnh ba biến liên tục, ràng buộc không lồi, chỉ có 2 phút.

**Các bạn có biết còn cách tối ưu bao xa không?** Chỉ biết cận trên theo diện tích, trung bình 95,92%. Cận này lỏng nên khoảng cách thật tới lời giải tốt nhất thì chưa biết.

**Thuật toán**

**Điểm khác của SeamNest là gì?** Tập trung vào câu hỏi "có thêm trọn một bộ được không". Chương trình dựng nháp n+1 bộ hơi dài, rồi co về đúng tấm. Từng thành phần đã có trong tài liệu. Đóng góp nằm ở cách kết hợp và điều chỉnh cho đề này.

**Vì sao nhiều chế độ vậy?** Không chế độ nào thắng trên mọi tấm. Mỗi chế độ thắng ở vài tấm khác nhau, và chương trình luôn giữ kết quả tốt nhất.

**Độ phức tạp của một lần đặt mảnh?** Khoảng số góc × số dải × số dải của mảnh. Nhờ cận dưới nên phần lớn vị trí bị loại sớm.

**Chương trình có cho kết quả giống nhau mỗi lần không?** Số ngẫu nhiên cố định, nhưng các lượt dừng theo đồng hồ. Máy chậm hơn có thể cho kết quả khác ở vài tấm.

**So với Sparrow thì sao?** Nhóm thử Sparrow trên 5 tấm, 45 giây, một hạt giống, cả 5 đều vượt chiều dài. Thử tiếp trên 48 tấm bắt đầu từ sơ đồ có sẵn cũng không thêm được bộ. Điều này chỉ đúng với cấu hình đã thử, không có nghĩa Sparrow kém hơn nói chung.

**Kết quả**

**84,68% đo thế nào?** 200 tấm công khai, 110 giây mỗi tấm, cả 200 sơ đồ hợp lệ khi kiểm tra bằng hai chương trình. So với bản 83,80%, có 45 tấm tăng, 155 giữ nguyên, không tấm nào giảm.

**Có bị overfit không?** Có rủi ro. Cả 200 tấm đã được dùng nhiều lần để so phiên bản. Cách giảm rủi ro là chỉnh trên 48 tấm rồi mới đo 152 tấm. Với ghép làn, nhóm 152 tăng 0,95 điểm, không kém nhóm 48 tăng 0,67 điểm. Điểm thật chỉ có khi chấm tập ẩn.

**So hai bản có công bằng không?** Chưa hoàn toàn. Bản cũ đo trên Apple M1, bản mới đo trên máy khác và dùng thêm 3 tiến trình cho mỗi tấm.

**Vì sao nhà máy hoặc đội khác nói được 90%?** Nhóm chưa xem được cách đo của đội khác. Với nhà máy, sơ đồ nhóm thấy trong chuyến tham quan có chiều dài tự do, trộn nhiều cỡ và chạy 10 đến 27 phút. Đề này cố định 6 m, chỉ tính bộ trọn và giới hạn 2 phút. Khi so, cần hỏi cùng dữ liệu, cùng khe và có tính bộ lẻ không.

**Sao không đạt 90%?** Do số bộ là số nguyên, mỗi tấm mất trung bình khoảng 2,6 điểm. Muốn trung bình 90% thì mật độ xếp thật phải khoảng 93% trên mọi tấm.

**Kiểm tra và giới hạn**

**Làm sao biết kết quả đúng?** Kiểm tra trên đa giác gốc sau khi đọc lại JSON, thêm một chương trình NumPy viết riêng. Có hơn 250 test tự động.

**Đã dùng được trong xưởng chưa?** Chưa. Chưa xét canh sợi, họa tiết, vùng vải lỗi, độ co và nhiều lớp vải. Cần thử với doanh nghiệp.

**Nhóm có dùng AI để viết mã không?** Trả lời đúng sự thật và khai báo theo thể lệ: công cụ nào, dùng cho phần nào. Thể lệ cho phép, nhưng yêu cầu nhóm giải thích được mã.

---

## 14. Những câu không nên nói

| Đừng nói | Nói đúng |
|---|---|
| "AI giúp đạt 84%" | "AI xếp thứ tự thử. Mức tăng chủ yếu từ thuật toán hình học" |
| "Đây là lời giải tối ưu" | "Đây là lời giải hợp lệ tốt nhất tìm được trong 110 giây" |
| "Đã thử hết mọi hướng" | "Đã thử hơn 30 hướng, còn vài hướng chưa thử, có ghi lại" |
| "Đạt 84,68% trên tập thi" | "Đạt trên 200 mẫu công khai, chưa có điểm tập ẩn" |
| "Tốt hơn Sparrow" | "Trên các tấm và cấu hình đã thử, Sparrow chưa thêm được bộ" |

---

## 15. Từ điển nhỏ

| Từ | Nghĩa |
|---|---|
| Rập | Mẫu hình của một mảnh vải |
| Giác sơ đồ (marker) | Xếp các rập lên khổ vải |
| Canh sợi | Hướng sợi dọc của vải. Mảnh cắt lệch canh sợi dễ bị vặn |
| Nesting | Tên tiếng Anh của bài toán xếp hình này |
| NFP (no-fit polygon) | Vùng mà nếu đặt mảnh B vào thì sẽ đè lên mảnh A |
| Heuristic | Cách tìm lời giải tốt nhưng không chứng minh là tốt nhất |
| Quy hoạch động | Chia bài toán thành các bước, lưu kết quả từng bước để dùng lại |
| Mô phỏng luyện kim | Đôi khi chấp nhận phương án tệ hơn để thoát chỗ kẹt, giảm dần theo thời gian |
| Holdout | Phần dữ liệu để riêng khi huấn luyện, dùng để đánh giá |
| p95 | 95% số lần chạy nhanh hơn hoặc bằng mức này |

## 16. Đọc sâu hơn

- [Nhật ký nghiên cứu](docs/NGHIEN-CUU.md), [lịch thi đấu](docs/LICH-THI-DAU.md), [ALNS](docs/ALNS.md), [dời mảnh](docs/DOI-MANH.md), [xếp xen kẽ](docs/XEP-XEN-KE.md)
- `local/research/port/docs/GHEP-LAN.md`: thuật toán ghép làn
- `local/research/HUONG-90-PHAN-TRAM.md`: khảo sát các hướng tới 90%
- `local/chung-ket/CHUAN-BI.md`: phần vải họa tiết cho chung kết
