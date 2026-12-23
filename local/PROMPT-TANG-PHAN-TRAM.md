# Prompt: đưa phần ghép làn vào SeamNest để tăng %

> **Cách dùng.** Mở Claude Code ở thư mục gốc repo, dán toàn bộ phần dưới đường kẻ.
>
> Trước khi dùng trong giờ thi, hỏi Ban Tổ chức xem mã viết trước có được dùng không. Theo Điều 9, mã cũ chỉ được dùng nếu **đã công khai trước 08:00 ngày 26/12/2026 và được khai báo**. Phần dùng lại không được tính điểm sáng tạo. Nếu không được dùng, chỉ đọc prompt này để hiểu ý tưởng, rồi viết lại trong giờ thi.

---

Bạn là kỹ sư C++/Python của nhóm ShipCODE. Trao đổi bằng tiếng Việt. Hãy đưa **ghép làn (chế độ 40)** vào bộ giải SeamNest.

## Kết quả đã đo

Đo trên 200 tấm công khai, 110 giây mỗi tấm, chạy 4 tệp song song, mỗi tệp 3 tiến trình ghép làn.

| | Trước | Sau |
|---|---:|---:|
| Số bộ | 3.876 | 3.922 |
| Dùng vải trung bình | 83,80% | 84,68% |
| Tổng WA | 291,58 m² | 275,69 m² |
| Tăng / giữ / giảm | | 45 / 155 / 0 |
| Thời gian trung vị / lâu nhất | 48 s / 110 s | 109,3 s / 109,9 s |

- Cả 200 sơ đồ qua `check` và `tests/audit_polygons.py`. Khe nhỏ nhất 1,010 mm.
- Mốc "Trước" đo trên Apple M1. Mốc "Sau" đo trên máy Windows/WSL 16 luồng. Bảng từng tấm ở `local/research/results/lanes-200.csv`.

## Ý tưởng

1. Mảnh cùng loại quay ngược đầu nhau thì lồng khít. Lặp lại theo chiều dài vải sẽ thành một **làn**.
2. Chọn các làn có tổng chiều cao vừa khổ 1.500 mm. Đây là bài toán cái túi. Phương pháp sinh cột gợi ý các cách chồng làn, rồi một bài toán quy hoạch tuyến tính nhỏ chia chiều dài thành 1 đến 4 đoạn.
3. Đặt mỗi làn như một khối cứng. Phần còn thiếu lấp bằng `attempt` có sẵn. Nén về đúng khổ bằng `smooth` và `untangle`, sau đó chỉ nhận nghiệm qua `saveFit` và `check` của Python.
4. Vài tiến trình chế độ 40 chạy song song với lịch cũ, mỗi tiến trình một hạt giống, cùng nhắm tới `n + 1` bộ. Có nghiệm hợp lệ thì nhận và chuyển sang `n + 2`.

Chi tiết thuật toán: `local/research/port/docs/GHEP-LAN.md`.

## Các tệp thay đổi

Bản sạch nằm trong `local/research/port/`, cùng cấu trúc với repo.

