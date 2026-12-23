# Cắt vải có họa tiết: nghiên cứu và hướng đi

Ngày 23/12/2026. Ba loại thông tin trong báo cáo:

- **[Nguồn]**: có tài liệu kiểm chứng, link ở mục 9.
- **[Đo]**: mô phỏng thử trên 5 mẫu IU, cách đo ở mục 4.
- **[Đề xuất]**: suy luận hoặc thiết kế, chưa cài đặt.

---

## 1. Kết luận

1. **"Bảo vệ họa tiết" gồm ba yêu cầu khác nhau:** đúng chiều họa tiết, khớp họa tiết qua đường may, và đặt họa tiết đúng chỗ trên mảnh. Nhóm cần chốt làm yêu cầu nào trước khi viết mã.
2. **Cả ba quy về hai ràng buộc hình học:** giới hạn góc xoay, và giới hạn vị trí đặt theo chu kỳ lặp của họa tiết.
3. **Dữ liệu IU chưa đủ để khớp họa tiết thật.** Tệp chỉ có `id`, `quantity`, `vertices` hoặc `radius`. Không có chu kỳ họa tiết, canh sợi hay điểm khớp giữa các mảnh. Phải bổ sung đầu vào.
4. **Khớp họa tiết làm tốn thêm vải, và tốn bao nhiêu tùy vào số mảnh bị buộc khớp.** Với kẻ sọc 50 mm, buộc mọi mảnh khớp mất 7 bộ trên 104. Chỉ buộc các mảnh lớn thì mất 2 bộ **[Đo]**.
5. **Nên làm theo thứ tự:** vải một chiều → kẻ sọc → ca rô. Mỗi mức dùng lại phần của mức trước và tự trình diễn được.
6. **Đây phải là chế độ riêng.** Đề vòng loại cho xoay tự do và không nhắc đến họa tiết. Bật ràng buộc này trong bài thi chính chỉ làm giảm số bộ.

---

## 2. Trong ngành may, họa tiết đòi hỏi gì?

### 2.1. Đúng chiều

| Kiểu xếp | Góc cho phép | Dùng cho |
|---|---|---|
| Hai chiều | 0° hoặc 180° cho từng mảnh | Vải trơn, họa tiết không phân biệt trên dưới |
| Mỗi bộ một chiều | Cả bộ cùng 0° hoặc cùng 180° | Vải có chiều, khi khách chấp nhận hai bộ ngược nhau |
| Một chiều | Chỉ 0° | Vải tuyết, hình in có đầu và chân (con vật, chữ) |

Cả ba kiểu đều loại góc 90° vì canh sợi phải chạy dọc vải **[Nguồn 5, 6]**. Một số xưởng cho lệch canh sợi chút ít nếu khách duyệt. Mình không tìm được con số chuẩn theo độ, nên phải hỏi doanh nghiệp.

### 2.2. Khớp qua đường may

Khi may hai mảnh lại, đường kẻ phải chạy liền từ mảnh này sang mảnh kia. Phần mềm và bằng sáng chế trong ngành đều làm theo một cách:

- Mỗi mảnh có **điểm khớp**, thường nằm trên đường may. Mảnh chính được neo theo họa tiết, các mảnh còn lại neo theo mảnh chính **[Nguồn 1]**.
- Gerber phân biệt hai loại: khớp mảnh với chu kỳ vải, và khớp mảnh với mảnh **[Nguồn 4]**.
- Người dùng nhập chu kỳ lặp và dung sai **[Nguồn 7]**.
- Nếu họa tiết đối xứng, mảnh phụ có thêm hướng đặt hợp lệ, giúp tiết kiệm vải **[Nguồn 2]**.

Với quần, các vị trí thường được soi là đường sườn ngoài, giữa trước và giữa sau. Các hướng dẫn may không thống nhất chỗ nào quan trọng nhất. Đường giàng trong thường khó khớp ở phần đùi **[Nguồn 8, 9]**.

