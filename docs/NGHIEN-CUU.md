# Xếp thêm một bộ rập trên khổ vải cố định

[Thuyết minh S1](DE-CUONG-S1.md) · [Cân bằng trên web](CAN-BANG-15.md) · [Bảng 200 mẫu](../models/benchmarks/balanced-15.csv) · [Tổng hợp](../models/benchmarks/balanced-15.json)

## Lịch thi đấu 110 giây

Trong lần đo [lịch mới](LICH-THI-DAU.md), nhóm đạt 3.873 bộ, tỷ lệ sử dụng vải trung bình 83,7274% và tổng WA 292,9064 m². So với mốc 3.869 bộ của ALNS, nhóm xếp thêm 4 bộ, giảm 1,3966 m² vải thừa và tăng 0,0776 điểm phần trăm. Các lượt sau khi hoàn tất ALNS và thử thứ tự cột trực tiếp xếp thêm 2 bộ, tương ứng 0,5027 m². Thời gian giải trung bình tăng từ 42,17 lên 56,55 giây mỗi mẫu.

## Mốc đối chứng trên web

Chế độ Cân bằng 15 giây đạt 3.833 bộ, tận dụng 82,9762% vải, tổng WA 306,428 m². [Đối chiếu lịch xếp trên cùng 200 mẫu](CAN-BANG-15.md) ghi cả hai mẫu giảm và thời gian tăng. Ở chế độ Thi đấu 110 giây, [lượt xếp lại từng nhóm rập bằng ALNS](ALNS.md) đạt 83,6498% trên 200 tấm. Riêng ALNS giảm 2,4777 m² so với sơ đồ ngay trước lượt này. Các phần dưới đây ghi kết quả của từng phiên bản tại thời điểm thử nghiệm.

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
| [PackingSolver, tìm kiếm trên cây](https://fontanf.github.io/packingsolver/internals/irregular/tree_search.html) | Giữ nhiều cách xếp dở dang và tính điểm theo phần vải đã dùng sau mỗi loại mảnh. |
| [Sparrow, chuỗi bài toán khả thi](https://arxiv.org/html/2509.13329v1) và [mã nguồn](https://github.com/JeroenGar/sparrow) | Giữ kích thước tấm cố định, tăng mục tiêu thêm một bộ. Lượt thử có thể dừng giữa chừng mà vẫn giữ được nghiệm đã kiểm tra. SeamNest tự tính các bước dịch chuyển và xoay bằng L-BFGS. |
| [jagua-rs, tách hình học khỏi tối ưu](https://arxiv.org/abs/2508.08341) | Bộ dựng C++ có thể thay cách tính điểm độc lập với bộ kiểm tra tọa độ Python. Một chương trình NumPy riêng kiểm lại các tệp đa giác. |
| [Gomes và Oliveira, mô phỏng luyện kim và quy hoạch tuyến tính](https://doi.org/10.1016/j.ejor.2004.09.008) và [quy hoạch nguyên theo lát dọc](https://www.sciencedirect.com/science/article/pii/S0377221723006148) | Hướng tiếp theo là cố định phần đã xếp tốt, chọn một vùng nhỏ và giải lại vùng đó. Chưa đưa trình giải quy hoạch nguyên vào bản thi. Cần đo cả chi phí khởi tạo trong giới hạn 120 giây. |
| [Học tăng cường có thông tin hình học](https://arxiv.org/abs/2606.10611) | Bài báo nêu khác biệt khi tăng từ 4 lên 8 đa giác. Các sơ đồ ở đây có thể gồm hàng trăm mảnh. Dùng học máy cho việc ưu tiên chiến lược, còn tọa độ do thuật toán hình học quyết định. |

## Nén liên tục để thêm bộ

Mẫu `set_000846` minh họa một giới hạn của cách xếp từng mảnh. Sau khi đặt 34 bộ, các khe còn lại nằm rải rác giữa các hàng. Bộ thứ 35 cần thêm 24 chi tiết. Nếu thử nới sơ đồ tạm thời rồi cho các chi tiết dịch và xoay cùng nhau, có thể thu được **35 bộ, 840 mảnh, tận dụng 85,91%** trên đúng tấm 6.000 × 1.500 mm.

Ý tưởng dựng một nghiệm trên dải dài hơn rồi thu dần vùng cho phép xuất phát từ cách tiếp cận khả thi của [Sparrow](https://arxiv.org/html/2509.13329v1). [Mô hình phi tuyến của PackingSolver](https://fontanf.github.io/packingsolver/internals/irregular/global_nonlinear_programming.html) cho thấy cách biểu diễn vị trí, góc xoay và điều kiện tách các phần lồi. Với hàng trăm chi tiết, SeamNest chọn giải gần đúng từng bước trên các tiếp xúc lân cận. Mã C++ trong [compact.hpp](../engine/compact.hpp) tự triển khai thuật toán. Khi một lượt thử thất bại, vẫn chưa thể kết luận bài toán vô nghiệm.

1. **Thử thêm một bộ.** Ở phiên bản 81,42%, từ phương án tốt nhất có n bộ, dựng phương án đủ n + 1 bộ trên dải tạm dài hơn 5%. Chế độ 20 hiện cho phép dài hơn 15%. Ở chế độ Cân bằng, thử tối đa 60 thứ tự và bộ trọng số, dải ngang 1,6 mm. Giữ tối đa 6 phương án ngắn nhất trong số các phương án vượt chiều dài cho phép không quá 4,5%.
2. **Tìm chỗ cần dịch.** Quét hộp bao theo trục x. Với các cặp gần nhau, tính khoảng cách có dấu từ đỉnh đến cạnh gần nhất theo cả hai chiều, cộng bán kính nếu có mảnh tròn. Ràng buộc ở bốn mép được tính riêng. Các mảnh khóa có chuyển vị và góc xoay bổ sung bằng 0.
3. **Nén và xoay.** Mỗi mảnh tự do có hai biến dịch chuyển và một biến góc. Chuẩn hóa góc theo khoảng cách từ tâm tới đỉnh xa nhất. Giảm chiều dài tối đa 0,7% mỗi bước thông thường hoặc 0,5% ở lượt tinh. Tuyến tính hóa biến thiên khe tại vị trí hiện tại, rồi giảm tổng bình phương phần thiếu khe bằng [L-BFGS của Liu và Nocedal](https://users.iems.northwestern.edu/~nocedal/PDFfiles/limited-memory.pdf), lưu bảy cặp cập nhật. Dựng lại các tiếp xúc từ tọa độ mới sau mỗi bước. Nếu không tiến triển, chuyển sang phương án khác.
4. **Kiểm tra ở kích thước gốc.** Hai đa giác mảnh có thể cắt nhau dù không có đỉnh nằm trong nhau. Vì vậy bộ giải kiểm tra cả giao cạnh. Phương án xuất còn phải qua bộ kiểm tra độc lập với thuật toán nén, gồm phép quay, khe Euclid, mép vải và số lượng theo từng bộ. Giới hạn 15 giây áp dụng chung cho toàn bộ chế độ Cân bằng, trong đó lượt nén đầu dùng tối đa 8,5 giây. Khi hết giờ, vẫn giữ kết quả hợp lệ tốt nhất đã tìm được.

## Thử nhiều cách xếp sau mỗi loại mảnh

Một hàng rập tiết kiệm vài milimét trước mắt có thể tạo ra khe dài và hẹp ở hàng kế tiếp. Nếu chỉ giữ một cách xếp, bộ giải phải dựng lại từ đầu mỗi khi gặp ngõ cụt. [Tìm kiếm trên cây của PackingSolver](https://fontanf.github.io/packingsolver/internals/irregular/tree_search.html) và [biến thể dành cho cụm lặp](https://fontanf.github.io/packingsolver/internals/irregular/tree_search_periodic_packing.html) gợi ý cách giữ nhiều lựa chọn. [Nghiên cứu beam search cho bài toán xếp dải](https://arxiv.org/abs/2503.08711) xét hình chữ nhật. Với rập IU, chúng tôi tự tính trạng thái theo các khoảng trống của từng dải và lấy trọn một loại mảnh làm một bước.

1. Sau khi tìm được n bộ, thử dựng n + 1 bộ từ đầu nếu không có mảnh khóa. Xét từng loại theo diện tích giảm dần. Mỗi nhánh chứa các vị trí đã đặt, những khoảng trống còn dùng được và thông tin căn hàng. Các nhánh con bắt đầu từ cùng phần đã xếp.
2. Với mỗi nhánh, thử năm cách tính chi phí đặt mảnh. Thay đổi mức ưu tiên hướng xoay, độ dài tăng thêm, khoảng trống và độ lệch giữa các dải. Nếu thiếu một bản sao của loại đang xét thì bỏ nhánh.
3. Gọi xᵢ là biên phải dải i, h là số dải, X là chiều dài đã dùng. Khi còn loại chưa xếp, ưu tiên giá trị nhỏ của Σxᵢ/h + αX + βΣ|xᵢ − xᵢ₋₁|. Lượt dải 2,2 mm dùng (α, β) = (0,22, 0,012). Lượt 1,6 mm dùng (0,05, 0,003) để chấp nhận biên gồ ghề hơn cho mảnh nhỏ. Giữ tối đa sáu nhánh. Bỏ các điểm gần trùng nhau trong 0,05 mm có thể bỏ sót hai bố cục khác nhau.
4. Ở bước cuối, ưu tiên chiều dài thực. Khi dựng chỉ được vượt chiều dài nội bộ tối đa 4,5%. Bước nén phải đưa các mảnh về đúng tấm ban đầu. Chỉ thay kết quả khi đủ bộ và qua kiểm tra hình học. Nếu hết giờ, lấy kết quả đã kiểm tra trước đó.

Trên 48 mẫu thử, khi cấp riêng thời gian để tìm thêm một bộ so với bản 81,42%, dải 2,2 mm tìm được phương án cho `set_000609` và `set_000529`. Dải 1,6 mm tìm được phương án cho `set_000577`. Một thử nghiệm khác chọn góc giảm khoảng cách lặp ngang của hai bản sao, quét ±9° mỗi 0,75° quanh hướng hộp bao, chưa tăng số bộ trên mẫu nào. Các phép thử này dùng số bộ cũ làm mục tiêu chẩn đoán. Bảng kết quả chính đo lại từ đầu vào gốc, không cung cấp sẵn số bộ hay vị trí.

### Chi phí và hiệu quả

Trong lần chạy đầu, các lượt tháo và xếp lại đi trước bước nén, bốn tác vụ dùng chung tiến trình Python. Kết quả trên 200 tệp đạt 81,5127%, thời gian trung bình 12,33 giây. Một số lượt nén không kịp trả kết quả. Trên 48 mẫu thử của bản 81,42%, 10 mẫu có phương án tốt nhất từ nén và xoay. Vì vậy nhóm chuyển một số lượt sửa cục bộ ra sau bước nén và tìm kiếm theo chùm khi đầu vào phù hợp miền huấn luyện. Tách bốn tác vụ thành bốn tiến trình để kiểm tra hình học của tệp này không giữ khóa trình thông dịch Python của tệp khác.

Trong bản đo cuối cùng, riêng hai lượt tìm kiếm theo chùm cộng lại tốn trung bình 2,24 giây mỗi tệp. Chúng trực tiếp bổ sung 11 bộ trên 11 mẫu, tương ứng 5,623 m² so với phương án ngay trước mỗi lượt. Đây là số đo trong cùng lần chạy. So với bản 81,42% trước đó, tổng diện tích thừa giảm 5,115 m². Chênh lệch giữa hai phép so sánh còn chịu ảnh hưởng bởi thứ tự các lượt và thời gian tính toán.

Hai mẫu giảm một bộ so với bản 81,42% đều dừng gần hết 15 giây. Chạy riêng lại từ đầu bằng CLI với `--quality deep --seconds 90` và kiểm tra độc lập bằng NumPy cho kết quả sau. Thời gian thực tính cả khởi động và ghi tệp. Không thay hai dòng của bảng Cân bằng bằng số liệu Chuyên sâu.

| Mẫu | Bản 81,42% | Cân bằng mới | Chuyên sâu | Thời gian thực | Khe nhỏ nhất |
|---|---:|---:|---:|---:|---:|
| `set_000375` | 27 | 26 | 27 | 43,34 giây | 1,020671 mm |
| `set_000846` | 35 | 34 | 35 | 47,66 giây | 1,018954 mm |

## So sánh mô hình chọn lượt đầu

[Cách chọn thuật toán theo từng đầu vào trong SATzilla](https://arxiv.org/abs/1111.2249) gợi ý học mức cải thiện của từng lựa chọn. Với bài IU, dự đoán theo diện tích tiết kiệm giúp phân biệt hai tệp cùng tăng một bộ nhưng dùng lượng vải khác nhau. Mỗi lượt chọn một trong 12 cấu hình tạo bởi ba cách 11, 17, 18 và bốn độ rộng dải 5, 3,8, 2,2 hoặc 1,6 mm. Đặc trưng đầu vào gồm 16 số mô tả hình và số lượng. Mục tiêu học là tỷ lệ dùng vải trừ trung bình 12 cấu hình của cùng mẫu, tính theo điểm phần trăm.

- [Bảng số bộ](../models/benchmarks/portfolio.csv) gồm 9.600 lượt dựng trên đúng 800 mẫu huấn luyện. Chia năm phần với seed 20261216. Ở mỗi lượt, chỉ dùng bốn phần huấn luyện để chọn cách cố định và học dự đoán. Tính tỷ lệ tận dụng trên phần còn lại.
- Mỗi lần chỉ chọn một cấu hình. Không dùng kết quả của 12 lần chạy làm đặc trưng lúc dự đoán. Mức cao nhất nếu biết trước cách tốt nhất trong 12 chỉ là mốc tham khảo cho lượt đầu, không phải cận trên của bài toán.
- Chỉ đưa mô hình học có trung bình cao nhất và cách cố định tốt nhất sang 200 tệp tách riêng. Kiểm tra tọa độ sau khi ghi và đọc JSON. [Kết quả](../models/benchmarks/portfolio.json) tách riêng phép đo này với kết quả sau khi sửa và nén. Bộ giải ngoại tuyến không đọc các bảng đo.

| Phương án | Trung bình 5 phần trên 800 mẫu |
|---|---:|
| Cố định, chọn trên các phần huấn luyện | 78,8173% |
| ExtraTrees | 78,8420% |
| Random Forest | 78,8010% |
| XGBoost | 78,7696% |
| Giả sử biết trước cách tốt nhất | 79,4138% |

Trên 200 tệp đánh giá, ExtraTrees đạt 78,9370% so với 78,9500% của cách 17 ở dải 1,6 mm. Có 3 mẫu tăng số bộ, 193 mẫu giữ nguyên và 4 mẫu giảm. Mô hình mới kém cách cố định 0,0130 điểm phần trăm trên tập đánh giá nên chưa thay XGBoost trong ứng dụng. Không dùng các kết quả này làm nhãn huấn luyện.

[Bản thảo Geometry-Aware Reinforcement Learning for 2D Irregular Nesting](https://arxiv.org/abs/2606.10611) học cách đặt trực tiếp từ hình học. Tác giả ghi nhận lợi thế nhỏ ở bài bốn đa giác và khó khăn khi tăng lên tám. Trong mẫu `set_000577`, riêng một bộ đã có nhiều chi tiết và cần xếp lặp lại. Vì vậy hướng thử hợp lý là học cách chọn nhánh ở từng loại mảnh, giữ bước kiểm tra hình học độc lập. Chưa có kết quả huấn luyện học tăng cường cho dữ liệu IU.

Để chạy lại so sánh ba mô hình trên CPU với nhãn có sẵn, dùng lệnh sau. Dùng `npm run portfolio -- --refresh` để dựng lại toàn bộ 9.600 kết quả huấn luyện và kiểm tra từng sơ đồ trước khi ghi đè bảng.

```sh
npm run portfolio
```

## Đọc đúng mốc 90%

Với mẫu có diện tích một bộ A, cần ít nhất ⌈0,9 × L × W / A⌉ bộ để riêng mẫu đó đạt 90%. Ví dụ, `set_000846` cần 37 bộ. Riêng `set_000493` có cận trên 7 bộ, tương ứng tối đa 88,42%. Mốc trung bình 90% trên cả tập vẫn có thể xét độc lập với yêu cầu từng mẫu đạt 90%.

Trên 200 tấm có tổng diện tích 1.800 m², mốc 90% cho phép thừa tối đa 180 m². Bản 81,88% thừa 326,180 m² nên cần xếp thêm **146,180 m²** rập đủ bộ. Nếu mỗi mẫu tăng tối đa k bộ mà vẫn tuân theo cận trên, ta có hai kịch bản sau.

| Điểm xuất phát | Thêm tối đa 1 bộ mỗi mẫu | Thêm tối đa 2 bộ mỗi mẫu |
|---|---:|---:|
| [Bản trước, 80,71%](../models/benchmarks/before-compaction.csv) | 85,91% | 90,61% |
| [Sau khi nén, 81,42%](../models/benchmarks/before-beam.csv) | 86,62% | 91,28% |
| Bản 81,71% tại `b056c8f` | 86,91% | 91,49% |
| [Mặc định, 81,88%](../models/benchmarks/evaluation.csv) | 87,08% | 91,63% |

Mỗi ô tính theo min(n + k, cận trên) cho từng tấm. Để tìm số bộ tối thiểu còn thiếu, giả sử có thể dùng hết số chỗ từ n đến cận trên. Xếp các chỗ này theo diện tích một bộ từ lớn đến nhỏ. Phải có **ít nhất 255 bộ mới** để đủ diện tích. Nếu xếp hạng theo tổng diện tích tối đa có thể thêm trên mỗi tấm, cần cải thiện **ít nhất 99 mẫu**. Hai cận này được tính riêng. Chưa có sơ đồ chứng minh có thể đồng thời đạt cả hai. Cận trên trung bình 95,92% cũng chưa xét hết các khoảng trống do hình dạng rập.

Chạy `npm run evaluate -- --report-only` để tính lại trường `target90` trong [báo cáo](../models/benchmarks/evaluation.json). Số liệu giả định chỉ dùng để phân tích. Bộ giải không đọc kết quả của 200 mẫu để chọn cách xếp.

### Thử nghiệm sau khi nén

Trên 48 mẫu chỉnh tham số, nhóm thử cho mảnh lấp một khe có một phần thông ra ngoài vùng đã xếp. Với dải 1,6 mm, tối đa 60 lượt xây dựng và 6 giây, 19 mẫu có phương án tạm đủ bộ để thử nén, nhưng không mẫu nào thêm được bộ hợp lệ so với bản 81,42%. Trên 19 mẫu đó, hai thử nghiệm riêng gồm tăng số bước L-BFGS và giới hạn mức dịch chuyển, xoay trong mỗi lần cập nhật cũng không xếp thêm được bộ nào trong 8 giây mỗi mẫu. Vì vậy bản hiện tại giữ cách chọn khe ban đầu.

Hướng thử tiếp theo là tìm cụm mảnh còn vi phạm khoảng cách sau khi nén, giữ cố định phần ở xa, rồi tháo và xếp lại cụm đó theo thứ tự khác. Cách này cho phép hai mảnh đổi vị trí khi các bước dịch chuyển nhỏ đã bị chặn.

### Nén trong lúc dựng

**Giả thuyết.** Toàn bộ tầng sửa chữa hiện có chỉ cộng 0,65 bộ mỗi tệp, trong khi riêng bước nén cuối lượt đã đưa 80,71% lên 81,42%. Nếu chạy chính bước nén đó bên trong vòng dựng, mặt trước của sơ đồ được thu lại trước khi đặt tiếp, nên khoảng trống không bị chia thành khe hẹp và bộ kế tiếp có chỗ hơn.

**Cách làm.** Thêm chế độ 22. Sau mỗi `k` lượt đặt, các mảnh có cạnh phải nằm trong 600 mm cuối mặt trước được thả tự do, phần còn lại khóa cứng. Bài toán con dùng đúng mô hình tiếp xúc của [compact.hpp](../engine/compact.hpp): giảm tổng bình phương phần thiếu khe, cho phép dịch và xoay, mục tiêu co 0,6% chiều dài hiện tại. Chỉ nhận trạng thái mới khi qua kiểm tra chồng cạnh và ngắn hơn mặt trước cũ, sau đó dựng lại mô hình dải từ tọa độ đã nới rồi xếp tiếp. Chế độ tắt mặc định; bật bằng biến môi trường `SEAMNEST_SETTLE=1` để chạy lại phép đo.

**Số đo trên 48 mẫu chỉnh tham số, ngân sách 15 giây, bốn tiến trình.**

| Phương án | Tổng bộ | Dùng vải trung bình | Tổng WA | Thời gian trung bình |
|---|---:|---:|---:|---:|
| Không nới (mặc định hiện tại) | 929 | 82,0601% | 77,5004 m² | 12,79 s |
| Có nới, cửa sổ 600 mm | 925 | 81,6826% | 79,1310 m² | 14,73 s |

**Số đo trên 5 mẫu, cùng số bộ, so chiều dài mặt trước.** Với `set_000659`, cách dựng thường cho 5.128 mm còn chế độ 22 cho 5.501–5.596 mm. Với `set_000628`, hai số là 5.764 mm và 5.772–5.871 mm. Với `set_000846` ở 34 bộ, chế độ 22 có lúc ngắn hơn 44 mm, nhưng lần lặp lại không giữ được mức đó.

**Các biến thể đã thử.** Mỗi lần đặt nới một lần (`k` = 6, 14, 25, 30, 35, 50) và mỗi 100 lượt nới một lần; chỉ tịnh tiến không xoay, 50 bước L-BFGS; nới toàn bộ sơ đồ thay vì cửa sổ 600 mm. Không biến thể nào vừa giữ được số bộ vừa ngắn mặt trước. Các lần nới tốn 0,5–1 giây cho một lượt dựng, gấp 10–50 lần cách dựng thường.

**Kết luận.** Cách dựng theo dải dựa vào việc mảnh giữ đúng hướng xoay đã lấy mẫu và tọa độ dọc rơi đúng biên dải. Một lần nới giữa chừng phá hai giả định đó: mảnh bị xoay tự do, khe được dựng lại từ tọa độ bất kỳ, nên các lượt đặt sau đẩy mặt trước ra xa hơn. Chi phí thời gian lại lấy từ ngân sách của chế độ 20 và 21, vốn là hai lượt ăn điểm. Vì vậy bản thi giữ nguyên lịch cũ. Kết quả này không phủ định hướng nén liên tục nói chung, nhưng cho thấy nó chỉ có ích khi mô hình vị trí chấp nhận tọa độ và góc bất kỳ, tức là khi thay cả cách dựng chứ không chèn thêm một bước.

### Ngưỡng nhận của bước nén

**Phát hiện.** Ở bản 81,42%, một lượt dựng thử bộ thứ n + 1 chỉ được đưa sang bước nén khi dài quá tấm không quá 4,5%. Mọi mẫu chỉnh tham số đều cho thấy phần lớn lượt dựng rơi vào khoảng 8–10% dài hơn tấm, nên phần lớn bị bỏ trước khi thử nén. Trong khi đó bước nén bằng L-BFGS vẫn thu được một số phương án ở mức 10%.

**Thay đổi.** Dựng và nhận phương án trên tấm tạm dài hơn 15% thay vì 5%, và cho bước nén thử cả các phương án dài tới 15%. Mọi thứ khác giữ nguyên.

**Số đo trên 48 mẫu chỉnh tham số, 15 giây, bốn tiến trình.**

| Phương án | Tổng bộ | Dùng vải trung bình | Tổng WA | Thời gian trung bình |
|---|---:|---:|---:|---:|
| Ngưỡng 4,5% (bản 81,71%) | 929 | 82,0601% | 77,5004 m² | 12,79 s |
| Ngưỡng 15% | 932 | 82,2649% | 76,6154 m² | 5,70 s |

**Số đo trên toàn bộ 200 mẫu, cùng ngân sách.**

| Phương án | Tổng bộ | Dùng vải trung bình | Tổng WA | Trung bình / trung vị / p95 |
|---|---:|---:|---:|---|
| [Bản 81,71%](https://github.com/nguyenkhang310/seamnest/blob/b056c8f/models/benchmarks/evaluation.csv) | 3.778 | 81,7052% | 329,306 m² | 10,12 / 10,19 / 14,87 s |
| Ngưỡng 15% | 3.787 | 81,8789% | 326,180 m² | 7,37 / 6,96 / 13,84 s |

Đối chiếu từng tệp với bản 81,71% tại `b056c8f` cho thấy 2 bộ tăng trên 48 mẫu chỉnh tham số và 7 bộ tăng trên 152 mẫu còn lại. Không mẫu nào giảm. Cả 200 sơ đồ qua bộ kiểm tra độc lập. Tốc độ có thể thay đổi theo tải máy.

### Các hướng đã thử và loại

| Hướng | Kết quả đo | Quyết định |
|---|---|---|
| Nén trong lúc dựng (chế độ 22) | 932 → 925 bộ trên 48 mẫu, chậm thêm 1,9 s | Tắt mặc định, giữ mã để chạy lại |
| Bộ tách chồng lấn bằng lấy mẫu + trọng số GLS (`separate.hpp`) | Không cứu được phương án nào trong ngân sách 15 giây; nén 10% cần hàng chục giây | Tắt mặc định, chỉ bật bằng `SEAMNEST_SEPARATE=1` |
| Ghép cụm hai loại mảnh khác nhau | Không thêm bộ nào trên 48 mẫu | Đã bỏ khỏi lịch |
| Thêm góc xoay cho chế độ 17 và 18 | Không thêm bộ nào | Đã bỏ |
| Lặp các lượt cuối cho tới hết ngân sách | Không thêm bộ nào; `deep` 90 giây chỉ thêm 1 bộ trên 12 mẫu | Đã bỏ |
| Dựng thử ở tỉ lệ 4% / 10% / 16% xen kẽ | Không thêm bộ nào | Đã bỏ |

**Đọc kết quả.** Trên bản 81,88%, có 45 tệp dưới 80% và 127 tệp từ 80% đến dưới 85%. Nhóm thứ hai chiếm 61,64% tổng WA. [Phép kiểm tra vùng trống và thử nén hai chiều](NEN-HAI-CHIEU.md) phân biệt việc chèn một bộ vào phần dư với việc thay đổi bố cục cả tấm.

### Vá và nén một bộ trên sơ đồ đã có (G0, 17/12/2026)

**Giả thuyết.** Giữ nguyên n bộ khi chèn bộ thứ n + 1 vào các khe và phần cuối tấm. Nếu ít nhất 29 trong 48 tệp chỉ tràn tối đa 2% chiều dài (120 mm), mới thử cho các mảnh cũ dịch chuyển trong bước nén.

**Cách đo.** Dùng đúng 48 tệp đầu của `holdout.csv` sau khi bật [nén hai chiều](NEN-HAI-CHIEU.md). Đối chiếu với `biaxial.csv` và kiểm tra độc lập 20.627 mảnh trong 935 bộ, khe nhỏ nhất 1,010000 mm. Chạy 4 tiến trình, mỗi tệp tối đa 15 giây, dải 1,8 mm, 6 lượt thay thứ tự và trọng số. Cho phép vượt chiều dài nội bộ 3% khi dựng. Chỉ tính độ tràn cho phương án đủ bộ đã qua kiểm tra hình học trên khổ tạm. Tính `over = (chiều dài thực dùng − 6000) / 6000`, lấy giá trị nhỏ nhất từng tệp. Tệp chưa dựng đủ bộ có ô `over` trống và vẫn tính vào mẫu số 48.

**Số đo.** Có 2/288 lượt dựng đủ bộ, cùng thuộc `set_000843` (35 lên 36 bộ trên khổ tạm). Phương án ngắn nhất dài 6.162,924 mm, tràn 2,7154%. Cả 47 tệp còn lại chưa chèn đủ bộ. Trung vị tỷ lệ diện tích bộ mới đã chèn được ở lượt tốt nhất mỗi tệp là 43,82%. Không lượt nào hết giờ. Thời gian gọi bộ dựng cho 6 lượt mỗi tệp có trung vị 0,139 giây, p95 0,433 giây, tối đa 0,442 giây. Thời gian này không gồm kiểm định hình học và không phải thời gian giải từ đầu.

**Quyết định.** G0 đạt 0/48, dừng trước bước tách va chạm và nén. Chưa đưa chế độ 24 vào lịch giải. Mốc đã kiểm định trên 200 mẫu vẫn là 3.793 bộ, 82,0373%, WA 323,329 m² khi bật chế độ 23.

**Ước lượng.** Chưa có cơ sở dự báo số bộ tăng từ cách vá này. Trên 200 tấm, mốc 83% tương ứng WA tối đa 306 m², cần giảm thêm 17,329 m² từ mốc nén hai chiều. WA 318 m² chỉ tương ứng khoảng 82,33%.

Để đo lại, dùng thư mục `pilot/after` của lần [đo nén hai chiều](../scripts/benchmark_biaxial.py) khớp với mốc 935 bộ. [Công cụ đo](../scripts/measure_insert.py) biên dịch riêng chương trình thử chèn, giữ nguyên tệp thực thi của bộ giải.

~~~sh
.venv/bin/python scripts/measure_insert.py --placements .cache/paired/pilot/after --workers 4 > .cache/insert-48.csv
~~~

## So sánh sáu hướng tìm thêm bộ (17/12/2026)

**Cách đo.** Dùng [mốc nén hai chiều](../models/benchmarks/biaxial.csv) gồm 935 bộ ở 48 tệp đầu và 2.858 bộ ở 152 tệp sau. Thứ tự lấy từ `holdout.csv`. Đây là dữ liệu công khai từng dùng đánh giá phiên bản. Chưa có điểm tập ẩn.

### Thử riêng trên 48 mẫu

Mỗi phương pháp tìm đúng n + 1 bộ với ngân sách riêng 4 giây mỗi tệp. Riêng D1 nhận cả các tọa độ đã kiểm tra. Mục tiêu n + 1 lấy từ bảng mốc **chỉ trong phép đo riêng**. Không cộng 4 giây vào kết quả chạy từ đầu. Mỗi phương án thành công được ghi và đọc lại, kiểm tra bằng `geometry.check`, sau đó đối chiếu độc lập bằng NumPy. Thời gian của phép thử gồm các lượt gọi và kiểm tra JSON, không gồm biên dịch, học mô hình, đọc mốc hay kiểm tra NumPy.

[Bảng từng lượt](../models/benchmarks/directions-48.csv) · [Mã thử nghiệm](../scripts/directions.hpp) · [Chương trình đo](../scripts/compare_directions.py)

| Hướng | Cách thử | Bộ tăng | Trung vị (s) | p95 (s) | Hết giờ |
|---|---|---:|---:|---:|---:|
| D1 | Vá, tháo một phần đuôi và nén | 0 | 2,700 | 3,792 | 0 |
| D2 | Ghép cụm chứa trọn bộ | 0 | 0,277 | 2,035 | 0 |
| D3 | Tinh chỉnh liên tục theo tiếp xúc | 0 | 3,086 | 4,017 | 14 |
| D4 | Đổi trục và mở rộng góc | 0 | 2,186 | 4,006 | 5 |
| D5 | Tháo cụm mảnh đang gây kẹt | 0 | 4,005 | 4,010 | 29 |
| D6 | Xếp hạng bằng ExtraTrees | 1 | 2,174 | 4,006 | 4 |
| Đối chứng | Cùng các cấu hình, thứ tự cố định | 1 | 2,240 | 4,006 | 3 |

Cột hết giờ tính cả khi hết ngân sách trước cấu hình sau. Các lượt này vẫn tính vào mẫu số 48. Thời gian thực có thể vượt 4 giây một chút do khởi động, dừng tiến trình và kiểm tra kết quả.

- **D1.** Ở G0, chỉ một tệp dựng đủ bộ và tràn 2,7154%. Biến thể mới thử 6 lần giữ nguyên các mảnh cũ ở mức nới 3%, rồi thử tháo các mảnh sát đầu dải với số lượng bằng khoảng ½, 1 và 1½ bộ, nới tối đa 6,5% khi dựng. Sau khi chèn đủ thì cho mọi mảnh dịch chuyển và xoay. Thử tách va chạm trên ứng viên ngắn nhất nếu nén thất bại. Không nhận đầu vào có mảnh khóa của người vận hành.
- **D2.** Mỗi cụm có 1 đến 3 bộ trọn vẹn, gồm cả phương án quay cả cụm 180°. Tính độ dịch ngang an toàn giữa hai cụm theo biên từng dải. Quy hoạch động giữ vị trí trái nhất theo số bộ và cụm cuối. Đây là nghiệm tốt nhất trong tập cụm và thứ tự trái sang phải đã xét. Cách này chưa bao phủ mọi mạng lặp hai chiều.
- **D3.** Khởi tạo từ các nhánh xếp theo dải. Tính trực tiếp vị trí tiếp xúc giữa đỉnh và cạnh theo cả hai chiều, có xét bán kính, đầu mút và tiếp tuyến. Thử dịch và xoay ở ba mức rồi nén đồng thời mọi mảnh. Phép đo chỉ xét tinh chỉnh cục bộ trên bố cục đã dựng. Chưa thay toàn bộ bước khởi tạo bằng tìm kiếm liên tục.
- **D4.** Đổi trục dựng, thử góc bổ sung ±0,04 radian cho các đa giác lớn, xếp trên khổ thật hoặc mở rộng tạm 1,2%. Xoay cả sơ đồ 90° về hệ tọa độ ban đầu để kiểm tra. Không phản chiếu.
- **D5.** Lưu các tiếp xúc khi nén không thành công. Bắt đầu từ mảnh có tổng bình phương độ vi phạm lớn, mở rộng theo các mảnh sát nhau. Tháo tối đa 4, 8 hoặc 16 mảnh ở chính các chỉ số đó trên phương án trước nén, thử xếp lại rồi nén cả tấm.
- **D6.** Lấy 800 mẫu trong `portfolio.csv`, kiểm tra không giao với 200 mẫu đánh giá. Trên mỗi mẫu, đặt mục tiêu cao hơn kết quả tốt nhất đã ghi một bộ và dựng 8 cấu hình. Nhãn là tổng phần tràn chiều dài tương đối và phần nới khổ tương đối, trừ giá trị thấp nhất trong cùng mẫu. Nếu không dựng đủ thì quy ước tỷ số chiều dài là 1,35. Mô hình ExtraTrees dùng 16 đặc trưng hình học để chọn 3 cấu hình. Đối chứng dùng 3 cấu hình theo thứ tự trung bình trên tập học. Cả hai giữ tối đa 4 nhánh khi giải.

**Kiểm định chéo 5 phần trên 800 mẫu học.** Với một lựa chọn, D6 chọn trúng hoặc đồng hạng ít tràn nhất 223 lần, so với 227 lần của thứ tự cố định. Với ba lựa chọn, kết quả lần lượt là 677 và 674. Đây là chỉ số về độ tràn, chưa phải WA. Trên 48 mẫu, cả hai cách đều chỉ tăng một bộ ở `set_000640` và xuất cùng một JSON. Cấu hình tạo ra kết quả này dùng khổ gốc, dải 2 mm và 4 nhánh. Chạy lại bằng chế độ 21 có sẵn cũng đạt 11 bộ. Chưa thấy phần WA giảm thêm nhờ bộ chọn AI.

### Đo lại từ đầu với giới hạn chung 15 giây

[Bảng đối chiếu từng tệp](../models/benchmarks/extra-beam.csv) ghi `before` ngay trước lượt bổ sung, `n` sau lượt đó và `archived` từ lần đo nén hai chiều trước. `old_wa`, `WA`, `archived_wa` tính bằng mm². Cột `extra` tính giây ở lượt bổ sung, bằng 0 khi bỏ qua. Chạy 4 tiến trình trên Apple M1. Không truyền n, tên tệp, cấu hình từ bảng hay tọa độ cũ cho bộ giải. Chỉ mở thêm một lượt của chế độ 21, dải 2 mm, giữ 4 nhánh, tối đa 4 giây trong phần còn lại. Cần có phương án hợp lệ, không có mảnh khóa, có nhiều loại mảnh và còn ít nhất 0,5 giây. Tắt mặc định.

| Tập | Bộ trước → sau | Tăng / giữ / giảm | Tận dụng sau | WA sau (m²) | Trung vị / p95 / tối đa (s) |
|---|---:|---:|---:|---:|---:|
| 48 mẫu đầu | 935 → 936 | 1 / 47 / 0 | 82,6893% | 74,7822 | 7,465 / 14,521 / 14,881 |
| 152 mẫu còn lại | 2.858 → 2.861 | 3 / 149 / 0 | 81,9415% | 247,0402 | 8,725 / 14,857 / 14,879 |
| 200 mẫu | 3.793 → 3.797 | 4 / 196 / 0 | **82,1210%** | **321,8224** | **8,484 / 14,856 / 14,881** |

**Số đo.** Trước lượt bổ sung, số bộ trùng mốc lưu ở cả 200 tệp. Sau lượt bổ sung, giảm 1,506823 m² WA, tăng 0,08371 điểm phần trăm. Không có JSON lỗi. Kiểm tra độc lập 20.667 mảnh ở nhóm đầu và 67.265 ở nhóm sau, tổng 87.932 mảnh, khe nhỏ nhất 1,010000 mm. Mức p95 lấy theo hạng làm tròn lên như `engine.evaluate`. Tổng thời gian giải trung bình mỗi mẫu từ 8,646 lên 9,073 giây. Riêng bước mới chạy được trên 185/200 tệp, thời gian trung vị 0,328 giây, p95 0,951 giây, tối đa 1,728 giây khi tính cả 15 tệp bỏ qua.

| Tệp | Số bộ | WA giảm (m²) | Thời gian bước mới (s) |
|---|---:|---:|---:|
| `set_000640` | 10 → 11 | 0,701716 | 0,771 |
| `set_000908` | 36 → 37 | 0,207654 | 0,721 |
| `set_000506` | 28 → 29 | 0,263384 | 0,642 |
| `set_000551` | 22 → 23 | 0,334069 | 0,537 |

**Quyết định.** D1 dừng ở G0 trong thử nghiệm ban đầu. Đợt so sánh mở rộng kiểm tra cả sáu hướng. Sau 48 mẫu, chốt riêng cấu hình cố định của chế độ 21 để kiểm chứng một lần trên 152 mẫu còn lại. Cấu hình này chưa đạt các ngưỡng 945, 2.866 và 3.807 bộ. Giữ nguyên lịch mặc định, chưa chạy đánh giá 100 giây trên 200 mẫu. Không cộng lợi ích của các lượt tìm được cùng một nghiệm.

**Khoảng cách theo diện tích.** Tổng diện tích là 1.800 m². Mốc 83% tương ứng WA tối đa 306 m², cần giảm thêm 15,8224 m². Mốc 85% cần giảm thêm 51,8224 m² và 90% cần 141,8224 m². Nếu mỗi tệp chỉ có thể thêm một bộ, kể cả chọn trước các bộ diện tích lớn nhất, cần ít nhất 17 tệp tăng để chạm 83%. Tăng một bộ ở cả 200 tệp tiết kiệm 93,6026 m², vẫn chưa đủ đạt 90%. Đây là phép tính giả định, không chứng minh có thể xếp được các bộ đó.

**Giả thuyết tiếp theo.** Nếu muốn tiếp tục hướng học máy, nên ghi nhãn theo WA giảm được sau nén và kiểm tra trong ngân sách còn lại. Xếp hạng theo độ tràn của một lượt dựng rẻ có thể ưu tiên nhầm các bố cục khó nén. Chưa đo hiệu quả của nhãn mới. Tỷ lệ diện tích trên bao lồi và kết quả của mẫu gần nhất không phải cận trên chặt cho rập lõm vì hai bao lồi có thể giao nhau khi rập thật vẫn tách rời.

### Tái lập

Dùng thư mục đầu ra mới. Sau khi kiểm thử và cài thư viện học máy, lệnh `benchmark_biaxial.py pilot` dựng lại mốc nén hai chiều trên máy hiện tại. Dùng CSV và tọa độ của cùng lần chạy. Để so đúng mốc lưu 935 bộ, dùng thư mục chứa 48 sơ đồ tương ứng với `biaxial.csv` và bỏ tham số `--reference`. Hai lệnh cuối chạy từ đầu và tự kiểm tra từng cặp JSON trong thư mục riêng, không ghi đè `.cache/placements`.

~~~sh
npm test
uv sync --frozen --inexact --group train
.venv/bin/python scripts/benchmark_biaxial.py pilot --workers 4 --output .cache/reference
.venv/bin/python scripts/compare_directions.py --workers 4 --output .cache/directions \
  --reference .cache/reference/pilot/results.csv --incumbents .cache/reference/pilot/after
.venv/bin/python scripts/benchmark_biaxial.py pilot --extra-beam --workers 4 --output .cache/extra
.venv/bin/python scripts/benchmark_biaxial.py rest --extra-beam --workers 4 --output .cache/extra
~~~

Chạy thử riêng một tệp với cả hai tùy chọn và kiểm tra lại tọa độ đa giác.

~~~sh
SEAMNEST_BIAXIAL=1 SEAMNEST_EXTRA_BEAM=1 .venv/bin/python -m engine.cli data/iu/train/set_000640.json --quality auto --seconds 15 -o .cache/extra/640.json
.venv/bin/python tests/audit_polygons.py data/iu/train/set_000640.json .cache/extra/640.json
~~~

## Chọn sơ đồ để nén bằng TabICLv2 (17/12/2026)

Tạo 3.200 bố cục trên 800 tệp học và lấy kết quả nén thực tế làm nhãn. TabICLv2 hỗ trợ huấn luyện 48 cây nhỏ dùng ngoại tuyến. Chế độ 31 dựng lại ở hai khổ, chấm điểm các khoảng trống có thể dùng tiếp và chọn tối đa ba bố cục để nén. Bật bằng `SEAMNEST_RANK=1`. Mặc định giữ lịch cũ.

Trên 48 mẫu đầu tăng từ 936 lên 937 bộ. Cố định lịch rồi đo 152 mẫu sau, tăng từ 2.861 lên 2.864 bộ. Tổng cộng đạt **3.801 bộ, 82,1995%, WA 320,4089 m²**. So với mốc 3.797 bộ, tiết kiệm 1,4135 m² và tăng thời gian trung bình từ 9,073 lên 10,549 giây. Không tệp nào giảm bộ. Cả 200 JSON hợp lệ.

Khi thử hết 674 ứng viên trên cùng 200 mục tiêu, chỉ 8 ứng viên của 7 tệp nén được. Cây và cách xếp theo độ tràn đều tìm đủ 7 tệp sau tối đa ba lần nén. Mức tăng 4 bộ là kết quả chung của cách dựng và lịch thử mới. [Chi tiết mô hình, từng tệp, kiểm tra độc lập và cách tái lập](XEP-HANG-NEN.md).

## Dời mảnh và xếp lại trên khổ gốc (17/12/2026)

Sau thử nghiệm xếp hạng, nhóm đổi cách tạo bố cục cho n + 1 bộ. Lượt 32 tìm các mảnh bị kẹt, chuyển một số mảnh vào vùng trống ở xa rồi dịch và xoay cả nhóm lân cận. Dùng hình học gốc để kiểm tra trước khi nhận. Bật bằng `SEAMNEST_RELOCATE=1`. Cờ này đã gồm các lượt xếp hạng, nén hai chiều và tìm kiếm bốn nhánh.

- [Cân bằng 15 giây](../models/benchmarks/relocate-15.csv) đạt 3.817 bộ, 82,5281%, WA 314,4948 m². So với cùng ngân sách ở mốc 3.801 bộ, có 18 tệp tăng, 180 giữ, 2 giảm.
- [Cân bằng 45 giây](../models/benchmarks/relocate-45.csv) đạt **3.830 bộ, 82,8583%, WA 308,5507 m²**. Trên 48 tệp đầu tăng 4 bộ, 152 tệp sau tăng 25 bộ, không tệp nào giảm so với mốc 3.801 bộ. Hai lượt dời mảnh ở cuối lịch trực tiếp thêm 28 bộ. Thời gian trung bình 15,567 giây, lâu nhất 44,861 giây.
- [Cân bằng 90 giây](../models/benchmarks/relocate-90.csv) đạt **3.838 bộ, 83,0052%, WA 305,9066 m²**. Thử thêm dải 3,15, 2,10, 3,65 và 4,25 mm giúp tăng 2 bộ trên 48 tệp đầu và 6 bộ trên 152 tệp sau so với lịch 45 giây. Trung bình 22,221 giây, lâu nhất 86,665 giây. Cả ba lần đo đều có 200/200 JSON hợp lệ.

[Phương pháp, thử nghiệm và kiểm tra độc lập](DOI-MANH.md) · [Tấm 512 từ 7 lên 8 bộ](so-sanh-512.svg) · [Tấm 628 từ 10 lên 11 bộ](so-sanh-628.svg).

## Xếp lệch cột (17/12/2026)

Lượt 33 dùng quy hoạch động để chọn hướng và độ lệch dọc cho nhiều cột của cùng loại mảnh. Sau đó xếp các bản sao còn lại và kiểm tra cả tấm bằng đa giác gốc. Bật bằng `SEAMNEST_COLUMNS=1` khi chạy Cân bằng từ 90 giây. Cờ đã gồm lịch dời mảnh.

Trên 48 tấm đầu tăng 4 bộ, tiết kiệm 1,3497 m². Trên 152 tấm sau tăng ròng 4 bộ, tiết kiệm 1,9043 m². Toàn bộ **3.846 bộ, 83,1860%, WA 302,6525 m²**. Lượt mới trực tiếp thêm 12 bộ. Bốn tấm hết giờ khi còn ở lịch cũ và giảm so với mốc 90 giây. Cả 200 kết quả hợp lệ, 89.007 mảnh đã qua kiểm tra NumPy. Còn thiếu 32,6525 m² cho mốc 85%.

[Đo lường, đối chứng và phân tích mốc 85%](XEP-LECH-COT.md) · [Bảng từng tấm](../models/benchmarks/columns-90.csv) · [Tấm 371](so-sanh-371.svg).

## Xếp xen kẽ hai loại mảnh (17/12/2026)

Lượt 34 chọn hai loại mảnh có thể xếp thành cột. Quy hoạch động tìm hướng và độ lệch dọc của từng cột trong cùng một dãy, có tính đến chênh lệch chiều cao giữa hai loại. Sau khi xếp phần còn lại, bộ giải nén và kiểm tra toàn bộ sơ đồ. Bật bằng `SEAMNEST_MIXED=1` ở chế độ Cân bằng 90 giây. Tùy chọn này đã bao gồm lịch xếp lệch cột.

Trên 48 tấm đầu tăng 2 bộ, tiết kiệm 0,5550 m². Trên 152 tấm sau tăng 8 bộ, tiết kiệm 3,2946 m². Tổng cộng **3.856 bộ, 83,3998%, WA 298,8029 m²**. Lượt 34 trực tiếp thêm 3 bộ trên các tấm 846, 820 và 611. Bảy bộ tăng còn lại xuất hiện ở các lượt khác. Cả 200 JSON hợp lệ, khe nhỏ nhất 1,010 mm. Còn thiếu 28,8029 m² để đạt 85%.

[Cách đo và giới hạn](XEP-XEN-KE.md) · [Kết quả từng tấm](../models/benchmarks/mixed-90.csv) · [Đối chứng cùng mục tiêu](../models/benchmarks/mixed-controls.csv) · [Tấm 846](so-sanh-846.svg).

## Tự tìm thứ tự cột (17/12/2026)

Ở 110 giây, cờ `SEAMNEST_MIXED=1` dành tối đa 20 giây cuối để tìm đồng thời thứ tự hai loại cột, hướng xoay và độ lệch. Lượt mới thêm 5 bộ, giảm 1,7539 m² trong cùng lần chạy. Hai tấm 511 và 788 thiếu một bộ từ trước khi vào lượt cuối so với lần đo 90 giây. Tính cả hai tấm này, tổng WA giảm 0,9862 m².

Chạy từ đầu trên đủ 200 tấm, đạt **3.859 bộ, 83,4546%, WA 297,8168 m²**. Kiểm tra độc lập 89.329 mảnh, khe nhỏ nhất 1,010 mm. Có 69 tấm đạt từ 85%. Muốn đạt trung bình 85% phải giảm thêm 27,8168 m². Nếu chỉ thử các mục tiêu dùng tối đa 87% tấm, ngay cả khi xếp được hết các bộ trong giới hạn đó cũng chỉ đạt trung bình 84,7037%.

[Đo lường và các cận](XEP-XEN-KE.md) · [Bảng 110 giây](../models/benchmarks/mixed-110.csv) · [Tấm 674](so-sanh-674.svg).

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
npm run portfolio
npm run evaluate -- --workers 4 --save
.venv/bin/python tests/audit_polygons.py --all
```

Lệnh đo 200 mẫu dùng ngân sách **chung 15 giây cho mỗi đầu vào**, không dùng cột kết quả trước để chọn mục tiêu. Kiểm tra kết quả lượt đầu với nhãn đã lưu, kiểm tra JSON sau khi ghi và đọc lại, rồi dùng chương trình độc lập đối chiếu lại mọi đỉnh. [Đối chiếu trước và sau](../models/benchmarks/evaluation.json) có hai nhóm riêng. So với phiên bản 81,42%, nhóm 48 mẫu dùng chỉnh tham số tăng 1 bộ, giảm 0,778 m² vải thừa. Nhóm 152 mẫu còn lại tăng 8 bộ, giảm 4,338 m² vải thừa. Tất cả thuộc dữ liệu công khai đã dùng so sánh phiên bản, chưa có điểm của bộ test ẩn.

## Đối chứng về độ mịn trước khi thêm bước nén

Ở phiên bản 80,71%, trên 48 mẫu chỉnh tham số, sau khi có kết quả Cân bằng, nhóm thử riêng cách 17 ở dải 0,8 mm với mục tiêu thêm một bộ. Sáu và 18 lượt không cải thiện mẫu nào. Với 52 lượt, chỉ mẫu `set_000545` tăng từ 15 lên 16 bộ. Chi phí trung bình riêng bước 52 lượt là 1,84 giây. Vì vậy bước này nằm trong Chuyên sâu. Ở bản hiện tại, bước nén trong chế độ Cân bằng cũng đã xếp được 16 bộ trên mẫu đó.

```sh
npm run --silent solve -- data/iu/train/set_000545.json --quality deep --seconds 90 -o .cache/545.json
.venv/bin/python tests/audit_polygons.py data/iu/train/set_000545.json .cache/545.json
```

## Thứ tự đặt mảnh theo kích thước

[Thử trên 48 và 152 mẫu, kiểm tra toàn lịch trên hai mẫu](THU-TU-MANH.md). Mẫu 249 thêm một bộ và tiết kiệm 0,515281 m². Trên 152 mẫu tiếp theo, lượt thử mới không thêm bộ nào. Chưa cập nhật mốc trung bình toàn lịch.

## Chọn góc theo khổ vải và chuyển lượt xếp cột lên sớm

[Thí nghiệm trên 48 và 152 mẫu](GOC-THEO-KHO.md) · [400 lượt xếp ở cùng độ mịn](../models/benchmarks/row-angles.csv). Ở 2,2 mm, góc mới giữ kết quả của 199 mẫu và mất một bộ ở mẫu 788 so với đối chứng. Trong phép đo cả lịch trên mẫu 511, chuyển lượt 2,2 mm lên sớm đủ để tìm 30 bộ ở giây 50,551 thay vì 87,171. Các cách xếp mới chỉ bật trong thí nghiệm.
