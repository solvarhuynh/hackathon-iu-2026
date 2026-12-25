// Nguồn dữ liệu duy nhất của trang tiến trình.
// Thêm thí nghiệm mới: 1) thêm một mục vào STEPS, 2) thêm hoặc đổi khối trong NODES
// với `at` là số thứ tự của mục đó, 3) chạy `npm run deploy`.
// `npm run check` tính lại mọi con số từ CSV gốc và dừng nếu lệch.

export type Source = { csv: string; n: string; area?: string; ref?: string };

export type Step = {
  name: string;
  date: string;
  by: string;
  text: string;
  /** Số bộ, % vải dùng, m² vải thừa trên 200 tấm kiểm chứng. */
  kits: number;
  util: number;
  waste: number;
  /** Mốc để tính mức tăng. Bỏ trống thì so với mục ngay trước. */
  base?: { kits: number; util: number; source: Source };
  seconds?: number;
  note?: string;
  source: Source;
  branch?: true;
  /** Từ khi có hai hướng chạy cùng lúc. `ground`: số bộ hướng 1 giữ trên tấm mẫu.
   *  `one`, `two`: số bộ mỗi hướng tìm ra trên 200 tấm, đếm từ nhật ký `log`. */
  race?: { ground: number; one?: number; two?: number; log: string; ver?: string };
};

const B = "models/benchmarks/";
const R = "local/research/results/";
const bench = (csv: string, n = "n"): Source => ({ csv: B + csv, n });

