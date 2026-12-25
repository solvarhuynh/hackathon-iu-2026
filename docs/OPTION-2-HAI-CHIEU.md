# Option 2: xếp rập trên vải hai chiều

Ngày 25/12/2026.

**Kết quả:** trên 1.000 mẫu IU, tỷ lệ sử dụng vải trung bình đạt **82,50%**, với 19.177 bộ hoàn chỉnh. Mỗi mảnh giữ hướng gốc (0°) hoặc quay đúng nửa vòng (180°). Option 1, chỉ cho phép 0°, đạt 77,12% với 17.945 bộ trong cùng thời gian chạy.

## 1. Bài toán

Vải hai chiều có canh sợi cố định nhưng đầu và chân vải như nhau, nên mảnh rập được quay ngược đầu.

| Thao tác | Có được phép không |
|---|---|
| Dời mảnh theo chiều ngang, chiều dọc | Có |
| Quay 180° | Có, chọn riêng cho từng mảnh |
| Xoay 90°, 270° hoặc góc lẻ | Không |
| Lật mặt | Không |

Góc được tính theo **hướng gốc của mảnh trong tệp đầu vào**, không theo mép vải. Mảnh đã nghiêng sẵn trong đề thì trên sơ đồ vẫn nghiêng như vậy.

Các điều kiện còn lại giữ như đề IU: tấm vải 6.000 × 1.500 mm, hai mảnh cách nhau ít nhất 1 mm, mảnh được chạm mép vải, chỉ tính bộ đủ mảnh.

**Cần ban tổ chức xác nhận:** được quay 180° theo từng mảnh hay cả bộ phải cùng một hướng. Các kết quả ở đây chỉ đúng với cách hiểu thứ nhất.

## 2. Cách sắp xếp

![Mẫu 313 trước và sau khi ghép làn](hinh-option-2-ghep-lan.png)

*Mẫu 313 tăng từ 36 lên 38 bộ, sử dụng 92,4% vải. Đây là mẫu cao nhất, không đại diện cho mức trung bình.*

1. **Xếp nhanh một sơ đồ ban đầu.** Bộ giải tìm được `n` bộ hợp lệ và giữ lại làm phương án dự phòng.
2. **Đặt mục tiêu `n + 1` bộ, rồi luân phiên hai cách xếp.** Mỗi lần thành công, mục tiêu tăng thêm một bộ.
   - **Ghép làn:** xếp cả tấm theo hàng dài, mô tả ở phần dưới.
   - **Cột so le:** xếp rập lớn thành cột, nhét rập nhỏ vào khe, đặt tạm các mảnh còn thiếu rồi đẩy ra cho hết chồng.
3. **Kiểm tra lại.** Chương trình kiểm tra góc 0° hoặc 180°, khe 1 mm, mép vải và số mảnh của từng bộ trên tọa độ xuất ra.

### Ghép làn

Một **làn** là một hàng, hoặc vài hàng lồng vào nhau, gồm các mảnh cùng loại và chạy dọc theo chiều dài vải.

1. **Tạo làn.** Với mỗi loại mảnh, chương trình tìm cách lặp khít nhất. Có làn đảo đầu, mảnh xuôi và mảnh ngược xen kẽ, và làn cùng chiều. Ống quần có một đầu to và một đầu nhỏ, nên xếp đảo đầu thì khít hơn.
2. **Chồng làn.** Chọn các làn có tổng chiều cao gần đúng khổ 1.500 mm.
3. **Chia đoạn.** Tấm vải được chia thành vài đoạn, mỗi đoạn dùng một nhóm làn, sao cho đủ số mảnh từng loại.
4. **Lấp khe và gỡ chồng.** Nhét mảnh còn thiếu vào chỗ trống, rồi dời các mảnh cho vừa tấm vải và đủ khe 1 mm.

Phần này dựa trên bộ ghép làn xoay tự do của nhóm. Bản hai chiều khóa góc ở 0° và 180° trong mọi bước, kể cả khi lấp khe và gỡ chồng, và thêm kiểu làn cùng chiều. Có 6 kiểu lập kế hoạch làn, mỗi lượt dùng một kiểu.

## 3. Kết quả

Mỗi mẫu được giải từ đầu trên Modal với 1 nhân CPU.

| Phiên bản | Thời gian tối đa | 200 mẫu đánh giá | 1.000 mẫu | Số bộ trên 1.000 mẫu |
|---|---:|---:|---:|---:|
| Cột so le, thử cả hai kiểu cột | 90 giây | 78,72% | 78,51% | 18.217 |
| Cột so le, đảo đầu | 285 giây | 79,50% | 79,39% | 18.425 |
| **Thêm ghép làn** | **285 giây** | **82,56%** | **82,50%** | **19.177** |

Bản có ghép làn so với bản đảo đầu, cùng 285 giây, trên 1.000 mẫu:

