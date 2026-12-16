# Thuyết minh đề tài tham gia vòng loại IT Hackathon 2026

_Bản dự thảo theo Mẫu S1 · Trường Đại học Quốc tế, ĐHQG-HCM · 16/12/2026_

## A1. Tên nhóm

ShipCODE

## A2. Tên đề tài

**Tiếng Việt**

SeamNest - Tối ưu số bộ rập hoàn chỉnh trên một tấm vải bằng học máy và tìm kiếm hình học

**English**

SeamNest - Maximizing Complete Garment Sets per Fabric Sheet Using Machine Learning and Geometric Search

## A3. Nhóm trưởng và A5. Thành viên

Hoàn thiện trên biểu mẫu gốc theo thông tin đăng ký của nhóm. Nhóm trưởng ký tên trên hồ sơ chính thức.

## B1. Tổng quan tình hình nghiên cứu trong và ngoài nước

Tại Việt Nam, Nguyễn Thị Lệ [1] khảo sát 30 đơn hàng áo T-shirt tại Xí nghiệp May xuất khẩu Yên Mỹ, HAFASCO. Nghiên cứu liên hệ các thông số của sơ đồ giác với định mức vải thực tế. Một câu hỏi cần giải quyết khi lập kế hoạch mua vải là khi nào một thay đổi trong cách giác giúp giảm được số tấm cần mua cho cả đơn hàng.

Trong nghiên cứu quốc tế, Elkeran [2] ghép các chi tiết thành cặp trước khi tìm cách bố trí. Cách ghép này gợi ý tận dụng phần lõm giữa các rập bất quy tắc. Umetani và Murakami [3] dùng biểu diễn theo đường quét để tăng tốc tìm kiếm trên hình đã rời rạc hóa. Gardeyn, Vanden Berghe và Wauters [4] chuyển bài toán tối ưu trên dải thành chuỗi bài toán tìm bố trí khả thi. Ba hướng này giải quyết những phần khác nhau của quy trình giác.

Với đề của IU [5], tấm vải có kích thước cố định. Một chi tiết bổ sung chỉ tạo ra giá trị tính điểm khi nó hoàn tất một bộ đủ số lượng từng loại. Nếu một bộ thiếu đúng một mảnh nhỏ, diện tích còn trống có thể đủ nhưng các khoảng trống nằm rải rác. Bài toán đặt ra là tìm được vùng cần sắp lại, đồng thời kiểm soát sai số hình học và giới hạn hai phút.

## B2. Ý tưởng khoa học, tính cấp thiết và tính mới

ShipCODE đặt câu hỏi ngay trong quá trình tìm kiếm **liệu có thể xếp trọn thêm một bộ sau khi thay đổi một phần sơ đồ hiện có hay không**. SeamNest luôn giữ một phương án đã kiểm tra để có thể kết thúc sớm. Với phương án có n bộ, hệ thống chọn một dải dọc và vùng cuối tấm, giữ các chi tiết bên ngoài, rồi xếp lại các chi tiết đã tháo cùng đủ thành phần của bộ thứ n + 1. Nếu chưa thành công, hệ thống thử thứ tự khác trong thời gian còn lại. Các vị trí do kỹ thuật viên khóa được bảo toàn.

Đóng góp đề xuất nằm ở cách phối hợp ba bước cho bộ dữ liệu và thước đo của IU.

1. **Chọn thứ tự bằng dữ liệu hình học.** Từ 3.000 lần dựng và kiểm tra sơ đồ, nhóm tạo nhãn để XGBoost ước lượng lợi ích của từng cách khởi tạo. Bộ giải vẫn thử các cách còn lại nếu còn thời gian.
2. **Thử thêm trọn bộ.** Hệ thống ghép các rập cùng loại quay ngược đầu, tìm khoảng trống và thay đổi góc theo cạnh. Khi chọn chỗ đặt, hệ thống tính cả phần diện tích bị kẹt và chênh lệch biên tại hai đầu mảnh để giảm khe hẹp. Thứ tự xếp và trọng số được điều chỉnh sau mỗi lần thử thêm bộ. Sau mỗi lần thử, hệ thống kiểm tra tọa độ trên hình gốc.
3. **Đo hiệu quả ở cấp đơn hàng.** Kỹ thuật viên xem cặp chi tiết có khe nhỏ nhất, khóa mảnh quan trọng và thử lại. Giao diện hiển thị ảnh hưởng của một bộ tăng thêm tới số tấm thực sự cần mua. Giá vải do người dùng nhập.