export const STEPS: Step[] = [
  {
    name: "Xếp hộp chữ nhật",
    date: "16/12/2026",
    by: "Khang",
    text: "Bọc mỗi mảnh rập bằng một hình chữ nhật rồi xếp cạnh nhau. Đơn giản nhất, dùng làm mốc so.",
    kits: 2802, util: 60.2, waste: 716.46,
    source: bench("evaluation.csv", "n_box"),
  },
  {
    name: "Xếp theo biên dạng thật",
    date: "16/12/2026",
    by: "Khang",
    text: "Đặt mảnh theo đường viền thật và lấp khe trống. Khi kẹt thì tháo một phần rồi xếp lại.",
    kits: 3377, util: 73.08, waste: 484.59,
    source: bench("baseline.csv"),
  },
  {
    name: "Cân bằng biên",
    date: "16/12/2026",
    by: "Khang",
    text: "Chọn chỗ đặt sao cho mép phải của sơ đồ luôn đều, để không sinh khe sâu ở cuối tấm.",
    kits: 3662, util: 79.06, waste: 377.01,
    source: bench("previous.csv"),
  },
  {
    name: "Căn dải theo biên cong",
    date: "16/12/2026",
    by: "Khang",
    text: "Mảnh cùng loại nằm thành dải, cong theo nhau. Máy thử nhiều thứ tự đặt hơn.",
    kits: 3732, util: 80.71, waste: 347.3, seconds: 15,
    source: bench("before-compaction.csv"),
  },
  {
    name: "Nén và xoay đồng thời",
    date: "16/12/2026",
    by: "Khang",
    text: "Dựng nháp dư một bộ trên tấm dài hơn 5%, rồi dịch và xoay mọi mảnh cùng lúc để ép về đúng 6 m.",
    kits: 3769, util: 81.42, waste: 334.42, seconds: 15,
    source: bench("before-beam.csv"),
  },
  {
    name: "Giữ nhiều phương án",
    date: "16/12/2026",
    by: "Khang",
    text: "Sau mỗi loại mảnh, máy giữ sáu cách xếp tốt nhất thay vì một. Gặp ngõ cụt vẫn còn đường khác.",
    kits: 3778, util: 81.71, waste: 329.31, seconds: 15,
    source: { csv: B + "evaluation.csv", n: "n", ref: "b056c8f" },
  },
  {
    name: "Nới bản nháp",
    date: "17/12/2026",
    by: "Khang",
    text: "Nháp được phép dài hơn tấm 15% thay vì 5%. Nhiều bản từng bị bỏ nay nén vừa.",
    kits: 3787, util: 81.88, waste: 326.18, seconds: 15,
    source: bench("evaluation.csv"),
  },
  {
    name: "Nén hai chiều",
    date: "17/12/2026",
    by: "Khang",
    text: "Khi dựng nháp, nới cả khổ vải thêm 1 đến 2%, rồi ép lại theo cả chiều dài lẫn chiều rộng.",
    kits: 3793, util: 82.04, waste: 323.33, seconds: 15,
    source: bench("biaxial.csv"),
  },
  {
    name: "Thêm lượt bốn phương án",
    date: "17/12/2026",
    by: "Khang",
    text: "Chạy thêm một lượt giữ bốn phương án trên lưới khác, để gặp những cách xếp mà các lượt trước bỏ qua.",
    kits: 3797, util: 82.12, waste: 321.82, seconds: 15,
    source: bench("extra-beam.csv"),
  },
  {
    name: "Chọn nháp đáng nén",
    date: "17/12/2026",
    by: "Khang",
    text: "Mô hình học máy đoán bản nháp nào dễ nén nhất, rồi nén bản đó trước.",
    kits: 3801, util: 82.2, waste: 320.41, seconds: 15,
    source: bench("ranked.csv"),
  },
  {
    name: "Dời mảnh bị kẹt",
    date: "17/12/2026",
    by: "Khang",
    text: "Mảnh nào chắn đường thì nhấc sang khoảng trống khác rồi xếp lại quanh đó.",
    kits: 3838, util: 83.01, waste: 305.91, seconds: 90,
    note: "Một phần mức tăng do thời gian tăng từ 15 lên 90 giây. Nếu giữ 15 giây thì đạt 82,53%.",
    source: bench("relocate-90.csv"),
  },
  {
    name: "Xếp lệch cột",
    date: "17/12/2026",
    by: "Khang",
    text: "Đẩy hai cột kề nhau lệch theo chiều dọc, để chỗ lồi rơi vào chỗ lõm.",
    kits: 3846, util: 83.19, waste: 302.65, seconds: 90,
    source: bench("columns-90.csv"),
  },
  {
    name: "Xen kẽ hai loại mảnh",
    date: "17/12/2026",
    by: "Khang",
    text: "Cho cột của hai loại mảnh đứng xen nhau, khi chúng khít hơn đứng riêng.",
    kits: 3856, util: 83.4, waste: 298.8, seconds: 90,
    source: bench("mixed-90.csv"),
  },
  {
    name: "Tự tìm thứ tự cột",
    date: "17/12/2026",
    by: "Khang",
    text: "Máy tìm cùng lúc thứ tự cột, hướng xoay và độ lệch, thay cho tám thứ tự có sẵn.",
    kits: 3859, util: 83.45, waste: 297.82, seconds: 110,
    source: bench("mixed-110.csv"),
  },
  {
    name: "Tháo và xếp lại từng nhóm",
    date: "18/12/2026",
    by: "Khang",
    text: "Tháo vài nhóm rập rồi xếp lại theo thứ tự khác. Cách nào hay thành công thì được chọn nhiều hơn (ALNS).",
    kits: 3869, util: 83.65, waste: 294.3, seconds: 110,
    source: bench("alns-110.csv"),
  },
  {
    name: "Lịch thích nghi",
    date: "18/12/2026",
    by: "Khang",
    text: "Thời gian còn dư được chia theo độ chật của từng tấm và số mảnh phải xếp.",
    kits: 3873, util: 83.73, waste: 292.91, seconds: 110,
    source: bench("adaptive-110.csv"),
  },
  {
    name: "Thử thêm hai cỡ lưới",
    date: "18/12/2026",
    by: "Khang",
    text: "Xếp lại trên lưới 2,10 mm và 3,05 mm. Đổi cỡ lưới một chút, có tấm lọt thêm được một bộ.",
    kits: 3876, util: 83.8, waste: 291.58, seconds: 110,
    source: bench("grid-110.csv"),
  },
  {
    name: "Ghép làn",
    date: "23/12/2026",
    by: "Nghĩa",
    text: "Mở hướng 2: lồng các mảnh cùng loại thành làn dài, rồi chồng các làn cho vừa khổ 1,5 m. Hướng 1 vẫn chạy cùng lúc.",
    kits: 3922, util: 84.68, waste: 275.69, seconds: 110,
    note: "Cùng mã này đo trên Modal được 84,77%. Các bước sau so với số đó.",
    source: { csv: R + "lanes-200.csv", n: "n" },
    race: { ground: 35, log: R + "modal-1k/results.jsonl" },
  },
  {
    name: "Ghép làn, bản 2",
    date: "24/12/2026",
    by: "Khang",
    text: "Mỗi làn được thử 360 góc. Tấm vải chia thành một đến bốn đoạn, mỗi đoạn một cách chồng làn.",
    kits: 3955, util: 85.32, waste: 264.22, seconds: 110,
    base: { kits: 3927, util: 84.77, source: { csv: R + "lan-v2/holdout-200.csv", n: "n_ban_dau", area: "kit_area_mm2" } },
    source: { csv: R + "lan-v2/holdout-200.csv", n: "n_lan_v2", area: "kit_area_mm2" },
  },
  {
    name: "Khóa nhịp và mặt bằng tự do",
    date: "24/12/2026",
    by: "Khang",
    text: "Giãn nhẹ một hàng để hai hàng khác loại cùng nhịp và cài vào nhau. Làn được đặt ở bất kỳ đâu trên tấm.",
    kits: 3980, util: 85.88, waste: 254.09, seconds: 116,
    source: { csv: R + "2026-12-24-khop-moi-noi/holdout-200.csv", n: "n_v4", area: "kit_area_mm2" },
    race: { ground: 35, one: 3818, two: 162, log: R + "2026-12-24-khop-moi-noi/full-holdout.jsonl", ver: "v4" },
  },
  {
    name: "Khớp đầu làn",
    date: "24/12/2026",
    by: "Nghĩa",
    text: "Chấm khoảng 100.000 cách ghép mỗi giây chỉ bằng đường viền hai đầu làn. Chỗ nào khớp mới dựng nháp.",
    kits: 3985, util: 86.04, waste: 251.35, seconds: 116,
    source: { csv: R + "2026-12-24-khop-moi-noi/holdout-200.csv", n: "n_moi", area: "kit_area_mm2" },
    race: { ground: 35, one: 3837, two: 148, log: R + "2026-12-24-khop-moi-noi/full-holdout.jsonl", ver: "new" },
  },
  {
    name: "Thêm kiểu mép làn",
    date: "25/12/2026",
    by: "Nghĩa",
    text: "Làn có số hàng chẵn nay được thử cả hai kiểu mép. Trước đây một nửa số làn này bị bỏ sót.",
    kits: 3996, util: 86.27, waste: 247.08, seconds: 116,
    note: "Trên đủ 1.000 tấm công khai đạt 86,22%.",
    source: { csv: R + "2026-12-25-mep-lan/holdout-200.csv", n: "n_moi", area: "kit_area_mm2" },
    race: { ground: 36, one: 3840, two: 156, log: R + "2026-12-25-mep-lan/full-1000.jsonl", ver: "edge" },
  },
  {
    name: "Sửa cục bộ bản nháp",
    date: "25/12/2026",
    by: "Nghĩa",
    text: "Lấy vài mảnh ra rồi xếp lại, hàng nghìn lần. Mười bản nháp chạy đua, bản nào khít nhanh hơn được thêm giờ.",
    kits: 4001, util: 86.37, waste: 245.38, seconds: 116,
    note: "Trên đủ 1.000 tấm công khai đạt 86,44%.",
    source: { csv: R + "2026-12-25-sua-cuc-bo/holdout-200.csv", n: "n_moi", area: "kit_area_mm2" },
    race: { ground: 36, one: 3838, two: 163, log: R + "2026-12-25-sua-cuc-bo/full-1000.jsonl", ver: "patch2" },
  },
  {
    name: "Chia dải độc lập",
    date: "25/12/2026",
    by: "Nghĩa",
    text: "Cắt khổ vải thành hai đến bốn dải, mỗi dải có chuỗi làn riêng. Đổi loại rập ở một dải thì chỉ hở ở dải đó, không hở ngang cả tấm.",
    kits: 4009, util: 86.60, waste: 241.17, seconds: 116,
    note: "Mới đo trên 200 tấm này, chưa đo đủ 1.000 tấm.",
    source: { csv: R + "2026-12-25-xep-thang/holdout-200.csv", n: "n_moi", area: "kit_area_mm2" },
    race: { ground: 36, one: 3831, two: 178, log: R + "2026-12-25-xep-thang/full-bands.jsonl", ver: "bands" },
  },
  {
    name: "Nháp trên khổ cao hơn",
    date: "25/12/2026",
    by: "Nghĩa",
    text: "Xếp nháp trên tấm cao hơn 8 đến 16 mm rồi ép về đúng khổ. Bản nào còn chồng ít thì nhấc vài mảnh đang kẹt, xếp lại cách khác.",
    kits: 4028, util: 87.03, waste: 233.51, seconds: 116,
    note: "Đo lại lần hai được 86,95%. Chưa đo đủ 1.000 tấm.",
    source: { csv: R + "2026-12-25-xep-thang/holdout-200-kho-cao-hon.csv", n: "n_moi", area: "kit_area_mm2" },
    race: { ground: 35, one: 3819, two: 209, log: R + "2026-12-25-xep-thang/full-final.jsonl", ver: "final" },
  },
  {
    name: "Vải một chiều",
    date: "25/12/2026",
    by: "Hoàng",
    text: "Vải nhung hay vải in hình không được xoay mảnh. Bản này giữ mọi mảnh ở 0°, xếp cột so le rồi tách chồng.",
    kits: 3530, util: 75.98, waste: 432.35, seconds: 285,
    base: { kits: 3323, util: 71.49, source: { ref: "origin/option-1-mot-chieu", csv: R + "2026-12-25-option-1/1-ban-dau.csv", n: "n" } },
    note: "Chế độ riêng, luật xếp khác, nên không so với bản chính.",
    source: { ref: "origin/option-1-mot-chieu", csv: R + "2026-12-25-option-1/3-luan-phien-285s.csv", n: "n" },
    branch: true,
  },
];