- Thêm 752 bộ và bớt 280 m² vải thừa, từ 1.855 m² xuống 1.575 m².
- 611 mẫu tăng, 388 mẫu giữ nguyên, 1 mẫu giảm một bộ.
- Cả 1.000 sơ đồ đều qua chương trình kiểm tra độc lập, kể cả góc của từng mảnh. Khe nhỏ nhất là 1,01 mm.
- Mẫu chạy lâu nhất mất 288,1 giây.

Trong 1.000 mẫu, 200 mẫu đã được dùng để chọn kiểu cột và 60 mẫu khác để chọn lịch ghép làn. Trên 740 mẫu chưa dùng cho việc nào, bản cuối đạt 82,47%, bản trước đạt 79,37%.

Kết quả từng mẫu trải từ 68,0% đến 92,4%. Có 229 mẫu đạt từ 85% trở lên, trong đó 1 mẫu vượt 90%.

### So với Option 1

Cả hai option đều có ghép làn và chạy 285 giây trên cùng 1.000 mẫu.

| Một bộ chiếm | Số mẫu | Option 1 | Option 2 |
|---|---:|---:|---:|
| Dưới 3% tấm vải | 164 | 80,11% | 85,19% |
| Từ 3% đến dưới 5% | 394 | 78,14% | 83,61% |
| Từ 5% trở lên | 442 | 75,11% | 80,52% |
| **Tất cả** | **1.000** | **77,12%** | **82,50%** |

Option 2 hơn 1.232 bộ: 890 mẫu nhiều bộ hơn, 110 mẫu bằng nhau, không mẫu nào ít hơn. Bộ rập càng lớn thì càng khó dồn đủ chỗ trống để thêm một bộ.

![Mẫu 652 với Option 1 và Option 2, trước khi có ghép làn](hinh-option-2.png)

*Mẫu 652 ở bản chưa có ghép làn: Option 1 xếp được 35 bộ, Option 2 xếp được 39 bộ. Mảnh lớn trong đề đã nghiêng sẵn 9,8°, nên trên sơ đồ vẫn nghiêng.*

### So với xoay tự do

Trên cùng 1.000 mẫu, một bản xoay tự do trước đây của nhóm, chưa có ghép làn, đạt 83,50%. Bản đó chạy với thời gian và máy khác, nên con số này chỉ để tham khảo.

## 4. Chọn kiểu cột

Phép đo này dành cho cách xếp cột so le, trước khi có ghép làn. Mỗi kiểu chạy trên 200 mẫu đánh giá, 90 giây mỗi mẫu:

| Kiểu cột cho rập lớn | Số bộ | Tỷ lệ sử dụng vải |
|---|---:|---:|
| Option 1, một chiều | 3.518 | 75,73% |
| Cùng chiều trong mỗi cột | 3.607 | 77,81% |
| Thử cả hai kiểu | 3.645 | 78,72% |
| **Đảo đầu** | **3.666** | **79,16%** |

![Mẫu 468 với bốn cách xếp](hinh-option-2-kich-ban.png)

*Mẫu 468, được chọn vì thể hiện rõ khác biệt giữa các kiểu.*

- "Đảo đầu" hơn "thử cả hai" 21 bộ. Có thể do "thử cả hai" phải chia thời gian cho hai kiểu. Nhóm chưa kiểm chứng nguyên nhân này.
- "Cùng chiều" chỉ giới hạn bước xếp cột. Các lượt xếp ban đầu vẫn được trộn hai hướng, nên trong hình vẫn có hàng xen kẽ.
- Tăng thời gian của "đảo đầu" từ 90 lên 285 giây thêm 18 bộ trên 200 mẫu.

## 5. Hạn chế

- Theo số đo của nhóm trên bản ghép làn xoay tự do, vải còn hở chủ yếu ở chỗ hai loại mảnh gặp nhau và ở đầu làn. Bản hai chiều chưa được đo riêng phần này.
- Mẫu 662 giảm một bộ so với bản chưa có ghép làn. Nhóm chưa tìm nguyên nhân.
- Tệp đầu vào phải có `"rotation_mode": "two_way"`, hoặc chạy lệnh với `--rotation two-way`. Thiếu cả hai thì hệ thống hiểu là được xoay tự do.
- Tên trường `rotation_mode` do nhóm tự đặt, chưa phải định dạng chính thức của ban tổ chức.
- Bản này chưa được nối vào ứng dụng web.

## 6. Mã nguồn và chạy lại

- [Mã nguồn và hướng dẫn chạy trên CPU, Modal](../local/research/option-2/README.md)
- [Kết quả từng mẫu của các phiên bản](../local/research/results/2026-12-25-option-2/)
- Báo cáo Option 1 nằm ở nhánh `option-1-mot-chieu`.