### 2.3. Đặt họa tiết đúng chỗ

Ví dụ: bông hoa phải nằm giữa túi, hoặc logo không bị cắt đôi. Về toán, đây là khớp họa tiết với vị trí tuyệt đối trên vải. Với họa tiết dày, không thể tránh cắt qua mọi hình, nên chỉ áp dụng cho vài mảnh được chọn.

### 2.4. Vải thật không đều

Vải có thể bị cong, xiên hoặc sai chu kỳ. Vì vậy xưởng để thêm vải quanh mảnh cần khớp, **có khi tới nửa chu kỳ**, rồi dùng camera chỉnh lại lúc cắt **[Nguồn 1]**. Sơ đồ của nhóm giả định họa tiết đều tuyệt đối. Cần nói rõ giới hạn này khi thuyết trình.

---

## 3. Tốn thêm bao nhiêu vải?

**Áo sơ mi nam, khổ 145 cm, HaUI 2020 [Nguồn 3]** (nghiên cứu nhóm đã trích trong hồ sơ):

| Loại vải | Hiệu suất sơ đồ |
|---|---:|
| Trơn | 85,15% |
| Một chiều | 84,33% |
| Kẻ ngang, chu kỳ 2 cm | 80,70% |
| Kẻ dọc, chu kỳ 2 cm | 79,04% |
| Ca rô 2 × 2 cm | 76,60% |
| Ca rô 6 × 6 cm | 72,00% |
| Ca rô 10 × 10 cm | 66,57% |

**Áo khoác, ca rô chu kỳ 5,5 cm, Industria Textila 2020 [Nguồn 10]:**

- Trung bình 5 kiểu: sơ đồ dài thêm 8,2%, hiệu suất giảm tương đối 10,2%.
- Phần mất phụ thuộc nhiều vào việc mảnh dài nhất có vừa số nguyên lần chu kỳ hay không. Rút áo ngắn 1,6 cm tiết kiệm được cả một chu kỳ ở hai cỡ, nhưng các cỡ khác không lợi.

**Rút ra:** đổi chiều tốn ít, khớp họa tiết tốn nhiều, và chu kỳ càng lớn càng tốn.

---

## 4. Mô phỏng trên mẫu IU [Đo]

**Cách đo.** Một bộ xếp tham lam đơn giản, lưới 5 mm, tấm 6.000 × 1.500 mm, chạy trên `set_000000`, `000001`, `000100`, `000371`, `000846`. Mọi dòng dùng cùng một bộ xếp. Trừ dòng ghi khác, mảnh được đặt ở 0° hoặc 180°.

| Ràng buộc | Tổng số bộ | Tận dụng trung bình |
|---|---:|---:|
| 4 hướng (0/90/180/270°) | 107 | 72,6% |
| **0° hoặc 180°, không khớp (mốc so sánh)** | **104** | **70,2%** |
| Chỉ 0° | 102 | 69,1% |
| Kẻ sọc 20 mm, mọi mảnh khớp | 102 | 69,1% |
| Kẻ sọc 50 mm, mọi mảnh khớp | 97 | 65,5% |
| Kẻ sọc 50 mm, **chỉ mảnh lớn** khớp | 102 | 69,1% |
| Kẻ sọc 50 mm, **các mảnh cùng loại trong bộ** khớp nhau | 102 | 69,1% |
| Ca rô 20 mm, mọi mảnh khớp | 102 | 69,2% |
| Ca rô 50 mm, mọi mảnh khớp | 94 | 63,5% |
| Ca rô 50 mm, chỉ mảnh lớn khớp | 97 | 65,7% |
| Ca rô 50 mm, các mảnh cùng loại trong bộ khớp nhau | 99 | 66,7% |
| Ca rô 100 mm, mọi mảnh khớp | 83 | 55,8% |
| Ca rô 100 mm, chỉ mảnh lớn khớp | 91 | 61,1% |
| Ca rô 100 mm, các mảnh cùng loại trong bộ khớp nhau | 94 | 63,4% |

