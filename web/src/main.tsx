import { createRoot } from "react-dom/client";
import {
  useState,
  useRef,
  useEffect,
  useLayoutEffect,
  useCallback,
} from "react";
import { motion, MotionConfig, AnimatePresence } from "motion/react";
import {
  Upload,
  Download,
  Scissors,
  Menu,
  X,
  ChevronDown,
  CircleCheck,
  Square,
  SlidersHorizontal,
  Ruler,
  Clock3,
  FileJson2,
  AlertTriangle,
  LockKeyhole,
  ArrowRight,
  Box,
  ScanLine,
  LoaderCircle,
  RefreshCw,
  ChevronUp,
  Info as InfoIcon,
} from "lucide-react";
import {
  api,
  ApiError,
  fmt,
  link,
  download,
  vectorFile,
  errorText,
  readFile,
  qualities,
  strategyLabel,
  type Config,
  type Job,
  type RecordRow,
  type Placement,
  type Input,
  type Info,
  type Quality,
} from "./domain";
import { pages, Sidebar } from "./Sidebar";
import { Board } from "./Board";
import { Dispatch } from "./Dispatch";
import {
  Metrics,
  Compare,
  Economics,
  Pieces,
  Library,
  History,
  Performance,
  Verify,
} from "./Panels";
import "./styles.css";

