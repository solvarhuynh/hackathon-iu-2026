# Option 2: bộ giải hai chiều

Mỗi mảnh giữ hướng gốc (0°) hoặc quay đúng 180°. Cách sắp xếp và kết quả nằm trong [báo cáo Option 2](../../../docs/OPTION-2-HAI-CHIEU.md).

Thư mục này chạy độc lập và chưa ghép vào `engine/` ở gốc repo. Mọi lệnh dưới đây chạy trong `local/research/option-2`.

## 1. Chuẩn bị

Cần Python 3.11 trở lên và `g++`. Các lệnh dưới dành cho Linux hoặc WSL.

```bash
cd local/research/option-2
python3 -m venv .venv && source .venv/bin/activate
pip install "numpy>=2,<3" "shapely>=2.1,<3" pytest

mkdir -p .cache data/iu
g++ -std=c++17 -O3 -ffast-math engine/nest.cpp -o .cache/nest
g++ -std=c++17 -O3 -ffast-math engine/lane/nest.cpp -o .cache/nest-lane
```

Dữ liệu IU không nằm trong Git. Lấy dữ liệu về `data/iu/train/` ở gốc repo theo [hướng dẫn dữ liệu](../../../data/README.md), rồi tạo bản sao có cờ hai chiều:

```bash
ln -s ../../../../../data/iu/train data/iu/train
python scripts/rotation_lab.py prepare
```

Kiểm tra bản cài đặt:

```bash
python -m pytest tests
```

## 2. Các bản có thể chạy

Mặc định là bản tốt nhất: ghép làn luân phiên với cột đảo đầu. Hai biến môi trường dưới đây chỉ dùng để so sánh.

| Biến | Giá trị |
|---|---|
| `SEAMNEST_LANES` | `0` tắt ghép làn, chỉ còn cột so le |
| `SEAMNEST_KIND` | Kiểu cột: `turn` đảo đầu (mặc định), `same` cùng chiều, `both` thử cả hai |

## 3. Chạy trên CPU của máy

**Một mẫu:**

```bash
python -m engine.cli data/iu/two-way/set_000652.json --quality auto --seconds 285 --progress -o .cache/652.json
python -m engine.cli data/iu/two-way/set_000652.json --check .cache/652.json
```

Với tệp chưa có `"rotation_mode": "two_way"`, thêm `--rotation two-way` vào cả hai lệnh. Thiếu cờ này, bộ giải hiểu là được xoay tự do.

**Nhiều mẫu:**

```bash
python scripts/rotation_lab.py run .cache/cpu-90 --count 48 --seconds 90 --workers 4
```

- `--workers`: số mẫu chạy cùng lúc, nên nhỏ hơn số nhân CPU.
- `--count`: tối đa 200 mẫu đánh giá. Dùng `--all` để chạy đủ 1.000 mẫu.
- Bị ngắt giữa chừng thì chạy lại đúng lệnh cũ, các mẫu đã xong được giữ lại.

## 4. Chạy trên Modal

Modal tính phí vào tài khoản đang đăng nhập. Lệnh này tải mã bộ giải và các mẫu IU lên Modal. Modal tự điều khiển lượt chạy, nên **tắt máy được ngay sau lệnh `launch`**.

```bash
pip install modal
modal setup

modal deploy deploy/modal_two_way.py
python deploy/modal_two_way.py launch hai-chieu-285 285 0
```

Các tham số sau `launch` lần lượt là:

1. Tên lượt chạy. Dùng tên mới nếu đã sửa mã hoặc đổi tham số.
2. Số giây mỗi mẫu, tối đa 298.
3. Số mẫu, `0` là đủ 1.000. 200 mẫu đánh giá luôn chạy trước. Số âm, ví dụ `-60`, lấy 60 mẫu ngoài 200 mẫu đánh giá để thử ý tưởng.
4. Bản cần chạy, có thể bỏ trống: `lanes` là bản có ghép làn, `columns` là bản trước đó. Viết `lanes,columns` để so hai bản.

Xem tiến độ và tải kết quả:

```bash
modal volume ls seamnest-option-2 hai-chieu-285
modal volume get seamnest-option-2 hai-chieu-285 .cache/
```

Có tệp `FINISHED` là đã chạy xong đủ mẫu. Kết quả nằm trong `lanes/results.csv` và `lanes/placements/`. Mẫu bị lỗi được ghi vào `errors.log`.

Với 100 mẫu cùng lúc, 1.000 mẫu ở mức 285 giây dùng tối đa khoảng 80 giờ CPU và mất khoảng 50 phút.

## 5. Các tệp chính

| Tệp | Vai trò |
|---|---|
| `engine/core.py` | Lịch chạy: sơ đồ ban đầu, sau đó luân phiên ghép làn (chế độ 40) và tách chồng (chế độ 49) |
| `engine/lane/` | Bộ ghép làn của nhóm, khóa ở 0° và 180°, dịch thành `.cache/nest-lane` |
| `engine/lane/laneplan.hpp` | Tạo các làn và chọn cách chồng làn theo khổ vải |
| `engine/infill.hpp` | Xếp rập lớn, nhét rập nhỏ, điều khiển tách chồng |
| `engine/lattice.hpp` | Các kiểu cột so le, cùng chiều và đảo đầu |
| `engine/relocate.hpp` | Đẩy các mảnh ra cho hết chồng |
| `engine/geometry.py` | Kiểm tra góc 0° và 180°, khe, mép vải và số bộ |
| `deploy/modal_two_way.py` | Chạy hàng loạt trên Modal |
| `scripts/rotation_lab.py` | Tạo dữ liệu hai chiều, chạy hàng loạt trên CPU |
