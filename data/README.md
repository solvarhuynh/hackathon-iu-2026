# Dữ liệu IU

`npm run data` lấy thư mục `train` và README từ [ITHackathon ở phiên bản 74dc598](https://github.com/miqua2308/ITHackathon/tree/74dc598ba24ae50e4b483cc6d452a932927db66c) vào `data/iu/`. Chương trình kiểm tra tên và SHA-256 của 1.000 tệp JSON theo thứ tự tên, giữ nguyên thư mục đã có nếu dữ liệu khác phiên bản.

Thư mục `iu/` được Git bỏ qua. Có thể chép nguyên thư mục `train` vào `data/iu/` khi cài ngoại tuyến. Lệnh `npm run solve` chỉ cần tệp đầu vào của bạn và các phụ thuộc đã cài.

Danh sách 200 mẫu đánh giá nằm trong [holdout.csv](../models/benchmarks/holdout.csv). Các mẫu còn lại dùng để huấn luyện bộ chọn chiến lược.