Khả năng thử nghiệm tại xưởng đến từ việc tính tại máy, xem lại phương án và đối chiếu từng tọa độ. Trước khi triển khai sản xuất cần kiểm chứng canh sợi, mặt vải, vùng lỗi và khả năng tận dụng vải cuối tấm với doanh nghiệp.

## B3. Kết quả nghiên cứu sơ khởi

Nhóm dùng 1.000 tệp huấn luyện công khai [6]. Qua kiểm đếm có 11.593 loại mảnh tính theo từng tệp. Mỗi tệp có từ 6 đến 16 loại, từ 9 đến 40 chi tiết mỗi bộ, toàn bộ là đa giác 4 đến 96 đỉnh. Ba cách khởi tạo tạo ra 3.000 kết quả đã kiểm tra để làm nhãn. Chia ngẫu nhiên với seed 20261216 thành 800 mẫu huấn luyện và 200 mẫu đánh giá. Kết quả dưới đây dùng đúng 200 mẫu, mỗi mẫu một tấm 9 m², khe 1 mm.

| Phương án | Tổng bộ | Dùng vải trung bình | Tổng WA |
|---|---:|---:|---:|
| Hộp bao | 2.802 | 60,20% | 716,465 m² |
| [Bản đầu](../models/benchmarks/baseline.csv) | 3.377 | 73,08% | 484,592 m² |
| [Trước khi căn dải](../models/benchmarks/previous.csv) | 3.662 | 79,06% | 377,006 m² |
| Lượt đầu do XGBoost chọn | 3.648 | 78,90% | 379,729 m² |
| Tốt nhất trong ba cách khởi tạo mới | 3.662 | 79,17% | 374,925 m² |
| [Trước khi nén](../models/benchmarks/before-compaction.csv) | 3.732 | 80,71% | 347,298 m² |
| [Sau khi nén](../models/benchmarks/before-beam.csv) | 3.769 | 81,42% | 334,421 m² |
| **Cân bằng, bản hiện tại** | **3.778** | **81,71%** | **329,306 m²** |

So với bản 81,42%, nhóm xếp thêm **9 bộ** và giảm tổng WA **5,115 m²** (1,53%). Có 11 mẫu tăng số bộ, 187 mẫu giữ nguyên và 2 mẫu giảm. Mỗi bộ có diện tích khác nhau tùy mã hàng.

**Mốc 90%.** Có 1/200 mẫu đạt ít nhất 90%. Cận trên trung bình 95,92% chỉ là giới hạn lý thuyết. Để đạt trung bình 90% còn phải tiết kiệm 149,306 m² trên 200 tấm.

**Phạm vi đo.** Dùng 48 mẫu đầu để thử tham số, đạt 82,14%. Trên 152 mẫu còn lại, tỷ lệ dùng vải từ 81,25% thành 81,57%, tổng WA giảm 4,338 m². Cả 200 mẫu đều thuộc dữ liệu công khai đã dùng so sánh phiên bản. Chưa có điểm trên tập ẩn.

**Kiểm tra hình học.** Cả 200 sơ đồ hợp lệ sau khi ghi và đọc lại JSON. Bộ kiểm tra độc lập bằng NumPy đã đối chiếu 87.473 mảnh, khe nhỏ nhất 1,010000 mm. Đặt ngân sách tìm kiếm 15 giây mỗi mẫu. Tính cả kiểm tra phương án, thời gian trung bình là 10,12 giây, trung vị 10,19 giây, p95 14,87 giây và lâu nhất 15,02 giây. Đề cho phép 120 giây mỗi mẫu. Đo trong hàm giải trên Apple M1 với bốn tác vụ đồng thời. Bản mới tách các tác vụ Python thành bốn tiến trình thay cho bốn luồng. Thời gian và số bộ có thể thay đổi theo tải máy. [Kết quả từng mẫu](../models/benchmarks/evaluation.csv) · [Tổng hợp](../models/benchmarks/evaluation.json).

**Đóng góp của AI.** XGBoost xếp thứ tự thử giữa cân bằng biên, căn dải theo biên cong và ưu tiên chiều dài. Chọn cấu hình bằng kiểm định chéo 5 phần trên 800 mẫu huấn luyện. Lượt đầu theo mô hình đạt 78,9039%, thấp hơn 0,0277 điểm phần trăm so với dùng cố định cách căn dải theo biên cong. Mô hình chọn đúng hoặc đồng hạng tốt nhất 186/200 lần. Phần cải thiện chủ yếu đến từ cách đặt mảnh và tìm thêm bộ. [Đối chứng 16 đặc trưng](../models/benchmarks/first-pass.json) · [Sáu cấu hình và mô hình đã chọn](../models/benchmarks/metrics.json).

