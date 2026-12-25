# Option 1: xếp rập trên vải một chiều

Ngày 25/12/2026.

**Kết quả:** trên 1.000 mẫu IU, tỷ lệ sử dụng vải trung bình đạt **77,12%**, với 17.945 bộ hoàn chỉnh. Mọi mảnh giữ đúng hướng 0° như trong tệp đầu vào. Bản một chiều đầu tiên của nhóm đạt 71,20%, với 16.583 bộ.

## 1. Bài toán

Vải nhung, vải tuyết và vải in hình có đầu có chân chỉ được cắt theo một chiều. Quay ngược một mảnh thì hình in bị lộn đầu hoặc màu vải bị lệch.

| Thao tác | Có được phép không |
|---|---|
| Dời mảnh theo chiều ngang, chiều dọc | Có |
| Xoay 90°, 180°, 270° hoặc góc lẻ | Không |
| Lật mặt | Không |

Các điều kiện còn lại giữ như đề IU: tấm vải 6.000 × 1.500 mm, hai mảnh cách nhau ít nhất 1 mm, mảnh được chạm mép vải, chỉ tính bộ đủ mảnh.

Đề IU cho xoay tự do. Vì vậy Option 1 là một chế độ riêng, và kết quả ở đây không so trực tiếp được với các bản xoay tự do.

## 2. Cách sắp xếp

![Cột so le và sơ đồ thật của mẫu 589](hinh-option-1.png)

*Hình A: hàng dưới dịch ngang để lồng vào hàng trên, mọi mảnh cùng một chiều. Hình B: sơ đồ thật của mẫu 589, tăng từ 25 lên 28 bộ, sử dụng 81,7% vải. Đây là một trong những mẫu tăng nhiều nhất, không đại diện cho mức trung bình.*

1. **Xếp nhanh một sơ đồ ban đầu.** Bộ giải tìm được `n` bộ hợp lệ và giữ lại làm phương án dự phòng.
2. **Đặt mục tiêu `n + 1` bộ và xếp rập lớn trước.** Các mảnh cùng loại được xếp thành cột so le để chỗ lồi của mảnh này nằm vào chỗ lõm của mảnh kia. Có hai kiểu cột: mảnh đi lệch sang bên cạnh nhau, và mảnh lồng vào nhau theo chiều dọc. Hai kiểu chạy luân phiên vì mỗi kiểu thắng ở những mẫu khác nhau.
3. **Nhét rập nhỏ vào khe trống.** Mảnh nào chưa đủ chỗ thì được đặt tạm, chồng nhẹ lên mảnh bên cạnh.
4. **Đẩy các mảnh ra cho hết chồng.** Bước này chỉ dời mảnh, không xoay. Nếu tách được hết, sơ đồ có thêm một bộ và quy trình lặp lại với mục tiêu mới. Nếu không, bộ giải giữ phương án trước đó.
5. **Kiểm tra lại.** Chương trình kiểm tra góc 0°, khe 1 mm, mép vải và số mảnh của từng bộ trên tọa độ xuất ra.

### Ghép làn một chiều

![Mẫu 164 trước và sau khi ghép làn](hinh-option-1-ghep-lan.png)

*Mẫu 164 tăng từ 28 lên 31 bộ. Đây là mẫu tăng nhiều nhất của bước này.*

Từ bước 2, bộ giải luân phiên cách trên với ghép làn. Phần này dựa trên bộ ghép làn xoay tự do của nhóm và được khóa ở 0°:

- **Làn** là một nhóm hàng cùng loại mảnh, chạy dọc theo chiều dài vải. Mọi mảnh cùng một chiều. Hàng sau dịch ngang một khoảng cố định để lồng vào hàng trước.
- Chương trình chọn các làn có tổng chiều cao vừa khổ 1.500 mm, lấp mảnh còn thiếu vào khe, rồi đẩy các mảnh ra cho hết chồng.
- Bước quay làn 180°, nghiêng mảnh nhỏ và xoay khi gỡ chồng đều bị tắt.
- Có 6 kiểu lập kế hoạch làn. Mỗi lượt dùng một kiểu, vì mỗi kiểu hợp với một nhóm mẫu.

## 3. Kết quả

Mỗi mẫu được giải từ đầu trên Modal với 1 nhân CPU. Từ bản thứ hai có thêm bước tách chồng.

| Phiên bản | Thời gian tối đa | 200 mẫu đánh giá | 1.000 mẫu | Số bộ trên 1.000 mẫu |
|---|---:|---:|---:|---:|
| Bản đầu tiên | 298 giây* | 71,49% | 71,20% | 16.583 |
| Thêm tách chồng | 90 giây | 75,51% | 75,45% | 17.544 |
| Thêm hai kiểu cột luân phiên | 285 giây | 75,98% | 75,88% | 17.648 |
| **Thêm ghép làn** | **285 giây** | **77,00%** | **77,12%** | **17.945** |

*\* Bản đầu tiên hết cách thử sau 2–15 giây nên không dùng hết thời gian.*

So với bản đầu tiên, trên 1.000 mẫu:

