# Chuẩn bị cho chế độ vải có họa tiết

Lập ngày 23/12/2026, giai đoạn `CHUAN_BI`. Tệp này không chứa mã tính năng. Trong giờ thi, dán prompt chính rồi yêu cầu Claude đọc thêm tệp này. **Khi hai tệp khác nhau, dùng tệp này. Khi đề chung kết khác cả hai, dùng đề chung kết.**

## 1. Các tệp trong thư mục này

| Tệp | Dùng để |
|---|---|
| `quan_gia_lap.json` | Mẫu quần giả lập do AI tạo. 10 loại, 15 mảnh, 444.139,2 mm² mỗi bộ |
| `hoa_tiet_quan.json` | Sọc ngang 50 mm, hai nhóm khớp |
| `CHUAN-BI.md` | Tệp này |
| `CONG-KHAI.md` | Rà soát và phương án công khai mã Vòng loại |

Khi vào giờ thi, chép hai tệp JSON vào `samples/` của **repo mới**.

## 2. Phần cần sửa so với prompt

### 2.1. Dùng điểm pha, không dùng ô pha

Ô rộng 2,5 mm lớn hơn dung sai 1 mm, nên hai mảnh cùng ô vẫn có thể lệch gần 2,5 mm. Thay bằng K = 20 **điểm pha**: 0; 2,5; 5; …; 47,5. Đẩy x sang phải tới đúng điểm còn được phép.

### 2.2. Tính cả canh sợi khác 0°

Gọi `g` là góc canh sợi của mảnh trong tệp gốc, `a` là góc đặt.

- Góc hợp lệ: `a + g` bằng 0° hoặc 180° (`one_way`: chỉ 0°).
- `X = Rot(a) · m + T`, với `m` trong tọa độ gốc.
- Dấu lấy theo `a + g`, không theo `a`: +1 khi bằng 0°, −1 khi bằng 180°. Sau đó nhân `mirror`.

`mirror` tính theo trục vải, sau khi canh sợi đã nằm dọc trục x.

### 2.3. Quy tắc mở điểm pha cho loại đầu tiên của nhóm

Mỗi bộ cần `q` bản, xếp `n` bộ, `c[b]` là số bản đã đặt ở điểm pha `b`. Được đặt thêm vào `b` khi thỏa một trong hai:

- `c[b]` chưa chia hết cho `q`; hoặc
- tổng `ceil(c[b] / q)` trên mọi điểm pha còn nhỏ hơn `n`.

Xếp đủ `q × n` bản theo quy tắc này thì mọi `c[b]` tự chia hết cho `q`. Khi đó `h[b] = c[b] / q`.

### 2.4. Lấp khe

Khi x đã đẩy vượt `safeUntil` nhưng chưa vượt `limit`, quét lại từ x mới. Chỉ bỏ khe khi x vượt `limit`. Nếu bỏ vì pha thì không cập nhật `item.floor`.

### 2.5. Các lượt khác trong `solve`

Khi bật họa tiết:

- Tắt mode 0, 1, 2, 3 và lưới dành cho bộ chỉ có một loại mảnh.
- `accept` gọi thêm `check_pattern`.
- Không nhận mảnh khóa và sơ đồ ban đầu. Báo lỗi rõ ràng.
- Mỗi loại mảnh chỉ thuộc một nhóm. Tệp vi phạm thì báo lỗi.

## 3. Mười ca thử

Chu kỳ 50 mm, tâm 0, dung sai 1 mm. "Trái" và "phải" là hai thân trước.