"Mảnh lớn" là mảnh có diện tích từ 25% mảnh lớn nhất trong bộ trở lên. Kẻ sọc chạy dọc theo chiều dài tấm vải.

**Đọc kết quả thế nào:**

- **Chỉ buộc khớp những mảnh cần thiết.** Mảnh nhỏ, mảnh bị che thì để tự do lấp khe. Đây là chỗ tiết kiệm được nhiều nhất.
- Kẻ sọc rẻ hơn ca rô vì mảnh vẫn trượt tự do dọc theo sọc.

**Giới hạn:**

- Chỉ dùng để so các dòng với nhau. Bộ xếp này yếu hơn SeamNest nhiều (SeamNest đạt 83,80% trên 200 mẫu), nên không lấy các tỉ lệ này làm dự báo.
- 5 mẫu là ít. Chênh 1–2 bộ có thể do ngẫu nhiên.
- Điểm khớp là góc hộp bao của mảnh, do mình tự đặt vì dữ liệu không có điểm khớp thật.
- Sơ đồ mô phỏng chưa qua `check` của nhóm.

---

## 5. Mô hình toán [Đề xuất]

Họa tiết lặp theo chu kỳ `px` (dọc vải) và `py` (ngang vải). Mảnh `j` có điểm khớp `m_j` trong tọa độ riêng. Sau khi xoay và dời, điểm đó nằm ở `X_j` trên vải.

**Pha** của mảnh là vị trí của điểm khớp so với họa tiết:

```
ψ_j = X_j            nếu mảnh đặt ở 0°
ψ_j = 2c − X_j       nếu mảnh đặt ở 180° (chỉ khi họa tiết đối xứng qua tâm c)
```

**Hai mảnh khớp nhau khi:**

```
ψ_j ≡ ψ_k   (mod px theo trục x, mod py theo trục y),  sai lệch ≤ τ
```

| Loại vải | Góc | Điều kiện vị trí |
|---|---|---|
| Có chiều, không cần khớp | 0°, hoặc cả bộ cùng chiều | Không |
| Kẻ sọc dọc vải | 0°/180° nếu sọc đối xứng | Chỉ trục y |
| Kẻ sọc ngang vải | 0°/180° nếu sọc đối xứng | Chỉ trục x |
| Ca rô | 0°/180° nếu đối xứng | Cả hai trục |
| Họa tiết đặt đúng chỗ | Theo họa tiết | Pha bằng một giá trị cố định |

**Bốn điểm dễ sai:**

- **Chỉ cần khớp trong cùng một bộ.** Bộ 1 và bộ 2 là hai sản phẩm khác nhau, nên mỗi bộ có pha riêng. Buộc mọi bộ chung một pha sẽ phí vải.
- **Mảnh xoay 180° phải dùng công thức riêng.** Dùng chung công thức với mảnh 0° sẽ báo khớp trong khi sọc thật bị lệch.
- **Điểm khớp nằm trên đường may, không phải mép cắt.** Hai mép cắt khớp nhau chưa chắc đường kẻ liền sau khi may.
- **Cặp trái và phải cần đối xứng gương**, nên pha của hai mảnh là đối nhau qua trục đối xứng của họa tiết, không phải bằng nhau.

---

## 6. Đầu vào cần thêm [Đề xuất]

Giữ nguyên JSON của đề. Thông tin họa tiết nằm trong **tệp riêng**, tệp kết quả vẫn chỉ có `placements`:

```json
{
  "fabric": {"type": "stripe_y", "repeat": [0, 50], "symmetric": true, "center": [0, 0]},
  "direction": "two_way",
  "tolerance": 1.0,
  "grain": {"piece1": 0, "piece4": 90},
  "groups": [
    {"name": "suon-ngoai", "points": {"piece1": [120.0, 0.0], "piece4": [15.0, 80.0]}}
  ]
}
```

