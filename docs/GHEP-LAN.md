# Ghép làn theo khổ vải

Trên 200 tấm kiểm chứng, lượt ghép làn đưa tỷ lệ sử dụng vải ở chế độ Thi đấu từ **84,77%** lên **85,32%**, tức thêm 28 bộ và giảm 9,855 m² vải thừa. Có 28 tấm tăng một bộ, không tấm nào giảm. Đợt này chỉ chọn tham số trên tập huấn luyện, không dùng 200 tấm đó.

## Vì sao cần thêm cách này?

Các lượt trước đặt từng mảnh hoặc từng cột, nên mỗi loại rập thường nằm thành nhiều cụm nhỏ. Khi một loại được lặp lại liên tục theo chiều dài cuộn vải, hai mảnh quay ngược đầu có thể lồng vào nhau và cả hàng giữ đúng một khoảng lệch. Nhóm gọi một hàng như vậy là **làn**. Bài toán trở thành chọn các làn sao cho tổng chiều cao vừa khổ 1.500 mm, và mỗi loại rập đủ số lượng của mục tiêu thêm một bộ.

## Các bước tính

1. **Lập danh sách làn.** Với mỗi loại rập, [laneplan.hpp](../engine/laneplan.hpp) thử 360 góc, cách nhau 0,5°. Ở mỗi góc có ba kiểu làn: lặp một hướng, lặp hai hướng ngược nhau, và nhiều hàng so le. Khoảng lệch được tính trên các dải rộng 0,6 mm, đã cộng khe.
2. **Chồng làn theo khổ.** Mỗi cách chồng làn là một lời giải của bài toán cái túi với sức chứa 1.500 mm. Phương pháp sinh cột dùng giá trị hiện tại của từng loại rập để tìm cách chồng tiếp theo.
3. **Chia đoạn theo chiều dài.** Tấm vải được chia thành một đến bốn đoạn, mỗi đoạn dùng một cách chồng. Một bài toán quy hoạch tuyến tính nhỏ tính chiều dài từng đoạn. Ở một số tiến trình, làn giống nhau ở hai đoạn được nối liền để bớt một mối nối.
4. **Dựng và cải thiện sơ đồ nháp.** [lanes.hpp](../engine/lanes.hpp) đặt mỗi làn như một khối cứng rồi lấp các mảnh còn thiếu. Chương trình thêm bớt mảnh ở đầu làn, đổi thứ tự, quay làn 180° hoặc đổi chỗ các đoạn. Lúc đầu có tám phương án song song, sau đó còn bốn, hai và một.
5. **Sửa về đúng khổ.** Khi sơ đồ nháp dài hơn tấm vải dưới 125 mm, bước nén trong [relocate.hpp](../engine/relocate.hpp) gỡ chồng lấn. Chỉ sơ đồ đạt đủ khe trên đường biên gốc mới được trả về. Python kiểm tra lại lần nữa trước khi nhận.

## Thay đổi có tác dụng nhất: phạt đầu làn vừa đủ

Hai đầu làn lởm chởm nên có chỗ trống. Bản đầu coi 70% chỗ trống đó là mất hẳn, vì vậy bộ lập kế hoạch né các phương án có nhiều đoạn. Thực tế các mảnh nhỏ và đoạn kế tiếp lấp được khá nhiều. Trên 38 tấm huấn luyện gần đạt thêm một bộ, mỗi cấu hình chạy hai lần 50 giây:

| Phần đầu làn bị tính là mất | Số tấm thêm được bộ |
|---:|---:|
| 70% | 10 |
| 55% | 18 |
| 40% | 18 |
| 25% | 19 |

Mỗi mức giải được một nhóm tấm hơi khác nhau. Vì vậy mỗi tiến trình dùng một mức riêng, và đổi mức khi hết nửa thời gian mà chưa có kết quả. Một lần chạy 100 giây giải được 17 đến 18 tấm, còn hai lần 50 giây giải được 19 đến 20.

## Chạy song song với lịch cũ

[race.py](../engine/race.py) mở vài tiến trình ghép làn cạnh lịch Thi đấu. Mỗi tiến trình nhận cùng dữ liệu và cùng mục tiêu thêm một bộ. Khi có tiến trình tìm được sơ đồ, chương trình kiểm tra, nhận kết quả rồi chuyển cả lịch lẫn các làn sang bộ kế tiếp. Lịch cũ thường xong sớm, khi đó các làn dùng nốt thời gian còn lại. Vì vậy phần lớn tấm dùng gần hết 116 giây.