- Thêm 1.362 bộ và bớt 533 m² vải thừa, từ 2.592 m² xuống 2.059 m².
- 908 mẫu tăng, 92 mẫu giữ nguyên, không mẫu nào giảm.
- Cả 1.000 sơ đồ đều qua chương trình kiểm tra độc lập. Khe nhỏ nhất là 1,01 mm.
- Mẫu chạy lâu nhất mất 286,5 giây.

Riêng bước ghép làn, so với bản hai kiểu cột trong cùng 285 giây: thêm 297 bộ, 285 mẫu tăng, 712 mẫu giữ nguyên, 3 mẫu giảm một bộ.

Trong 1.000 mẫu, 200 mẫu đã được dùng để so sánh các phiên bản. Lịch ghép làn được chọn trên 60 mẫu khác. Trên 740 mẫu chưa dùng cho việc nào, bản cuối đạt 77,14%, bản trước đạt 75,86%.

### Bộ rập càng lớn càng khó tăng

Chỉ bộ hoàn chỉnh mới được tính. Nếu một bộ chiếm 5% tấm vải thì phải dồn được cả 5% chỗ trống mới thêm được một bộ.

| Một bộ chiếm | Số mẫu | Bản đầu tiên | Bản cuối |
|---|---:|---:|---:|
| Dưới 3% tấm vải | 164 | 74,19% | 80,11% |
| Từ 3% đến dưới 5% | 394 | 72,25% | 78,14% |
| Từ 5% trở lên | 442 | 69,15% | 75,11% |

Kết quả từng mẫu trải từ 63,2% đến 87,6%.

## 4. So với nghiên cứu trong ngành

Nguyễn Thị Thơm và cộng sự (Đại học Công nghiệp Hà Nội, 10/2020) giác sơ đồ áo sơ mi nam bằng phần mềm Lectra trên khổ vải 1.450 mm. Vải trơn đạt 85,15%, vải một chiều đạt 84,33% ([bài gốc](https://khcn.haui.edu.vn/media/30/uffile-upload-no-title30801.pdf)).

Hai con số này không so trực tiếp được với 77,12% của nhóm, vì điều kiện đo khác nhau:

| | Nghiên cứu HaUI | Option 1 |
|---|---|---|
| Chiều dài vải | Tự do, dài 4,08 m với vải một chiều | Cố định 6 m, phần thừa cuối tấm tính là phí |
| Mục tiêu | Xếp 4 áo trên đoạn vải ngắn nhất | Xếp nhiều bộ hoàn chỉnh nhất trên một tấm |
| Số sơ đồ của mỗi con số | 1 | 1.000 |
| Khổ vải | 1.450 mm | 1.500 mm |

Với tấm vải dài cố định, chỉ thiếu chỗ cho một mảnh là mất cả bộ. Trung bình một bộ chiếm khoảng 5% tấm vải.

**Giới hạn hướng làm tốn thêm bao nhiêu vải?**

| So sánh | Chênh lệch |
|---|---:|
| HaUI: vải trơn, được quay ngược đầu, so với vải một chiều | 0,82 điểm % |
| Nhóm: xoay tự do (83,50%) so với một chiều (77,12%), cùng 1.000 mẫu | 6,38 điểm % |

Mức chênh của nhóm lớn hơn vì xoay tự do cho phép cả 90° và góc lẻ, không chỉ quay ngược đầu. Bản xoay tự do cũng được cải tiến lâu hơn, và hai bản chạy với thời gian và máy khác nhau. Con số 0,82 điểm của HaUI chỉ dựa trên một cặp sơ đồ áo sơ mi, nên chưa phải quy luật chung.

## 5. Những cách đã thử

| Cách thử | Kết quả |
|---|---|
| Tăng thời gian từ 90 lên 285 giây, bản hai kiểu cột | Thêm 12 bộ trên 200 mẫu |
| Chỉ dùng kiểu lồng dọc | Kém 1 bộ trên 200 mẫu, nên cho chạy luân phiên |
| Xếp từ hai đầu tấm vào giữa | Không thêm bộ nào trên 18 mẫu khó |
| Trộn hai loại rập lớn | Thêm 1 bộ trên 18 mẫu khó, chưa đưa vào bản cuối |
| Bỏ bớt các lượt xếp nhanh để dành thời gian cho ghép làn | Kém 3 đến 4 bộ trên 60 mẫu, nên giữ lại |
| Quét vị trí đặt bằng GPU | Cùng số bộ, chậm hơn CPU trên 4 mẫu |

## 6. Hạn chế

- Nhiều mẫu khó còn thiếu chỗ cho phần mảnh chiếm 3–6% tấm vải. Chạy lâu hơn khó giải quyết được. Hướng tiếp theo là một bộ tách chồng mạnh hơn.
- Tệp đầu vào phải có `"rotation_mode": "one_way"`, hoặc chạy lệnh với `--rotation one-way`. Thiếu cả hai thì hệ thống hiểu là được xoay tự do.
- Tên trường `rotation_mode` do nhóm tự đặt, chưa phải định dạng chính thức của ban tổ chức.
- Chưa hỗ trợ quy định hướng riêng cho từng mảnh.
- Bản này chưa được nối vào ứng dụng web.

## 7. Mã nguồn và chạy lại

- [Mã nguồn và hướng dẫn chạy trên CPU, Modal](../local/research/option-1/README.md)
- [Kết quả từng mẫu của bốn phiên bản](../local/research/results/2026-12-25-option-1/)