- `grain`: góc canh sợi của từng mảnh trong tọa độ gốc. Ở 5 mẫu đã xem, đa số mảnh lớn dài theo trục x, nhưng một số mảnh cong dài theo trục y. **Không nên tự đoán canh sợi**, cần cho người dùng chỉnh.
- `groups`: các mảnh phải khớp với nhau. Mảnh không nằm trong nhóm nào thì chỉ bị giới hạn góc.
- Khi chưa có điểm khớp thật, dùng mức tối thiểu có nghĩa: **các mảnh cùng loại trong một bộ phải có họa tiết giống nhau**.

---

## 7. Ghép vào SeamNest [Đề xuất]

| Phần | Hiện tại | Cần đổi |
|---|---|---|
| Góc xoay, [nest.cpp](../engine/nest.cpp) `prepare` | Lấy góc hình chữ nhật bao nhỏ nhất, cộng bội của 90° | Thay bằng danh sách góc theo canh sợi và chiều vải |
| Vị trí ngang vải, `attempt` | Mảnh bắt đầu ở hàng cách nhau `dy` | Chọn `dy` là ước của `py`, chỉ xét hàng đúng pha. `Profile` đã có tham số `sub` để dịch mảnh lệch hàng |
| Vị trí dọc vải, `attempt` | x liên tục | Kẻ sọc dọc: giữ nguyên. Ca rô: đẩy x tới vị trí đúng pha kế tiếp |
| Nén, [compact.hpp](../engine/compact.hpp) | L-BFGS dịch và xoay tự do | Khóa xoay. Kẻ sọc dọc: chỉ cho dịch theo x. Ca rô: bỏ qua bước này ở bản đầu |
| Kiểm tra, [geometry.py](../engine/geometry.py) | `check` xét khe, mép và đủ bộ | Giữ nguyên `check`, thêm `check_pattern` xét góc và pha. `fit` đã trả về góc và độ dời cần dùng |
| Web | Vải một màu | Vẽ họa tiết lên nền vải và trong từng mảnh |

**Vì sao kẻ sọc dọc hợp với mã hiện có:** ràng buộc chỉ rơi vào trục y, là trục đã chia hàng sẵn. Trục x vẫn liên tục, nên bước đẩy sát và nén theo x còn dùng được.

Các chế độ khác (xếp cột, xếp xen kẽ, đổi mảnh) cũng tự chọn góc và vị trí. Bản đầu nên **tắt hết** khi bật họa tiết, rồi mở lại từng cái sau khi `check_pattern` đã chạy ổn.

---

## 8. Lộ trình và việc cần chốt

| Bước | Kết quả | Điều kiện xong |
|---|---|---|
| 1. Bộ kiểm tra | `check_pattern` và vài ca thử tính tay, có mảnh xoay 180° | Bắt được sơ đồ lệch pha, sai chiều |
| 2. Vải một chiều | Chọn 0°, 0°/180° hoặc cả bộ cùng chiều | Mọi sơ đồ qua cả hai bộ kiểm tra |
| 3. Kẻ sọc | Khớp mảnh cùng loại trong bộ, sau đó khớp theo `groups` | Như trên, kèm số bộ mất so với vải trơn |
| 4. Trình diễn | Web vẽ sọc thật, nút so sánh "có khớp / không khớp" và lượng vải tốn thêm | Người xem thấy sọc liền ở đường may |
| 5. Ca rô | Khớp hai trục | Làm khi còn thời gian |

Nên làm bộ kiểm tra trước, vì sai công thức pha thì mọi sơ đồ phía sau đều sai mà mắt khó thấy.

