# Ghép làn theo khổ vải

@@SUMMARY@@

## Vì sao cần thêm cách này?

Các lượt trước đặt từng mảnh hoặc từng cột, nên mỗi loại rập thường nằm thành nhiều cụm nhỏ. Khi một loại được lặp lại liên tục theo chiều dài cuộn vải, hai mảnh quay ngược đầu có thể lồng vào nhau và cả hàng giữ đúng một khoảng lệch. Nhóm gọi một hàng như vậy là **làn**. Bài toán trở thành chọn các làn sao cho tổng chiều cao vừa khổ 1.500 mm, và mỗi loại rập đủ số lượng của mục tiêu thêm một bộ.

## Các bước tính

1. **Lập danh sách làn.** Với mỗi loại rập, [laneplan.hpp](../engine/laneplan.hpp) thử 180 góc, cách nhau 1°. Ở mỗi góc có ba kiểu làn: lặp một hướng, lặp hai hướng ngược nhau, và nhiều hàng so le. Khoảng lệch được tính trên các dải rộng 1,25 mm, đã cộng khe. Với mỗi chiều cao, chương trình chỉ giữ làn đặt được nhiều mảnh nhất trên một milimét chiều dài.
2. **Chồng làn theo khổ.** Mỗi cách chồng làn là một lời giải của bài toán cái túi với sức chứa 1.500 mm. Phương pháp sinh cột dùng giá trị hiện tại của từng loại rập để tìm cách chồng tiếp theo.
3. **Chia đoạn theo chiều dài.** Tấm vải được chia thành một đến bốn đoạn, mỗi đoạn dùng một cách chồng. Một bài toán quy hoạch tuyến tính nhỏ tính chiều dài từng đoạn. Phần thiếu ở hai đầu làn được trừ trước.
4. **Dựng và cải thiện sơ đồ nháp.** [lanes.hpp](../engine/lanes.hpp) đặt mỗi làn như một khối cứng rồi dùng bộ xếp sẵn có để lấp các mảnh còn thiếu. Chương trình thêm bớt mảnh ở đầu làn, đổi thứ tự, quay làn 180° hoặc đổi chỗ các đoạn. Lúc đầu có tám phương án song song, sau đó còn bốn, hai và một.
5. **Sửa về đúng khổ.** Khi sơ đồ nháp dài hơn tấm vải dưới 125 mm, chương trình thêm các mảnh rất nhỏ rồi dùng bước nén có sẵn trong [relocate.hpp](../engine/relocate.hpp) để gỡ chồng lấn. Chỉ sơ đồ đạt đủ khe trên đường biên gốc mới được trả về. Python kiểm tra lại lần nữa trước khi nhận.

Trong lúc làm, nhóm phát hiện bước gỡ chồng lấn chỉ đo tại các đỉnh. Một dải dài và hẹp có thể nằm vắt qua mảnh khác mà mức chồng lấn vẫn gần bằng 0. Bước kiểm tra cuối luôn chặn các sơ đồ này, nên chưa có kết quả sai nào được xuất ra, nhưng thời gian sửa bị lãng phí. Riêng lượt ghép làn thêm các điểm nằm trên cạnh dài để đo đúng. Hình dạng mảnh không đổi.

## Chạy song song với lịch cũ

[race.py](../engine/race.py) mở vài tiến trình ghép làn cạnh lịch Thi đấu. Mỗi tiến trình nhận cùng dữ liệu, cùng mục tiêu thêm một bộ và một số ngẫu nhiên khác nhau. Khi có tiến trình tìm được sơ đồ, chương trình kiểm tra, nhận kết quả rồi chuyển cả lịch lẫn các làn sang bộ kế tiếp. Lịch cũ thường xong sớm, khi đó các làn dùng nốt thời gian còn lại. Vì vậy phần lớn tấm dùng gần hết 110 giây.

`SEAMNEST_LANES` là số tiến trình. Giá trị `0` giữ nguyên lịch cũ và là mặc định của dòng lệnh. Giá trị `auto` dùng nửa số nhân, tối đa bốn. Lượt này chỉ chạy ở chế độ Thi đấu 110 giây, khe 1 mm, toàn đa giác và không có mảnh khóa.

## Kết quả

@@RESULT@@

## Các hướng đã thử nhưng không giúp thêm

- Làn ghép xen kẽ hai loại rập: trên 20 tấm, chiều dài tính bằng quy hoạch tuyến tính không đổi ở tấm nào.
- Đổi loại rập giữa làn: trên 27 tấm gần đạt, chiều dài sơ đồ nháp trung bình là 6.111,9 mm so với 6.108,2 mm khi không đổi. Cả hai cấu hình đều thêm được bộ ở 5 tấm.

## Đo lại

```sh
.venv/bin/python scripts/benchmark_adaptive.py --grid-retry --lanes 3 .cache/lanes-new
SEAMNEST_LANES=auto SEAMNEST_ALNS=1 SEAMNEST_MIXED=1 SEAMNEST_SPAN=1 SEAMNEST_ADAPTIVE=1 SEAMNEST_GRID_RETRY=1 npm run --silent solve -- data/iu/train/set_000025.json --quality auto --seconds 110 -o .cache/output.json
```
