# Ghép làn theo khổ vải

Trên 200 tấm kiểm chứng, lượt ghép làn đưa tỷ lệ sử dụng vải ở chế độ Thi đấu từ **84,77%** lên **85,32%**, tức thêm 28 bộ và giảm 9,855 m² vải thừa. Có 28 tấm tăng một bộ, không tấm nào giảm. Đợt này chỉ chọn tham số trên tập huấn luyện, không dùng 200 tấm đó.

Bản hiện tại đạt **87,03%**, 4.028 bộ trên cùng 200 tấm. Phần [Khổ cao hơn, ép sớm và gỡ từng nhóm mảnh](#khổ-cao-hơn-ép-sớm-và-gỡ-từng-nhóm-mảnh) ghi thay đổi mới nhất và số đo đầy đủ. Lần đo đủ 1.000 tấm gần nhất dùng bản [Sửa cục bộ](#sửa-cục-bộ-bản-nháp), đạt 86,44%.

## Vì sao cần thêm cách này?

Các lượt trước đặt từng mảnh hoặc từng cột, nên mỗi loại rập thường nằm thành nhiều cụm nhỏ. Khi một loại được lặp lại liên tục theo chiều dài cuộn vải, hai mảnh quay ngược đầu có thể lồng vào nhau và cả hàng giữ đúng một khoảng lệch. Nhóm gọi một hàng như vậy là **làn**. Bài toán trở thành chọn các làn sao cho tổng chiều cao vừa khổ 1.500 mm, và mỗi loại rập đủ số lượng của mục tiêu thêm một bộ.

## Các bước tính

1. **Lập danh sách làn.** Với mỗi loại rập, [laneplan.hpp](../engine/laneplan.hpp) thử 360 góc, cách nhau 0,5°. Ở mỗi góc có ba kiểu làn: lặp một hướng, lặp hai hướng ngược nhau, và nhiều hàng so le. Khoảng lệch được tính trên các dải rộng 0,6 mm, đã cộng khe.
2. **Chồng làn theo khổ.** Mỗi cách chồng làn là một lời giải của bài toán cái túi với sức chứa 1.500 mm. Phương pháp sinh cột dùng giá trị hiện tại của từng loại rập để tìm cách chồng tiếp theo.
3. **Chia đoạn theo chiều dài.** Tấm vải được chia thành một đến bốn đoạn, mỗi đoạn dùng một cách chồng. Một bài toán quy hoạch tuyến tính nhỏ tính chiều dài từng đoạn. Ở một số tiến trình, làn giống nhau ở hai đoạn được nối liền để bớt một mối nối.
4. **Chia dải.** [bands.hpp](../engine/bands.hpp) lập thêm kiểu kế hoạch thứ hai: cắt khổ vải thành hai đến bốn dải ngang, mỗi dải một chuỗi làn riêng. [tune.hpp](../engine/tune.hpp) chỉnh cả hai kiểu bằng đường viền hai đầu làn.
5. **Dựng nháp.** [lanes.hpp](../engine/lanes.hpp) đặt mỗi làn như một khối cứng rồi lấp các mảnh còn thiếu. Bản nháp nằm trên tấm cao hơn tấm thật 8 đến 16 mm.
6. **Đua.** Mỗi bản nháp được sửa ngắn trong 0,25 đến 2 giây bằng [patch.hpp](../engine/patch.hpp), rồi ép thử vào tấm thật bằng [relocate.hpp](../engine/relocate.hpp). Bản nào còn chồng lấn ít nhất thì đi tiếp và sinh biến thể.
7. **Gỡ từng nhóm mảnh.** Sơ đồ chỉ còn chồng nhẹ được [polish.hpp](../engine/polish.hpp) sửa từng chỗ. Chỉ sơ đồ đạt đủ khe trên đường biên gốc mới được trả về. Python kiểm tra lại lần nữa trước khi nhận.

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

Bản 85,32% chưa được đo trên đủ 1.000 tấm. Bản mới nhất đạt [86,44% trên 1.000 tấm](#sửa-cục-bộ-bản-nháp).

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

> Phần này ghi lại bản v4. Từ ngày 25/12/2026, [chia dải độc lập](#chia-dải-độc-lập) đã thay cho mặt bằng tự do và `floor.hpp` không còn trong `engine/`.

Bước lập kế hoạch chỉ chọn một đến bốn đoạn, và mỗi đoạn chiếm hết khổ vải. Kit có nhiều loại rập lớn thường không vừa khuôn này. Trên 60 tấm huấn luyện lấy ngẫu nhiên, 2 tấm không ra được kế hoạch nào. Mẫu 499 có 15 loại rập, bộ thứ 7 chỉ cần 82,9% vải nhưng bước ghép làn không dựng được bản nháp.

`floor.hpp` coi mỗi làn là một khối có chiều cao cố định, còn chiều dài thay đổi theo số mảnh. Khối được đặt ở bất kỳ đâu trên tấm, nên các làn khác loại không phải kết thúc cùng một chỗ.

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

## Khớp đầu làn ở mối nối

Hai đầu làn lởm chởm, nên chỗ hai loại rập gặp nhau thường hở khoảng 150 mm. Đo trên cặp làn đã chọn đúng kiểu, đúng hướng quay thì khe hở chỉ còn 2 đến 50 mm. Trước đây chương trình ít khi gặp được cặp khớp, vì mỗi lần thử phải dựng cả sơ đồ nháp, tốn hàng chục mili giây.

Bản này chấm một kế hoạch chỉ bằng đường viền hai đầu của từng làn, khoảng 100.000 kế hoạch mỗi giây. Nhờ vậy chương trình thử được nhiều cách ghép trước khi dựng bản nháp đầu tiên.

1. **Chỉnh kế hoạch bằng đường viền.** [tune.hpp](../engine/tune.hpp) lấy tối đa 64 kế hoạch chia đoạn, đổi thứ tự làn, hướng quay, số mảnh và kiểu lồng nhau, rồi bỏ dần nửa kém hơn. Phần này dùng 15% thời gian của mỗi tiến trình.
2. **Mặt bằng tự do cũng quay được khối 180°.** `floor.hpp` chỉ tính lại từ khối đầu tiên bị đổi, và chạy tám phương án song song thay cho tám lần nối tiếp.
3. **Chọn thay đổi trước khi dựng.** Khi cải thiện bản nháp, chương trình chấm tám thay đổi bằng đường viền rồi chỉ dựng thay đổi tốt nhất.
4. **Lập kế hoạch với hai mức mất ở đầu làn.** Mối nối khớp mất ít vải hơn mối nối lởm chởm. Mỗi tiến trình lập kế hoạch cho cả hai mức, bước 1 quyết định dùng cái nào.
5. **Dựng nháp nhanh hơn.** Dải chiếu rộng 4 mm thay cho 2 mm, và phép tính khoảng cách nhanh gần gấp đôi. Bước sửa cuối vẫn dùng đường biên gốc và khe 1 mm như cũ.

### Đo trên tấm huấn luyện

172 tấm huấn luyện mà bộ kế tiếp cần từ 88,2% vải trở xuống được chia đôi. Nửa đầu dùng để chọn cấu hình, nửa sau dùng để xác nhận. Trên nửa sau, nhóm chỉ so thêm số đoạn và mốc chuyển nhân, và cả hai đều giữ giá trị cũ. Mỗi tấm chạy ba lượt, mỗi lượt một nhân và 40 giây.

| Nửa chọn cấu hình, 86 tấm | Lượt thành công | Số tấm thêm được bộ |
|---|---:|---:|
| Bản trước | 40/258 | 23 |
| Mặt bằng tự do mới | 46 | 23 |
| Thêm chỉnh kế hoạch bằng đường viền | 49 | 27 |
| Thêm dải 4 mm và phép tính khoảng cách nhanh | 60 | 28 |
| Thêm chọn thay đổi bằng đường viền | 61 đến 66 | 30 đến 34 |
| Thêm một mức mất ở đầu làn thấp hơn, 20% | 77 | 38 |
| Thay bằng hai mức trong cùng tiến trình | **79** | **38** |

| Nửa xác nhận, 86 tấm | Bản trước | Bản mới |
|---|---:|---:|
| Lượt thành công, một nhân 40 giây | 61/258 | **89/258** |
| Số tấm thêm được bộ | 28 | **39** |
| Cả bộ giải, 4 nhân 116 giây | 1.724 bộ, 84,36% | **1.736 bộ, 85,01%** |

Ở dòng cuối có 14 tấm tăng, 70 tấm giữ và 2 tấm giảm. Mẫu 806 tăng từ 75,06% lên 85,78%, mẫu 653 từ 79,16% lên 87,96%.

### Đo trên 200 tấm kiểm chứng

Hai bản chạy cùng lúc trên cùng loại máy, mỗi tấm 4 nhân và 116 giây. Đây là lần đầu bản có mặt bằng tự do được đo đủ 200 tấm.

| Nhóm | Bản trước | Khớp đầu làn | Tăng / giữ / giảm |
|---|---:|---:|---:|
| 48 tấm đầu | 976 bộ, 85,96% | 978 bộ, 86,19% | 2 / 46 / 0 |
| 152 tấm còn lại | 3.004 bộ, 85,86% | 3.007 bộ, 85,99% | 4 / 147 / 1 |
| **Đủ 200 tấm** | **3.980 bộ, 85,88%** | **3.985 bộ, 86,04%** | **6 / 193 / 1** |

Vải thừa giảm từ 254,087 xuống 251,355 m². Cả 200 sơ đồ hợp lệ sau khi ghi và đọc lại JSON, khe nhỏ nhất 1,010 mm, lâu nhất 115,58 giây. [Kết quả từng tấm](../local/research/results/2026-12-24-khop-moi-noi/holdout-200.csv).

Mức tăng ở đây nhỏ hơn nhiều so với bảng trước, vì bảng trước chỉ gồm tấm gần đạt thêm một bộ. 6 tăng và 1 giảm vẫn có thể do may rủi khi xét riêng 200 tấm này. Bằng chứng chính là nửa xác nhận: 14 tăng và 2 giảm.

### Các cách đã thử trong đợt này nhưng không giúp thêm

- Dựng nháp trên tấm rộng hơn khổ vải rồi nén lại: rộng thêm 8 mm được 4 lượt trên 29, ngang cách cũ. Thêm 16 mm được 1 lượt, thêm 28 mm không được lượt nào. Với cách ép và gỡ mới, kết quả [đã đảo lại](#khổ-cao-hơn-ép-sớm-và-gỡ-từng-nhóm-mảnh).
- Cho mỗi loại rập một khối chiếm hết khổ vải: riêng các khối đã cần khoảng 6.000 mm chiều dài.
- Chia tới năm đoạn thay cho bốn: 84 lượt thành công, so với 89.
- Chấm 30 thay đổi mỗi bước thay cho tám: 56 lượt, so với 61 đến 66.
- Chỉ sửa bản nháp đã rất ngắn: 55 đến 58 lượt, so với 61 đến 66.
- Chuyển nhân cho các làn từ giây thứ 20 thay cho 45: 1.734 bộ, so với 1.736 trên nửa xác nhận.

### Thêm nhân có giúp không?

Cùng 86 tấm xác nhận, cùng 116 giây, chỉ đổi số tiến trình ghép làn:

| Máy cho mỗi tấm | Tiến trình ghép làn | Số bộ | Tỷ lệ | Vải thừa |
|---|---:|---:|---:|---:|
| 4 nhân | 3 | 1.736 | 85,01% | 116,000 m² |
| 8 nhân | 8 | 1.736 | 85,15% | 114,913 m² |
| 8 nhân | 15 | 1.737 | 85,25% | 114,161 m² |

Gấp năm lần số tiến trình chỉ thêm một bộ. Số tấm tăng và giảm giữa các dòng gần bằng nhau, nên phần chênh còn nằm trong dao động giữa các lượt chạy. Máy 4 nhân vì vậy đã gần đủ, và muốn tăng tiếp thì cần cách xếp khít hơn.

## Thêm kiểu mép cho làn có số hàng chẵn

Một làn hai hàng gồm một hàng mảnh xuôi và một hàng mảnh quay 180°. Hàng nào nằm ngoài cùng quyết định hai mép của làn. Trước đây chương trình luôn đặt hàng xuôi ở dưới, nên chỉ thử một trong hai cách.

Cách còn lại có cùng độ khít bên trong, nhưng hai mép ngoài là phía bên kia của mảnh và nhiều khi phẳng hơn hẳn. Với làn có số hàng lẻ, quay cả làn 180° đã cho cách thứ hai. Với số hàng chẵn, quay cả làn vẫn ra đúng mép cũ, nên một nửa số làn loại này bị bỏ sót. Hàm `laneKinds` trong [laneplan.hpp](../engine/laneplan.hpp) nay sinh cả hai. Thay đổi này chỉ khoảng 15 dòng mã, và bước lập kế hoạch chậm thêm khoảng 0,4 giây.

### Đo trên tấm huấn luyện

Mỗi tấm chạy ba lượt, mỗi lượt một nhân và 40 giây. Nhóm thứ hai gồm 60 tấm mà bộ kế tiếp cần từ 88,2% đến 90% vải.

| Nhóm | Bản trước | Có cả hai kiểu mép |
|---|---:|---:|
| 86 tấm chọn cấu hình, lượt thành công | 80/258 | **123/258** |
| 86 tấm chọn cấu hình, số tấm thêm được bộ | 46 | **52** |
| 60 tấm khó, lượt thành công | 22/180 | **39/180** |
| 60 tấm khó, số tấm thêm được bộ | 13 | **18** |
| 86 tấm xác nhận, cả bộ giải, 4 nhân 116 giây | 1.736 bộ, 85,01% | **1.745 bộ, 85,66%** |

Ở dòng cuối có 12 tấm tăng, 71 tấm giữ và 3 tấm giảm. Nhóm chạy lại ba tấm giảm, mỗi tấm năm lượt 60 giây trên một nhân. Cả hai bản chỉ thành công 0 đến 1 lượt, nên các tấm này được hay mất một bộ chủ yếu do may rủi.

### Đo trên 200 tấm kiểm chứng

Mỗi tấm dùng 4 nhân và 116 giây trên Modal. Bản trước được đo ngày 24/12, bản mới ngày 25/12, cùng cấu hình máy.

| Nhóm | Khớp đầu làn | Có cả hai kiểu mép | Tăng / giữ / giảm |
|---|---:|---:|---:|
| 48 tấm đầu | 978 bộ, 86,19% | 981 bộ, 86,48% | 3 / 45 / 0 |
| 152 tấm còn lại | 3.007 bộ, 85,99% | 3.015 bộ, 86,21% | 9 / 142 / 1 |
| **Đủ 200 tấm** | **3.985 bộ, 86,04%** | **3.996 bộ, 86,27%** | **12 / 187 / 1** |

Vải thừa giảm từ 251,355 xuống 247,078 m². Cả 200 sơ đồ hợp lệ, khe nhỏ nhất 1,010 mm, lâu nhất 115,51 giây. Mẫu 277, trước đây kẹt ở 22 bộ, nay được 23. [Kết quả từng tấm](../local/research/results/2026-12-25-mep-lan/holdout-200.csv).

### Đo trên 1.000 tấm công khai

Mốc so là lần chạy 1.000 tấm ngày 24/12 với bản ghép làn đầu. Lần này nhóm chạy lại 849 tấm. 151 tấm còn lại giữ số cũ, vì bộ kế tiếp của chúng cần trên 92% vải. Trong 31 tấm cùng nhóm đó đã được chạy lại, không tấm nào đổi số bộ.

| Nhóm | Bản đầu, 110 giây | Bản mới, 116 giây | Tăng / giữ / giảm |
|---|---:|---:|---:|
| 200 tấm kiểm chứng | 3.928 bộ, 84,79% | 3.996 bộ, 86,27% | 68 / 132 / 0 |
| 800 tấm huấn luyện | 15.769 bộ, 84,88% | 16.000 bộ, 86,21% | 229 / 571 / 0 |
| **1.000 tấm** | **19.697 bộ, 84,86%** | **19.996 bộ, 86,22%** | **297 / 703 / 0** |

Vải thừa giảm từ 1.362,29 xuống 1.239,84 m². Cả 849 sơ đồ mới đều hợp lệ, khe nhỏ nhất 1,010 mm, lâu nhất 115,61 giây. [Kết quả từng tấm](../local/research/results/2026-12-25-mep-lan/eval-1000.csv).

### Các cách đã thử trong đợt này nhưng không giúp thêm

Các dòng ghi mm là mức thay đổi trung bình của chiều dài kế hoạch hoặc bản nháp, số âm là ngắn hơn. Sai số chuẩn ghi sau dấu ±.

- Tháo một vùng của bản nháp rồi lấp lại: ngắn hơn 9 mm sau 12 giây, quá ít so với thời gian bỏ ra.
- Cắt làn ở cả hai đầu thay cho một đầu: ngắn hơn 1,4 mm.
- Góc 0,25°, dải 0,4 mm hoặc giữ nhiều chu kỳ hơn: ngắn hơn 2 đến 6 mm.
- Giữ thêm các làn có hai đầu phẳng hơn: 124 lượt trên 258, so với 127.
- Hai hàng cùng hướng cài vào nhau: 128 lượt, so với 122. Kế hoạch ngắn hơn 13,7 mm nhưng mức chênh lượt còn trong nhiễu.
- Cài sẵn mảnh còn thiếu vào mối nối lúc lập kế hoạch: kế hoạch ngắn hơn 141 mm, nhưng bản nháp thật dài hơn 13 đến 22 mm.
- Giảm giá của mảnh nhỏ khi lập kế hoạch: bản nháp dài hơn 13 mm.
- Khóa nhịp hai hàng ở mọi tiến trình: bản nháp dài hơn 31 mm (±8).
- Năm đoạn thay cho bốn: dài hơn 6 mm (±5).
- Mức phạt đầu làn 20%/35% hoặc 30%/45%: ngắn hơn 6 đến 7 mm, nhỏ hơn sai số (±7 đến 9).

### Phần còn lại nằm ở đâu?

Tính trên 200 tấm kiểm chứng với bản thêm kiểu mép làn, xét lượng vải mà bộ kế tiếp cần dùng:

| Bộ kế tiếp cần | Số tấm | Tỷ lệ trung bình nếu giải được tất cả |
|---:|---:|---:|
| Đến 88% | 7 | 86,52% |
| Đến 89% | 22 | 86,95% |
| Đến 90% | 46 | 87,54% |
| Đến 92% | 125 | 89,45% |

Đây là phép tính số học, không phải dự báo. Muốn đạt 87% cần thêm khoảng 28 bộ, nên chương trình phải xếp được cả những sơ đồ khít trên 89%.

Trên 1.000 tấm, 30 tấm còn dưới 80% đều có bộ rất to, mỗi tấm chỉ 5 đến 8 bộ. Thêm một bộ ở loại này đáng khoảng 13 điểm cho riêng tấm đó. Nhóm thử 51 tấm huấn luyện có từ 12 bộ trở xuống và bộ kế tiếp cần dưới 90% vải, mỗi tấm một nhân 40 giây. Không tấm nào thêm được bộ, và bản nháp trung bình còn dài hơn tấm khoảng 280 mm. Tăng thời gian đặt mặt bằng tự do từ 4,8 lên 10 hoặc 16 giây không giúp (dài hơn 5 và 10 mm, sai số ±9). Giảm xuống dưới 0,5 giây thì kém hẳn, dài hơn khoảng 40 mm.

## Sửa cục bộ bản nháp

Trước đây mỗi thay đổi trong kế hoạch đều phải dựng lại bản nháp từ đầu. Các mảnh nhỏ khi đó rơi vào chỗ khác hẳn, nên một thay đổi tốt vài mm thường bị lẫn trong dao động của lần lấp mới. Bản này giữ nguyên bản nháp và chỉ sửa từng chỗ. Mã nằm ở [patch.hpp](../engine/patch.hpp).

1. **Đặt vách.** Vách đứng trước đầu phải của bản nháp 10 mm. Mảnh nào vượt qua vách thì được lấy ra và nằm chờ.
2. **Mở một cửa sổ nhỏ.** Cửa sổ rộng 80 đến 520 mm, ưu tiên chỗ có khoảng trống lớn. Lấy tối đa 14 mảnh trong đó ra. Trong 30% số bước, mảnh thuộc làn cũng được lấy ra.
3. **Xếp lại.** Mảnh vừa lấy ra và mảnh đang chờ được đặt lại, mảnh lớn trước, vào chỗ khít nhất. Kết quả được nhận nếu diện tích mảnh còn chờ giảm, hoặc nếu các khoảng trống nhỏ gộp thành khoảng lớn hơn. Lúc đầu chương trình nhận cả bước hơi kém rồi siết dần.
4. **Khi không còn mảnh nào chờ**, bản nháp đã ngắn hơn ít nhất 10 mm. Vách lại dịch vào 10 mm.

Từ 40% thời gian của mỗi tiến trình, tối đa mười bản nháp **chạy đua**. Mỗi bản được chấm theo chiều dài hiện có trừ đi phần thường còn rút ngắn được sau chừng ấy giây. Đường này đo trên tấm huấn luyện. Bản kém bị loại, bản mới được sinh ra từ các bản dẫn đầu. Bước nén và kiểm tra khe phía sau không đổi, nên sơ đồ trả về vẫn đúng khe trên đường biên gốc.

### Kết quả đo

Đo trên Modal, mỗi tấm 4 nhân và 116 giây. Cả 1.000 tấm đều chạy mới.

| Nhóm | Thêm kiểu mép | Sửa cục bộ | Tăng / giữ / giảm |
|---|---:|---:|---:|
| 48 tấm đầu | 981 bộ, 86,48% | 982 bộ, 86,55% | 1 / 47 / 0 |
| 152 tấm còn lại | 3.015 bộ, 86,21% | 3.019 bộ, 86,31% | 5 / 146 / 1 |
| **Đủ 200 tấm kiểm chứng** | **3.996 bộ, 86,27%** | **4.001 bộ, 86,37%** | **6 / 193 / 1** |
| 800 tấm huấn luyện | 16.000 bộ, 86,21% | 16.044 bộ, 86,46% | 53 / 738 / 9 |
| **1.000 tấm** | **19.996 bộ, 86,22%** | **20.045 bộ, 86,44%** | **59 / 931 / 10** |

Vải thừa trên 1.000 tấm giảm từ 1.239,84 xuống 1.220,37 m², trên 200 tấm kiểm chứng từ 247,08 xuống 245,38 m². Mọi sơ đồ hợp lệ, khe nhỏ nhất 1,010 mm, trung vị 115,39 giây, lâu nhất 115,75 giây. Nhóm chỉnh thuật toán trên một phần của 800 tấm huấn luyện, nên mức tăng 0,25 điểm ở đó có thể hơi đẹp hơn thực tế. Mức tăng 0,10 điểm trên 200 tấm kiểm chứng có sai số chuẩn 0,05. Kết quả từng tấm: [200 tấm](../local/research/results/2026-12-25-sua-cuc-bo/holdout-200.csv), [1.000 tấm](../local/research/results/2026-12-25-sua-cuc-bo/eval-1000.csv).

Ở lượt sàng 86 tấm huấn luyện, mỗi tấm hai lượt, một nhân 40 giây, sửa cục bộ nâng số lượt thêm được bộ từ 79 lên khoảng 100 đến 105 trên 172.

### Cách này còn đi được bao xa?

Không nhiều nếu chỉ thêm thời gian tính. Mỗi lần nhân đôi lượng tính thêm khoảng 0,06 điểm phần trăm. Gộp mọi lượt thử của đợt này trên 231 tấm, tức gấp khoảng năm lần một lượt thi, nhóm tấm đó chỉ từ 85,77% lên 86,01%. Muốn đạt 87%, bản nháp còn phải ngắn thêm khoảng 35 đến 60 mm mỗi tấm.

Phần mất lớn nhất là lúc chồng làn theo khổ 1.500 mm. Kế hoạch tối ưu, chưa tính mối nối, đã dài hơn mức lặp khít lý tưởng 76 đến 205 mm trên các tấm khó. Trộn hai loại rập lớn trong cùng một ô lặp không lấp được phần này: ở 47 trên 48 cặp đã ước lượng, ô trộn kém khít hơn để riêng từng loại.

Danh sách đầy đủ các cách đã thử mà không tăng nằm ở mục 2.7 của [THI-NGHIEM.md](../THI-NGHIEM.md).

## Chia dải độc lập

Kế hoạch chia đoạn đổi loại rập trên cả khổ vải cùng một lúc, nên mỗi lần đổi mất một mối nối dài 1.500 mm. [bands.hpp](../engine/bands.hpp) cắt khổ vải thành hai, ba hoặc bốn dải ngang. Mỗi dải có chuỗi làn riêng chạy từ đầu tới cuối tấm, nên đổi loại rập ở dải nào thì chỉ hở ở dải đó.

Cách này thay cho mặt bằng tự do. Phần cũ còn có một lỗi: nó dựng làn khóa nhịp bằng hàm của làn thường, nên kế hoạch có làn khóa nhịp không khớp với bản nháp.

Trên 200 tấm kiểm chứng: 4.001 → 4.009 bộ, 86,37% → 86,60%, vải thừa 245,377 → 241,173 m². Có 9 tấm tăng, 190 tấm giữ và 1 tấm giảm. [Kết quả từng tấm](../local/research/results/2026-12-25-xep-thang/holdout-200.csv).

## Khổ cao hơn, ép sớm và gỡ từng nhóm mảnh

Đây là bản đang có trong mã. Nó sửa ba chỗ yếu của các bản trước.

1. **Chiều cao các làn hiếm khi cộng lại vừa đúng 1.500 mm.** Trước đây cách chồng nào cao hơn khổ vài mm cũng bị bỏ ngay khi lập kế hoạch, dù khe giữa các làn thường còn co lại được. Nay ba tiến trình lập kế hoạch và xếp nháp trên tấm cao hơn 12, 8 và 16 mm. Bước ép bằng đường biên thật rút chiều cao thừa và chiều dài thừa cùng lúc.
2. **Chiều dài bản nháp không cho biết bản nào sẽ vừa.** Nay mỗi bản nháp chỉ được sửa 0,25 đến 2 giây rồi ép thử ngay vào tấm thật. Mức chồng lấn còn lại quyết định bản nào đi tiếp. Trước đây bước ép chỉ chạy khi bản nháp đã đủ ngắn, và tám chuỗi ủ nhiệt chiếm phần lớn thời gian.
3. **Lắc cả tấm thường đưa sơ đồ về đúng chỗ cũ.** Khi sơ đồ chỉ còn chồng nhẹ, [polish.hpp](../engine/polish.hpp) nhấc tối đa chín mảnh quanh một chỗ đang chồng và xếp lại chúng theo cách khác trên lưới 2 mm. Các mảnh trong vòng 120 mm được nhường chỗ. Chỉ giữ thay đổi nào làm giảm chồng lấn.

### Mỗi phần giúp bao nhiêu?

Đo trên 75 tấm huấn luyện khó, mỗi lượt một nhân và 40 giây:

| Cấu hình | Lượt thêm được bộ |
|---|---:|
| Chia dải, bản trước | 19/225, 8% |
| Ép sớm, xếp hạng theo mức chồng lấn còn lại | 33/225, 15% |
| Thêm gỡ từng nhóm mảnh, phần chừa thêm của khe nhỏ lại | 33/225, 15% |
| Thêm các cách chồng làn cao hơn khổ 9 mm | 38/150, 25% |
| Cả bản nháp nằm trên khổ cao hơn 12 mm | 42/150, 28% |
| Lập kế hoạch ngắn hơn, đua từ 10% thời gian thay cho 35% | 43/150, 29% |
| Bản chốt sau khi dọn mã, lượt 46 giây | 96/300, 32% |

Ở phép đo này, riêng gỡ từng nhóm mảnh chưa thêm được lượt nào. Nhóm giữ nó vì khi chạy tiếp 24 giây từ cùng các sơ đồ gần xong, nó giải được 91 trên 267 lượt, cách gỡ cũ giải được 68.

### Đo trên 200 tấm kiểm chứng

Mỗi tấm dùng 4 nhân và 116 giây trên Modal. Hai bản đo cùng ngày 25/12, cùng cấu hình máy. Mọi tham số được chọn trên tấm huấn luyện.

| Nhóm | Chia dải | Bản mới | Tăng / giữ / giảm |
|---|---:|---:|---:|
| 48 tấm đầu | 985 bộ, 86,78% | 989 bộ, 87,13% | 4 / 44 / 0 |
| 152 tấm còn lại | 3.024 bộ, 86,54% | 3.039 bộ, 87,00% | 15 / 137 / 0 |
| **Đủ 200 tấm** | **4.009 bộ, 86,60%** | **4.028 bộ, 87,03%** | **19 / 181 / 0** |

Vải thừa giảm từ 241,173 xuống 233,509 m². Mức tăng 0,43 điểm có sai số chuẩn 0,11. Trung vị 115,4 giây, lâu nhất 115,85 giây. [Kết quả từng tấm](../local/research/results/2026-12-25-xep-thang/holdout-200-kho-cao-hon.csv).

Đo lại lần hai với cùng mã và cùng cấu hình máy được 4.024 bộ, 86,95%, vải thừa 234,967 m²: 15 tấm tăng so với bản chia dải, không tấm nào giảm. Mức của bản này vì vậy là khoảng 87,0%, hai lượt nằm hai bên mốc 87%. Trên máy nhà, 5 trong 6 tấm giải lại đạt đúng số bộ mới.

Trên 100 tấm huấn luyện chưa dùng để chỉnh, bản thử trước khi dọn mã đạt 2.109 bộ, 86,35%, so với 2.101 bộ, 85,88% của bản chia dải. Có 8 tấm tăng và không tấm nào giảm. Bản này chưa được đo trên đủ 1.000 tấm.

### Khe dự phòng

Cả 200 sơ đồ hợp lệ. Khe nhỏ nhất là 1,0005 mm, các bản trước là 1,010 mm. Đề yêu cầu 1 mm và cho sai số 0,000001 mm. Phần chừa thêm này do nhóm tự đặt, khe của đề không đổi. Đo riêng trên tấm huấn luyện, giảm phần chừa gần như không thêm được bộ (123 lượt so với 124 trên 172). Muốn chừa nhiều hơn thì sửa `aim`, `wall` và `miss` trong [relocate.hpp](../engine/relocate.hpp).

Danh sách các cách đã thử mà không tăng nằm ở mục 2.9 của [THI-NGHIEM.md](../THI-NGHIEM.md).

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