`SEAMNEST_LANES` là số tiến trình. Giá trị `0` giữ nguyên lịch cũ và là mặc định của dòng lệnh. Giá trị `auto` dùng nửa số nhân, tối đa tám. Lượt này chỉ chạy khi khe là 1 mm, toàn đa giác và không có mảnh khóa.

## Kết quả đo

Đo trên Modal, mỗi tấm 4 nhân và 110 giây, khe 1 mm. Hai bản chạy cùng loại máy, cùng danh sách tấm.

| Nhóm tấm | Bản đầu | Ghép làn mới | Vải thừa |
|---|---:|---:|---:|
| 48 tấm đầu | 963 bộ, 84,82% | 970 bộ, 85,41% | 65,587 → 63,017 m² |
| 152 tấm còn lại | 2.964 bộ, 84,76% | 2.985 bộ, 85,29% | 208,493 → 201,207 m² |
| Đủ 200 tấm | 3.927 bộ, 84,77% | **3.955 bộ, 85,32%** | 274,079 → **264,224 m²** |

Cả 200 sơ đồ hợp lệ sau khi ghi và đọc lại JSON. Khe nhỏ nhất đo bằng chương trình kiểm tra độc lập là 1,010 mm. Thời gian trung vị 109,3 giây, lâu nhất 109,7 giây. Kết quả từng tấm nằm trong [holdout-200.csv](../local/research/results/lan-v2/holdout-200.csv).

Bản 85,32% chưa được đo trên đủ 1.000 tấm. Mốc 84,86% trên 1.000 tấm thuộc về bản đầu.

## Khóa nhịp hai hàng khác loại và gỡ chồng lấn nhanh hơn

Ban tổ chức góp ý rằng bước ghép làn chỉ lồng các mảnh cùng loại, nên chỗ giáp nhau giữa hai hàng khác loại còn hở. Đợt này thêm hai thay đổi nhắm vào chỗ đó, và tăng ngân sách từ 110 lên 116 giây.

- **Khóa nhịp hai hàng.** [ties.hpp](../engine/ties.hpp) giãn nhẹ một hàng để hai hàng có cùng chu kỳ, ví dụ 1 : 1 hoặc 1 : 2. Khi đó mép lồi của hàng này luôn rơi vào chỗ lõm của hàng kia. Chương trình thử bốn cách quay và mọi độ lệch, rồi chỉ giữ cặp tiết kiệm được chiều rộng nhiều hơn phần mất do giãn. Giá của từng loại rập trong bài toán tuyến tính giúp lọc trước, nên phép tìm chỉ mất khoảng 0,1 giây. Hai trong sáu kiểu tiến trình dùng cách này.
- **Gỡ chồng lấn bằng Newton.** Bước cũ dừng khi các mảnh chưa ổn định. Bước mới trong [compact.hpp](../engine/compact.hpp) chỉ tính độ cong trên những chỗ đang chồng nhau, nên hội tụ sâu hơn trong cùng thời gian.
- **Chuyển nhân cho các làn sau 45 giây.** Các lượt cũ hiếm khi thêm được bộ sau mốc này.

Trên 38 tấm huấn luyện gần đạt thêm một bộ, mỗi cấu hình chạy 152 lượt 50 giây:

| Cấu hình | Lượt thành công | Số tấm thêm được bộ |
|---|---:|---:|
| Bản 85,32% | 58 | 21 |
| Thêm khóa nhịp | 60 đến 62 | 23 đến 24 |
| Thêm Newton | 72 | 24 |

Riêng số tấm chênh 2 đến 3 vẫn gần mức nhiễu. Hai cách giải được các tấm khác nhau: gộp lại giải được 26 tấm.

### Đo trên tấm kiểm chứng

Lượt đo dừng ở 99 trong 200 tấm vì hết hạn mức máy chủ. Mỗi tấm dùng 4 nhân. Bản trước chạy 110 giây, bản mới 116 giây.

| Nhóm | Số tấm | Bản 85,32% | Bản mới | Tăng / giữ / giảm |
|---|---:|---:|---:|---:|
| 48 tấm đầu | 48 | 970 bộ, 85,41% | 976 bộ, 85,98% | 7 / 40 / 1 |
| Các tấm tiếp theo | 51 | 1.016 bộ, 85,40% | 1.020 bộ, 85,80% | 4 / 47 / 0 |
| **Cộng** | **99** | **1.986 bộ, 85,41%** | **1.996 bộ, 85,88%** | **11 / 87 / 1** |
| Nửa có mảnh lõm nhiều hơn | 49 | 85,12% | 85,32% | 3 / 45 / 1 |
| Nửa có mảnh gọn hơn | 50 | 85,69% | 86,44% | 8 / 42 / 0 |

