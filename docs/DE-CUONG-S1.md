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

1. **Chọn thứ tự bằng kết quả xếp thử.** Cùng một tập thông số diện tích có thể cho nhiều cách lồng rập. Hệ thống thử một phần nhỏ trên dải thưa để lấy tín hiệu về độ khít, sau đó dùng XGBoost ước lượng lợi ích của từng cách khởi tạo.
2. **Thử thêm trọn bộ.** Hệ thống ghép các rập cùng loại quay ngược đầu, tìm khoảng trống và thay đổi góc theo cạnh. Khi chọn chỗ đặt, hệ thống tính cả phần diện tích bị kẹt và chênh lệch biên tại hai đầu mảnh để giảm khe hẹp. Thứ tự xếp và trọng số được điều chỉnh sau mỗi lần thử thêm bộ. Sau mỗi lần thử, hệ thống kiểm tra tọa độ trên hình gốc.
3. **Đo hiệu quả ở cấp đơn hàng.** Kỹ thuật viên xem cặp chi tiết có khe nhỏ nhất, khóa mảnh quan trọng và thử lại. Giao diện hiển thị ảnh hưởng của một bộ tăng thêm tới số tấm thực sự cần mua. Giá vải do người dùng nhập.

Khả năng thử nghiệm tại xưởng đến từ việc tính tại máy, xem lại phương án và đối chiếu từng tọa độ. Trước khi triển khai sản xuất cần kiểm chứng canh sợi, mặt vải, vùng lỗi và khả năng tận dụng vải cuối tấm với doanh nghiệp.

## B3. Kết quả nghiên cứu sơ khởi

Nhóm dùng 1.000 tệp huấn luyện công khai [6]. Qua kiểm đếm có 11.593 loại mảnh tính theo từng tệp. Mỗi tệp có từ 6 đến 16 loại, từ 9 đến 40 chi tiết mỗi bộ, toàn bộ là đa giác 4 đến 96 đỉnh. Ba cách khởi tạo tạo ra 3.000 kết quả đã kiểm tra để làm nhãn. Chia ngẫu nhiên với seed 20261216 thành 800 mẫu huấn luyện và 200 mẫu đánh giá. Kết quả dưới đây dùng đúng 200 mẫu, mỗi mẫu một tấm 9 m², khe 1 mm.

| Phương án | Tổng số bộ | Tỷ lệ sử dụng trung bình | Tổng diện tích thừa |
|---|---:|---:|---:|
| Xếp theo hộp bao | 2.802 | 60,20% | 716,465 m² |
| Chọn tốt nhất giữa xếp theo bộ, gom theo loại, ghép ngược đầu | 3.201 | 69,33% | 552,022 m² |
| Cân bằng, bản trước | 3.377 | 73,08% | 484,592 m² |
| **Cân bằng, bản hiện tại** | **3.662** | **79,06%** | **377,006 m²** |

So với [bản trước](../models/benchmarks/baseline.csv), phiên bản mới xếp thêm **285 bộ**, giảm **107,587 m²** vải thừa (22,20%). Số bộ tăng ở 175 mẫu và giữ nguyên ở 25 mẫu. So với kết quả tốt nhất trong ba cách khởi tạo, 195 mẫu tăng số bộ và 5 mẫu giữ nguyên.

Nhóm đã dùng 48 mẫu đầu trong bảng gốc để thử tham số tìm kiếm. Trên 152 mẫu còn lại, tỷ lệ tận dụng tăng từ 73,10% lên 79,07%, tổng diện tích thừa giảm 22,20%. Cả 200 mẫu đã được dùng để so sánh các phiên bản mô hình. Kết quả chỉ phản ánh tập công khai.

**200/200** sơ đồ qua kiểm tra hình học sau khi ghi và đọc lại JSON. Bộ kiểm tra độc lập bằng NumPy đã đối chiếu 84.807 mảnh. Khe nhỏ nhất đo được là 1,01 mm. Với ngân sách 15 giây mỗi mẫu, thời gian trung bình là 4,91 giây, dài nhất 13,50 giây. Đo trong hàm giải trên Apple M1 với bốn tác vụ đồng thời. Mỗi lần giải dùng một luồng C++ trên CPU. Thời gian và số bộ tìm được có thể thay đổi theo tải máy. [Kết quả từng mẫu](../models/benchmarks/evaluation.csv) · [Tổng hợp](../models/benchmarks/evaluation.json).

**Thí nghiệm tách riêng tác dụng của AI.** Khi chỉ lấy cách đầu tiên, phương án cố định được chọn từ tập huấn luyện đạt 67,8024%. Dùng 16 đặc trưng hình học đạt 67,8439%. Thêm 6 đặc trưng thăm dò đạt 67,9398%, cao hơn cách cố định 0,1374 điểm phần trăm. Mô hình chọn đúng hoặc đồng hạng tốt nhất trong 149/200 mẫu. Lợi ích chính quan sát được đến từ các bước tìm kiếm bổ sung. Cùng tập đánh giá đã được dùng để so sánh hai phiên bản, nên cần kiểm tra lại trên các họ rập khác. [Kết quả XGBoost](../models/benchmarks/metrics.json).

**Ví dụ vận hành.** Với mẫu minh họa set_000000, cách hộp bao cho 25 bộ, bám cạnh dài cho 30 bộ. Đơn 280 bộ cần lần lượt 12 và 10 tấm nếu mua theo tấm nguyên. Theo đơn giá giả định 85.000 đồng/m², chênh lệch là 2 × 9 × 85.000 = 1.530.000 đồng. Với đơn 100 bộ, cả hai phương án cần 4 tấm. Cách tính chưa xét giá trị vải dư có thể thu hồi. Đây là ước tính trên dữ liệu cuộc thi, chưa có đơn hàng thực nghiệm tại xưởng.