/** Bản chính mới nhất, không tính nhánh riêng. */
export const LATEST = STEPS.findLastIndex((s) => !s.branch);
const ONE_WAY = STEPS.findIndex((s) => s.branch);

export type Kind = "block" | "pill" | "data" | "gate";
/** Từ mục `at`, khối mang nhãn `label`. `label` rỗng nghĩa là khối biến mất. */
export type State = { at: number; label: string; hint: string };
export type Node = { id: string; kind: Kind; x: number; z: number; outer?: true; states: State[] };

/** Giãn các hàng để mũi tên giữa hai khối không bị che. */
export const ROW = 1.12;
const node = (id: string, x: number, z: number, states: State[], kind: Kind = "block"): Node => ({ id, kind, x, z: z * ROW, states });
const outer = (id: string, x: number, z: number, label: string, hint: string, kind: Kind = "block"): Node => ({
  id, kind, x, z: z * ROW, outer: true, states: [{ at: 0, label, hint }],
});
const s = (at: number, label: string, hint: string): State => ({ at, label, hint });
const gone = (at: number): State => ({ at, label: "", hint: "" });

export const COL = 3;
const LANE = ONE_WAY; // Nhánh một chiều không dùng các khối này.

export const NODES: Node[] = [
  outer("start", 0, -3.1, "Bắt đầu", "Nhận một bộ rập và một tấm vải 6 × 1,5 m.", "pill"),
  outer("data", 0, -1.6, "Dữ liệu bộ rập", "Đọc hình dạng và số lượng từng loại mảnh từ JSON.", "data"),

  node("init", 0, 0, [
    s(1, "Chọn cách khởi tạo", "Đoán nên bắt đầu bằng cách xếp nào."),
    gone(ONE_WAY),
  ]),
  node("place", 0, 1.6, [
    s(0, "Xếp hộp chữ nhật", "Mỗi mảnh chiếm trọn hình chữ nhật bao quanh nó."),
    s(1, "Xếp theo biên dạng thật", "Đặt mảnh theo đường viền thật."),
    s(2, "Xếp, giữ mép đều", "Chọn chỗ đặt để mép phải luôn đều."),
    s(3, "Xếp theo dải biên cong", "Mảnh cùng loại nằm thành dải, cong theo nhau."),
    s(ONE_WAY, "Xếp nhanh, giữ 0°", "Có ngay một sơ đồ hợp lệ, không xoay mảnh nào."),
  ]),
  node("valid", 0, 3.95, [s(0, "Sơ đồ hợp lệ?", "Đủ bộ, không chồng nhau, khe ít nhất 1 mm.")], "gate"),
  node("keep", 0, 5.85, [s(0, "Giữ sơ đồ tốt nhất", "Có thêm trọn một bộ thì thay bản cũ.")]),
  node("time", 0, 7.8, [s(1, "Dừng tìm kiếm?", "Còn giờ thì nhắm thêm một bộ nữa.")], "gate"),

  node("redo", -COL, 7.8, [
    s(1, "Đổi cách xếp", "Chọn cách khác cho lượt sau."),
    s(15, "Lịch thích nghi", "Chọn lượt sau theo độ chật của tấm."),
    s(16, "Lịch thích nghi, thêm hai cỡ lưới", "Còn giờ thì thử thêm lưới 2,10 và 3,05 mm."),
    s(ONE_WAY, "Nhắm n + 1 bộ", "Đặt mục tiêu nhiều hơn một bộ."),
  ]),
  node("alns", -2 * COL, -0.6, [
    s(14, "Tháo và xếp lại nhóm", "Tháo vài nhóm rập, xếp lại theo thứ tự khác."),
    gone(ONE_WAY),
  ]),
  node("beam", -2 * COL, 1.0, [
    s(5, "Giữ sáu phương án", "Đi tiếp từ sáu cách xếp dở dang tốt nhất."),
    s(8, "Giữ nhiều phương án, thêm lượt", "Thêm một lượt giữ bốn phương án trên lưới khác."),
    gone(ONE_WAY),
  ]),
  node("draft", -2 * COL, 2.6, [
    s(4, "Dựng nháp dư một bộ", "Tấm nháp dài hơn tấm thật 5%."),
    s(6, "Dựng nháp dài hơn 15%", "Nới giới hạn nháp từ 5% lên 15%."),
    s(ONE_WAY, "Cột so le, hai kiểu", "Lệch ngang hoặc lồng dọc, chạy luân phiên."),
  ]),
  node("cols", -2 * COL, 4.2, [
    s(11, "Xếp lệch cột", "Đẩy cột bên cạnh lên xuống cho khít."),
    gone(ONE_WAY),
  ]),
  node("mixed", -2 * COL, 5.8, [
    s(12, "Xen kẽ hai loại mảnh", "Cột của hai loại đứng xen nhau."),
    s(13, "Xen kẽ, tự tìm thứ tự", "Máy tự tìm thứ tự, hướng xoay và độ lệch."),
    gone(ONE_WAY),
  ]),
  node("rank", -COL, -0.6, [
    s(9, "Chọn nháp đáng nén", "Học máy đoán bản nào dễ nén nhất."),
    s(ONE_WAY, "Nhét rập nhỏ vào khe", "Mảnh chưa đủ chỗ được đặt tạm, chồng nhẹ."),
  ]),
  node("press", -COL, 1.0, [
    s(4, "Nén và xoay", "Ép nháp về đúng 6 m, mọi mảnh cùng dịch và xoay."),
    s(7, "Nén hai chiều", "Ép theo cả chiều dài lẫn khổ vải."),
    s(ONE_WAY, "Tách chồng, không xoay", "Đẩy các mảnh ra, chỉ dời chứ không xoay."),
  ]),
  node("move", -COL, 2.6, [
    s(10, "Dời mảnh bị kẹt", "Nhấc mảnh chắn đường sang chỗ trống khác."),
    gone(ONE_WAY),
  ]),

  node("fork", COL, 7.8, [s(17, "Chạy song song", "Hướng 1 vẫn chạy, mở thêm vài tiến trình cho hướng 2."), gone(LANE)]),
  node("lanes", 2 * COL, 7.8, [
    s(17, "Lồng mảnh thành làn", "Hai mảnh quay ngược đầu cài vào nhau, lặp thành làn."),
    s(18, "Lồng làn, thử 360 góc", "Mỗi loại mảnh thử 360 góc, cách nhau 0,5°."),
    s(21, "Lồng làn, đủ hai kiểu mép", "Làn có số hàng chẵn được thử cả hai kiểu mép."),
    gone(LANE),
  ]),
  node("tie", 2 * COL, 5.7, [s(19, "Khóa nhịp hai hàng", "Giãn nhẹ một hàng để chỗ lồi rơi vào chỗ lõm."), gone(LANE)]),
  node("stack", 2 * COL, 3.6, [
    s(17, "Chồng làn theo khổ", "Chọn các làn cộng lại vừa 1,5 m."),
    s(18, "Chồng làn, chia đoạn", "Tấm chia thành một đến bốn đoạn."),
    gone(LANE),
  ]),
  node("floor", 2 * COL, 1.5, [
    s(19, "Mặt bằng tự do", "Làn được đặt ở bất kỳ đâu trên tấm."),
    s(23, "Chia dải độc lập", "Hai đến bốn dải, mỗi dải có chuỗi làn riêng."),
    gone(LANE),
  ]),
  node("tune", 2 * COL, -0.6, [s(20, "Khớp đầu làn", "Tìm chỗ hai đầu làn ăn khớp trước khi dựng."), gone(LANE)]),
  node("build", COL, -0.6, [
    s(17, "Dựng nháp từ làn", "Đặt cả làn như một khối, lấp mảnh còn thiếu."),
    s(24, "Nháp trên khổ cao hơn", "Tấm nháp cao hơn 8 đến 16 mm, làn không cần vừa khít."),
    gone(LANE),
  ]),
  node("patch", COL, 1.0, [
    s(22, "Sửa cục bộ", "Lấy vài mảnh ra, xếp lại cho khít hơn. Mười bản nháp chạy đua."),
    s(24, "Sửa ngắn, ép thử ngay", "Bản nào còn chồng ít nhất sau khi ép thì đi tiếp."),
    gone(LANE),
  ]),
  node("fix", COL, 2.6, [
    s(17, "Sửa về đúng khổ", "Gỡ chỗ chồng và ép về đúng 6 m."),
    s(19, "Gỡ chồng bằng Newton", "Tính sâu hơn ở đúng chỗ đang chồng nhau."),
    s(24, "Gỡ từng nhóm mảnh", "Nhấc tối đa chín mảnh đang kẹt, xếp lại cách khác."),
    gone(LANE),
  ]),

  outer("file", -COL, 10.6, "Tệp kết quả", "Ghi JSON để nộp, chạy không cần mạng.", "data"),
  outer("ticket", 0, 10.6, "Lập phiếu cắt", "Web tạo phiếu cắt kèm mã QR."),
  outer("phone", COL, 10.6, "Nhận phiếu cắt", "Thợ quét mã QR bằng điện thoại."),
  outer("view", COL, 12.2, "Xem sơ đồ", "Thợ xem sơ đồ trên điện thoại."),
  outer("done", COL, 13.8, "Xác nhận đã cắt", "Thợ bấm xác nhận khi cắt xong."),
  outer("track", 0, 13.8, "Theo dõi tiến độ", "Quản lý thấy tiến độ trên web."),
  outer("end", 0, 15.4, "Kết thúc", "Xong một tấm vải.", "pill"),
];

/** Trạng thái của khối tại mục `step`, hoặc null nếu khối chưa có. */
export function stateAt(n: Node, step: number): State | null {
  const found = n.states.findLast((x) => x.at <= step);
  return found?.label ? found : null;
}
export const isNew = (n: Node, step: number) => step > 0 && !n.outer && n.states.some((x) => x.at === step && x.label);
