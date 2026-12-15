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
  LayoutDashboard,
  PanelLeftClose,
  PanelLeftOpen,
  Layers3,
  ChartNoAxesColumn,
  BrainCircuit,
  History as HistoryIcon,
  FileCheck2,
  Sun,
  Moon,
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
  fmt,
  link,
  download,
  vectorFile,
  errorText,
  readFile,
  qualities,
  type Config,
  type Job,
  type RecordRow,
  type Placement,
  type Input,
  type Info,
  type Quality,
} from "./domain";
import { Board } from "./Board";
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

const pages = [
  ["Tổng quan", LayoutDashboard],
  ["Bàn giác sơ đồ", Scissors],
  ["Thư viện rập", Layers3],
  ["So sánh", ChartNoAxesColumn],
  ["Kiểm tra", FileCheck2],
  ["Mô hình AI", BrainCircuit],
  ["Lịch sử", HistoryIcon],
] as const;
type Source = { data: Input; name: string };
const initial: Config = { quality: "auto", gap: 1, seconds: 15 };
function App() {
  const [page, setPage] = useState(0),
    [fold, setFold] = useState(false),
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
    [highlight, setHighlight] = useState(""),
    [message, setMessage] = useState(""),
    [offline, setOffline] = useState(false),
    [expanded, setExpanded] = useState(true);
  const [removeId, setRemoveId] = useState(""),
    [drag, setDrag] = useState(false);
  const [revision, setRevision] = useState(0);
  const file = useRef<HTMLInputElement>(null),
    main = useRef<HTMLElement>(null),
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
  async function sample(key: string, settings: Config = cfg) {
    setLoading(true);
    try {
      const data = await api<Input>("sample/" + key);
      await launch({ name: key + ".json", data }, settings);
    } catch (e) {
      notify(errorText(e));
      setLoading(false);
    }
  }
  async function boot() {
    try {
      const [out, rows] = await Promise.all([api<Info>("info"), histories()]);
      setInfo(out);
      setOffline(false);
      if (rows.length) await open(rows[0].id);
      else if (out.samples.length) await sample(out.samples[0], initial);
      else setLoading(false);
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
      ?.setAttribute("content", dark ? "#090909" : "#f6f9fc");
  }, [dark]);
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
          void histories();
          if (data.error) notify(data.error);
          return;
        }
      } catch {
        if (!gone) setOffline(true);
      }
      if (!gone) timer = window.setTimeout(poll, 400);
    }
    timer = window.setTimeout(poll, 250);
    return () => {
      gone = true;
      clearTimeout(timer);
    };
  }, [job?.id, active, revision]);
  useEffect(() => {
    if (page === 6) histories().catch((e) => notify(errorText(e)));
  }, [page, active]);
  // Clear stale positions before painting a different result or allowing a lock.
  useLayoutEffect(() => {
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
  const nav = (i: number) => {
    const [text, Icon] = pages[i];
    return (
      <button
        key={i}
        className="navitem"
        onClick={() => go(i)}
        title={text}
        aria-label={text}
        aria-current={page === i ? "page" : undefined}
      >
        {page === i && (
          <motion.div
            className="navactive"
            layoutId="active"
            transition={{ type: "spring", stiffness: 395, damping: 34 }}
          />
        )}
        <Icon />
        <span>{text}</span>
      </button>
    );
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
            Sơ đồ cắt vải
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
              Tốt nhất · {job.results[job.best]?.title}
            </option>
            {job.results.map((r, i) => (
              <option key={i} value={i}>
                {r.title} · {r.n} bộ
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
          Khe nhỏ nhất{" "}
          <b>{view.minGap === null ? "—" : fmt(view.minGap, 3) + " mm"}</b>
        </button>
        {page === 1 && view.pairs > 0 && <span>{view.pairs} cặp ghép</span>}
        {page === 1 && view.filled > 0 && (
          <span>{view.filled} lần lấp khe</span>
        )}
        {page === 0 ? (
          <button className="link push" onClick={() => go(1)}>
            Mở bàn giác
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
      className={"shell " + (fold ? "compact " : "") + (menu ? "menu " : "")}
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
      <div className="backdrop">
        <div />
        <div className="wave" />
      </div>
      {menu && (
        <button
          className="veil"
          aria-label="Đóng menu"
          onClick={() => setMenu(false)}
        />
      )}
      <aside
        className="side"
        onPointerMove={(e) => {
          if (e.pointerType !== "mouse") return;
          const rect = e.currentTarget.getBoundingClientRect();
          e.currentTarget.style.setProperty(
            "--glint",
            String(e.clientY - rect.top) + "px",
          );
          if (!fold) return;
          e.currentTarget
            .querySelectorAll<HTMLElement>(".navitem")
            .forEach((b) => {
              const rect = b.getBoundingClientRect(),
                distance = Math.min(
                  1,
                  Math.abs(e.clientY - rect.top - rect.height / 2) / 81,
                );
              b.style.setProperty(
                "--dock",
                String(1 + 0.19 * (1 + Math.cos(Math.PI * distance))),
              );
            });
        }}
        onPointerLeave={(e) => {
          e.currentTarget.style.removeProperty("--glint");
          e.currentTarget
            .querySelectorAll<HTMLElement>(".navitem")
            .forEach((b) => b.style.removeProperty("--dock"));
        }}
      >
        <button className="brand" onClick={() => go(0)}>
          <img alt="ShipCODE" src="/shipcode.png" />
          <span>
            Seam<b>Nest</b>
          </span>
        </button>
        <button
          className="icon collapse"
          title={fold ? "Mở rộng" : "Thu gọn"}
          onClick={() => {
            if (menu) setMenu(false);
            else setFold(!fold);
          }}
        >
          {menu ? <X /> : fold ? <PanelLeftOpen /> : <PanelLeftClose />}
        </button>
        <nav aria-label="Điều hướng chính">
          {[0, 1, 2].map(nav)}
          <hr />
          {[3, 4, 5, 6].map(nav)}
        </nav>
        <div className="side-end">
          <button
            className="switch-theme"
            aria-label="Chế độ tối"
            aria-pressed={dark}
            onClick={() => setDark(!dark)}
            title="Đổi giao diện"
          >
            {dark ? <Moon /> : <Sun />}
            <span>Chế độ tối</span>
            <i className={dark ? "on" : ""} />
          </button>
        </div>
      </aside>
      <main ref={main}>
        <header>
          <div className="tools">
            <button
              className="icon menu-toggle"
              aria-label="Menu"
              onClick={() => setMenu(true)}
            >
              <Menu />
            </button>
            <h1>{page === 0 ? "Tổng quan giác sơ đồ" : pages[page][0]}</h1>
          </div>
          <div className="actions">
            {openButton}
            {canExport ? (
              <a className="btn export" href={link(job!, index)} download>
                <Download />
                Xuất JSON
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
          aria-label="Nhập bộ rập"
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
                  Bộ rập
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
                  value={cfg.quality}
                  disabled={busy}
                  onChange={(e) => {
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
                </select>
              </label>
              <label>
                <span>
                  <Ruler />
                  Khe cắt
                </span>
                <select
                  aria-label="Khe cắt"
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
                  Giới hạn
                </span>
                <select
                  aria-label="Giới hạn"
                  value={cfg.seconds}
                  disabled={busy}
                  onChange={(e) =>
                    setConfig({ ...cfg, seconds: +e.target.value })
                  }
                >
                  {[5, 15, 30, 60, 90, 110].map((t) => (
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
            {job.phase.title}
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
            Khe hiện tại {job.gap} mm. Chọn Tối ưu để cập nhật.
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
              <p className="note">Xoay góc vuông · Tối đa 400 mảnh</p>
              {cfg.quality === "viewer" && locks.length > 0 ? (
                <p className="note">Mở khóa tất cả mảnh để chạy Demo IU.</p>
              ) : job.quality !== "viewer" ? (
                <p className="note">Chọn Tối ưu để tạo bản demo.</p>
              ) : (
                <p className="note">
                  Dán JSON vào{" "}
                  <a
                    className="link"
                    href="https://it-hackathon-2026.vercel.app/"
                    rel="noreferrer"
                    target="_blank"
                  >
                    trang IU
                  </a>
                  , rồi chọn Nạp bố trí. Chỉ dùng dữ liệu được phép chia sẻ.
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
          transition={{ duration: 0.34, ease: [0.2, 0, 0, 1] }}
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
              fail={notify}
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
                      Chọn mẫu rập
                    </button>
                  </>
                )}
              </section>
            )}
        </motion.div>
      </main>
      {drag && (
        <div className="drop" onDragLeave={() => setDrag(false)}>
          Thả tệp rập JSON vào đây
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
              Xóa mọi phương án của lượt này, giữ lại tệp rập gốc.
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
