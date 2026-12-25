# Danh mục tệp thí nghiệm

Ghi lại mọi thư mục và tệp do các lần thí nghiệm sinh ra, để biết cái gì cần giữ, cái gì xóa được. Cập nhật 24/12/2026.

**Quy ước từ nay:**
1. Mỗi lần thí nghiệm chỉ ghi kết quả vào **một** thư mục `local/research/results/<ngày>-<tên-ngắn>/`, ví dụ `results/2026-12-24-modal-1k/`. Không tạo thư mục mới ở gốc repo, trong `.cache/` hay rải trong `exp/`.
2. Mã chạy thí nghiệm để trong `local/research/exp/`.
3. Thêm một dòng vào bảng ở mục 2 ngay khi tạo thư mục. Khi xóa thì xóa luôn dòng đó.
4. Nếu chạy trên Modal hoặc WSL, ghi cả vị trí ở đó vào mục 3, vì những chỗ này không nằm trong repo.

**Nhãn ở cột "Giữ?":**
- **Giữ**: là bằng chứng cho số liệu trong THI-NGHIEM.md, hoặc mã đang dùng.
- **Sau thi**: hiện vẫn có ích, xóa được sau vòng chung kết.
- **Xóa được**: bản nháp, bản trùng hoặc tệp tạm.

## 1. Tài liệu (`local/`)

| Đường dẫn | Nội dung | Git | Giữ? |
|---|---|---|---|
| `local/01 - Hồ sơ đăng ký…docx` | Hồ sơ đăng ký, có thông tin cá nhân | bỏ qua | Giữ, **không bao giờ push** |
| `local/de-thi.md`, `local/the-le.md` | Đề và thể lệ chép lại | có | Giữ |
| `local/PROMPT-TANG-PHAN-TRAM.md` | Prompt đưa ghép làn vào mã chính | có | Giữ đến khi đưa vào xong |
| `local/VAI-HOA-TIET.md`, `local/chung-ket/` | Chuẩn bị chế độ vải họa tiết. `CONG-KHAI.md` có gmail cá nhân | có | Giữ, **xóa gmail trước khi công khai** |
| `local/research/HUONG-90-PHAN-TRAM.md` | Báo cáo hướng lên 90% | có | Giữ |
| `local/research/MANIFEST.md` | Tệp này | có | Giữ |

## 2. Thí nghiệm và kết quả (`local/research/`)