Cả 99 sơ đồ hợp lệ, khe nhỏ nhất 1,010 mm, lâu nhất 115,55 giây. 101 tấm còn lại được đo ở đợt sau. Nhóm mảnh lõm tăng ít hơn hẳn, nên góp ý về mảnh cong, lõm mới được giải quyết một phần. Mẫu 277 vẫn 22 bộ, vì bộ thứ 23 cần dùng 86,9% vải.

Chỉ 4 trong 99 tấm có lần tăng cuối sau giây thứ 60, và không tấm nào tăng sau giây thứ 106. Thêm thời gian vì vậy gần như không đổi kết quả. [Kết quả từng tấm](../local/research/results/lan-v3/holdout-99.csv).

## Mặt bằng tự do cho kit nhiều loại rập

Bước lập kế hoạch chỉ chọn một đến bốn đoạn, và mỗi đoạn chiếm hết khổ vải. Kit có nhiều loại rập lớn thường không vừa khuôn này. Trên 60 tấm huấn luyện lấy ngẫu nhiên, 2 tấm không ra được kế hoạch nào. Mẫu 499 có 15 loại rập, bộ thứ 7 chỉ cần 82,9% vải nhưng bước ghép làn không dựng được bản nháp.

[floor.hpp](../engine/floor.hpp) coi mỗi làn là một khối có chiều cao cố định, còn chiều dài thay đổi theo số mảnh. Khối được đặt ở bất kỳ đâu trên tấm, nên các làn khác loại không phải kết thúc cùng một chỗ.

1. **Điểm xuất phát.** Năm kế hoạch chia đoạn tốt nhất được chuyển thành khối, cộng thêm ba lần bắt đầu ngẫu nhiên.
2. **Tìm mặt bằng.** Mỗi bước đổi thứ tự khối, đổi kiểu làn, tách, gộp hoặc chuyển mảnh giữa hai khối cùng loại. Chương trình dùng đường viền răng cưa thật ở hai đầu khối, nên biết trước chỗ nào ăn khớp.
3. **Chọn bản nháp.** Mỗi tiến trình dựng cả hai kiểu kế hoạch bằng mảnh thật, rồi giữ tám bản ngắn nhất để cải thiện tiếp.

Phần này dùng 12% thời gian của mỗi tiến trình, hoặc 25% khi bước chia đoạn không có kế hoạch.

Đo trên 53 tấm huấn luyện khó, mỗi tấm hai lượt 40 giây, một tiến trình:

| Cấu hình | Lượt thành công | Số tấm thêm được bộ |
|---|---:|---:|
| Chỉ chia đoạn | 19/106 | 14 |
| Chỉ mặt bằng tự do | 12/106 | 8 |
| Dựng cả hai, giữ bản ngắn nhất | 22/106 | 15 |

Chênh 3 lượt vẫn gần mức nhiễu. Ở 74 lượt mà cả hai cấu hình chưa giải được, bản nháp ngắn hơn trung bình 8,6 mm (sai số chuẩn 4,1 mm). Với kit thử có 16 đến 20 loại rập, bản trước không dựng được sơ đồ nào trong 6 lượt, bản mới dựng được cả 6.

### Đo trên tấm kiểm chứng

Bản mới được đo trên 101 tấm mà đợt trước chưa đo. Mỗi tấm dùng 4 nhân và 116 giây. Mốc so là bản 85,32%, chạy 110 giây.

| Nhóm | Số tấm | Bản 85,32% | Bản mới | Tăng / giữ / giảm |
|---|---:|---:|---:|---:|
| **101 tấm** | 101 | 1.969 bộ, 85,24% | **1.980 bộ, 85,67%** | **11 / 90 / 0** |
| Nửa có mảnh lõm nhiều hơn | 50 | 85,01% | 85,40% | 4 / 46 / 0 |
| Nửa có mảnh gọn hơn | 51 | 85,46% | 85,93% | 7 / 44 / 0 |