**Giới hạn đánh giá.** Bộ dữ liệu trên chưa có hình tròn. Nhóm đã kiểm thử trường hợp hỗn hợp theo ví dụ của đề và một số hình tự tạo. Trang minh họa của IU [5] có giới hạn hiển thị 400 mảnh và có khác biệt khi đọc một số góc quay. Nhóm dùng chế độ góc vuông riêng để trình diễn. Bốn tệp ở chế độ này hiển thị 0 vi phạm, gồm set_000000, set_000422, set_000846 và set_000589. Các số liệu trong bảng dùng chế độ Cân bằng. Chưa có điểm từ bộ chấm chính thức hay tập ẩn.

## B4. Tài liệu tham khảo

1. Nguyễn Thị Lệ (2019). [Ảnh hưởng của thông số sơ đồ giác tới định mức vải áo T-shirt trong may công nghiệp](https://khcn.haui.edu.vn/media/29/uffile-upload-no-title29293.pdf). Tạp chí Khoa học & Công nghệ, Trường Đại học Công nghiệp Hà Nội, số 50, tr. 80-82.
2. Ahmed Elkeran (2013). [A new approach for sheet nesting problem using guided cuckoo search and pairwise clustering](https://doi.org/10.1016/j.ejor.2013.06.020). European Journal of Operational Research, 231(3), 757-769.
3. Shunji Umetani và Shohei Murakami (2022). [Coordinate descent heuristics for the irregular strip packing problem of rasterized shapes](https://doi.org/10.1016/j.ejor.2022.03.034). European Journal of Operational Research, 303(3), 1009-1026.
4. Jeroen Gardeyn, Greet Vanden Berghe và Tony Wauters (2025). [An open-source heuristic to reboot 2D nesting research](https://arxiv.org/abs/2509.13329). arXiv 2509.13329. [Kho mã Sparrow](https://github.com/JeroenGar/sparrow).
5. Ban tổ chức IT Hackathon 2026, Trường Đại học Quốc tế. Đề thi IT Hackathon 2026, tệp số 02 trong hồ sơ vòng loại và [trang minh họa](https://it-hackathon-2026.vercel.app/).
6. [Fabric Cutting Layout Training Dataset](https://github.com/miqua2308/ITHackathon). 1.000 tệp đầu vào do ban tổ chức dẫn trong đề thi.

## B5. Kế hoạch và phương pháp nghiên cứu

### B5.1. Mục tiêu

Tối đa số bộ hoàn chỉnh n trên tấm vải 6.000 × 1.500 mm. Với diện tích một bộ A, hệ thống giảm tổng diện tích thừa WA = L × W − n × A trên các đầu vào. Khe giữa mọi cặp chi tiết ít nhất 1 mm, cho phép chạm mép tấm, chỉ xoay và tịnh tiến. Mục tiêu vận hành là trả được JSON hợp lệ trong 120 giây và quản lý số tấm theo đơn hàng. Khi tổng WA chênh lệch dưới 0,01 mm², ưu tiên thời gian chạy theo đề.

### B5.2. Nội dung

**Nội dung 1. Chuẩn bị dữ liệu và kiểm chứng hình học**

Mục tiêu là phát hiện ngay lỗi có thể làm mất điểm một mẫu. Kiểm đếm số loại, số mảnh và số đỉnh. Tính diện tích theo công thức dây giày và πr². Từ đầu ra, khôi phục phép quay và tịnh tiến tốt nhất bằng số phức sau khi trừ trung bình tọa độ. So sánh mọi đỉnh với dung sai 0,000001 mm, kiểm tra biên tấm và số lượng từng loại theo mã bộ. Với hình tròn, dùng khoảng cách từ tâm trừ bán kính. Dùng chỉ mục không gian để lọc cặp cần đo. Kiểm thử thêm hình lõm, tiếp xúc đúng khe, vượt mép, thiếu đỉnh, lật và bộ thiếu mảnh.

**Nội dung 2. Xây dựng thuật toán xếp và cải thiện cục bộ**

Mục tiêu là xếp thêm bộ trong giới hạn thời gian. Chia theo dải ngang và tính biên trái, phải của hình trên cả dải. Với từng độ lệch dọc, tìm độ dịch ngang an toàn cho hai rập quay ngược đầu bằng hiệu biên trên các dải chung. Duyệt vị trí còn trống, chọn góc theo cạnh và tìm sơ đồ khả thi. Ưu tiên duy trì biên liên tục giữa các dải lân cận. Với những lần thử chưa đủ bộ, dùng diện tích đã đặt để chọn thứ tự cần cải thiện. Thử tháo một vùng rồi xếp thêm trọn một bộ. Lưu phương án hợp lệ có số bộ cao nhất. Phương pháp lấy mẫu góc và độ rộng dải có thể bỏ sót nghiệm tối ưu toàn cục.

**Nội dung 3. Chọn chiến lược và đo đóng góp của từng bước**

Mục tiêu là có phương án tốt sớm và định lượng phần đóng góp của mô hình. Dùng hai mô hình hồi quy XGBoost để dự đoán mức chênh lệch so với xếp theo bộ. Mỗi đầu vào có 16 đặc trưng mô tả hình và số lượng, thêm 6 đặc trưng từ xếp thử. Tên tệp chỉ dùng ghép bảng đánh giá. Khi gặp cấu hình ngoài miền huấn luyện, dùng trực tiếp tìm kiếm hình học. Giai đoạn tiếp theo cần tách theo họ hình, cố định cùng ngân sách thời gian cho từng phương án, thử bỏ từng bước ghép và sửa, báo cáo cả chi phí thăm dò và thời gian đạt phương án tốt nhất.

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