| Ca | Tình huống | Kết quả đúng |
|---|---|---|
| 1–5 | Như bảng trong prompt | 0; 20; 0 và 0; 0 và 20; 0,6 mm |
| 6a | Bộ 1: trái T=(160,100), phải T=(160,50). Bộ 2: trái T=(185,300), phải T=(185,250). Tất cả 0° | Cả hai bộ đạt |
| 6b | Như 6a nhưng tráo `set_id` của hai thân phải | Cả hai bộ lệch 25 mm |
| 7 | Họa tiết không đối xứng theo x, có mảnh xoay 180° | Báo lỗi hướng |
| 8 | Canh sợi 90°, m=(−10,90), mirror (1,1), xoay −90°, T=(160,100) | Pha (0, 10) |
| 9 | Như ca 3, thân phải dời thêm theo x | 1,00 mm đạt; 1,01 mm không đạt |
| 10 | Trái trước T=(160,100), thân sau trái T=(180,400), cùng 0° | Pha 0 và 20. Hai nhóm: đạt. Gộp nhóm: lệch 20 mm |

- Các ca này chỉ thử pha, không thử va chạm.
- Ca 9 nằm đúng biên nên cộng thêm 0,000001 mm vào dung sai để tránh sai số làm tròn.
- Phép thử độc lập phải so **màu vải** tại các điểm tương ứng, không gọi hàm tính pha.

## 4. Môi trường chạy

`npm test` không chạy thẳng trên Windows vì `scripts/run.mjs` gọi `.venv/bin/python` và `c++`. Dùng WSL Ubuntu.

Bản chuẩn bị nằm ở `~/seam-prep` trong Ubuntu: `repo/` là bản sao commit `9519ac2`, `node/` là Node 26.15.1. WSL chưa cài Node riêng, và lệnh `npm` mặc định trong đó trỏ sang bản Windows. Vì vậy luôn chạy dòng đầu tiên dưới đây trước:

```bash
export PATH=~/seam-prep/node/bin:$PATH
cd <thư mục repo mới trong Ubuntu>
cp -r ~/seam-prep/repo/data/iu data/iu
npm test
```

Để repo trong ổ của Ubuntu (`~/...`), không để ở `/mnt/d`, vì đọc ghi qua `/mnt` chậm hơn.

### Kết quả chạy thử trên WSL, 23/12/2026

Chạy trên bản sao commit `9519ac2`, chưa sửa gì. g++ 15.2, Python 3.12, Node 26.15.1. Bắt đầu sau khi lượt đo của phiên khác đã xong.

| Phần | Kết quả |
|---|---|
| Biên dịch C++ (`-O3 -ffast-math -Wall -Wextra`) | Qua, 0 cảnh báo |
| `npm run build` (web) | Qua |
| Ruff | Qua |
| pytest | **255/256 qua.** Hỏng 1: `test_alns.py::test_long_repair_uses_geometry_with_renamed_patterns` |

**Về test hỏng.** Ca này yêu cầu ALNS thêm bộ thứ 36 cho `set_000843`. Số đo lưu trong repo ghi rằng bộ đó chỉ tìm được ở vòng 87 trên 96. Trên WSL, test trượt cả 3 lần chạy riêng khi máy rảnh, và vẫn trượt khi bỏ `-ffast-math` hoặc dùng `-O2`: bộ xếp chạy hết 96 vòng mà không thêm được bộ.

Giả thuyết, **chưa kiểm chứng**: số đo được lấy trên Apple M1, với trình biên dịch và thư viện C++ khác, nên đường tìm kiếm khác. Vì vậy đây không phải lỗi do bước chuẩn bị gây ra.

Trong giờ thi:
- Lấy 255 qua, 1 hỏng làm mốc. Chỉ coi là hỏng mới khi có test khác trượt.
- Nếu có máy Mac, chạy lại test này để xác nhận giả thuyết.
- Không sửa test này cho qua.

**Bộ xếp hiện có trên mẫu quần** (khe 1 mm, bước 2 mm, chưa có họa tiết, xoay tự do):

| Mode | Số bộ, tấm 6.000 mm | Chiều dài đã dùng | Thời gian |
|---|---:|---:|---:|
| 11 | 17 | 5.881,6 mm | 0,3–0,5 s |
| 15 | 17 | 5.900,4 mm | 0,2–0,4 s |
| 17 | 17 | 5.898,5 mm | 0,2–0,4 s |
| 18 | 17 | 5.827,0 mm | 0,3–0,5 s |