Trong [thử nghiệm 12 cách khởi tạo](../models/benchmarks/portfolio.json), ExtraTrees đạt 78,9370%, cách cố định tốt nhất trên tập huấn luyện đạt 78,9500% trên cùng 200 mẫu. Đây là kết quả lượt đầu. Kết quả Cân bằng ở trên dùng XGBoost và các bước tìm kiếm hình học.

**Kiểm tra hiệu quả trên một mã hàng ngoài 48 mẫu thử.** Ở mẫu `set_000248`, lượt đầu xếp được 9 bộ. Giữ nhiều phương án rồi nén giúp xếp 10 bộ, tăng tỷ lệ dùng vải từ 76,91% lên 85,45%. Số đo khe nhỏ nhất sau khi xuất là 1,030530 mm. Với đơn giả định 90 bộ, khổ vải giữ nguyên và chỉ mua nguyên tấm, cần 9 tấm thay vì 10. Tính riêng từng tấm, phần vải thừa giảm 0,769 m². Mức tiết kiệm khi mua cả đơn còn phụ thuộc cách xưởng sử dụng phần vải còn lại.

**Ví dụ vận hành.** Với mẫu minh họa set_000000, cách hộp bao cho 25 bộ, bám mép vải cho 30 bộ. Đơn 280 bộ cần lần lượt 12 và 10 tấm nếu mua theo tấm nguyên. Theo đơn giá giả định 85.000 đồng/m², chênh lệch là 2 × 9 × 85.000 = 1.530.000 đồng. Với đơn 100 bộ, cả hai phương án cần 4 tấm. Cách tính chưa xét giá trị vải dư có thể thu hồi. Đây là ước tính trên dữ liệu cuộc thi, chưa có đơn hàng thực nghiệm tại xưởng.

**Giới hạn đánh giá.** Bộ dữ liệu trên chưa có hình tròn. Nhóm đã kiểm thử trường hợp hỗn hợp theo ví dụ của đề và một số hình tự tạo. Trang minh họa của IU [5] có giới hạn hiển thị 400 mảnh và có khác biệt khi đọc một số góc quay. Nhóm dùng chế độ góc vuông riêng để trình diễn. Bốn tệp ở chế độ này hiển thị 0 vi phạm, gồm set_000000, set_000422, set_000846 và set_000589. Các số liệu trong bảng dùng chế độ Cân bằng. Chưa có điểm từ bộ chấm chính thức hay tập ẩn.

## B4. Tài liệu tham khảo

