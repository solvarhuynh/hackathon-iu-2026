# Đề thi chính thức — Vòng loại IT Hackathon 2026

> Đoàn TNCS Hồ Chí Minh · Ban Chấp hành Đoàn Khoa Công nghệ Thông tin, Trường Đại học Quốc tế
> TP. Hồ Chí Minh, ngày 02/12/2026 · Ban hành kèm Kế hoạch 08-KH/ĐTN-CNTT ngày 30/11/2026 của Ban Thường vụ Đoàn Khoa CNTT

- Link demo: <https://it-hackathon-2026.vercel.app/>
- Link dataset: <https://github.com/miqua2308/ITHackathon.git>

**Lưu ý**

- Dựa theo chất lượng sản phẩm Vòng loại, Ban Giám khảo chọn sản phẩm tham dự Vòng Chung kết.
- Sản phẩm Vòng Chung kết bắt buộc kế thừa từ Vòng loại và phát triển thêm. Phần “phát triển thêm” sẽ được công bố trước khi bắt đầu Vòng Chung kết.

---

## 1. Đề bài

Mô phỏng khâu lập sơ đồ cắt vải trong ngành may.

- Tấm vải hình chữ nhật dài **L**, rộng **W** (mm, số nguyên).
- Một **bộ** sản phẩm gồm nhiều loại mảnh rập; mỗi loại có số lượng cố định trong một bộ.
- Mỗi mảnh là **đa giác đơn** (cạnh không tự cắt, có thể lõm, không có lỗ) hoặc **hình tròn**.
- Yêu cầu: xếp được nhiều **bộ hoàn chỉnh** nhất lên một tấm vải, với diện tích vải thừa nhỏ nhất.

### Công thức

| Ký hiệu | Ý nghĩa |
|---|---|
| `n` | Số bộ xếp được trên tấm vải |
| `A_bộ` | Tổng diện tích các mảnh của một bộ (mm²) |
| `WA` | Diện tích vải thừa (Waste Area) |

```
WA = L × W − n × A_bộ   (mm²)
```

Vì `A_bộ` cố định nên WA nhỏ nhất khi `n` lớn nhất, tức là không thể xếp thêm bộ nào nữa. Hai giá trị WA chênh nhau dưới **0,01 mm²** được coi là bằng nhau.

### Xếp hạng

