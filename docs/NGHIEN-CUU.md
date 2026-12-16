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
| [Sparrow, chuỗi bài toán khả thi](https://arxiv.org/html/2509.13329v1) và [mã nguồn](https://github.com/JeroenGar/sparrow) | Giữ kích thước tấm cố định, tăng mục tiêu thêm một bộ. Lượt thử có thể dừng giữa chừng mà vẫn giữ được nghiệm đã kiểm tra. SeamNest tự tính các bước dịch chuyển và xoay bằng L-BFGS. |
| [jagua-rs, tách hình học khỏi tối ưu](https://arxiv.org/abs/2508.08341) | Bộ dựng C++ có thể thay cách tính điểm độc lập với bộ kiểm tra tọa độ Python. Một chương trình NumPy riêng kiểm lại các tệp đa giác. |
| [Gomes và Oliveira, mô phỏng luyện kim và quy hoạch tuyến tính](https://doi.org/10.1016/j.ejor.2004.09.008) và [quy hoạch nguyên theo lát dọc](https://www.sciencedirect.com/science/article/pii/S0377221723006148) | Hướng tiếp theo là cố định phần đã xếp tốt, chọn một vùng nhỏ và giải lại vùng đó. Chưa đưa trình giải quy hoạch nguyên vào bản thi. Cần đo cả chi phí khởi tạo trong giới hạn 120 giây. |
| [Học tăng cường có thông tin hình học](https://arxiv.org/abs/2606.10611) | Bài báo nêu khác biệt khi tăng từ 4 lên 8 đa giác. Các sơ đồ ở đây có thể gồm hàng trăm mảnh. Dùng học máy cho việc ưu tiên chiến lược, còn tọa độ do thuật toán hình học quyết định. |

## Nén liên tục để thêm bộ

Mẫu `set_000846` minh họa một giới hạn của cách xếp từng mảnh. Sau khi đặt 34 bộ, các khe còn lại nằm rải rác giữa các hàng. Bộ thứ 35 cần thêm 24 chi tiết. Nếu thử nới sơ đồ tạm thời rồi cho các chi tiết dịch và xoay cùng nhau, có thể thu được **35 bộ, 840 mảnh, tận dụng 85,91%** trên đúng tấm 6.000 × 1.500 mm.

Ý tưởng dựng một nghiệm trên dải dài hơn rồi thu dần vùng cho phép xuất phát từ cách tiếp cận khả thi của [Sparrow](https://arxiv.org/html/2509.13329v1). [Mô hình phi tuyến của PackingSolver](https://fontanf.github.io/packingsolver/internals/irregular/global_nonlinear_programming.html) cho thấy cách biểu diễn vị trí, góc xoay và điều kiện tách các phần lồi. Với hàng trăm chi tiết, SeamNest chọn giải gần đúng từng bước trên các tiếp xúc lân cận. Mã C++ trong [compact.hpp](../engine/compact.hpp) tự triển khai thuật toán. Khi một lượt thử thất bại, vẫn chưa thể kết luận bài toán vô nghiệm.

1. **Thử thêm một bộ.** Từ phương án tốt nhất có n bộ, dựng phương án đủ n + 1 bộ trên dải tạm dài hơn 5%. Ở chế độ Cân bằng, thử tối đa 60 thứ tự và bộ trọng số, dải ngang 1,6 mm. Giữ tối đa 6 phương án ngắn nhất trong số các phương án vượt chiều dài cho phép không quá 4,5%.
2. **Tìm chỗ cần dịch.** Quét hộp bao theo trục x. Với các cặp gần nhau, tính khoảng cách có dấu từ đỉnh đến cạnh gần nhất theo cả hai chiều, cộng bán kính nếu có mảnh tròn. Ràng buộc ở bốn mép được tính riêng. Các mảnh khóa có chuyển vị và góc xoay bổ sung bằng 0.
3. **Nén và xoay.** Mỗi mảnh tự do có hai biến dịch chuyển và một biến góc. Chuẩn hóa góc theo khoảng cách từ tâm tới đỉnh xa nhất. Giảm chiều dài tối đa 0,7% mỗi bước thông thường hoặc 0,5% ở lượt tinh. Tuyến tính hóa biến thiên khe tại vị trí hiện tại, rồi giảm tổng bình phương phần thiếu khe bằng [L-BFGS của Liu và Nocedal](https://users.iems.northwestern.edu/~nocedal/PDFfiles/limited-memory.pdf), lưu bảy cặp cập nhật. Dựng lại các tiếp xúc từ tọa độ mới sau mỗi bước. Nếu không tiến triển, chuyển sang phương án khác.
4. **Kiểm tra ở kích thước gốc.** Hai đa giác mảnh có thể cắt nhau dù không có đỉnh nằm trong nhau. Vì vậy bộ giải kiểm tra cả giao cạnh. Phương án xuất còn phải qua bộ kiểm tra độc lập với thuật toán nén, gồm phép quay, khe Euclid, mép vải và số lượng theo từng bộ. Giới hạn 15 giây áp dụng chung cho toàn bộ chế độ Cân bằng, trong đó bước nén dùng tối đa 6 giây. Khi hết giờ, vẫn giữ kết quả hợp lệ tốt nhất đã tìm được.

## Đọc đúng mốc 90%

Với mẫu có diện tích một bộ A, cần ít nhất ⌈0,9 × L × W / A⌉ bộ để riêng mẫu đó đạt 90%. Ví dụ, `set_000846` cần 37 bộ. Riêng `set_000493` có cận trên 7 bộ, tương ứng tối đa 88,42%. Mốc trung bình 90% trên cả tập vẫn có thể xét độc lập với yêu cầu từng mẫu đạt 90%.

Trên 200 tấm có tổng diện tích 1.800 m², mốc 90% cho phép thừa tối đa 180 m². Bản hiện tại thừa 334,421 m² nên cần xếp thêm **154,421 m²** rập đủ bộ. Nếu mỗi mẫu tăng tối đa k bộ mà vẫn tuân theo cận trên, ta có hai kịch bản sau.

| Điểm xuất phát | Thêm tối đa 1 bộ mỗi mẫu | Thêm tối đa 2 bộ mỗi mẫu |
|---|---:|---:|
| [Bản trước, 80,71%](../models/benchmarks/before-compaction.csv) | 85,91% | 90,61% |
| [Bản hiện tại, 81,42%](../models/benchmarks/evaluation.csv) | 86,62% | 91,28% |

Mỗi ô tính theo min(n + k, cận trên) cho từng tấm. Để tìm số bộ tối thiểu còn thiếu, giả sử có thể dùng hết số chỗ từ n đến cận trên. Xếp các chỗ này theo diện tích một bộ từ lớn đến nhỏ. Ngay cả 270 bộ lớn nhất cũng chỉ thêm 154,140 m². Phải có **ít nhất 271 bộ mới** để đủ diện tích. Nếu xếp hạng theo tổng diện tích tối đa có thể thêm trên mỗi tấm, cần cải thiện **ít nhất 102 mẫu**. Hai cận này được tính riêng. Chưa có sơ đồ chứng minh có thể đồng thời đạt cả hai. Cận trên trung bình 95,92% cũng chưa xét hết các khoảng trống do hình dạng rập.

Chạy `npm run evaluate -- --report-only` để tính lại trường `target90` trong [báo cáo](../models/benchmarks/evaluation.json). Số liệu giả định chỉ dùng để phân tích. Bộ giải không đọc kết quả của 200 mẫu để chọn cách xếp.

### Thử nghiệm sau khi nén

Trên 48 mẫu chỉnh tham số, nhóm thử cho mảnh lấp một khe có một phần thông ra ngoài vùng đã xếp. Với dải 1,6 mm, tối đa 60 lượt xây dựng và 6 giây, 19 mẫu có phương án tạm đủ bộ để thử nén, nhưng không mẫu nào thêm được bộ hợp lệ so với bản 81,42%. Trên 19 mẫu đó, hai thử nghiệm riêng gồm tăng số bước L-BFGS và giới hạn mức dịch chuyển, xoay trong mỗi lần cập nhật cũng không xếp thêm được bộ nào trong 8 giây mỗi mẫu. Vì vậy bản hiện tại giữ cách chọn khe ban đầu.

Hướng thử tiếp theo là tìm cụm mảnh còn vi phạm khoảng cách sau khi nén, giữ cố định phần ở xa, rồi tháo và xếp lại cụm đó theo thứ tự khác. Cách này cho phép hai mảnh đổi vị trí khi các bước dịch chuyển nhỏ đã bị chặn.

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

## Thử từng cách xếp trên 48 mẫu trước khi thêm bước nén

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

Lệnh đo 200 mẫu dùng ngân sách **chung 15 giây cho mỗi đầu vào**, không dùng cột kết quả trước để chọn mục tiêu. Kiểm tra kết quả lượt đầu với nhãn đã lưu, kiểm tra JSON sau khi ghi và đọc lại, rồi dùng chương trình độc lập đối chiếu lại mọi đỉnh. [Đối chiếu trước và sau](../models/benchmarks/evaluation.json) có hai nhóm riêng. So với phiên bản 80,71%, nhóm 48 mẫu dùng chỉnh tham số tăng 10 bộ. Nhóm 152 mẫu còn lại tăng 27 bộ, giảm 9,499 m² vải thừa. Tất cả thuộc dữ liệu công khai đã dùng so sánh phiên bản, chưa có điểm của bộ test ẩn.

## Đối chứng về độ mịn trước khi thêm bước nén

Ở phiên bản 80,71%, trên 48 mẫu chỉnh tham số, sau khi có kết quả Cân bằng, nhóm thử riêng cách 17 ở dải 0,8 mm với mục tiêu thêm một bộ. Sáu và 18 lượt không cải thiện mẫu nào. Với 52 lượt, chỉ mẫu `set_000545` tăng từ 15 lên 16 bộ. Chi phí trung bình riêng bước 52 lượt là 1,84 giây. Vì vậy bước này nằm trong Chuyên sâu. Ở bản hiện tại, bước nén trong chế độ Cân bằng cũng đã xếp được 16 bộ trên mẫu đó.

```sh
npm run --silent solve -- data/iu/train/set_000545.json --quality deep --seconds 90 -o .cache/545.json
.venv/bin/python tests/audit_polygons.py data/iu/train/set_000545.json .cache/545.json
```