| Đường dẫn | Nội dung | Dung lượng | Git | Giữ? | Tạo lại bằng |
|---|---|---:|---|---|---|
| `port/` | Bản ghép làn sạch (engine, tests, scripts, deploy, docs) để chép vào mã chính | 0,2 MB | có | **Giữ** | — |
| `results/lanes-48.jsonl`, `lanes-152.jsonl`, `lanes-200.csv` | Ghép làn trên 200 tấm holdout, máy nhà (84,68%) | < 0,1 MB | có | **Giữ** | `exp/exp_run.py` qua `contest48.sh` hoặc `contestport.sh` |
| `results/base-152.jsonl` | Đối chứng lịch cũ cùng máy, 152 tấm | < 0,1 MB | có | **Giữ** | `exp/exp_run.py` qua `contest48.sh` hoặc `contestport.sh` |
| `results/modal-1k/results.jsonl` | 1.000 tấm trên Modal, mỗi tấm một dòng (84,86%) | 0,2 MB | có | **Giữ** | `exp/modal_1k.py` |
| `results/modal-1k/checkpoint-*.json`, `run.log` | Điểm lưu mỗi 100 tấm, nhật ký Modal | < 0,1 MB | có | Sau thi | như trên |
| `results/modal-1k/plans/*.json.gz` | 1.000 sơ đồ xếp thật (đầu ra `placements`), dùng để kiểm tra lại hoặc mở trên viewer | 250 MB | có | Sau thi (xem ghi chú) | chạy lại Modal khoảng 40 phút |
| `option-2/` | Bộ giải hai chiều (0° và 180°), chạy độc lập trên CPU hoặc Modal | 0,3 MB | có | **Giữ** | — |
| `results/2026-12-25-option-2/*.csv` | Ba lượt hai chiều trên 1.000 tấm (78,51%, 79,39%, 82,50%) và hai lượt trên 200 tấm | 0,2 MB | có | **Giữ** | `option-2/deploy/modal_two_way.py` |
| `exp/modal_1k.py` | Chạy 1.000 tấm trên Modal: `debug`, `launch`, `fetch` | | có | Giữ | — |
| `exp/check1k.py` | Kiểm tra lại toàn bộ `plans/` bằng `check` | | có | Giữ | — |
| `exp/laneplan*.hpp`, `exp/lanes*.hpp` (có `_vN`) | Các bản nháp C++ của ghép làn. Bản cuối đã nằm ở `port/` | 0,3 MB | có | Xóa được | — |
| `exp/lane_plan*.py`, `lanes.py`, `lattice.py`, `lat2.py`, `lat3.py` | Bản thử ghép làn bằng Python, trước khi viết C++ | | có | Xóa được | — |
| `exp/exp_*.py` | Thử nghiệm không tăng: draft, long, ps, tiles, warm (THI-NGHIEM phần 2) | | có | Sau thi | — |
| `exp/*.sh`, `patch_*.py`, `port*.py`, `dbg.py`, `cmp_*.py`, `collect.py`, `dens.py`, `overlap.py`, `analyze_low.py`, `draw.py`, `cpp_lanes.py`, `race.py`, `test_lanes.py` | Kịch bản chạy, dựng, so sánh và vẽ trên WSL | | có | Sau thi | — |
| `exp/img/` | Ảnh và JSON minh họa (bản nháp, sơ đồ chật) | 9 MB | có | Sau thi | `exp/draw.py` |
| `exp/__pycache__/`, `exp/porttest.log` | Tệp tạm | | bỏ qua | Xóa được | — |

**Về `plans/`:** đây là phần nặng nhất (250 MB). Số liệu đã nằm trong `results.jsonl`, còn `plans/` chỉ dùng để chứng minh sơ đồ hợp lệ hoặc mở xem từng tấm. Nếu muốn repo nhẹ hơn, có thể xóa thư mục này khỏi Git sau khi thi. Lưu ý: xóa bằng commit mới không làm lịch sử nhẹ đi, muốn nhẹ thật phải viết lại lịch sử.

## 3. Ngoài repo

| Vị trí | Nội dung | Dung lượng | Giữ? |
|---|---|---:|---|
| Modal, profile `hanky77k1`, volume `seamnest-1k` | Bản gốc của `results/modal-1k/` (`/rows`, `/plans`, `/checkpoint-*`) | ~250 MB | Xóa được, vì đã có bản sao trong repo. Lệnh: `MODAL_PROFILE=hanky77k1 python -m modal volume delete seamnest-1k` |
| Modal, app `seamnest-lanes-1k` | Ứng dụng đã chạy xong, không tốn phí khi dừng | — | Xóa được |
| WSL `~/seamnest` | Bản repo để dựng và chạy thí nghiệm, có `.venv` | 679 MB | Sau thi |
| WSL `~/seam-base` | Bản repo gốc để đo đối chứng | 188 MB | Sau thi |
| WSL `~/seam-prep` | Phiên khác dùng để chuẩn bị chung kết, **không tự xóa** | 792 MB | Hỏi người tạo |
| WSL `/tmp/check1k.json` | Kết quả `check1k.py` lần gần nhất | nhỏ | Xóa được |

## 4. Đã dọn

- 24/12/2026: xóa `.cache/modal-1k/` (250 MB) vì trùng hoàn toàn với `results/modal-1k/plans/` (đã so mã băm). Chuyển `.cache/scripts/check1k.py` sang `exp/check1k.py`.