- Lời giải có **WA nhỏ nhất** thắng; nếu WA bằng nhau thì lời giải **chạy nhanh hơn** thắng.
- Cách đo thời gian chạy sẽ được công bố sau.
- Xếp hạng chung tính theo mục [Công bố và chấm điểm](#8-công-bố-và-chấm-điểm).

## 2. Ràng buộc

| Ràng buộc | Quy định |
|---|---|
| Xoay | Góc bất kỳ trong `[0°, 360°)` (tức `[0, 2π)` rad) |
| Lật | **Không được lật.** Mảnh đối xứng (vd. thân áo trái/phải) là hai loại mảnh khác nhau trong dữ liệu |
| Vị trí | Bất kỳ, nhưng mảnh phải nằm trọn trong tấm vải; **chạm mép được phép** |
| Khe dao cắt | Hai mảnh bất kỳ cách nhau ít nhất **g = 1 mm**; không áp dụng giữa mảnh và mép vải |
| Bộ dở dang | **Không được.** Mỗi bộ phải có đủ mọi loại mảnh với đúng số lượng |

### Nộp bài và checker

- Với mỗi mảnh đã đặt, nộp **vị trí cuối cùng của từng đỉnh** trên tấm vải (hình tròn: vị trí cuối cùng của **tâm**). Không cần ghi góc xoay.
- Checker chỉ cần thấy các đỉnh nộp chính là đa giác đầu vào sau một phép xoay và một phép dời.
- Checker kiểm tra mọi ràng buộc và trả về: lời giải có hợp lệ không, `n`, WA (mm²), tỉ lệ sử dụng vải (`= n × A_bộ ÷ (L × W)`, từ 0 đến 1) và danh sách lỗi.
- Bắt buộc phải đủ tất cả các đỉnh của một mảnh; **thiếu 1 đỉnh thì bộ đó không được tính**. Số bộ ghi nhận là số bộ sau khi trừ các bộ vi phạm.
- Danh sách mảnh rỗng vẫn hợp lệ, cho `n = 0` và `WA = L × W` (đây là kết quả tối ưu khi không có bộ nào xếp vừa tấm vải).

## 3. Quy ước hình học và cách checker kiểm tra

**Hệ tọa độ.** Trục x hướng sang phải theo chiều dài L, trục y hướng lên theo chiều rộng W, gốc `(0, 0)` ở góc dưới-trái tấm vải. Góc quay dương là ngược chiều kim đồng hồ.

**Bản sao cứng (xoay và dời, không lật).** Với mảnh có các đỉnh đầu vào `P1 … Pm`, các đỉnh nộp `Q1 … Qm` phải cùng số lượng, cùng thứ tự, và tồn tại góc θ cùng vectơ dời T sao cho:

```
Qi = T + Rot(θ) · Pi,    Rot(θ) = [[cos θ, −sin θ],
                                   [sin θ,  cos θ]]
```

- Xoay quanh điểm nào cũng được, vì xoay quanh một điểm bất kỳ rồi dời cho cùng loại kết quả.
- Nếu nghĩ theo cách “xoay quanh trọng tâm góc θ rồi đặt trọng tâm tại C”: `Qi = C + Rot(θ) · (Pi − G)`, với G là trọng tâm của đa giác đầu vào (công thức dây giày).
- Phép đối xứng gương (lật) hoặc đổi kích thước không có dạng này và bị từ chối.

**Cách checker khớp.** Với mỗi mảnh nộp, checker tìm phép xoay + dời khớp nhất từ đa giác đầu vào sang các đỉnh nộp (dùng trung bình các đỉnh và phép quay số phức), rồi yêu cầu mọi đỉnh nộp lệch bản khớp không quá **ε = 0,000001 mm**. Mọi kiểm tra tiếp theo (nằm trong vải, khe cắt) đều làm trên **bản khớp** — một bản xoay chính xác của đa giác đầu vào — nên sai số làm tròn khi in số không bao giờ bị tính là biến dạng hình.

**Hình tròn.** Hình tròn bán kính r chỉ cần nộp tâm; mảnh được đặt với tâm tại điểm đã nộp.

**Nằm trong vải.** Toàn bộ hình của mảnh nằm trong hình chữ nhật đóng `[0, L] × [0, W]`; chạm mép được phép.

**Khe cắt.** Khoảng cách Euclid nhỏ nhất giữa hai mảnh phải `≥ g = 1 mm`, với **mọi cặp mảnh, kể cả hai mảnh cùng một bộ**. Hai mảnh giao nhau, chạm nhau hoặc nằm trong nhau có khoảng cách 0 nên vi phạm; khoảng cách đúng 1 mm vẫn hợp lệ.

**Mảnh lõm.** Một mảnh được phép nằm trong chỗ lõm của mảnh khác (vd. hõm chữ L, chữ T, hình sao lõm), miễn khoảng cách giữa hai hình vẫn `≥ 1 mm`.

**Bộ.** Các mảnh cùng `set_id` thuộc cùng một bộ. Mỗi bộ phải có đủ mọi loại mảnh với đúng `quantity`. `n` là số giá trị `set_id` khác nhau.

**Độ chính xác.** Checker tính bằng số thực double (IEEE 754), chấp nhận sai số ε = 0,000001 mm:

- khoảng cách giữa hai mảnh `≥ g − ε`;
- mảnh nằm trong `[−ε, L + ε] × [−ε, W + ε]`;
- mỗi đỉnh nộp lệch bản khớp không quá ε.

Nên in tọa độ với **ít nhất 9 chữ số thập phân** và chừa biên an toàn lớn hơn ε. Checker không dùng ảnh.

## 4. Giới hạn

| Thông số | Giá trị |
|---|---|
| Kích thước tấm vải | `L = 6000 mm`, `W = 1500 mm` |
| Số loại mảnh mỗi bộ | Tối đa 30 |
| Tổng số mảnh mỗi bộ | Tối đa 40 |
| Số đỉnh mỗi đa giác | 3–256 |
| Thời gian chạy | Tối đa **2 phút** cho mỗi bộ |

## 5. Dữ liệu vào/ra

### Đầu vào

File JSON gồm `L`, `W` (mm) và danh sách loại mảnh `pieces`. Khe `g = 1 mm` cố định cho mọi bộ test nên **không ghi trong file**. Tọa độ trong file là tọa độ riêng của từng mảnh, không cho biết mảnh sẽ nằm ở đâu trên tấm vải.

| Trường | Mô tả |
|---|---|
| `id` | Tên loại mảnh |
| `quantity` | Số lượng loại mảnh này trong một bộ |
| `vertices` | Các đỉnh đa giác `[x, y]` theo thứ tự **ngược chiều kim đồng hồ** (mm, số thực, tối đa 6 chữ số thập phân) |
| `radius` | Bán kính hình tròn (số nguyên ≥ 1), dùng **thay cho** `vertices` |

### Đầu ra

Đối tượng JSON có khóa `placements` là danh sách các mảnh đã đặt:

| Trường | Mô tả |
|---|---|
| `set_id` | Số thứ tự của bộ (số nguyên) |
| `piece_id` | Tên loại mảnh |
| `vertices` | Vị trí cuối cùng của từng đỉnh `[[x, y], ...]` (mm, số thực), **cùng thứ tự** với đỉnh đầu vào. Chỉ dùng cho đa giác |
| `center` | `[x, y]`, vị trí cuối cùng của tâm (mm, số thực). Chỉ dùng cho hình tròn |

## 6. Ví dụ

**Đầu vào** — một bộ gồm 2 chữ nhật `R1` và 1 hình tròn `C1`:

```json
{"L": 6000, "W": 1500, "pieces": [
  {"id": "R1", "quantity": 2, "vertices": [[0,0],[60,0],[60,80],[0,80]]},
  {"id": "C1", "quantity": 1, "radius": 50}]}
```

**Đầu ra hợp lệ với n = 1.**

- `R1` thứ nhất giữ nguyên chỗ cũ.
- `R1` thứ hai xoay 90° quanh trọng tâm `(30, 40)` rồi đặt trọng tâm tại `(140, 30)`: đỉnh `(0, 0)` có vectơ `(−30, −40)` tính từ trọng tâm, xoay 90° thành `(40, −30)`, cộng `(140, 30)` ra `(180, 0)`; ba đỉnh còn lại cho `(180, 60)`, `(100, 60)`, `(100, 0)`.
- Hình tròn có tâm tại `(260, 50)`.

```json
{"placements": [
  {"set_id": 1, "piece_id": "R1", "vertices": [[0,0],[60,0],[60,80],[0,80]]},
  {"set_id": 1, "piece_id": "R1", "vertices": [[180,0],[180,60],[100,60],[100,0]]},
  {"set_id": 1, "piece_id": "C1", "center": [260, 50]}]}
```

**Đầu ra hợp lệ với n = 2** — toàn bộ mảnh của bộ 2 dời sang phải 400 mm:

```json
{"placements": [
  {"set_id": 1, "piece_id": "R1", "vertices": [[0,0],[60,0],[60,80],[0,80]]},
  {"set_id": 1, "piece_id": "R1", "vertices": [[180,0],[180,60],[100,60],[100,0]]},
  {"set_id": 1, "piece_id": "C1", "center": [260, 50]},

  {"set_id": 2, "piece_id": "R1", "vertices": [[400,0],[460,0],[460,80],[400,80]]},
  {"set_id": 2, "piece_id": "R1", "vertices": [[580,0],[580,60],[500,60],[500,0]]},
  {"set_id": 2, "piece_id": "C1", "center": [660, 50]}
]}
```

### Cam kết về dữ liệu đầu vào

- Mọi đa giác là đa giác đơn, diện tích lớn hơn 0, không có lỗ, các đỉnh liệt kê ngược chiều kim đồng hồ.
- Hai đỉnh liên tiếp không trùng nhau; các đỉnh **có thể thẳng hàng**.
- Bán kính hình tròn là số nguyên ≥ 1.
- L, W và bán kính đều là số nguyên (mm). Tọa độ đỉnh là số thực với tối đa 6 chữ số thập phân.
- Một loại mảnh là ảnh gương của loại khác thì là một loại riêng. Thí sinh không bao giờ phải lật mảnh.

## 7. Sử dụng dữ liệu

**Được phép**

- Chuyển file JSON đầu vào sang bất kỳ định dạng hoặc biểu diễn nội bộ nào (SVG, ảnh bitmap, lưới ô, đa giác xấp xỉ, thư viện hình học như Shapely).
- Dùng bất kỳ công thức hình học nào, tính từ các điểm đỉnh hoặc đo trên ảnh, để tìm lời giải.

**Bắt buộc**

- Đầu ra là JSON các điểm đặt với tọa độ đỉnh sau cùng như ví dụ trên. **Không nộp SVG hay ảnh.**
- Kết quả chính thức chỉ do checker xác định, bằng hình học vector chính xác trên đỉnh và bán kính trong file JSON gốc. Checker không đọc SVG hay ảnh và không chấp nhận kết quả đo trên ảnh.

> **Lưu ý về ảnh bitmap.** Ảnh có sai số ở biên. Với độ phân giải 1 mm mỗi điểm ảnh, sai số có thể lớn hơn chính khe 1 mm, mà **chỉ một vi phạm khe là lời giải bị tính n = 0**. Nên kiểm tra lại bằng hình học vector trước khi nộp.
>
> **Lưu ý về SVG.** Trục y của SVG hướng xuống, còn trục y của đề hướng lên. Hình tròn xấp xỉ bằng đa giác sẽ lệch so với hình tròn thật mà checker dùng.

**Không được phép**

- Nhận diện bộ test (theo tên file, mã băm, kích thước) để trả bố cục dựng sẵn.
- Truy cập mạng khi chạy.

Lời giải phải tính bố cục từ dữ liệu đầu vào.

### Dữ liệu huấn luyện

Thư mục có 1000 file đầu vào, từ `set_000000.json` đến `set_000999.json`, đúng định dạng đầu vào ở trên. Các mảnh là đường viền rập quần thật (xem `README.md` trong thư mục). Trong các file này:

- Mỗi file có 6–16 loại mảnh và 8–40 mảnh mỗi bộ.
- Mỗi đa giác có 4–96 đỉnh.
- Các file đầu vào khác dùng đường viền khác hoặc khoảng giá trị khác.

## 8. Công bố và chấm điểm

- Checker và công cụ vẽ SVG hiển thị cách đặt mảnh được công bố trên trang web cuộc thi.
- Bộ test dùng để chấm điểm sẽ được sử dụng sau khi vào Vòng Chung kết.
- Mỗi bộ test được xếp hạng theo **WA nhỏ nhất**, tức `n` lớn nhất.
- Bộ test không hợp lệ hoặc vượt quá 2 phút có `WA = L × W` và **vẫn cộng vào tổng**.
- Hai tổng WA chênh nhau dưới 0,01 mm² được coi là bằng nhau và xếp theo thời gian chạy.
