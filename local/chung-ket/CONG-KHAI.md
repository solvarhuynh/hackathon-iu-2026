# Phương án công khai mã Vòng loại

Rà ngày 23/12/2026 trên commit `9519ac2`. **Chưa tạo repo, chưa đẩy, chưa đổi quyền.** Repo cũ `nguyenkhang310/seamnest` giữ nguyên chế độ riêng tư.

## 1. Cách làm đề xuất

- Tạo một repo mới, chỉ một commit chứa nội dung `9519ac2` cộng các chỉnh sửa ở mục 4, rồi gắn tag `vong-loai`.
- Lịch sử cũ không đi theo. Như vậy email cá nhân của tác giả các commit cũ (`nguyenkhang290290@gmail.com`) cũng không bị lộ.
- Đặt tác giả commit bằng email `…@users.noreply.github.com`.
- Tạo repo ở chế độ riêng tư trước, kiểm tra lại, rồi mới chuyển sang công khai.
- **Hạn:** trước 08:00 ngày 26/12, theo Điều 9.

## 2. Khóa, token, URL có bí mật

- **gitleaks 8.30.1:** không phát hiện gì trên cây mã của `9519ac2` (2,14 MB), cũng không phát hiện gì trên toàn bộ 10 commit lịch sử.
- **Tìm thủ công:** mã có dùng `token` và `secrets`, nhưng chỉ để tạo cookie phiên và mã phiếu QR lúc chạy ([api.py](../../engine/api.py), [tickets.py](../../engine/tickets.py)). Không có giá trị nào viết cứng trong mã.
- **Cách đăng nhập Modal:** khóa nằm trong `~/.modal.toml` trên máy của người triển khai, không nằm trong repo.

## 3. Thông tin cá nhân

| Mục | Trạng thái | Việc cần làm |
|---|---|---|
| Hồ sơ đăng ký `01 - …docx` (có số điện thoại, MSSV, ngày sinh, địa chỉ) | Nằm trong `local/`, không có trong Git | Loại |
| `.local/`, `.cache/history/`, `.env*` | Không có trong Git, đã có trong `.gitignore` | Không cần làm gì |
| `local/` (đề, thể lệ, nghiên cứu, thư mục này) | Chưa có trong Git. Thay đổi `.gitignore` đang chờ commit sẽ loại thư mục này | Đưa thay đổi `.gitignore` vào commit mới |
| Email tác giả trong lịch sử Git | Có trong repo cũ | Tránh được nhờ repo mới một commit |
| **Tên miền demo `buinguyennguyenkhang03102006--seamnest…modal.run`** | Chứa họ tên đầy đủ và **ngày sinh** của nhóm trưởng | Nhóm trưởng quyết định (xem bên dưới) |
| Tên, MSSV, số điện thoại trong các tệp còn lại | Không tìm thấy. Vài kết quả tìm kiếm chỉ là con số trùng trong CSV hoặc SVG | Không cần làm gì |

**Tên miền demo** đang xuất hiện ở 4 tệp: `README.md` (dòng 7, 15, 26, 27), `docs/CAN-BANG-15.md` (dòng 63), `mobile/metro.config.js` (dòng 20) và `mobile/src/lib/client.ts` (dòng 7). Có ba cách:

1. Giữ nguyên, nếu nhóm trưởng đồng ý công khai.
2. Đổi tên workspace trên Modal, triển khai lại, rồi thay URL ở cả 4 tệp. Sau đó phải kiểm tra lại web và mobile.
3. Bỏ link trong `README.md` và `docs/`, ghi "link demo gửi riêng cho Ban Tổ chức". Hai tệp mobile thì vẫn cần một URL để chạy.

Trang demo đã công khai từ trước, nên cách 2 và 3 chỉ giảm chứ không xóa được dấu vết.

## 4. `deploy/modal_app.py`

**Không có bí mật trong tệp này.** Tệp chỉ ghi tên app `seamnest-shipcode`, tên volume `seamnest-tickets`, cấu hình CPU, bộ nhớ và các biến `SEAMNEST_*`. Có thể giữ nguyên.

- Phần cần cân nhắc là tên miền ở mục 3, không nằm trong tệp này.
- Khi triển khai, tệp này đóng gói 1.000 mẫu IU vào ảnh máy chủ. Đó là chuyện phân phối dữ liệu lúc chạy, không phải nội dung của repo. Xem mục 5.

## 5. Giấy phép

| Thành phần | Giấy phép | Ghi chú |
|---|---|---|
| React, React DOM, Motion, FastAPI | MIT | Đã ghi trong `docs/DE-CUONG-S1.md` |
| Lucide React, qrcode.react | ISC | qrcode.react **chưa** có trong danh sách đã ghi |
| Be Vietnam Pro (qua `@fontsource`) | OFL-1.1 | Repo chỉ có `package.json`, phông được tải khi `npm ci`. Bản web dựng ra có kèm phông, OFL cho phép |
| Shapely, NumPy, Uvicorn, Starlette | BSD-3-Clause (NumPy kèm thêm vài giấy phép khác) | |
| XGBoost, Playwright | Apache-2.0 | |
| lightningcss (công cụ dựng web) | MPL-2.0 | Chỉ dùng lúc dựng, không sửa mã nên không phát sinh nghĩa vụ |
| Phụ thuộc mobile | Phần lớn là MIT/ISC/BSD, có một gói CC-BY-4.0 | Không nằm trong repo, chỉ có lockfile |
| **Logo `shipcode.png`** (web, mobile, favicon) | **Chưa rõ** | README ghi "lấy từ dự án ShipCODE tại UTE". Cần xác nhận ai giữ quyền và nhóm được phép dùng |
| **Dữ liệu IU** `miqua2308/ITHackathon` | **Repo không có giấy phép** | `data/iu/` không có trong Git, nên không phát hành lại dữ liệu. Nhưng `docs/so-sanh-*.svg` và các ảnh chụp có vẽ hình mảnh lấy từ dữ liệu. Nên hỏi Ban Tổ chức |
| Đề, thể lệ | Của Ban Tổ chức | Repo chỉ dẫn link, không chép nội dung |