Cả 101 sơ đồ hợp lệ, khe nhỏ nhất 1,010 mm, lâu nhất 115,41 giây. Mức tăng này gồm cả khóa nhịp, bước Newton, 6 giây thêm và mặt bằng tự do. Chưa có phép đo tách riêng từng phần trên tấm kiểm chứng.

Ghép 101 tấm này với 99 tấm của đợt trước thì đủ 200 tấm: 3.955 → 3.976 bộ, 85,32% → **85,77%**, vải thừa 264,224 → 256,057 m². Có 22 tấm tăng và 1 tấm giảm. Đây là số ghép từ hai phiên bản, vì 99 tấm kia chưa được đo lại với mặt bằng tự do. [Kết quả từng tấm](../local/research/results/lan-v4/holdout-200.csv).
## Vải còn mất ở đâu?

Số đo trong bảng này lấy từ bản 85,32%, trước khi khóa nhịp.

Nhóm vẽ bản nháp của 7 tấm chưa thêm được bộ và chia phần vải quanh mỗi mảnh cho mảnh gần nhất, rồi so với cách lặp khít nhất của chính loại đó. Trung bình mỗi tấm dư 465 mm chiều dài.

| Vị trí | Phần dư |
|---|---:|
| Mảnh lớn cạnh mối nối giữa hai đoạn | 152 mm |
| Mảnh lớn ở ranh giới hai làn khác loại | 120 mm |
| Mảnh cỡ vừa | 87 mm |
| Mảnh nhỏ | 51 mm |
| Mảnh lớn sát mép tấm | 39 mm |
| Mảnh lớn nằm giữa làn cùng loại | 21 mm |

Bên trong làn gần như đã khít. Phần còn mất chủ yếu ở chỗ hai loại rập gặp nhau.

## Các hướng đã thử nhưng không giúp thêm

Các hướng dưới đây được so trên tấm huấn luyện, cùng thời gian. Mức chênh vài lượt giải nằm trong nhiễu.

- Đặt sẵn mảnh nhỏ vào khoảng trống của làn. Với lưới mịn kết quả ngang hoặc kém nhẹ, với lưới thô kém hẳn (16% so với 32% lượt chạy thành công). Phần này đã được bỏ khỏi mã.
- Đổi loại làn hoặc đổi loại rập giữa làn trong lúc tìm kiếm: 28 đến 30 lượt thành công trên 76, so với 28.
- Giữ vài đoạn đã dựng rồi lập lại kế hoạch cho phần còn lại: bản nháp ngắn hơn trung bình 16 mm, nhưng số lượt thành công không đổi.
- Xếp cả các mảnh còn dư thành làn thay vì lấp từng mảnh: bản nháp ngắn hơn 12 mm, nhưng 35 lượt thành công trên 196, so với 39.
- Ghi nhớ cách lấp mảnh thiếu trong phương án: 42 lượt trên 196, so với 39.
- Dành 80% nửa sau thời gian cho bước sửa: 40 lượt trên 196, so với 39.
- Chấm điểm bản nháp theo diện tích tràn thay cho chiều dài: không đổi số tấm giải được.
- Ghép xen kẽ hai loại rập trong một làn: kém hơn ở 979 trên 980 cặp.
- Khóa nhịp ba hàng thay cho hai: 61 lượt thành công trên 152, so với 60.
- Sàng nhanh nhiều bản nháp rồi mới sửa bản tốt nhất: 70 lượt trên 152, so với 72.
- Gỡ chồng lấn từng vùng nhỏ thay cho cả tấm: ở tấm 308, sau 8 giây còn 59, cách cũ còn 3,7.
- Đổi chỗ, xoay ngược hoặc dời từng mảnh tại chỗ đang chồng lấn rồi chỉ tính lại vùng quanh đó: 17 tấm trên 38, bằng cách cũ. Lượt 60 giây trên 27 tấm khó được 6 tấm, so với 8.
- Nén bản nháp bằng Sparrow trong 60 giây: không rút ngắn được bản nháp đã thử.

## Đo lại

```sh
.venv/bin/python scripts/benchmark_adaptive.py --grid-retry --lanes 3 .cache/lanes-new
SEAMNEST_LANES=auto SEAMNEST_ALNS=1 SEAMNEST_MIXED=1 SEAMNEST_SPAN=1 SEAMNEST_ADAPTIVE=1 SEAMNEST_GRID_RETRY=1 npm run --silent solve -- data/iu/train/set_000025.json --quality auto --seconds 116 -o .cache/output.json
```
