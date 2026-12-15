# Giác thêm một bộ rập trên khổ vải cố định

[Thuyết minh S1](DE-CUONG-S1.md) · [Bảng 200 mẫu](../models/benchmarks/evaluation.csv) · [Tổng hợp](../models/benchmarks/evaluation.json)

## Tiêu chí chọn phương pháp

Với diện tích một bộ là A, mỗi bộ trọn vẹn làm giảm WA đúng A mm². Xếp thêm một mảnh rời không làm thay đổi điểm. Khi so sánh hai phiên bản trên nhiều mã hàng, cần cộng WA theo diện tích thực của từng bộ. Chỉ cộng số bộ có thể dẫn đến chọn nhầm phiên bản.

SeamNest giữ phương án hợp lệ tốt nhất. Mỗi lượt cải thiện tìm cách xếp thêm trọn một bộ. Khi thử thất bại, diện tích đã đặt giúp chọn thứ tự cho lượt sau. Tất cả số liệu dưới đây dùng dữ liệu công khai của [IT Hackathon 2026](https://github.com/miqua2308/ITHackathon).

## Các hướng đã đối chiếu

Các công trình dưới đây có bài toán, kích thước và điều kiện xoay khác nhau. Bảng ghi ý tưởng đã tham khảo và cách áp dụng tại ShipCODE. Không lấy điểm số của các công trình làm mốc so sánh với IU.

| Hướng và tài liệu | Quyết định cho SeamNest |
|---|---|
| [Tổng quan về xếp hình bất quy tắc](https://www.frontiersin.org/journals/mechanical-engineering/articles/10.3389/fmech.2022.966691/full) | Tách ba việc có thể đo riêng gồm mô tả hình, chọn vị trí và cải thiện thứ tự. |
| [Burke và cộng sự, no-fit polygon](https://dspace.stir.ac.uk/handle/1893/15777?mode=simple) và [mở rộng cho đoạn thẳng và cung tròn](https://doi.org/10.1287/opre.1090.0770) | Với mỗi độ lệch dọc, lấy độ dịch ngang an toàn từ hiệu biên lớn nhất. Đây chỉ là biên tiếp cận từ một phía. Chưa tính toàn bộ đa giác cấm và các hốc bên trong nó. |
| [Umetani và Murakami, tìm kiếm theo đường quét](https://arxiv.org/abs/2104.04525) | Lưu các khoảng trống trên từng dải. Tính biên ngoài của cả dải để giữ cả đỉnh nhọn nằm giữa hai đường quét. |
| [Elkeran, ghép cặp](https://doi.org/10.1016/j.ejor.2013.06.020) và [xếp tuần hoàn số lượng lớn](https://www.sciencedirect.com/science/article/abs/pii/S0377221707009320) | Thử ghép hai bản sao quay ngược đầu và căn rập theo dải có sẵn. Ghép cứng có thể làm mất vị trí tốt cho mảnh đơn nên giữ cả hai lựa chọn. |
| [PackingSolver, tìm kiếm trên cây](https://fontanf.github.io/packingsolver/internals/irregular/tree_search.html) | Tham khảo cách tính điểm diện tích bị kẹt khi xây dựng lời giải. Bộ giải hiện tại đổi thứ tự và trọng số sau mỗi lần dựng, chưa lưu đồng thời nhiều nhánh cây. |
| [Sparrow, chuỗi bài toán khả thi](https://arxiv.org/html/2509.13329v1) và [mã nguồn](https://github.com/JeroenGar/sparrow) | Giữ kích thước tấm cố định, tăng mục tiêu thêm một bộ. Lượt thử có thể dừng giữa chừng mà vẫn giữ được nghiệm đã kiểm tra. Chưa triển khai cơ chế gỡ chồng lấn liên tục của Sparrow. |
| [jagua-rs, tách hình học khỏi tối ưu](https://arxiv.org/abs/2508.08341) | Bộ dựng C++ có thể thay cách tính điểm độc lập với bộ kiểm tra tọa độ Python. Một chương trình NumPy riêng kiểm lại các tệp đa giác. |
| [Gomes và Oliveira, mô phỏng luyện kim và quy hoạch tuyến tính](https://doi.org/10.1016/j.ejor.2004.09.008) và [quy hoạch nguyên theo lát dọc](https://www.sciencedirect.com/science/article/pii/S0377221723006148) | Hướng tiếp theo là cố định phần đã xếp tốt, chọn một vùng nhỏ và giải lại vùng đó. Chưa đưa trình giải quy hoạch nguyên vào bản thi. Cần đo cả chi phí khởi tạo trong giới hạn 120 giây. |
| [Học tăng cường có thông tin hình học](https://arxiv.org/abs/2606.10611) | Bài báo nêu khác biệt khi tăng từ 4 lên 8 đa giác. Các sơ đồ ở đây có thể gồm hàng trăm mảnh. Dùng học máy cho việc ưu tiên chiến lược, còn tọa độ do thuật toán hình học quyết định. |

## Từ rập đến vị trí đặt

**Khe theo khoảng cách Euclid.** Với khe g, trong các lượt theo dải, mỗi bên dành bán kính r = (g + 0,01) / 2 mm. Một đoạn thẳng quét bởi đĩa tròn có hai đoạn song song cách cạnh gốc r và hai đầu tròn. Trên mỗi dải ngang, bộ giải tính các giao điểm với hai đường biên dải và khoảng phủ của đĩa tại từng đỉnh. Với mảnh tròn, bán kính mới bằng bán kính ban đầu cộng r. Hai góc xiên có thể sát hơn so với đệm bằng hình vuông. Khung vải cũng được mở rộng tương ứng để mảnh gốc chạm mép được. Do lấy bao trái và phải trên từng dải, một số hốc lõm vẫn bị bỏ qua.

**Ưu tiên cạnh và dải.** Khi đặt mảnh sát mép vải, chỉ còn một phía tiếp giáp với dải khác. Cách thứ hai thưởng thêm cho mảnh cùng loại có đầu hoặc cuối dải trùng với vị trí đã dùng. Mức thưởng ở mép tỷ lệ với căn bậc hai diện tích rập. Một biến thể ưu tiên nằm dọc chiều dài tấm cho mảnh lớn. Điểm thưởng được tính cả khi loại sớm vị trí. Các mức thưởng chỉ đổi thứ tự ưu tiên, không làm giảm khe an toàn.

**Duyệt khe nhanh hơn.** Gọi [a, b] là khoảng trống trên một hàng và [l, r] là phần mảnh phủ hàng đó khi tọa độ ngang bằng 0. Điều kiện để đặt trọn mảnh trong khoảng là a − l ≤ x ≤ b − r. Sau khi một số hàng đã đạt, lưu giá trị nhỏ nhất của b − r. Khi cần dịch sang phải, chỉ phải kiểm lại các hàng đó nếu x vượt giá trị đã lưu. Duyệt từ hai đầu vào giữa. Nếu một hàng hết mọi khoảng về bên phải thì các khoảng tiếp theo của hàng neo cũng không thể giúp trong lượt này.

**Các trường hợp đều.** Với một loại chữ nhật, xét cả hai hướng chia tấm thành hai vùng, xoay vùng thứ hai 90°. Với một loại hình tròn, thử dịch hàng chẵn theo phần chiều dài còn dư. Khoảng cách dọc giữa hai hàng bằng √(p² − s²), trong đó p là đường kính cộng khe và 0 ≤ s ≤ p/2 là độ dịch ngang. Mỗi kết quả phải đủ bội số lượng mảnh của một bộ.

## Cận trên có tính khe cắt

Phần này dùng đúng dung sai của đề, tách riêng phần chừa thêm 0,01 mm của bộ dựng. Gọi ε = 10⁻⁶ mm, r = (g − ε)/2, l = L + 2ε, w = W + 2ε. Một bộ có m mảnh kể cả bản sao, tổng diện tích A và tổng chu vi **bao lồi** P. Với hình tròn bán kính R, cộng 2πR vào P.

Khi nở mỗi mảnh thêm một đĩa bán kính r, phần trong của các hình nở không giao nhau. Tất cả nằm trong hình chữ nhật l × w đã nở cùng bán kính. Theo [công thức Steiner trong mặt phẳng](https://www.math.utah.edu/~treiberg/MixedAreaSlides.pdf#page=20), diện tích tấm sau khi nở bằng lw + 2r(l + w) + πr².

Với mảnh lồi, diện tích tăng đúng r lần chu vi cộng πr². Để dùng được cho rập lõm liên thông, nhóm dùng lập luận sau.

1. Cộng Minkowski một đoạn dài d vào mảnh. Mỗi lát cắt song song với đoạn và có giao với mảnh tăng chiều dài ít nhất d. Nếu lát cắt chỉ là một khoảng thì tăng đúng d.
2. Hình chiếu vuông góc của mảnh liên thông là một khoảng, trùng với hình chiếu của bao lồi. Tích phân theo các lát cắt cho thấy diện tích tăng ít nhất bằng mức tăng của bao lồi.
3. Sau khi cộng đoạn, hình vẫn liên thông và bao lồi mới bằng bao lồi cũ cộng cùng đoạn. Có thể lặp lại cho tổng nhiều đoạn. Một đa giác đều có số cạnh chẵn là tổng các đoạn theo mỗi cặp cạnh đối, tới một phép tịnh tiến. Cho các đa giác đều nội tiếp tiến tới đĩa tròn. Mức tăng diện tích của mảnh khi cộng đĩa ít nhất bằng mức tăng của bao lồi khi cộng đĩa.

Suy ra cận dùng trong [geometry.py](../engine/geometry.py).

```text
n ≤ floor(min(lw / A, (lw + 2r(l + w) + πr²) / (A + rP + mπr²)))
```

Cận mới giảm một bộ ở 15/200 mẫu so với cận dựa vào đường kính. Không mẫu nào trong 200 mẫu chạm cận. Chỉ khi một phương án hợp lệ đạt cận mới có thể kết luận tối ưu về số bộ trên tấm đó. Hết thời gian hoặc thử nhiều lượt thất bại đều chưa đủ để kết luận.

## Thử từng cách xếp trên 48 mẫu

Dùng 48 dòng đầu của [kết quả phiên bản trước](../models/benchmarks/previous.csv) để chỉnh tham số. Với từng đầu vào, đặt mục tiêu cao hơn phiên bản đó một bộ, dựng lại từ đầu, thử 12 lượt cho mỗi cấu hình, tối đa 15 giây **riêng từng cấu hình**. Không nạp tọa độ cũ. [Bảng chi tiết](../models/benchmarks/pilot.csv) ghi số bộ thêm được. Số 0 nghĩa là lượt đó không vượt mốc. Công cụ chẩn đoán này tách riêng khỏi đường chạy thi.

| Mã | Cách tính vị trí | Dải yêu cầu (mm) | Mẫu tăng số bộ |
|---|---|---:|---:|
| 11 | Cân bằng biên | 2 | 0 |
| 14 | Bám mép vải | 2 | 14 |
| 15 | Căn theo dải | 2 | 17 |
| 17 | Căn dải theo biên cong | 2 | 18 |
| 18 | Ưu tiên chiều dài | 2,5 | 17 |
| 16 | Ghép cặp sát mép | 3 | 4 |
| 19 | Ép biên cong | 1,4 | 13 |

Bốn dòng đầu dùng cùng độ rộng dải để so sánh cách tính vị trí. Ba dòng sau thay cả độ rộng dải. Hợp các trường hợp thành công cho 21 mẫu khác nhau. Không thể cộng số lần thành công vì nhiều chiến lược cùng cải thiện một mẫu. Các thử nghiệm mở rộng góc, trộn nhóm rập và tăng lượt tìm ở cấu hình cũ cho ít lợi ích hơn trên nhóm thử.

## Tách vai trò của mô hình

Tạo 3.000 nhãn bằng cách chạy độc lập các cách 11, 17 và 18 trên 1.000 đầu vào, dải 3 mm, chưa sửa thứ tự. Kiểm tra hình học trước khi lưu số bộ. Hai bộ hồi quy XGBoost dự đoán chênh lệch tỷ lệ tận dụng so với cách 11. Tên tệp chỉ dùng để ghép kết quả. Mỗi lần giải vẫn thử cả ba cách nếu còn thời gian.

Trên 800 mẫu huấn luyện, chia 5 phần để so sánh 16 đặc trưng hình học với 22 đặc trưng có thêm xếp thử. Mỗi bộ thử ba cặp độ sâu và số cây gồm (2, 36), (3, 68), (4, 100). Tiêu chí chọn là tỷ lệ tận dụng trung bình khi ra quyết định trên phần để riêng. [Kết quả kiểm định chéo](../models/benchmarks/metrics.json) chọn 16 đặc trưng, độ sâu 2, mỗi bộ hồi quy 36 cây. Bản chạy hiện tại bỏ được ba lượt thăm dò.

Trên 200 mẫu còn lại, dùng cố định cách 17 đạt 78,9316%. Lượt đầu theo mô hình đạt 78,9039%, thấp hơn 0,0277 điểm phần trăm. Mô hình chọn đúng hoặc đồng hạng tốt nhất 186/200 lần. So trực tiếp với cách 17, có 199 lần bằng nhau và 1 lần kém hơn. Thay ba cách khởi tạo và tìm thêm bộ mới đem lại phần lớn cải thiện. Chưa có bằng chứng cho thấy bộ chọn học máy vượt cách cố định trên tập này.

## Tái lập phép đo

```sh
npm run data
npm run train
npm run evaluate -- --pilot --workers 3
npm run evaluate -- --workers 4 --save
.venv/bin/python tests/audit_polygons.py --all
```

Lệnh đo 200 mẫu dùng ngân sách **chung 15 giây cho mỗi đầu vào**, không dùng cột kết quả trước để chọn mục tiêu. Kiểm tra kết quả lượt đầu với nhãn đã lưu, kiểm tra JSON sau khi ghi và đọc lại, rồi dùng chương trình độc lập đối chiếu lại mọi đỉnh. [Đối chiếu trước và sau](../models/benchmarks/evaluation.json) có hai nhóm riêng. Nhóm 48 mẫu dùng chỉnh tham số tăng 21 bộ. Nhóm 152 mẫu còn lại tăng 49 bộ, giảm 20,305 m² vải thừa. Tất cả thuộc dữ liệu công khai đã dùng so sánh phiên bản, chưa có điểm của bộ test ẩn.

## Khi nào nên chạy Chuyên sâu

Trên 48 mẫu chỉnh tham số, sau khi có kết quả Cân bằng, nhóm thử riêng cách 17 ở dải 0,8 mm với mục tiêu thêm một bộ. Sáu và 18 lượt không cải thiện mẫu nào. Với 52 lượt, chỉ mẫu `set_000545` tăng từ 15 lên 16 bộ. Chi phí trung bình riêng bước 52 lượt là 1,84 giây. Vì vậy bước này nằm trong Chuyên sâu. Bảng 200 mẫu phía trên chỉ tính kết quả Cân bằng.

```sh
npm run --silent solve -- data/iu/train/set_000545.json --quality deep --seconds 90 -o .cache/545.json
.venv/bin/python tests/audit_polygons.py data/iu/train/set_000545.json .cache/545.json
```
