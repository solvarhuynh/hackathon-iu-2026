# Option 1: bộ giải một chiều

Mọi mảnh giữ hướng 0° như trong tệp đầu vào. Cách sắp xếp và kết quả nằm trong [báo cáo Option 1](../../../docs/OPTION-1-MOT-CHIEU.md).

Thư mục này chạy độc lập và chưa ghép vào `engine/` ở gốc repo. Mọi lệnh dưới đây chạy trong `local/research/option-1`.

## 1. Chuẩn bị

Cần Python 3.11 trở lên và `g++`. Các lệnh dưới dành cho Linux hoặc WSL.

```bash
cd local/research/option-1
python3 -m venv .venv && source .venv/bin/activate
pip install "numpy>=2,<3" "shapely>=2.1,<3" pytest

mkdir -p .cache data/iu
g++ -std=c++17 -O3 -ffast-math engine/nest.cpp -o .cache/nest
```

Dữ liệu IU không nằm trong Git. Lấy dữ liệu về `data/iu/train/` ở gốc repo theo [hướng dẫn dữ liệu](../../../data/README.md), rồi tạo bản sao có cờ một chiều:

```bash
ln -s ../../../../../data/iu/train data/iu/train
python scripts/rotation_lab.py prepare
```

Kiểm tra bản cài đặt:

```bash
python -m pytest tests
```

## 2. Chạy trên CPU của máy

**Một mẫu:**

```bash
python -m engine.cli data/iu/one-way/set_000589.json --quality auto --seconds 285 --progress -o .cache/589.json
python -m engine.cli data/iu/one-way/set_000589.json --check .cache/589.json
```

Với tệp chưa có `"rotation_mode": "one_way"`, thêm `--rotation one-way` vào cả hai lệnh. Thiếu cờ này, bộ giải hiểu là được xoay tự do.

**Nhiều mẫu:**

```bash
python scripts/rotation_lab.py run .cache/cpu-90 --count 48 --seconds 90 --workers 4
```

- `--workers`: số mẫu chạy cùng lúc, nên nhỏ hơn số nhân CPU.
- `--count`: tối đa 200 mẫu đánh giá. Dùng `--all` để chạy đủ 1.000 mẫu.
- Bị ngắt giữa chừng thì chạy lại đúng lệnh cũ, các mẫu đã xong được giữ lại.
- 200 mẫu, 90 giây, 4 mẫu cùng lúc mất khoảng 75 phút.

## 3. Chạy trên Modal

Modal tính phí vào tài khoản đang đăng nhập. Lệnh này tải mã bộ giải và các mẫu IU lên Modal.

```bash
pip install modal
modal setup

export SEAMNEST_MODAL_CONTAINERS=100
modal run deploy/modal_rotation.py --out .cache/modal-285 --count 200 --seconds 285
```

- `SEAMNEST_MODAL_CONTAINERS`: số mẫu chạy cùng lúc, tối đa 128 và không vượt giới hạn của tài khoản Modal. Mặc định là 16.
- `--count 1000`: chạy đủ 1.000 mẫu. 200 mẫu đánh giá luôn chạy trước.
- `--seconds`: tối đa 298.
- Giữ máy bật và có mạng cho tới khi xong. Nếu bị ngắt, chạy lại đúng lệnh cũ.
- Chạy lại với `--count` lớn hơn và cùng `--out` thì dùng lại các mẫu đã xong. Nếu đã sửa mã hoặc đổi `--seconds`, chọn `--out` khác.

Với 100 mẫu cùng lúc, thời gian đã đo:

| Lượt chạy | Thời gian chờ | CPU tối đa |
|---|---:|---:|
| 200 mẫu, 90 giây | khoảng 4 phút | 5 giờ |
| 200 mẫu, 285 giây | khoảng 11 phút | 16 giờ |
| 1.000 mẫu, 90 giây | khoảng 16 phút | 25 giờ |

Kết quả ghi vào `results.csv` và `placements/` trong thư mục `--out`.

## 4. Các tệp chính

| Tệp | Vai trò |
|---|---|
| `engine/core.py` | Lịch chạy một chiều: sơ đồ ban đầu, sau đó các lượt tách chồng (chế độ 49) |
| `engine/infill.hpp` | Xếp rập lớn, nhét rập nhỏ, điều khiển tách chồng |
| `engine/lattice.hpp` | Hai kiểu cột so le |
| `engine/relocate.hpp` | Đẩy các mảnh ra cho hết chồng |
| `engine/geometry.py` | Kiểm tra góc 0°, khe, mép vải và số bộ |
| `deploy/modal_rotation.py` | Chạy hàng loạt trên Modal |
| `scripts/rotation_lab.py` | Tạo dữ liệu một chiều, chạy hàng loạt trên CPU |
