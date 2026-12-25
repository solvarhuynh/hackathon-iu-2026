# Danh mục tệp thí nghiệm

Ghi lại mọi thư mục và tệp do các lần thí nghiệm sinh ra, để biết cái gì cần giữ, cái gì xóa được. Cập nhật 25/12/2026.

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
| `exp/modal_1k.py` | Chạy 1.000 tấm trên Modal: `debug`, `launch`, `fetch` | | có | Giữ | — |
| `exp/check1k.py` | Kiểm tra lại toàn bộ `plans/` bằng `check` | | có | Giữ | — |
| `exp/laneplan*.hpp`, `exp/lanes*.hpp` (có `_vN`) | Các bản nháp C++ của ghép làn. Bản cuối đã nằm ở `port/` | 0,3 MB | có | Xóa được | — |
| `exp/lane_plan*.py`, `lanes.py`, `lattice.py`, `lat2.py`, `lat3.py` | Bản thử ghép làn bằng Python, trước khi viết C++ | | có | Xóa được | — |
| `exp/exp_*.py` | Thử nghiệm không tăng: draft, long, ps, tiles, warm (THI-NGHIEM phần 2) | | có | Sau thi | — |
| `exp/*.sh`, `patch_*.py`, `port*.py`, `dbg.py`, `cmp_*.py`, `collect.py`, `dens.py`, `overlap.py`, `analyze_low.py`, `draw.py`, `cpp_lanes.py`, `race.py`, `test_lanes.py` | Kịch bản chạy, dựng, so sánh và vẽ trên WSL | | có | Sau thi | — |
| `results/2026-12-24-khop-moi-noi/holdout-200.csv`, `full-holdout.jsonl` | Bản khớp đầu làn (86,04%) và bản trước (85,88%), đo cạnh nhau trên 200 tấm kiểm chứng | < 0,2 MB | có | **Giữ** | `exp/wide/mfull.py` |
| `results/2026-12-24-khop-moi-noi/full-train.jsonl`, `cores-train.jsonl` | Cả bộ giải trên 86 tấm huấn luyện: so phiên bản và so số tiến trình | < 0,1 MB | có | **Giữ** | như trên |
| `results/2026-12-24-khop-moi-noi/b1` đến `b7.jsonl` | Các lượt sàng cấu hình, một nhân 40 giây | 0,6 MB | có | **Giữ** | `exp/wide/mbench.py` |
| `results/2026-12-24-khop-moi-noi/smoke*.jsonl` | Lượt chạy thử kịch bản | < 0,1 MB | có | Xóa được | — |
| `results/2026-12-25-mep-lan/holdout-200.csv` | Bản thêm kiểu mép làn (86,27%) đặt cạnh bản khớp đầu làn (86,04%), 200 tấm kiểm chứng | < 0,1 MB | có | **Giữ** | `exp/wide/mfull.py` |
| `results/2026-12-25-mep-lan/full-1000.jsonl`, `eval-1000.csv` | Cả bộ giải bản thêm kiểu mép: 849 tấm đo mới, 151 tấm giữ số của `modal-1k`. Cột `nguon` ghi rõ từng tấm | 0,4 MB | có | **Giữ** | như trên, danh sách `rest.txt` |
| `results/2026-12-25-mep-lan/c1` đến `c4.jsonl` | Các lượt sàng cấu hình, một nhân 40 giây | 0,3 MB | có | **Giữ** | `exp/wide/mbench.py` |
| `exp/wide/` | Mã của đợt khớp đầu làn và đợt thêm kiểu mép: đo trên Modal (`mbench.py`, `mfull.py`), dựng bản cố định (`ver.sh`), chạy test (`tests.sh`), danh sách tấm (`half.txt`, `half2.txt`, `dense.txt`, `rest.txt`, `big.txt`), các bản thử không tăng | 0,3 MB | có | Sau thi, riêng `mfull.py` và `mbench.py` giữ | — |
| `results/2026-12-25-sua-cuc-bo/` | Bản sửa cục bộ (86,37% trên 200 tấm, 86,44% trên 1.000 tấm): `full-1000.jsonl`, `eval-1000.csv`, `holdout-200.csv`. Cả 1.000 tấm đều đo mới | 0,4 MB | có | **Giữ** | `exp/wide/mfull.py`, danh sách `train800.txt` và `holdout` |
| `results/2026-12-25-xep-thang/holdout-200-kho-cao-hon.csv`, `full-final.jsonl`, `full-final2.jsonl` | Bản xếp nháp trên khổ cao hơn (87,03%) đặt cạnh bản chia dải (86,60%), 200 tấm kiểm chứng, và lượt đo lại lần hai | < 0,2 MB | có | **Giữ** | `exp/wide/mfull.py` |
| `results/2026-12-25-xep-thang/holdout-200.csv`, `full-bands.jsonl` | Bản chia dải độc lập (86,60%) đặt cạnh bản sửa cục bộ (86,37%) | < 0,1 MB | có | **Giữ** | như trên |
| `results/2026-12-25-xep-thang/full-openB.jsonl`, `full-tall.jsonl` | Cả bộ giải trên 100 tấm huấn luyện chưa dùng để chỉnh | < 0,1 MB | có | **Giữ** | như trên, danh sách `openB.txt` |
| `results/2026-12-25-xep-thang/`, các tệp còn lại | Các lượt sàng của đợt sửa cục bộ và đợt lên 87%, gồm cả những cách không tăng (THI-NGHIEM mục 2.7 và 2.9) | 30 MB | có 5 MB, 25 MB nhật ký chi tiết chưa commit | **Giữ** | `exp/wide/mbench.py` |
| `results/2026-12-25-xep-thang/lenh-modal.md` | 77 lệnh Modal của đợt lên 87%, kèm kết quả đếm lại từ nhật ký | < 0,1 MB | có | **Giữ** | — |
| `exp/wide/mstate.py`, `few.txt`, `hard.txt`, `scan.txt` | Đo bước ép và bước gỡ trên các sơ đồ gần xong đã lưu sẵn, và danh sách tấm huấn luyện khó | < 0,1 MB | có | Sau thi | — |
| `exp/wide/latmix.cpp`, `lm.py` | Ước lượng độ khít khi trộn hai loại rập trong một ô lặp. Chạy trên máy nhà, không tốn Modal | < 0,1 MB | có | Sau thi | — |
| `exp/wide/hoang/` | Bản thử ghép cách nhét rập nhỏ của Hoàng vào ghép làn, khóa chuỗi nhiều làn, và các phép đo trần (THI-NGHIEM mục 2.8). Không vào mã chính | 0,2 MB | có | Sau thi | — |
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
| Modal, profile `hanky77k1`, volume `seamnest-full` | Sơ đồ xếp của các lượt đo cả bộ giải. `/full-holdout/new/` là 200 sơ đồ của mốc 86,04%, `/full-1000/edge/` là 849 sơ đồ của bản thêm kiểu mép | — | Giữ đến sau thi |
| Modal, profile `hoconlinea10`, volume `seamnest-full` | `/full-1000/patch2/` là 1.000 sơ đồ của bản sửa cục bộ | — | Giữ đến sau thi |
| Modal, profile `IU`, volume `seamnest-full` | `/full-final/final/` và `/full-final2/final/` là 200 sơ đồ của mỗi lượt đo bản 87,03%. Bản sao ở `.cache/plans/` trên máy Windows | — | Giữ đến sau thi |
| `.cache/engine-*` trên máy Windows | Các engine thử nghiệm của đợt lên 87% | nhỏ | Sau thi |
| `.cache/engine-exp/` trên máy Windows | Engine thử nghiệm có nhiều công tắc của đợt sửa cục bộ. Bản chính thức đã nằm ở `engine/` | nhỏ | Sau thi |
| WSL `~/seam-next` | Thư mục dựng và chạy test của đợt khớp đầu làn | 608 MB | Sau thi |
| `.cache/ver/`, `.cache/bin/`, `.cache/engine-knobs/` trên máy Windows | Bản engine cố định và chương trình đã dựng để đo | 51 MB | Sau thi |
| `timeline/` | Trang tiến trình, đã lên Vercel (dự án `seamnest-timeline`). `node_modules/` và `dist/` dựng lại được | 100 MB | **Giữ** mã, xóa được `node_modules/` |
| `.cache/check86/`, `.cache/shots/`, WSL `~/seam-next/run/live` | Kịch bản kiểm lại mốc 86,27% và chụp thử trang tiến trình | nhỏ | Xóa được |
| Modal, profile `hoconlinea10` | Tài khoản dùng trong ngày 25/12/2026, thay `hanky77k1` đã hết credit | — | Không dùng nữa |
| Modal, profile `IU` | Tài khoản đang dùng. Mọi lệnh chạy qua `modal-repo`, tên profile đọc từ `.modal-profile` | — | Đang dùng |
| WSL `/tmp/check1k.json` | Kết quả `check1k.py` lần gần nhất | nhỏ | Xóa được |

## 4. Đã dọn

- 24/12/2026: xóa `.cache/modal-1k/` (250 MB) vì trùng hoàn toàn với `results/modal-1k/plans/` (đã so mã băm). Chuyển `.cache/scripts/check1k.py` sang `exp/check1k.py`.