1. Nguyễn Thị Lệ (2019). [Ảnh hưởng của thông số sơ đồ giác tới định mức vải áo T-shirt trong may công nghiệp](https://khcn.haui.edu.vn/media/29/uffile-upload-no-title29293.pdf). Tạp chí Khoa học & Công nghệ, Trường Đại học Công nghiệp Hà Nội, số 50, tr. 80-82.
2. Ahmed Elkeran (2013). [A new approach for sheet nesting problem using guided cuckoo search and pairwise clustering](https://doi.org/10.1016/j.ejor.2013.06.020). European Journal of Operational Research, 231(3), 757-769.
3. Shunji Umetani và Shohei Murakami (2022). [Coordinate descent heuristics for the irregular strip packing problem of rasterized shapes](https://doi.org/10.1016/j.ejor.2022.03.034). European Journal of Operational Research, 303(3), 1009-1026.
4. Jeroen Gardeyn, Greet Vanden Berghe và Tony Wauters (2025). [An open-source heuristic to reboot 2D nesting research](https://arxiv.org/abs/2509.13329). arXiv 2509.13329. [Kho mã Sparrow](https://github.com/JeroenGar/sparrow).
5. Ban tổ chức IT Hackathon 2026, Trường Đại học Quốc tế. Đề thi IT Hackathon 2026, tệp số 02 trong hồ sơ vòng loại và [trang minh họa](https://it-hackathon-2026.vercel.app/).
6. [Fabric Cutting Layout Training Dataset](https://github.com/miqua2308/ITHackathon). 1.000 tệp đầu vào do ban tổ chức dẫn trong đề thi.
7. Burke và cộng sự (2010). [Irregular Packing Using the Line and Arc No-Fit Polygon](https://doi.org/10.1287/opre.1090.0770). Operations Research.
8. A. Treibergs. [Mixed Area and the Isoperimetric Inequality](https://www.math.utah.edu/~treiberg/MixedAreaSlides.pdf#page=20). University of Utah.
9. Dong C. Liu và Jorge Nocedal (1989). [On the Limited Memory BFGS Method for Large Scale Optimization](https://doi.org/10.1007/BF01589116). Mathematical Programming.

10. Florian Fontan, [PackingSolver, tìm kiếm trên cây cho hình bất kỳ](https://fontanf.github.io/packingsolver/internals/irregular/tree_search.html).
11. Lin Xu và cộng sự, [SATzilla, lựa chọn thuật toán theo đầu vào](https://arxiv.org/abs/1111.2249).

## B5. Kế hoạch và phương pháp nghiên cứu

### B5.1. Mục tiêu

Tối đa số bộ hoàn chỉnh n trên tấm vải 6.000 × 1.500 mm. Với diện tích một bộ A, hệ thống giảm tổng diện tích thừa WA = L × W − n × A trên các đầu vào. Khe giữa mọi cặp chi tiết ít nhất 1 mm, cho phép chạm mép tấm, chỉ xoay và tịnh tiến. Mục tiêu vận hành là trả được JSON hợp lệ trong 120 giây và quản lý số tấm theo đơn hàng. Khi tổng WA chênh lệch dưới 0,01 mm², ưu tiên thời gian chạy theo đề.

### B5.2. Nội dung

**Nội dung 1. Chuẩn bị dữ liệu và kiểm chứng hình học**

Mục tiêu là phát hiện ngay lỗi có thể làm mất điểm một mẫu. Kiểm đếm số loại, số mảnh và số đỉnh. Tính diện tích theo công thức dây giày và πr². Từ đầu ra, khôi phục phép quay và tịnh tiến tốt nhất bằng số phức sau khi trừ trung bình tọa độ. So sánh mọi đỉnh với dung sai 0,000001 mm, kiểm tra biên tấm và số lượng từng loại theo mã bộ. Với hình tròn, dùng khoảng cách từ tâm trừ bán kính. Dùng chỉ mục không gian để lọc cặp cần đo. Kiểm thử thêm hình lõm, tiếp xúc đúng khe, vượt mép, thiếu đỉnh, lật và bộ thiếu mảnh.

**Nội dung 2. Xây dựng thuật toán xếp và cải thiện cục bộ**

Mục tiêu là xếp thêm bộ trong giới hạn thời gian. Chia theo dải ngang và tính biên trái, phải của hình trên cả dải. Với từng độ lệch dọc, tìm độ dịch ngang an toàn cho hai rập quay ngược đầu bằng hiệu biên trên các dải chung. Tính phần đệm bằng cung tròn quanh đỉnh và đoạn song song với cạnh [7]. Khi dịch sang phải, chỉ quét lại các hàng đã duyệt nếu vượt giới hạn của khoảng trống đã tìm. Ưu tiên bám mép vải và căn thẳng rập cùng loại. Dùng chu vi bao lồi và công thức Steiner [8] để tính cận trên có xét khe. Xem [lập luận và kết quả thử từng cách](NGHIEN-CUU.md). Ưu tiên duy trì biên liên tục giữa các dải lân cận. Với những lần thử chưa đủ bộ, dùng diện tích đã đặt để chọn thứ tự cần cải thiện. Thử tháo một vùng rồi xếp thêm trọn một bộ. Với phương án chỉ dài hơn tấm thật tối đa 4,5%, dùng L-BFGS [9] để giảm đồng thời phần thiếu khe và phần vượt mép. Cho các mảnh tự do dịch chuyển và xoay, giữ nguyên mảnh khóa. Kiểm tra lại mọi tọa độ trên tấm gốc. Lưu phương án hợp lệ có số bộ cao nhất. Phương pháp lấy mẫu góc và độ rộng dải có thể bỏ sót nghiệm tối ưu toàn cục.

Để tránh chốt vị trí của một loại rập quá sớm, nhóm áp dụng tìm kiếm theo chùm (beam search) [10]. Mỗi bước xếp đủ số bản sao của một loại cho n + 1 bộ. Với mỗi nhánh, thử năm cách ưu tiên hướng xoay, chiều dài và khoảng trống. Giữ tối đa sáu cách xếp sau mỗi bước, xét chiều dài trung bình trên các dải, chiều dài lớn nhất và độ gồ ghề của biên. Khi đã đủ các loại, ưu tiên sơ đồ ngắn nhất để nén. Lượt này chỉ áp dụng khi không có mảnh khóa.

**Nội dung 3. Chọn chiến lược và đo đóng góp của từng bước**

Mục tiêu là có phương án tốt sớm và định lượng phần đóng góp của mô hình. Dùng hai mô hình hồi quy XGBoost để dự đoán mức chênh lệch so với cân bằng biên. So sánh 16 đặc trưng mô tả hình và số lượng với phương án thêm 6 đặc trưng xếp thử. Kiểm định chéo chọn 16 đặc trưng và 36 cây độ sâu 2 cho mỗi mô hình. Tên tệp chỉ dùng ghép bảng đánh giá. Khi gặp cấu hình ngoài miền huấn luyện, dùng trực tiếp tìm kiếm hình học. Giai đoạn tiếp theo cần tách theo họ hình, cố định cùng ngân sách thời gian cho từng phương án, thử bỏ từng bước ghép và sửa, báo cáo cả chi phí thăm dò và thời gian đạt phương án tốt nhất.

Nhóm cũng so sánh cách chọn thuật toán theo từng đầu vào [11] với cách cố định. Dùng 800 mẫu để học từ 9.600 lượt dựng trên 12 tổ hợp độ rộng dải và cách đặt. Ba mô hình ExtraTrees, Random Forest và XGBoost cùng dự đoán chênh lệch tỷ lệ dùng vải. Chỉ đo mô hình thắng kiểm định chéo và phương án cố định trên 200 tệp còn lại. Phép đo này dành riêng cho lượt đầu.

**Nội dung 4. Xây dựng công cụ cho kỹ thuật viên và đối chiếu thực tế**

Mục tiêu là giúp kỹ thuật viên đánh giá quyết định mua vải. Website cục bộ hiển thị sơ đồ theo milimét, cặp mảnh gần nhất, số bộ, WA, thời gian, chi phí ước tính và lịch sử. Chọn chi tiết cần giữ rồi xếp lại. Khi có dữ liệu xưởng, so sánh với sơ đồ hiện hành trên cùng mã hàng, khổ vải, hướng sợi và nghiệp vụ xử lý phần dư. Cập nhật kiểm thử bằng công cụ chấm chính thức khi có và bổ sung yêu cầu chung kết sau khi ban tổ chức công bố.

## B6. Sản phẩm của đề tài

- Một bộ giải ngoại tuyến và bộ kiểm tra tọa độ cho đa giác, hình tròn, có giao diện dòng lệnh nhận và xuất JSON.
- Một mô hình chọn chiến lược gồm hai bộ hồi quy XGBoost kèm quy trình tạo nhãn, huấn luyện và đánh giá.
- Một ứng dụng web cục bộ cho kỹ thuật viên, hỗ trợ khóa chi tiết, so sánh, xem lịch sử, ước tính chi phí và xuất JSON, SVG, CSV.
- Báo cáo thực nghiệm và bảng kết quả tái kiểm tra được trên 200 mẫu.

---

## Ghi chú cho nhóm khi hoàn thiện hồ sơ

**Khai báo AI dự kiến.** Nhóm sử dụng OpenAI Codex để hỗ trợ đọc đề, tra cứu nghiên cứu, đề xuất thuật toán, tạo mã nguồn C++, Python và TypeScript, tích hợp giao diện, huấn luyện, viết và chạy kiểm thử, phân tích kết quả và soạn dự thảo này. Mô hình chạy bên trong sản phẩm là XGBoost trên CPU cục bộ. Cần cập nhật khai báo theo công việc thực tế của từng thành viên trước khi ký.

**Nguồn và giấy phép.** Thuật toán được triển khai riêng theo các ý tưởng đã trích dẫn ở B4. Dữ liệu và đề do ban tổ chức cung cấp. Logo dùng từ dự án ShipCODE tại UTE. Tham khảo giao diện UTE, AWS TTS và [Climate Lab](https://climatelab-shipcode.vercel.app/). React, React DOM, Motion và FastAPI dùng MIT. Lucide React dùng ISC, Be Vietnam Pro dùng OFL-1.1. Shapely và Uvicorn dùng BSD-3-Clause, XGBoost dùng Apache-2.0. NumPy gồm BSD-3-Clause và các thông báo kèm theo. Kiểm tra tệp giấy phép đi kèm từng phiên bản và các phụ thuộc gián tiếp trước khi phân phối.

**Thủ tục.** Đối chiếu Mẫu S1 gốc, hoàn tất thông tin A3, A5, ngày và chữ ký. Theo [thể lệ, Điều 8 đến 10 và 22](https://drive.google.com/file/d/1jIezSsPTNhp5ivj2uzhcDu2BRN-9w39J/view), lưu ý mốc dự kiến trước 23 giờ 59 ngày 20/12/2026. Nếu được chọn vào chung kết, kiểm tra thông báo về phần phát triển thêm, thời điểm lập kho mã mới, điều kiện công khai và khai báo phần có sẵn. Tách rõ nghiên cứu vòng loại với phần phát triển trong giờ thi. [Mã nguồn vòng loại](https://github.com/nguyenkhang310/seamnest).