- Cận trên là 20 bộ.
- Mode 17 xếp 17 bộ trên tấm `L` = 5.800 mm, nhưng chỉ được 16 bộ khi `L` = 5.500 mm.
- **14 vòng và 40 vòng cho kết quả giống hệt nhau** trong mọi lượt chạy. Vì vậy quy tắc "đổi thứ hạng giữa hai số vòng" ở mục 5 gần như không phát hiện được gì. Nên thay bằng 2–3 hạt giống khác nhau, nếu mã mới hỗ trợ.
- Mỗi lượt dưới 0,6 s. Quét `L` mỗi 10 mm từ 6.000 xuống 5.034 là khoảng 97 lượt cho một cấu hình. Bốn cấu hình nhân hai thiết lập là khoảng 800 lượt. Chạy 4 tiến trình song song thì mất khoảng 2 phút.

## 5. Cách đo mẫu quần

- Với n = 17, dải `L` là 6.000 xuống 5.034 mm. Với 16 bộ là 4.738, với 15 bộ là 4.442.
- Bộ xếp hiện tại luôn thử thêm một bộ sau khi đạt mục tiêu. Khi đo `L` ngắn nhất nên dừng ngay khi đủ n bộ để đỡ tốn giờ.
- Bốn cấu hình dùng cùng mode, bước, số vòng và hạt giống. Không so với kết quả SeamNest đầy đủ.

## 6. Thứ tự trong giờ thi

1. Đọc đề chung kết, đối chiếu với prompt. Dừng lại hỏi nếu mâu thuẫn.
2. Tạo repo mới, cấp quyền đọc cho Ban Tổ chức, chạy `npm test`, lưu sơ đồ đối chứng.
3. `check_pattern` và mười ca thử.
4. Góc theo canh sợi.
5. Sọc ngang, hai nhóm, trên mẫu quần.
6. Giao diện. **Đến đây đã trình diễn được.**
7. Tùy chọn gộp nhóm và bảng đo bốn dòng.
8. 48 mẫu IU, nếu còn giờ.

Commit sau mỗi bước, cách nhau không quá 2 giờ.

## 7. Nháp `AI-USAGE.md`

> **Trước giờ thi.** Nhóm dùng Claude để tra cứu tài liệu về vải có họa tiết, mô phỏng và thử nghiệm sơ bộ, đọc mã SeamNest và lập kế hoạch, viết prompt, chuẩn bị môi trường chạy, và tạo hai tệp dữ liệu giả lập `quan_gia_lap.json`, `hoa_tiet_quan.json`. Mã thử nghiệm sơ bộ không được đưa vào sản phẩm. Các số đo sơ bộ không được dùng làm kết quả.
>
> **Trong giờ thi.**
>
> | Thời điểm | Công cụ | Phần việc | Người kiểm tra |
> |---|---|---|---|

Đây là bản ghi nội bộ. Nhóm vẫn phải khai theo mẫu của Ban Tổ chức (Điều 10).

## 8. Việc của nhóm trước 08:00 ngày 26/12

- [ ] Hỏi Ban Tổ chức: tệp dữ liệu, prompt và tài liệu chuẩn bị trước có cần khai báo riêng không?
- [ ] Hỏi Ban Tổ chức: repo mới có được bắt đầu từ mã Vòng loại không, và cần ghi nguồn thế nào?
- [ ] **Mã Vòng loại chưa công khai.** Tối 23/12, mở `github.com/nguyenkhang310/seamnest` khi không đăng nhập thì GitHub trả về 404. Điều 9 yêu cầu mã viết trước phải công khai trước ngày khai mạc. Nhóm quyết định có công khai không, và rà thông tin cá nhân, khóa dịch vụ trong cả lịch sử Git trước khi làm.
- [ ] Lấy mẫu khai báo AI trên fanpage.
- [ ] Mỗi thành viên tự giải thích được ca 1, ca 2 và ca 6 mà không nhìn tài liệu.