type Source = { data: Input; name: string };
const initial: Config = { quality: "auto", gap: 1, seconds: 15 };
function App() {
  const [page, setPage] = useState(0),
    [menu, setMenu] = useState(false),
    [dark, setDark] = useState(
      () => localStorage.getItem("sn-theme") === "dark",
    );
  const [info, setInfo] = useState<Info>({ samples: [], modes: [] }),
    [job, setJob] = useState<Job | null>(null),
    [history, setHistory] = useState<RecordRow[]>([]);
  const [cfg, setConfig] = useState<Config>(initial),
    [source, setSource] = useState<Source>(),
    [loading, setLoading] = useState(true),
    [stopping, setStopping] = useState(false);
  const [variant, setVariant] = useState(-1),
    [plan, setPlan] = useState<Placement[] | null>(null),
    [locks, setLocks] = useState<number[]>([]),
    [focus, setFocus] = useState(false),
    [reportTarget, inspect] = useState<{ index: number } | null>(null),
    [highlight, setHighlight] = useState(""),
    [message, setMessage] = useState(""),
    [offline, setOffline] = useState(false),
    [expanded, setExpanded] = useState(true);
  const [removeId, setRemoveId] = useState(""),
    [drag, setDrag] = useState(false);
  const [revision, setRevision] = useState(0);
  const file = useRef<HTMLInputElement>(null),
    menuButton = useRef<HTMLButtonElement>(null),
    generation = useRef(0),
    toast = useRef<number>(0);
  const index = variant < 0 ? (job?.best ?? -1) : variant,
    view = job?.results[index];
  const active = job?.status === "running",
    busy = active || loading;
  const canExport = !!(job && view && view.valid && plan);
  const notify = useCallback((s: string) => {
    setMessage(s);
    clearTimeout(toast.current);
    toast.current = window.setTimeout(() => setMessage(""), 5500);
  }, []);
  function go(i: number) {
    setPage(i);
    setMenu(false);
    window.scrollTo({ top: 0, behavior: "instant" });
  }
  function clearView() {
    setVariant(-1);
    setLocks([]);
    setHighlight("");
    setFocus(false);
    setPlan(null);
  }
  function pick(i: number) {
    setVariant(i);
    setLocks([]);
    setFocus(false);
    setHighlight("");
    if (page === 3) go(1);
  }
  async function histories() {
    const rows = await api<RecordRow[]>("jobs");
    setHistory(rows);
    return rows;
  }
  async function open(key: string, navigate = true) {
    const seq = ++generation.current;
    setLoading(true);
    try {
      const r = await api<Job>("jobs/" + key);
      if (seq !== generation.current) return;
      // Reopen the same run from history even if its selected index hasn't changed.
      setRevision(seq);
      setOffline(false);
      clearView();
      setLocks(Array.from({ length: r.lockCount }, (_, i) => i));
      setJob(r);
      setSource({ name: r.name, data: r.data });
      setConfig({ gap: r.gap, quality: r.quality, seconds: r.seconds });
      setStopping(false);
      if (navigate) go(0);
    } catch (e) {
      notify(errorText(e));
    } finally {
      if (seq === generation.current) setLoading(false);
    }
  }
  async function launch(s: Source, settings: Config = cfg, reuse = false) {
    setLoading(true);
    try {
      const result = await api<{ id: string }>("jobs", {
        ...s,
        ...settings,
        ...(reuse && job && locks.length
          ? { previous: job.id, locks, variant: index }
          : {}),
      });
      await open(result.id, page !== 1);
    } catch (e) {
      notify(errorText(e));
      setLoading(false);
      histories().catch(() => {});
    }
  }
  async function boot() {
    setLoading(true);
    try {
      const { recent, example, ...out } = await api<
        Info & { recent?: RecordRow[]; example?: Input }
      >("info?startup=true");
      setInfo(out);
      setOffline(false);
      const rows = recent ?? (await api<RecordRow[]>("jobs"));
      setHistory(rows);
      // A shared link may only select a public input. Never share a job,
      // a ticket or a saved solution. Refresh resumes the new job as usual.
      const url = new URL(window.location.href);
      const requested = url.searchParams.has("sample");
      const id = url.searchParams.get("sample") ?? "";
      const key = /^\d{1,6}$/.test(id) ? "set_" + id.padStart(6, "0") : "";
      const active = rows.find((row) => row.status === "running");
      if (requested) {
        url.searchParams.delete("sample");
        window.history.replaceState(window.history.state, "", url);
      }
      if (active) {
        await open(active.id);
        if (key && active.name !== key + ".json")
          notify("Đang tối ưu mẫu khác. Hãy mở lại liên kết khi chạy xong.");
      } else if (key && out.samples.includes(key)) {
        const data =
          key === out.samples[0] && example
            ? example
            : await api<Input>("sample/" + key);
        await launch({ name: key + ".json", data }, initial);
      } else if (requested) {
        setLoading(false);
        go(2);
        notify("Không tìm thấy mẫu trong thư viện.");
      } else if (rows.length) await open(rows[0].id);
      else if (out.samples.length) {
        const key = out.samples[0];
        const data = example ?? (await api<Input>("sample/" + key));
        await launch({ name: key + ".json", data }, initial);
      } else setLoading(false);
    } catch (e) {
      setOffline(true);
      setLoading(false);
      notify(errorText(e));
    }
  }
  useEffect(() => {
    void boot();
  }, []);
  useEffect(() => {
    document.documentElement.dataset.theme = dark ? "dark" : "light";
    localStorage.setItem("sn-theme", dark ? "dark" : "light");
    document
      .querySelector('meta[name="theme-color"]')
      ?.setAttribute("content", dark ? "#000000" : "#f6f9fc");
  }, [dark]);
  useEffect(() => {
    if (!menu) return;
    const mobile = window.matchMedia("(max-width: 1010px)");
    const close = () => setMenu(false);
    const trigger = menuButton.current;
    mobile.addEventListener("change", close);
    return () => {
      mobile.removeEventListener("change", close);
      trigger?.focus({ preventScroll: true });
    };
  }, [menu]);
  useEffect(() => {
    const key = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        setMenu(false);
        setRemoveId("");
      }
    };
    window.addEventListener("keydown", key);
    return () => window.removeEventListener("keydown", key);
  }, []);
  useEffect(() => {
    if (!job || !active) return;
    const key = job.id;
    let gone = false,
      timer = 0;
    async function poll() {
      try {
        const data = await api<Job>("jobs/" + key);
        if (gone) return;
        setJob(data);
        setOffline(false);
        if (data.status !== "running") {
          setStopping(false);
          histories().catch((e) => notify(errorText(e)));
          if (data.error) notify(data.error);
          return;
        }
      } catch (e) {
        if (!gone && e instanceof ApiError && [401, 404].includes(e.status)) {
          setJob((current) => current && { ...current, status: "interrupted" });
          setStopping(false);
          setLocks([]);
          notify("Phiên chạy đã kết thúc. Chọn Tối ưu để chạy lại.");
          return;
        }
        if (!gone) setOffline(true);
      }
      if (!gone) timer = window.setTimeout(poll, info.hosted ? 950 : 400);
    }
    timer = window.setTimeout(poll, 250);
    return () => {
      gone = true;
      clearTimeout(timer);
    };
  }, [job?.id, active, revision, info.hosted]);
  useEffect(() => {
    if (page === 6) histories().catch((e) => notify(errorText(e)));
  }, [page, active]);
  // Clear stale positions before painting a different result or allowing a lock.
  useLayoutEffect(() => {
    inspect(null);
    if (!job || index < 0 || !view) {
      setPlan(null);
      return;
    }
    let gone = false;
    setPlan(null);
    api<{ placements: Placement[] }>("jobs/" + job.id + "/result/" + index)
      .then((o) => {
        if (!gone) setPlan(o.placements);
      })
      .catch((e) => {
        if (!gone) notify(errorText(e));
      });
    return () => {
      gone = true;
    };
  }, [index, job?.id, !!view, revision]);
  async function upload(f: File) {
    if (busy) return;
    setLoading(true);
    try {
      const data = await readFile(f);
      if (!data || !Array.isArray(data.pieces))
        throw Error(
          "Cần JSON đầu vào có danh sách pieces. Dùng mục Kiểm tra để mở kết quả.",
        );
      await api("inspect", data);
      await launch({ name: f.name, data });
    } catch (e) {
      notify(errorText(e));
      setLoading(false);
    }
  }
  async function erase() {
    try {
      await api("jobs/" + removeId, undefined, "DELETE");
      const rows = await histories();
      if (removeId === job?.id) {
        setJob(null);
        setSource(undefined);
        clearView();
        if (rows.length) await open(rows[0].id, false);
      }
    } catch (e) {
      notify(errorText(e));
    }
    setRemoveId("");
  }
  const stop = async () => {
    if (!job) return;
    setStopping(true);
    try {
      await api("jobs/" + job.id + "/stop", {});
    } catch (e) {
      notify(errorText(e));
      setStopping(false);
    }
  };
  const selectView = (i: number) => {
    if (locks.length && index !== i) {
      notify("Mở khóa các mảnh trước khi đổi phương án.");
      return;
    }
    pick(i);
  };
  const openButton = (
    <button
      className="btn"
      disabled={busy}
      onClick={() => file.current?.click()}
    >
      <Upload />
      Nhập JSON
    </button>
  );
  const board = job && view && (
    <section
      className={"glass panel mainboard " + (page === 1 ? "studio" : "")}
    >
      <div className="title">
        <div className="tools wrap">
          <h2>
            <ScanLine />
            {page === 0 ? "Sơ đồ cắt vải" : "Vị trí các mảnh"}
          </h2>
          <button
            className="chip mint"
            onClick={() => go(4)}
            title="Kiểm tra tọa độ"
          >
            <CircleCheck />
            Hợp lệ
          </button>
        </div>
        <div className="tools">
          <span className="dim">
            {fmt(job.data.L)} × {fmt(job.data.W)} mm
          </span>
          <button
            className="link vector"
            title="Tải sơ đồ SVG theo milimét"
            disabled={!plan}
            onClick={() =>
              plan &&
              download(
                "seamnest.svg",
                vectorFile(job.data, plan),
                "image/svg+xml",
              )
            }
          >
            <Download />
            SVG
          </button>
          <select
            className="strategy"
            value={variant}
            aria-label="Phương án đang xem"
            disabled={!!locks.length}
            onChange={(e) => selectView(+e.target.value)}
          >
            <option value="-1">
              Tốt nhất · {strategyLabel(job.results[job.best]?.title)}
            </option>
            {job.results.map((r, i) => (
              <option key={i} value={i}>
                {strategyLabel(r.title)} · {r.n} bộ
              </option>
            ))}
          </select>
        </div>
      </div>
      {plan ? (
        <Board
          data={job.data}
          plan={plan}
          locks={locks}
          onLocks={(a) => {
            setLocks(a);
            if (a.length) setVariant(index);
          }}
          focus={focus ? view.closest : []}
          reportTarget={reportTarget}
          highlight={highlight}
          onHighlight={(s) => {
            setHighlight(s);
            setFocus(false);
          }}
          editable={!busy && (cfg.quality !== "viewer" || locks.length > 0)}
        />
      ) : (
        <div className="skeleton" />
      )}
      <div className="board-foot">
        <button
          className={"link " + (focus ? "accent" : "")}
          disabled={!view.closest.length}
          onClick={() => {
            setFocus(!focus);
            setHighlight("");
          }}
        >
          <Ruler />
          Khoảng cách nhỏ nhất{" "}
          <b>{view.minGap === null ? "—" : fmt(view.minGap, 3) + " mm"}</b>
        </button>
        {info.mobile && !busy && plan && view.n > 0 && view.valid && (
          <Dispatch
            key={job.id + ":" + index}
            job={job.id}
            index={index}
            inspect={(i) => {
              if (!plan[i]) return;
              setFocus(false);
              setHighlight("");
              inspect({ index: i });
              go(1);
            }}
            notify={notify}
          />
        )}
        {page === 1 && view.pairs > 0 && <span>{view.pairs} cặp ghép</span>}
        {page === 1 && view.filled > 0 && (
          <span>{view.filled} lần lấp chỗ trống</span>
        )}
        {page === 0 ? (
          <button className="link push" onClick={() => go(1)}>
            Mở sơ đồ
            <ArrowRight />
          </button>
        ) : (
          <button className="link push" onClick={() => go(4)}>
            Kiểm tra tọa độ
            <ArrowRight />
          </button>
        )}
      </div>
      {view.limited && job.quality !== "viewer" && (
        <p className="hint alert">
          Đã giới hạn số mảnh để bảo vệ bộ nhớ. Phương án này có thể chưa tận
          dụng hết vải.
        </p>
      )}
    </section>
  );
  return (
    <div
      className={menu ? "shell menu" : "shell"}
      onDragOver={(e) => {
        if (e.dataTransfer.types.includes("Files")) {
          e.preventDefault();
          setDrag(true);
        }
      }}
      onDrop={(e) => {
        e.preventDefault();
        setDrag(false);
        if (e.dataTransfer.files[0]) void upload(e.dataTransfer.files[0]);
      }}
    >
      <div className="backdrop" aria-hidden="true">
        <div />
        <div className="wave" />
      </div>
      <button
        className="veil"
        aria-label="Đóng menu"
        tabIndex={-1}
        onClick={() => setMenu(false)}
      />
      <Sidebar
        page={page}
        go={go}
        dark={dark}
        toggleTheme={() => setDark(!dark)}
        menu={menu}
        closeMenu={() => setMenu(false)}
      />
      <main inert={menu}>
        <header>
          <div className="tools">
            <button
              ref={menuButton}
              className="icon menu-toggle"
              aria-controls="navigation"
              aria-expanded={menu}
              aria-label="Menu"
              onClick={() => setMenu(true)}
            >
              <Menu />
            </button>
            <h1>{pages[page][0]}</h1>
          </div>
          <div className="actions">
            {openButton}
            {canExport ? (
              <a
                className="btn export"
                href={link(job!, index)}
                download
                onClick={(event) => {
                  if (!info.hosted || !plan) return;
                  // A completed diagram stays downloadable even after scale-down.
                  event.preventDefault();
                  download(
                    (job!.quality === "viewer"
                      ? "seamnest-demo-iu-"
                      : "seamnest-") +
                      job!.id.slice(0, 8) +
                      "-" +
                      index +
                      ".json",
                    JSON.stringify({ placements: plan }),
                  );
                }}
              >
                <Download />
                {job!.quality === "viewer" ? "Xuất Demo IU" : "Xuất JSON"}
              </a>
            ) : (
              <button className="btn export" disabled>
                <Download />
                Xuất JSON
              </button>
            )}
          </div>
        </header>
        <input
          aria-label="Nhập mẫu cắt"
          type="file"
          ref={file}
          hidden
          accept=".json,application/json"
          onChange={(e) => {
            const f = e.target.files?.[0];
            e.target.value = "";
            if (f) void upload(f);
          }}
        />
        {offline && (
          <div className="hint alert">
            <AlertTriangle />
            Máy chủ chưa sẵn sàng.
            <button className="link" onClick={boot}>
              <RefreshCw />
              Thử lại
            </button>
          </div>
        )}
        {page < 2 && (
          <section className="glass config">
            <button
              className="mobile-settings"
              onClick={() => setExpanded(!expanded)}
            >
              <SlidersHorizontal />
              <span>{source?.name || "Thiết lập"}</span>
              {expanded ? <ChevronUp /> : <ChevronDown />}
            </button>
            <div className={"control-row " + (!expanded ? "hide-mobile" : "")}>
              <label>
                <span>
                  <FileJson2 />
                  Mẫu cắt
                </span>
                <button
                  title={source?.name}
                  className="file-select"
                  onClick={() => go(2)}
                >
                  <span>{source?.name || "Chọn mẫu"}</span>
                  <ChevronDown />
                </button>
              </label>
              <label>
                <span>
                  <SlidersHorizontal />
                  Chế độ tối ưu
                </span>
                <select
                  aria-label="Chế độ tối ưu"
                  value={
                    info.mixed &&
                    cfg.quality === "auto" &&
                    cfg.gap === 1 &&
                    cfg.seconds === 110
                      ? "contest"
                      : cfg.quality
                  }
                  disabled={busy}
                  onChange={(e) => {
                    if (e.target.value === "contest") {
                      setConfig({ quality: "auto", gap: 1, seconds: 110 });
                      return;
                    }
                    const quality = e.target.value as Quality;
                    setConfig({
                      ...cfg,
                      quality,
                      seconds: { quick: 5, auto: 15, deep: 90, viewer: 15 }[
                        quality
                      ],
                    });
                  }}
                >
                  {Object.entries(qualities).map(([id, a]) => (
                    <option key={id} value={id}>
                      {a}
                    </option>
                  ))}
                  {info.mixed && <option value="contest">Thi đấu</option>}
                </select>
              </label>
              <label>
                <span>
                  <Ruler />
                  Khoảng cách
                </span>
                <select
                  aria-label="Khoảng cách"
                  value={cfg.gap}
                  disabled={busy}
                  onChange={(e) => setConfig({ ...cfg, gap: +e.target.value })}
                >
                  {[1, 1.2, 1.5, 2, 3, 5, 10].map((v) => (
                    <option key={v} value={v}>
                      {fmt(v, Number.isInteger(v) ? 0 : 1)} mm
                    </option>
                  ))}
                </select>
              </label>
              <label>
                <span>
                  <Clock3 />
                  Thời gian
                </span>
                <select
                  aria-label="Thời gian"
                  value={cfg.seconds}
                  disabled={busy}
                  onChange={(e) =>
                    setConfig({ ...cfg, seconds: +e.target.value })
                  }
                >
                  {[5, 15, 30, 45, 60, 90, 110].map((t) => (
                    <option key={t} value={t}>
                      {t} giây
                    </option>
                  ))}
                </select>
              </label>
            </div>
            {active ? (
              <button
                className="btn run stop"
                onClick={stop}
                disabled={stopping}
              >
                <Square />
                {stopping ? "Đang dừng" : "Dừng xếp"}
              </button>
            ) : (
              <button
                className="btn run primary"
                disabled={
                  !source ||
                  busy ||
                  (cfg.quality === "viewer" && locks.length > 0)
                }
                onClick={() => source && launch(source, cfg, true)}
              >
                {locks.length ? <LockKeyhole /> : <Scissors />}
                {locks.length ? "Xếp lại" : "Tối ưu"}
              </button>
            )}
          </section>
        )}
        {active && job && (
          <div className="progress">
            <LoaderCircle className="spin" />
            {strategyLabel(job.phase.title)}
            <span>
              {job.phase.index + 1}/{job.phase.total} lượt
            </span>
            <div>
              <i
                style={{
                  width:
                    (100 * (job.phase.index + 0.5)) / job.phase.total + "%",
                }}
              />
            </div>
          </div>
        )}
        {job && page < 2 && job.gap !== cfg.gap && (
          <p className="hint">
            <InfoIcon />
            Khoảng cách hiện tại là {fmt(job.gap, 2)} mm. Chọn{" "}
            {locks.length ? "Xếp lại" : "Tối ưu"} để cập nhật.
          </p>
        )}
        {page < 2 &&
          job &&
          (cfg.quality === "viewer" || job.quality === "viewer") && (
            <section className="glass panel">
              <div className="title">
                <h2>
                  <InfoIcon /> Demo IU
                </h2>
                <button
                  className="link"
                  onClick={async () => {
                    try {
                      await navigator.clipboard.writeText(
                        JSON.stringify(job.data),
                      );
                      notify("Đã sao chép JSON đầu vào.");
                    } catch {
                      download("rap-iu.json", JSON.stringify(job.data));
                      notify(
                        "Đã tải tệp đầu vào. Chép nội dung vào ô JSON trên trang IU.",
                      );
                    }
                  }}
                >
                  Chép đầu vào
                </button>
              </div>
              <p className="note">
                Bản trình diễn chỉ xoay theo bội số 90° và hiển thị tối đa 400
                mảnh.
              </p>
              {cfg.quality === "viewer" && locks.length > 0 ? (
                <p className="note">Mở khóa tất cả mảnh để chạy Demo IU.</p>
              ) : job.quality !== "viewer" ? (
                <p className="note">Chọn Tối ưu để tạo bản demo.</p>
              ) : (
                <p className="note">
                  Dán nội dung đã chép vào ô JSON trên{" "}
                  <a
                    className="link"
                    href="https://it-hackathon-2026.vercel.app/"
                    rel="noreferrer"
                    target="_blank"
                  >
                    trang IU
                  </a>
                  , rồi chọn Nạp bố trí và mở tệp seamnest-demo-iu. Chỉ dùng dữ
                  liệu được phép chia sẻ.
                  {info.mixed &&
                    " Để lấy kết quả dự thi, hãy chạy lại ở chế độ Thi đấu."}
                </p>
              )}
            </section>
          )}
        {job?.error && <p className="hint alert">{job.error}</p>}
        <motion.div
          className="flow content"
          key={page}
          initial={{ opacity: 0, y: 8 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.24, ease: [0.22, 1, 0.36, 1] }}
        >
          {page < 2 && job && view && (
            <>
              <Metrics job={job} view={view} />
              {board}
              {page === 0 ? (
                <div className={job.quality === "viewer" ? "flow" : "duo"}>
                  <Compare
                    job={job}
                    index={index}
                    choose={selectView}
                    onExpand={() => go(3)}
                  />
                  {job.quality !== "viewer" && (
                    <Economics job={job} view={view} />
                  )}
                </div>
              ) : (
                <Pieces
                  data={job.data}
                  active={highlight}
                  select={setHighlight}
                />
              )}
            </>
          )}
          {page === 2 && (
            <Library
              info={info}
              load={(data, name) => launch({ data, name })}
              locked={busy}
              notify={notify}
            />
          )}
          {page === 3 && job && view && (
            <>
              <Compare job={job} index={index} choose={selectView} wide />
              {job.quality !== "viewer" && <Economics job={job} view={view} />}
            </>
          )}
          {page === 4 && job && view && plan && (
            <Verify
              key={job.id + ":" + index}
              job={job}
              data={job.data}
              plan={plan}
            />
          )}
          {page === 5 && <Performance job={job} info={info} />}
          {page === 6 && (
            <History
              rows={history}
              hosted={!!info.hosted}
              open={(id) => {
                if (active && job?.id !== id)
                  notify("Hãy dừng lượt hiện tại trước khi đổi sơ đồ.");
                else void open(id);
              }}
              remove={setRemoveId}
            />
          )}
          {[0, 1, 3, 4].includes(page) &&
            (!job || !view || (page === 4 && !plan)) && (
              <section className="glass panel blank">
                {busy ? (
                  <>
                    <LoaderCircle className="spin" />
                    <h2>Đang chuẩn bị sơ đồ</h2>
                  </>
                ) : (
                  <>
                    <Box />
                    <h2>Chưa có sơ đồ</h2>
                    <button className="btn" onClick={() => go(2)}>
                      Chọn mẫu cắt
                    </button>
                  </>
                )}
              </section>
            )}
        </motion.div>
      </main>
      {drag && (
        <div className="drop" onDragLeave={() => setDrag(false)}>
          Thả tệp JSON vào đây
        </div>
      )}
      <AnimatePresence>
        {message && (
          <motion.div
            role="alert"
            className="toast"
            initial={{ opacity: 0, y: 15 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: 15 }}
          >
            {message}
            <button className="icon" onClick={() => setMessage("")}>
              <X />
            </button>
          </motion.div>
        )}
      </AnimatePresence>
      {removeId && (
        <div className="modal">
          <section
            className="glass panel"
            role="dialog"
            aria-label="Xóa lượt chạy"
          >
            <h2>Xóa lượt chạy này?</h2>
            <p className="note">
              Các phương án của lượt này sẽ bị xóa. Tệp gốc vẫn được giữ lại.
            </p>
            <div className="actions">
              <button className="btn" onClick={() => setRemoveId("")}>
                Hủy
              </button>
              <button className="btn stop" onClick={erase}>
                Xóa lượt chạy
              </button>
            </div>
          </section>
        </div>
      )}
    </div>
  );
}
createRoot(document.getElementById("root")!).render(
  <MotionConfig reducedMotion="user">
    <App />
  </MotionConfig>,
);