**Repo chưa có tệp `LICENSE`.** Khi không có tệp này, mã công khai vẫn giữ toàn quyền: người khác chỉ được xem, không được dùng lại. Điều 21 cho Nhà tài trợ quyền ưu tiên đàm phán chuyển nhượng hoặc cấp phép độc quyền trong 60 ngày. Nếu công khai kèm MIT, bất kỳ ai cũng được dùng mã, nên không còn gì độc quyền để thỏa thuận. **Đề xuất: không thêm giấy phép mở, ghi rõ trong README là "công khai để Ban Tổ chức kiểm tra".** Đây là việc nhóm cần cả bốn thành viên đồng ý (Điều 19).

## 6. Danh sách giữ và loại

**Giữ** (165 tệp Git đang theo dõi, sửa như cột ghi chú):

| Nhóm | Tệp | Ghi chú |
|---|---|---|
| Mã | `engine/`, `scripts/`, `tests/`, `web/`, `mobile/` (trừ thư mục bị bỏ qua), `deploy/` | Thay URL nếu chọn cách 2 hoặc 3 ở mục 3 |
| Cấu hình | `package.json`, `package-lock.json`, `pyproject.toml`, `uv.lock`, `.gitignore` (có thêm dòng `local/`) | |
| Mô hình, số đo | `models/` | Chỉ có tên tệp mẫu và số đo |
| Tài liệu | `README.md`, `AGENTS.md`, `data/README.md`, `docs/` | Thêm đoạn ở mục 7. Sửa link `github.com/nguyenkhang310/seamnest/blob/b056c8f/...` trong `docs/NGHIEN-CUU.md` (dòng 155) vì link đó sẽ hỏng. Sửa dòng cuối mục "Thủ tục" trong `docs/DE-CUONG-S1.md` sang repo mới |
| Hình | `docs/*.png`, `docs/*.svg`, `web/public/shipcode.png`, `mobile/assets/shipcode.png` | Chờ xác nhận về logo và dữ liệu |

**Loại** (không có trong Git, giữ ngoài repo):

`local/` (gồm hồ sơ đăng ký, đề, thể lệ, nghiên cứu, `chung-ket/`), `.claude/`, `.local/`, `.cache/`, `data/iu/`, `node_modules/`, `.venv/`, `dist/`, `mobile/dist/`, `mobile/assets/practice.json`, `.env*`.

**Kiểm tra cuối trước khi đẩy:**

```bash
git ls-files | wc -l                        # khoảng 165 tệp
git ls-files | grep -E '^(local|\.claude|\.cache|data/iu)/'   # phải rỗng
gitleaks dir . && gitleaks git .
git log --format='%an <%ae>'                # chỉ có email noreply
```

## 7. Đoạn thêm vào README

Đặt ngay dưới tiêu đề:

> **Mã nguồn Vòng loại.** Repo này công khai ngày `__/12/2026`, trước lễ khai mạc Vòng Chung kết IT Hackathon 2026 (08:00 ngày 26/12/2026), để thực hiện Điều 9 của thể lệ. Tag `vong-loai` là đúng mã đã nộp ở Vòng loại, tương ứng commit nội bộ `9519ac2` ngày 18/12/2026. Lịch sử phát triển trước đó được giữ riêng và có thể cung cấp cho Ban Tổ chức khi có yêu cầu.
>
> Phần phát triển thêm trong 24 giờ thi nằm ở một repo khác, tạo sau khi công bố đề chung kết. Mọi phần kế thừa từ repo này đều được khai báo.
>
> Repo được công khai để Ban Tổ chức và Ban Giám khảo kiểm tra, không kèm giấy phép sử dụng lại. Nhóm ShipCODE giữ quyền tác giả. Thư viện bên thứ ba theo giấy phép riêng, xem `docs/DE-CUONG-S1.md`.

## 8. Câu hỏi cho Ban Tổ chức

1. Mã Vòng loại có phải công khai theo Điều 9 không? Repo một commit, gắn tag và giữ lịch sử riêng có được chấp nhận không?
2. Repo mới của chung kết được phép bắt đầu bằng bản sao mã Vòng loại, hay phải tham chiếu sang repo này?
3. Có được vẽ hình mảnh từ dữ liệu IU trong ảnh và tài liệu công khai không?

## 9. Nhóm cần quyết định

- [ ] Nhóm trưởng chọn cách xử lý tên miền demo (mục 3).
- [ ] Xác nhận quyền dùng logo ShipCODE.
- [ ] Cả nhóm đồng ý không thêm giấy phép mở.
- [ ] Chọn tài khoản GitHub đứng tên repo mới.
