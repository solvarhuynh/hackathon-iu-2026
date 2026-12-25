# Option 2: xếp rập trên vải hai chiều

Ngày 25/12/2026.

**Kết quả:** trên 1.000 mẫu IU, tỷ lệ sử dụng vải trung bình đạt **79,39%**, với 18.425 bộ hoàn chỉnh. Mỗi mảnh giữ hướng gốc (0°) hoặc quay đúng nửa vòng (180°). Option 1, chỉ cho phép 0°, đạt 75,88% với 17.648 bộ trong cùng thời gian chạy.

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

![Mẫu 652 với Option 1 và Option 2](hinh-option-2.png)

*Mẫu 652: Option 1 xếp được 35 bộ, Option 2 xếp được 39 bộ. Mảnh lớn trong đề đã nghiêng sẵn 9,8°. Đây là mẫu thêm được nhiều bộ nhất, không đại diện cho mức trung bình.*

Quy trình giống Option 1: xếp nhanh một sơ đồ ban đầu, đặt mục tiêu thêm một bộ, xếp rập lớn thành cột so le, nhét rập nhỏ vào khe, đẩy các mảnh ra cho hết chồng, rồi kiểm tra lại. Có hai điểm khác:

1. **Rập lớn được xếp đảo đầu.** Trong một cột, mảnh xuôi và mảnh ngược nằm xen kẽ. Ống quần có một đầu to và một đầu nhỏ, nên xếp đảo đầu thì khít hơn.
2. **Rập nhỏ được thử cả hai hướng** khi nhét vào khe.

Khi đẩy các mảnh ra cho hết chồng, chương trình chỉ dời mảnh và không xoay thêm góc lẻ.

## 3. Kết quả

Mỗi mẫu được giải từ đầu trên Modal với 1 nhân CPU.

| Phiên bản | Thời gian tối đa | 200 mẫu đánh giá | 1.000 mẫu | Số bộ trên 1.000 mẫu |
|---|---:|---:|---:|---:|
| Option 1, một chiều | 285 giây | 75,98% | 75,88% | 17.648 |
| Option 2, thử cả hai kiểu cột | 90 giây | 78,72% | 78,51% | 18.217 |
| **Option 2, đảo đầu** | **285 giây** | **79,50%** | **79,39%** | **18.425** |

Bản đảo đầu so với Option 1, cùng 285 giây, trên 1.000 mẫu:

- Thêm 777 bộ và bớt 317 m² vải thừa, từ 2.171 m² xuống 1.855 m².
- 652 mẫu tăng, 343 mẫu giữ nguyên, 5 mẫu giảm một bộ.
- Cả 1.000 sơ đồ đều qua chương trình kiểm tra độc lập, kể cả góc của từng mảnh. Khe nhỏ nhất là 1,01 mm.
- Mẫu chạy lâu nhất mất 285,9 giây.

Trong 1.000 mẫu, 200 mẫu đã được dùng để chọn kiểu cột. Trên 800 mẫu còn lại, bản đảo đầu đạt 79,37%.

Kết quả từng mẫu trải từ 65,5% đến 88,4%. Có 45 mẫu đạt từ 85% trở lên, chưa mẫu nào đạt 90%.

### Kết quả theo kích thước bộ rập

| Một bộ chiếm | Số mẫu | Option 1 | Option 2 |
|---|---:|---:|---:|
| Dưới 3% tấm vải | 164 | 78,69% | 81,46% |
| Từ 3% đến dưới 5% | 394 | 76,79% | 80,35% |
| Từ 5% trở lên | 442 | 74,01% | 77,77% |

### So với xoay tự do

Trên cùng 1.000 mẫu, bản xoay tự do của nhóm đạt 83,50%. Bản đó chạy với thời gian và máy khác, nên mức chênh khoảng 4 điểm chỉ để tham khảo.

## 4. Chọn kiểu cột

Đo trên 200 mẫu đánh giá, 90 giây mỗi mẫu:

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

- Bản 285 giây vẫn kém bản "thử cả hai" 90 giây ở 30 mẫu, và kém Option 1 ở 5 mẫu. Nhóm chưa tìm nguyên nhân.
- Tệp đầu vào phải có `"rotation_mode": "two_way"`, hoặc chạy lệnh với `--rotation two-way`. Thiếu cả hai thì hệ thống hiểu là được xoay tự do.
- Phải đặt `SEAMNEST_KIND=turn` để chạy kiểu đảo đầu. Bỏ trống thì bộ giải thử cả hai kiểu cột.
- Tên trường `rotation_mode` do nhóm tự đặt, chưa phải định dạng chính thức của ban tổ chức.
- Bản này chưa được nối vào ứng dụng web.

## 6. Mã nguồn và chạy lại

- [Mã nguồn và hướng dẫn chạy trên CPU, Modal](../local/research/option-2/README.md)
- [Kết quả từng mẫu của các phiên bản](../local/research/results/2026-12-25-option-2/)
- Báo cáo Option 1 nằm ở nhánh `option-1-mot-chieu`.