| Tệp | Loại | Nội dung |
|---|---|---|
| `engine/laneplan.hpp` | Mới, 457 dòng | `laneKinds` tạo làn theo 180 góc. `laneSequence` sinh vị trí trong làn. `sizeSections` là simplex nhỏ. `laneStacks` sinh cột theo bài toán cái túi. `laneProposals` chia đoạn |
| `engine/lanes.hpp` | Mới, 568 dòng | `LaneSearch`: dựng nháp từ làn, lấp, đột biến. `planLanes` ra 160 bản nháp nguyên. `laneDrafts` chạy mô phỏng luyện kim với 8, 4, 2, 1 chuỗi, rồi `repair` và `retry` |
| `engine/race.py` | Mới, 105 dòng | `workers()` đọc `SEAMNEST_LANES` (0 là tắt, `auto` là min(4, số nhân/2)). `LaneRace` chạy tiến trình con, ghi ra tệp tạm. `won()` chỉ ngắt lượt khác khi đã có nghiệm |
| `engine/core.py` | Sửa | Thêm `decode()` để đọc kết quả chế độ 40. Trong `solve`: tạo `LaneRace` khi lịch thích nghi bật, không có mảnh khóa và khe bằng 1. `poll()` nhận nghiệm qua `accept`. Truyền `cancel=... or race.won()` vào `trial`. Sau lịch cũ, chờ các làn tới hết giờ. Dừng tiến trình trong `finally` |
| `engine/nest.cpp` | Sửa, +6 dòng | `#include <map>`, `<tuple>`, `"laneplan.hpp"`, `"lanes.hpp"`. Trong `search`: `if (mode == 40) return laneDrafts(lower, rounds)` |
| `engine/relocate.hpp` | Sửa, +46 dòng | `densify()` và `denseShapes` thêm điểm trên cạnh dài của mảnh mỏng, vì chồng lấn trước đây chỉ đo tại đỉnh. `startFit` dùng bản đã thêm điểm. `untangle` nhận thêm tham số `shake` cho hạt giống |
| `scripts/run.mjs` | Sửa, +3 dòng | Thêm hai `.hpp` vào danh sách biên dịch lại. Bật `SEAMNEST_LANES ??= "auto"` khi ở chế độ thi |
| `deploy/modal_app.py` | Sửa, +3 dòng | Thêm `laneplan.hpp`, `lanes.hpp`, `engine/race.py` vào ảnh Modal |
| `scripts/benchmark_adaptive.py` | Sửa, +2 dòng | Thêm cờ `--lanes N` |
| `tests/test_lanes.py` | Mới, 9 test | Sơ đồ hợp lệ sau khi ghi JSON. Mục tiêu bất khả thì trả rỗng. Hình tròn bị bỏ qua. Không còn tiến trình sót. Tiến trình lỗi không ngắt lịch. Số tiến trình |
| `docs/GHEP-LAN.md` | Mới | Giải thích thuật toán. `@@SUMMARY@@` và `@@RESULT@@` chờ điền số |

## Các bước

1. Chạy `git status`, rồi sao lưu `models/benchmarks/grid-110.csv` làm mốc.
2. Chép từng tệp trong `local/research/port/` vào đúng vị trí trong repo. Với tệp đã có, so diff trước khi chép, vì repo có thể đã đổi sau ngày 23/12.
3. Biên dịch bằng `g++ -std=c++17 -O3 -ffast-math -Wall -Wextra engine/nest.cpp -o .cache/nest`. Không được có cảnh báo mới.
4. Chạy `ruff check engine tests` và `pytest -q tests/`, mỗi tệp test một tiến trình song song.
   - `test_alns.py::test_long_repair_uses_geometry_with_renamed_patterns` đã lỗi sẵn trên Linux ở mã gốc. Không tính là lỗi mới, nhưng phải ghi rõ.
5. Kiểm tra khi tắt `SEAMNEST_LANES`: kết quả chế độ cũ phải giống từng byte với bản trước, cùng đầu vào và hạt giống.
6. Đo 48 tấm đầu, rồi 152 tấm sau:

   ```sh
   .venv/bin/python scripts/benchmark_adaptive.py --grid-retry --lanes 3 .cache/lanes-new
   ```

   So từng tấm với `grid-110.csv`. Báo số tấm tăng, giữ, giảm, tổng WA, tỷ lệ trung bình, thời gian trung vị, p95 và lâu nhất, cùng số lỗi.
7. Kiểm tra độc lập: `.venv/bin/python tests/audit_polygons.py --all`.
8. Điền số vào `docs/GHEP-LAN.md`. Cập nhật README, gồm lệnh chạy có `SEAMNEST_LANES=auto` và một dòng trong bảng kết quả.
9. Commit. Ghi việc dùng AI vào `AI-USAGE.md`.

## Cấm

- Không giảm khe 1 mm, không nới dung sai, không bỏ mẫu khó.
- Không đọc kết quả cũ, tên tệp hay bảng đo trong lúc giải.
- Không bỏ bước `check` của Python trước khi nhận nghiệm từ chế độ 40.
- Không bật ghép làn khi có mảnh khóa, hình tròn hoặc khe khác 1 mm. Mã hiện đã tự tắt trong các trường hợp này.

## Hướng có thể tăng thêm

Các hướng dưới đây **chưa đo**.

- Dùng 8 đến 14 tiến trình ghép làn cho mỗi tấm nếu máy chấm nhiều nhân. Hiện dùng 3.
- Dừng sớm khi các làn không tiến triển, để giảm thời gian.
- Tấm gần đạt nhưng nháp còn dài hơn tấm 100 đến 170 mm. Thường cần dưới 70 đến 85 mm thì mới nén được.

Hai hướng **đã thử và không giúp**, đừng làm lại: ghép xen kẽ hai loại mảnh trong một làn (v14) và đổi loại mảnh giữa làn (v15). Xem `THI-NGHIEM.md`.
