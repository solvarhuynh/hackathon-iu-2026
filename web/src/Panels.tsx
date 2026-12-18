import { useState, useEffect, useMemo } from "react";
import {
  BrainCircuit,
  ArrowUpRight,
  BadgeCheck,
  ChartNoAxesColumn,
  CircleCheck,
  CircleAlert,
  Download,
  FileJson2,
  Wallet,
  Trash2,
  ScanLine,
  Search,
  Upload,
  FileCheck2,
  Clock3,
  Link2,
  Layers3,
  ArrowRight,
  Maximize2,
  ArrowUp,
} from "lucide-react";
import {
  api,
  fmt,
  pc,
  state,
  date,
  hue,
  area,
  areaLabel,
  pieceLabel,
  readFileText,
  download,
  errorText,
  qualities,
  strategyLabel,
  type RecordRow,
  type Report,
  type Placement,
  type Input,
  type Job,
  type Variant,
  type Info,
} from "./domain";
import { Board, Shape } from "./Board";

export function Metrics({ job, view }: { job: Job; view: Variant }) {
  const metrics = [
    {
      label: "Tận dụng vải",
      value: fmt(view.util * 100, 2),
      unit: "%",
      title:
        fmt((view.util * job.data.L * job.data.W) / 1e6, 3) + " m² đã dùng",
    },
    {
      label: "Bộ hoàn chỉnh",
      value: fmt(view.n),
      unit: "bộ",
      title: fmt(view.n * job.m) + " mảnh",
    },
    {
      label: "Vải thừa",
      value: fmt(view.WA / 1e6, 3),
      unit: "m²",
      title: pc(1 - view.util) + " diện tích vải",
    },
    {
      label: "Thời gian chạy",
      value: fmt(job.elapsed, 2),
      unit: "giây",
      title: job.results.length + " phương án",
    },
  ];

  return (
    <section className="stats" aria-label="Kết quả xếp mẫu">
      <dl>
        {metrics.map(({ label, value, unit, title }) => (
          <div className="stat" key={label} title={title}>
            <dt>{label}</dt>
            <dd>
              {value}
              <span>{unit}</span>
            </dd>
          </div>
        ))}
      </dl>
    </section>
  );
}

// Compare actual layouts from this run. The aggregate benchmark cannot
// tell us what happened on an uploaded pattern.
function beforeGain(job: Job) {
  const advanced = job.results.findIndex((r) => [32, 33, 34].includes(r.mode));
  for (let i = advanced - 1; i >= 0; i--) {
    const r = job.results[i];
    if (r.improved) return job.results[job.best].n > r.n ? { i, r } : undefined;
  }
}