**Cách trình bày với giám khảo:** "Khách chọn mức khớp, chương trình cho biết mức đó tốn thêm bao nhiêu mét vuông vải." Xưởng dùng con số này để báo giá. Trong các tài liệu tìm được, mình chưa thấy bài học thuật nào đưa ra thuật toán xếp hình có ràng buộc chu kỳ họa tiết. Phần này chủ yếu nằm trong bằng sáng chế và phần mềm thương mại. Mình chỉ tra một số lượt nên **không nên tuyên bố là "đầu tiên"**.

### Câu hỏi cho nhóm và Ban Tổ chức

1. Task này đến từ yêu cầu của Ban Tổ chức hay là ý tưởng của nhóm? Nếu từ Ban Tổ chức, xin nguyên văn đề.
2. "Bảo vệ họa tiết" là đúng chiều, khớp đường may, hay không cắt qua hình?
3. Có dữ liệu canh sợi, chu kỳ và điểm khớp không? Nếu không, nhóm có được tự tạo dữ liệu giả lập không?
4. Có tính điểm bằng WA khi bật họa tiết không? Dung sai khớp là bao nhiêu mm?

### Lưu ý thể lệ

Theo [Điều 9](the-le.md), mã phát triển thêm cho chung kết phải viết trong 24+ giờ thi. Mã viết trước chỉ được dùng nếu đã công khai trước ngày khai mạc (26/12) và được khai báo, và phần đó không được tính điểm sáng tạo, kỹ thuật. Từ giờ tới lúc thi, an toàn nhất là chốt yêu cầu, công thức và ca thử. Phần viết mã nên để trong giờ thi, hoặc hỏi Ban Tổ chức trước.

---

## 9. Nguồn

1. Bằng sáng chế US 5,333,111, căn họa tiết bằng điểm khớp và camera: https://patents.google.com/patent/US5333111A/en
2. Bằng sáng chế US 5,508,936, họa tiết đối xứng: https://patents.google.com/patent/US5508936A/en
3. Nguyễn Thị Thơm và cộng sự, HaUI, 10/2020, ảnh hưởng của bề mặt vải đến định mức áo sơ mi: https://khcn.haui.edu.vn/media/30/uffile-upload-no-title30801.pdf
4. Gerber Cutworks, thiết lập chu kỳ và kiểu khớp: https://help.gerbertechnology.com/Cutworks/Nesting_a_Job.htm
5. Các kiểu xếp theo chiều vải: https://www.scribd.com/presentation/260345828/Marker-Making
6. MPattern, tùy chọn chiều vải 0° và 0°/180°: https://www.mpattern.app/en/manual/marker/fabric-width-placement
7. Lescut, chu kỳ và dung sai khớp: https://lescut.com/fabric-nesting
8. Oregon State, kiểm tra vị trí khớp ca rô: https://ir.library.oregonstate.edu/downloads/k930bx33c
9. PatternReview, khớp ca rô trên quần ống côn: https://sewing.patternreview.com/SewingDiscussions/topic/109598
10. Vilumsone-Nemes, Industria Textila 3/2020, vải ca rô: https://revistaindustriatextila.ro/images/2020/3/013%20INETA%20VILUMSONE-NEMES_Industria%20Textila%203_2020.pdf

**Tham khảo thêm khi viết mã:**

- patternfoundry PR #65, mã nguồn mở đặt mảnh theo bội chu kỳ ca rô, không cho xoay: https://github.com/SiteSentrix/patternfoundry/pull/65
- Toledo và cộng sự 2013, xếp mảnh trên các điểm rời rạc (gần với bài toán ca rô): https://repositorio.inesctec.pt/handle/123456789/4664

**Mức độ đọc nguồn.** Nguồn 3 và 10 đọc từ PDF gốc. Nguồn 1, 2 và 7 đọc qua bản tóm tắt tự động của trang, hai bằng sáng chế chưa đọc hết phần yêu cầu bảo hộ. Nguồn 4, 5, 6, 8, 9 và bài Toledo mới xem đoạn trích từ kết quả tìm kiếm. Nên mở lại bản gốc trước khi trích dẫn chính thức.