export function Compare({
  job,
  index,
  choose,
  onExpand,
  wide = false,
}: {
  job: Job;
  index: number;
  choose: (i: number) => void;
  onExpand?: () => void;
  wide?: boolean;
}) {
  const box = job.results.find((r) => r.mode === 0);
  const rows = job.results.map((r, i) => ({ r, i }));
  const best = job.results[job.best];
  const gain = beforeGain(job);
  const compact = !wide && rows.length > 5;
  // Keep the reference, the current selection and the winner in view.
  const order = compact
    ? [...rows].sort((a, b) => b.r.n - a.r.n || a.i - b.i)
    : rows;
  const keep = new Set(
    [
      job.best,
      index,
      gain?.i ?? -1,
      job.results.findIndex((r) => r.mode === 0),
    ].filter((i) => i >= 0),
  );
  for (const { i } of order) {
    if (keep.size >= 5) break;
    keep.add(i);
  }
  const visible = compact ? order.filter(({ i }) => keep.has(i)) : order;
  const exportTable = () =>
    download(
      "seamnest.csv",
      "\uFEFFPhương án,Bộ,Tận dụng (%),Vải thừa (mm²),Khoảng cách (mm),Giây khi ghi nhận\n" +
        job.results
          .map((r) =>
            [
              '"' + strategyLabel(r.title).replaceAll('"', '""') + '"',
              r.n,
              (r.util * 100).toFixed(4),
              r.WA.toFixed(4),
              r.minGap,
              r.elapsed,
            ].join(","),
          )
          .join("\n"),
      "text/csv",
    );
  return (
    <section className="glass panel">
      <div className="title">
        <h2>
          <ChartNoAxesColumn />
          So sánh phương án
        </h2>
        <button onClick={exportTable} title="Tải bảng CSV" className="link">
          <Download />
          CSV
        </button>
      </div>
      <div className="chart">
        {visible.map(({ r, i }) => (
          <button
            className={
              "bar-row " +
              (i === index ? "chosen " : "") +
              (i === job.best ? "winner" : "")
            }
            key={i}
            onClick={() => choose(i)}
            aria-pressed={i === index}
          >
            <span>
              {strategyLabel(r.title)}
              {i === job.best && <BadgeCheck size={16} />}
            </span>
            <div className="bar">
              <i style={{ width: Math.max(0.3, r.util * 100) + "%" }} />
            </div>
            <b>{pc(r.util)}</b>
            <em>{r.n} bộ</em>
          </button>
        ))}
      </div>
      {gain ? (
        <div className="hint success layout-gain">
          <span>
            {gain.r.n} → {best.n} bộ · Giảm{" "}
            {fmt((gain.r.WA - best.WA) / 1e6, 3)} m² vải thừa
          </span>
          <button
            className="link"
            onClick={() => choose(index === gain.i ? -1 : gain.i)}
          >
            {index === gain.i ? "Xem bản tốt nhất" : "Xem bản trước"}
            <ArrowRight />
          </button>
        </div>
      ) : (
        box && (
          <div className="hint success">
            <ArrowUp /> {job.results[job.best].n - box.n} bộ so với cách xếp
            theo khung
          </div>
        )
      )}
      {compact && onExpand && (
        <button className="link all-results" onClick={onExpand}>
          Xem cả {rows.length} phương án <ArrowRight />
        </button>
      )}
      {wide && (
        <>
          <div className="tablebox">
            <table>
              <thead>
                <tr>
                  <th>Phương án</th>
                  <th>Số bộ</th>
                  <th>Vải thừa (m²)</th>
                  <th>Ghép cặp</th>
                  <th>Lấp chỗ trống</th>
                  <th>Thời điểm</th>
                </tr>
              </thead>
              <tbody>
                {job.results.map((r, i) => (
                  <tr key={i}>
                    <td>
                      <button className="link" onClick={() => choose(i)}>
                        {strategyLabel(r.title)}
                      </button>
                    </td>
                    <td>{r.n}</td>
                    <td>{fmt(r.WA / 1e6, 4)}</td>
                    <td>{r.pairs}</td>
                    <td>{r.filled}</td>
                    <td>{fmt(r.elapsed, 2)} s</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          {job.skipped.map((s, i) => (
            <p className="note" key={i}>
              {strategyLabel(s.title)} · {s.reason}
            </p>
          ))}
        </>
      )}
    </section>
  );
}
export function Economics({ job, view }: { job: Job; view: Variant }) {
  const [price, setPrice] = useState(
    () => localStorage.getItem("seam-price") || "",
  );
  const [batch, setBatch] = useState("280");
  const [comparison, setComparison] = useState<string>();
  const box = job.results.find((r) => r.mode === 0);
  const prior = beforeGain(job)?.r;
  const usePrior = comparison === job.id && !!prior;
  const ref = usePrior ? prior : box;
  const count = +batch;
  const diff = ref ? (ref.WA - view.WA) / 1e6 : 0;
  const saved =
    ref?.n && view.n > 0 && count > 0
      ? Math.ceil(count / ref.n) - Math.ceil(count / view.n)
      : null;
  return (
    <section className="glass panel">
      <div className="title">
        <h2>
          <Wallet />
          Hiệu quả sản xuất
        </h2>
        {prior && box ? (
          <select
            aria-label="Mốc tính chi phí"
            title="Ước tính theo số tấm nguyên, chưa trừ giá trị vải dư."
            value={usePrior ? "prior" : "box"}
            onChange={(e) =>
              setComparison(e.target.value === "prior" ? job.id : undefined)
            }
          >
            <option value="box">So với khung · {box.n} bộ</option>
            <option value="prior">So với bản trước · {prior.n} bộ</option>
          </select>
        ) : (
          <span
            className="chip subtle"
            title="So với cách xếp theo khung. Tính theo số tấm nguyên, chưa trừ giá trị vải dư."
          >
            Ước tính
          </span>
        )}
      </div>
      <div className="fields">
        <label>
          Đơn hàng (bộ)
          <input
            type="number"
            min={1}
            max={100000000}
            value={batch}
            onChange={(e) => setBatch(e.target.value)}
          />
        </label>
        <label>
          Giá vải (đ/m²)
          <input
            type="number"
            value={price}
            min={0}
            placeholder="Nhập đơn giá"
            onChange={(e) => {
              setPrice(e.target.value);
              localStorage.setItem("seam-price", e.target.value);
            }}
          />
        </label>
      </div>
      {!ref ? (
        <p className="note">Cần có kết quả xếp theo khung để so sánh.</p>
      ) : (
        <>
          <div className="kv">
            <span>Vải thừa {diff < 0 ? "tăng" : "giảm"} trên mỗi tấm</span>
            <b>{fmt(Math.abs(diff), 3)} m²</b>
          </div>
          <div className="kv">
            <span>Chiều dài vải dư cuối tấm</span>
            <b>{fmt(job.data.L - view.used, 1)} mm</b>
          </div>
          {saved !== null && Number.isSafeInteger(count) && count <= 1e8 ? (
            <>
              <div className="kv">
                <span>Chênh lệch số tấm cần mua</span>
                <b>{fmt(saved)} tấm</b>
              </div>
              <div className="benefit">
                {saved < 0
                  ? "Chi phí tăng"
                  : saved > 0
                    ? "Chi phí giảm"
                    : "Chi phí không đổi"}{" "}
                <strong>
                  {price && +price >= 0 && +price < 1e12
                    ? fmt(
                        ((Math.abs(saved) * job.data.L * job.data.W) / 1e6) *
                          +price,
                      ) + " đ"
                    : "—"}
                </strong>
              </div>
            </>
          ) : (
            <p className="note">
              Cần số bộ nguyên dương và hai phương án đủ bộ.
            </p>
          )}
        </>
      )}
    </section>
  );
}
export function Pieces({
  data,
  select,
  active,
}: {
  data: Input;
  select?: (v: string) => void;
  active?: string;
}) {
  return (
    <section className="glass panel">
      <h2>
        <Layers3 />
        Các mảnh trong bộ{" "}
        <span className="chip">{data.pieces.length} loại</span>
      </h2>
      <div className="pieces">
        {data.pieces.map((p, i) => (
          <button
            key={p.id}
            disabled={!select}
            className={active === p.id ? "active" : ""}
            onClick={() => select?.(active === p.id ? "" : p.id)}
          >
            <Shape piece={p} color={hue(i)} />
            <span>
              <b title={p.id}>{pieceLabel(p.id)}</b>
              <small>
                {p.radius
                  ? "R " + p.radius + " mm"
                  : p.vertices!.length + " đỉnh"}{" "}
                · {areaLabel(area(p))}
              </small>
            </span>
            <em>×{p.quantity}</em>
          </button>
        ))}
      </div>
    </section>
  );
}
export function Performance({ job, info }: { job?: Job | null; info: Info }) {
  const m = info.training;
  const ev = info.evaluation;
  const contest = info.contest;
  // Earlier jobs index gains by modes 1, 2 and 3.
  const modes = job?.choice.modes ?? [1, 2, 3];
  const target = job?.area
    ? Math.ceil((0.9 * job.data.L * job.data.W) / job.area)
    : 0;
  return (
    <div className="flow">
      <div className="duo">
        <section className="glass panel">
          <h2>
            <BrainCircuit />
            Thứ tự AI đề xuất
          </h2>
          {job?.choice.ai ? (
            <>
              {job.choice.order.map((id, i) => (
                <div className="rank" key={id}>
                  <span className="chip">{i + 1}</span>
                  <b>{strategyLabel(info.modes[id])}</b>
                  <em
                    title={`Chênh lệch so với ${strategyLabel(info.modes[modes[0]])}, tính theo điểm phần trăm`}
                  >
                    {job.choice.gain[modes.indexOf(id)] > 0 ? "+" : ""}
                    {fmt(job.choice.gain[modes.indexOf(id)], 2)} đpt
                  </em>
                </div>
              ))}
            </>
          ) : (
            <p className="note">Đang dùng thuật toán hình học.</p>
          )}
        </section>
        <section className="glass panel">
          <h2>
            <ScanLine />
            Số bộ tối đa theo lý thuyết
          </h2>
          {job && (
            <>
              <div className="kv">
                <span>Diện tích một bộ</span>
                <b>{areaLabel(job.area, 2)}</b>
              </div>
              <div className="kv">
                <span>Chỉ tính diện tích</span>
                <b>
                  {job.area
                    ? fmt(Math.floor((job.data.L * job.data.W) / job.area))
                    : 0}{" "}
                  bộ
                </b>
              </div>
              <div className="kv">
                <span>Tính cả khoảng cách</span>
                <b>{fmt(job.bound)} bộ</b>
              </div>
              <div className="kv">
                <span>Để đạt 90%</span>
                <b>
                  {!job.area || target > job.bound
                    ? "Vượt giới hạn"
                    : fmt(target) + " bộ"}
                </b>
              </div>
              <div className="kv">
                <span>
                  {job.results[job.best]?.n === job.bound
                    ? "Đã đạt tối đa"
                    : "Đã xếp được"}
                </span>
                <b>{job.results[job.best]?.n ?? 0} bộ</b>
              </div>
            </>
          )}
        </section>
      </div>
      {m && (
        <section className="glass panel benchmark-report">
          <div className="title">
            <h2>
              <ChartNoAxesColumn />
              Tỷ lệ tận dụng vải trung bình
            </h2>
            <span className="chip sky">XGBoost</span>
          </div>
          {[
            "Một cách cố định",
            "Lượt đầu do AI chọn",
            "Tốt nhất trong ba cách",
            ...(ev?.comparison
              ? [info.sprint ? "Bản trước · 15 giây" : "Bản trước"]
              : []),
            ...(ev ? ["Cân bằng · 15 giây"] : []),
            ...(contest ? ["Thi đấu · 110 giây"] : []),
          ].map((text, i) => {
            const pct = [
              m.single[m.trainBest - 1],
              m.ai,
              m.best3,
              ...(ev?.comparison ? [ev.comparison.previousMeanUtil] : []),
              ...(ev ? [ev.meanUtil] : []),
              ...(contest ? [contest.meanUtil] : []),
            ][i];
            return (
              <div
                className={
                  "rank benchmark" +
                  (text.startsWith(contest ? "Thi đấu" : "Cân bằng")
                    ? " winner"
                    : "")
                }
                key={text}
              >
                <span>{text}</span>
                <div className="bar">
                  <i style={{ width: pct + "%" }} />
                </div>
                <b>{fmt(pct, 2)}%</b>
              </div>
            );
          })}
          <div className="kv">
            <span>AI chọn đúng hoặc đồng hạng tốt nhất</span>
            <b>
              {m.top1}/{m.holdout}
            </b>
          </div>
          {ev && (
            <div className="kv">
              <span>
                Cân bằng · {ev.valid}/{ev.count} hợp lệ
              </span>
              <b>
                {fmt(ev.sets)} bộ · {fmt(ev.totalWA, 2)} m² thừa
              </b>
            </div>
          )}
          {ev?.comparison && (
            <div className="kv">
              <span>So với bản trước · 15 giây</span>
              <b>
                +{fmt(ev.comparison.extraSets)} bộ · Giảm{" "}
                {fmt(ev.comparison.savedWA, 2)} m²
              </b>
            </div>
          )}
          {contest && (
            <div className="kv">
              <span>Thi đấu · {contest.count} mẫu công khai</span>
              <b>
                {fmt(contest.sets)} bộ · {fmt(contest.waste, 2)} m² thừa
              </b>
            </div>
          )}
        </section>
      )}
      <details className="glass panel methodology">
        <summary>Phương pháp và nguồn dữ liệu</summary>
        {contest && (
          <p className="note">
            Nhóm đo trên Apple M1 với khe 1 mm. Chế độ Thi đấu dành tối đa 110
            giây để thử các cách xếp và tìm thêm bộ hoàn chỉnh. Kết quả từng mẫu
            có thể thay đổi theo máy và thời gian chạy.
          </p>
        )}
        {m && (
          <p className="note">
            {m.train} mẫu huấn luyện · {m.holdout} mẫu đánh giá · {m.features}{" "}
            đặc trưng. Nhóm chọn mô hình bằng kiểm định chéo 5 phần, thử tham số
            trên 48 mẫu đầu và so sánh các phiên bản trên cả 200 mẫu công khai.
            Nhóm chưa có điểm trên tập ẩn.
          </p>
        )}
        {ev && (
          <p className="note">
            {ev.comparison && (
              <>
                So với bản Cân bằng trước, {ev.comparison.improved} mẫu tăng số
                bộ, {ev.comparison.equal} mẫu giữ nguyên và{" "}
                {ev.comparison.regressed} mẫu giảm.{" "}
              </>
            )}
            Thời gian dài nhất {fmt(ev.maxSeconds, 2)} giây.
          </p>
        )}
        <p className="note">
          AI dự đoán chênh lệch so với {strategyLabel(info.modes[modes[0]])},
          tính bằng điểm phần trăm. Bộ kiểm tra hình học xác nhận tọa độ. Nhóm
          dùng Codex và Claude để hỗ trợ nghiên cứu, lập trình và kiểm thử.
        </p>
        <div className="tools wrap">
          {[
            ["Dữ liệu IU", "https://github.com/miqua2308/ITHackathon"],
            ["Sparrow", "https://arxiv.org/abs/2509.13329"],
            ["Scanline", "https://doi.org/10.1016/j.ejor.2022.03.034"],
          ].map(([a, b]) => (
            <a
              className="link"
              key={a}
              href={b}
              target="_blank"
              rel="noreferrer"
            >
              {a}
              <ArrowUpRight />
            </a>
          ))}
        </div>
      </details>
    </div>
  );
}
export function Library({
  info,
  load,
  locked,
  notify,
}: {
  info: Info;
  load: (data: Input, name: string) => void;
  locked: boolean;
  notify: (s: string) => void;
}) {
  const [search, setSearch] = useState(""),
    [selected, setName] = useState(""),
    [preview, setPreview] = useState<{ name: string; data: Input }>();
  const list = useMemo(
    () =>
      info.samples.filter((v) =>
        v.includes(search.toLowerCase().replace(".json", "")),
      ),
    [info, search],
  );
  const name = selected || list[0] || "";
  const data = preview?.name === name ? preview.data : undefined;
  useEffect(() => {
    let active = true;
    if (name)
      api<Input>("sample/" + name)
        .then((v) => {
          if (active) setPreview({ name, data: v });
        })
        .catch((e) => {
          if (active) notify(errorText(e));
        });
    return () => {
      active = false;
    };
  }, [name, notify]);
  return (
    <div className="library">
      <section className="glass panel">
        <div className="title">
          <h2>
            <FileJson2 />
            Mẫu IU
          </h2>
          <span className="chip">{list.length} tệp</span>
        </div>
        <label className="search">
          <Search />
          <input
            aria-label="Tìm mẫu"
            placeholder="Tên hoặc số thứ tự"
            value={search}
            onChange={(e) => {
              setSearch(e.target.value);
              setName("");
            }}
          />
        </label>
        {!search && info.samples.length > 0 && (
          <div className="examples" role="group" aria-label="Mẫu minh họa">
            {["248", "674", "701", "846"].map((id) => {
              const key = "set_000" + id;
              return (
                info.samples.includes(key) && (
                  <button
                    key={key}
                    aria-pressed={key === name}
                    onClick={() => setName(key)}
                  >
                    Mẫu {id}
                  </button>
                )
              );
            })}
          </div>
        )}
        <div className="list">
          {list.map((f) => (
            <button
              key={f}
              className={f === name ? "active" : ""}
              onClick={() => setName(f)}
            >
              <FileJson2 />
              {f}.json
              <ArrowRight />
            </button>
          ))}
          {!list.length && <p className="note">Không tìm thấy mẫu.</p>}
        </div>
      </section>
      <div className="flow">
        {data && (
          <>
            <section className="glass panel">
              <div className="title">
                <h2>{name}.json</h2>
                <div className="tools">
                  <button
                    className="icon"
                    aria-label="Sao chép liên kết mẫu"
                    title="Sao chép liên kết mẫu"
                    onClick={async () => {
                      const url = new URL("/", window.location.origin);
                      url.searchParams.set("sample", name.slice(4));
                      try {
                        await navigator.clipboard.writeText(url.href);
                        notify("Đã sao chép liên kết mẫu.");
                      } catch {
                        notify("Trình duyệt chưa cho phép sao chép.");
                      }
                    }}
                  >
                    <Link2 />
                  </button>
                  <button
                    className="btn"
                    onClick={() =>
                      download(name + ".json", JSON.stringify(data))
                    }
                  >
                    <Download />
                    JSON
                  </button>
                  <button
                    className="btn primary"
                    disabled={locked}
                    onClick={() => load(data, name + ".json")}
                  >
                    Dùng mẫu
                    <ArrowRight />
                  </button>
                </div>
              </div>
              <p className="note">
                {data.L} × {data.W} mm ·{" "}
                {data.pieces.reduce((s, p) => s + p.quantity, 0)} mảnh mỗi bộ
              </p>
            </section>
            <Pieces data={data} />
          </>
        )}
      </div>
    </div>
  );
}
export function History({
  rows,
  hosted,
  open,
  remove,
}: {
  rows: RecordRow[];
  hosted: boolean;
  open: (id: string) => void;
  remove: (id: string) => void;
}) {
  return (
    <section className="glass panel">
      <div className="title">
        <h2>
          <Clock3 />
          Các lượt chạy
        </h2>
        <span className="chip">{rows.length} lượt</span>
      </div>
      {hosted && (
        <p className="note">
          Lịch sử chỉ lưu tạm cho trình duyệt này. Hãy xuất JSON trước khi kết
          thúc demo.
        </p>
      )}
      <div className="tablebox">
        <table>
          <thead>
            <tr>
              <th>Tệp mẫu</th>
              <th>Thời điểm</th>
              <th>Chế độ</th>
              <th>Số bộ</th>
              <th>Tận dụng</th>
              <th>Trạng thái</th>
              <th />
            </tr>
          </thead>
          <tbody>
            {rows.map((r) => (
              <tr key={r.id}>
                <td>
                  <button className="link" onClick={() => open(r.id)}>
                    {r.name}
                    <Maximize2 />
                  </button>
                </td>
                <td>{date(r.created)}</td>
                <td>
                  {r.contest ? "Thi đấu" : qualities[r.quality]}
                  {r.seconds && ` · ${r.seconds} giây`}
                </td>
                <td>{r.result?.n ?? "—"}</td>
                <td>{r.result ? pc(r.result.util) : "—"}</td>
                <td>{state[r.status]}</td>
                <td>
                  <button
                    title="Xóa lượt chạy"
                    className="icon"
                    disabled={r.status === "running"}
                    onClick={() => remove(r.id)}
                  >
                    <Trash2 />
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {!rows.length && <p className="note">Chưa có lượt chạy.</p>}
    </section>
  );
}
export function Verify({
  data,
  plan,
  job,
}: {
  data: Input;
  plan: Placement[] | null;
  job: Job;
}) {
  const [output, setOutput] = useState<string | null>(null),
    [preview, setPreview] = useState<Placement[]>(),
    [result, setResult] = useState<Report>(),
    [message, setMessage] = useState(""),
    [title, setTitle] = useState("Sơ đồ đang chọn"),
    [point, setPoint] = useState<number[]>([]),
    [busy, setBusy] = useState(false);
  async function go(text: string | null) {
    setResult(undefined);
    setPreview(undefined);
    if (text === "" || (text === null && !plan)) {
      setMessage("Tệp kết quả không có dữ liệu.");
      return;
    }
    setMessage("");
    setBusy(true);
    setPoint([]);
    try {
      const rep = await api<Report>("check", {
        data,
        output: text ?? { placements: plan },
        gap: job.gap,
      });
      if (text !== null) setPreview(JSON.parse(text).placements);
      setResult(rep);
      setPoint(rep.errors[0]?.indices || rep.closest);
    } catch (e) {
      setMessage(errorText(e));
    } finally {
      setBusy(false);
    }
  }
  const v = output === null ? plan : preview;
  const safe =
    result &&
    v &&
    v.length < 30000 &&
    v.every(
      (p) =>
        p &&
        typeof p.piece_id === "string" &&
        Number.isSafeInteger(p.set_id) &&
        p.set_id > 0 &&
        (p.center
          ? Array.isArray(p.center) &&
            p.center.length === 2 &&
            p.center.every(Number.isFinite)
          : Array.isArray(p.vertices) &&
            p.vertices.length <= 256 &&
            p.vertices.every(
              (q) =>
                Array.isArray(q) && q.length === 2 && q.every(Number.isFinite),
            )),
    );
  return (
    <div className="flow">
      <section className="glass panel">
        <div className="title">
          <h2>
            <FileCheck2 />
            Kiểm tra tọa độ
          </h2>
          <div className="tools wrap">
            <label className="btn">
              <Upload />
              Mở kết quả JSON
              <input
                hidden
                type="file"
                accept=".json"
                disabled={busy}
                onChange={async (e) => {
                  const f = e.target.files?.[0];
                  if (!f) return;
                  e.target.value = "";
                  try {
                    const o = await readFileText(f);
                    setOutput(o);
                    setTitle(f.name);
                    setResult(undefined);
                    await go(o);
                  } catch (ex) {
                    setOutput("");
                    setTitle(f.name);
                    setMessage(errorText(ex));
                    setResult(undefined);
                  }
                }}
              />
            </label>
            <button
              className="btn primary"
              disabled={!(output ?? plan) || busy}
              onClick={() => go(output)}
            >
              Kiểm tra
            </button>
          </div>
        </div>
        <p className="note">
          {job.name} · {title} · Khoảng cách {fmt(job.gap, 2)} mm
        </p>
        {message && <p className="hint alert">{message}</p>}
        {result && (
          <>
            <div className={"hint " + (result.valid ? "success" : "alert")}>
              {result.valid ? (
                <>
                  <CircleCheck />
                  Hợp lệ · {result.n} bộ · {pc(result.util)} · Khoảng cách nhỏ
                  nhất{" "}
                  {result.minGap === null ? "—" : fmt(result.minGap, 6) + " mm"}
                </>
              ) : (
                <>
                  <CircleAlert />
                  {result.errorCount} lỗi · Hiện tối đa 40 lỗi
                </>
              )}
            </div>
            <div className="issues">
              {result.errors.map((issue, i) => (
                <button key={i} onClick={() => setPoint(issue.indices)}>
                  {issue.message}{" "}
                  {issue.indices.map((j) => "#" + (j + 1)).join(", ")}
                </button>
              ))}
            </div>
          </>
        )}
      </section>
      {safe && (
        <section className="glass panel">
          <h2>
            <ScanLine />
            {result.valid ? "Cặp mảnh gần nhất" : "Vị trí cần kiểm tra"}
          </h2>
          <Board
            {...{
              data,
              plan: v,
              focus: point,
              locks: [],
              editable: false,
              issue: !result.valid,
            }}
          />
        </section>
      )}
    </div>
  );
}
