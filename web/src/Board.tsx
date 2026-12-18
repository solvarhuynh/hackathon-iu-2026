import { useEffect, useRef, useState, useMemo, useId, memo } from "react";
import {
  ZoomIn,
  ZoomOut,
  Maximize,
  Minimize,
  RotateCcw,
  Play,
  Pause,
  Scan,
  LockKeyhole,
  LockKeyholeOpen,
  Focus,
  Grid2X2,
  Move,
} from "lucide-react";
import {
  fmt,
  hue,
  pieceLabel,
  type Input,
  type Placement,
  type Piece,
} from "./domain";

export function Shape({ piece, color }: { piece: Piece; color: string }) {
  const v = piece.vertices || [];
  const X = v.map((a) => a[0]),
    Y = v.map((a) => a[1]),
    x = Math.min(...X),
    y = Math.min(...Y);
  const w = Math.max(...X) - x,
    h = Math.max(...Y) - y;
  return (
    <svg
      aria-hidden="true"
      className="shape"
      viewBox={piece.radius ? "0 0 2 2" : [x, y, w, h].join(" ")}
      fill={color}
    >
      {piece.radius ? (
        <circle cx="1" cy="1" r="1" />
      ) : (
        <polygon
          points={v.join(" ")}
          transform={"translate(0 " + (2 * y + h) + ") scale(1 -1)"}
        />
      )}
    </svg>
  );
}
type Props = {
  data: Input;
  plan: Placement[];
  locks: number[];
  onLocks?: (a: number[]) => void;
  focus: number[];
  highlight?: string;
  onHighlight?: (id: string) => void;
  editable?: boolean;
  issue?: boolean;
  reportTarget?: { index: number } | null;
};
const Drawing = memo(function Drawing({
  data,
  plan,
  locks,
  focus,
  highlight,
  setId,
  qty,
  selected,
  issue,
  onPick,
}: {
  data: Input;
  plan: Placement[];
  locks: number[];
  focus: number[];
  highlight?: string;
  setId: number;
  qty: number;
  selected: number;
  issue?: boolean;
  onPick: (i: number) => void;
}) {
  const map = useMemo(
    () => new Map(data.pieces.map((p, i) => [p.id, i])),
    [data],
  );
  const shapes = useMemo(() => plan.map((p) => p.vertices?.join(" ")), [plan]);
  return (
    <g transform={"translate(0 " + data.W + ") scale(1 -1)"}>
      {plan.map((p, j) => {
        if (j >= qty) return null;
        const i = map.get(p.piece_id) ?? -1;
        const pin = locks.includes(j),
          special = focus.includes(j),
          active = j === selected;
        const style = {
          fill: special
            ? issue
              ? "#d71e31"
              : "var(--gap-fill, #f77a0b)"
            : hue(i),
          stroke: active
            ? "var(--cut-focus, #07133a)"
            : pin
              ? "var(--cut-lock, #921e36)"
              : special
                ? "#75331a"
                : "var(--cut-edge, #ffffff)",
          strokeWidth: active || pin ? 2.3 : special ? 1.6 : 0.64,
          opacity:
            ((highlight && highlight !== p.piece_id) ||
              (setId > 0 && p.set_id !== setId) ||
              (focus.length > 0 && !special)) &&
            !pin &&
            !active
              ? 0.13
              : 1,
          vectorEffect: "non-scaling-stroke",
        };
        return (
          <g key={j} className="cut" onClick={() => onPick(j)} data-cut={j}>
            <title>
              {p.piece_id + " · Bộ " + p.set_id + (pin ? " · Đã khóa" : "")}
            </title>
            {p.center ? (
              <circle
                {...style}
                cx={p.center[0]}
                cy={p.center[1]}
                r={data.pieces[i]?.radius || 0}
              />
            ) : (
              <polygon {...style} points={shapes[j]} />
            )}
          </g>
        );
      })}
    </g>
  );
});
export function Board({
  data,
  plan,
  locks,
  onLocks,
  focus,
  highlight,
  onHighlight,
  editable = true,
  reportTarget,
  issue,
}: Props) {
  const id = useId(),
    wrap = useRef<HTMLDivElement>(null);
  const [zoom, setZoom] = useState(1),
    [pos, setPosition] = useState([0, 0]),
    [large, setLarge] = useState(false),
    [grid, setGrid] = useState(true);
  const [qty, setQty] = useState(plan.length),
    [playing, setPlaying] = useState(false),
    [selected, setSelected] = useState(-1),
    [setId, setSetId] = useState(0);
  const setIds = useMemo(
    () => [...new Set(plan.map((p) => p.set_id))].sort((a, b) => a - b),
    [plan],
  );
  const drag = useRef<number[] | null>(null),
    moved = useRef(false);
  const v = plan[selected],
    L = data.L,
    W = data.W;
  const ratio = L / W;
  const measure = (f: number, axis: number) =>
    (f - 0.5 - pos[axis]) / zoom + 0.5;
  const ticks = (f: number, length: number) =>
    fmt(Math.max(0, Math.min(1, f)) * length);
  const reset = () => {
    setZoom(1);
    setPosition([0, 0]);
  };
  const changeZoom = (by: number) => {
    const z = Math.max(1, Math.min(8, zoom * by));
    setZoom(z);
    if (z === 1) setPosition([0, 0]);
    else
      setPosition(
        pos.map((v) =>
          Math.max(-0.5 * (z - 1), Math.min(0.5 * (z - 1), (v * z) / zoom)),
        ),
      );
  };
  useEffect(() => {
    setQty(plan.length);
    setPlaying(false);
    setSelected(-1);
    setSetId(0);
    reset();
  }, [plan]);
  useEffect(() => {
    if (!reportTarget) return;
    const item = plan[reportTarget.index];
    if (!item) return;
    // The SVG flips the vertical axis. Clamp the view at the fabric edges.
    const points = item.vertices ?? (item.center ? [item.center] : []);
    if (!points.length) return;
    let x0 = Infinity,
      y0 = Infinity,
      x1 = -Infinity,
      y1 = -Infinity;
    for (const [x, y] of points) {
      x0 = Math.min(x, x0);
      x1 = Math.max(x, x1);
      y0 = Math.min(y, y0);
      y1 = Math.max(y, y1);
    }
    const radius = item.center
      ? (data.pieces.find((p) => p.id === item.piece_id)?.radius ?? 0)
      : 0;
    const z = Math.max(
      1,
      Math.min(
        5,
        (0.62 * L) / (x1 - x0 + 2 * radius),
        (0.62 * W) / (y1 - y0 + 2 * radius),
      ),
    );
    const shift = (t: number) =>
      Math.min((z - 1) / 2, Math.max(-(z - 1) / 2, (0.5 - t) * z));
    setPlaying(false);
    setQty(plan.length);
    setSetId(0);
    setSelected(reportTarget.index);
    setZoom(z);
    setPosition([shift((x0 + x1) / (2 * L)), shift(1 - (y0 + y1) / (2 * W))]);
    wrap.current?.scrollIntoView({ block: "center", behavior: "instant" });
  }, [reportTarget, plan, L, W]);
  useEffect(() => {
    if (!playing) return;
    const timer = setInterval(
      () =>
        setQty((k) =>
          Math.min(plan.length, k + Math.max(1, Math.ceil(plan.length / 150))),
        ),
      40,
    );
    return () => clearInterval(timer);
  }, [playing, plan]);
  useEffect(() => {
    if (qty >= plan.length) setPlaying(false);
  }, [qty, plan]);
  useEffect(() => {
    if (!large) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") setLarge(false);
    };
    window.addEventListener("keydown", onKey);
    document.body.style.overflow = "hidden";
    return () => {
      window.removeEventListener("keydown", onKey);
      document.body.style.overflow = "";
    };
  }, [large]);
  const toggle = (index: number) =>
    onLocks?.(
      locks.includes(index)
        ? locks.filter((j) => j !== index)
        : [...locks, index],
    );
  return (
    <div className={"viewer " + (large ? "full" : "")}>
      <div className="board-tools">
        <div className="tools">
          <select
            aria-label="Lọc theo bộ"
            value={setId}
            onChange={(e) => {
              setSetId(+e.target.value);
              setSelected(-1);
            }}
          >
            <option value={0}>Tất cả bộ</option>
            {setIds.map((s) => (
              <option key={s} value={s}>
                Bộ {s}
              </option>
            ))}
          </select>
          {onHighlight && (
            <select
              aria-label="Lọc theo loại mảnh"
              value={highlight || ""}
              onChange={(e) => onHighlight(e.target.value)}
            >
              <option value="">Tất cả mảnh</option>
              {data.pieces.map((p) => (
                <option key={p.id} value={p.id} title={p.id}>
                  {pieceLabel(p.id)}
                </option>
              ))}
            </select>
          )}
        </div>
        <div className="tools">
          <button
            className="icon"
            title="Lưới đo"
            aria-pressed={grid}
            onClick={() => setGrid(!grid)}
          >
            <Grid2X2 />
          </button>
          <i />
          <button
            className="icon"
            title="Thu nhỏ"
            disabled={zoom <= 1}
            onClick={() => changeZoom(0.8)}
          >
            <ZoomOut />
          </button>
          <button className="scale" title="Đặt lại khung nhìn" onClick={reset}>
            {fmt(zoom * 100)}%
          </button>
          <button
            className="icon"
            title="Phóng to"
            disabled={zoom >= 8}
            onClick={() => changeZoom(1.25)}
          >
            <ZoomIn />
          </button>
          <button
            className="icon"
            title={large ? "Thoát toàn màn hình" : "Toàn màn hình"}
            onClick={() => setLarge(!large)}
          >
            {large ? <Minimize /> : <Maximize />}
          </button>
        </div>
      </div>
      <div className="board-frame">
        <div className="xaxis">
          {Array.from({ length: 13 }, (_, i) => (
            <span key={i} style={{ left: (i / 12) * 100 + "%" }}>
              {ticks(measure(i / 12, 0), L)}
            </span>
          ))}
        </div>
        <div className="yaxis">
          {Array.from({ length: 4 }, (_, i) => (
            <span key={i} style={{ bottom: (i / 3) * 100 + "%" }}>
              {ticks(1 - measure(1 - i / 3, 1), W)}
            </span>
          ))}
        </div>
        <span className="axis-unit">mm</span>
        <div
          ref={wrap}
          className={"fabric " + (zoom > 1 ? "zoomed" : "")}
          style={{ aspectRatio: Math.min(4, Math.max(1, ratio)) }}
          onPointerDown={(e) => {
            moved.current = false;
            if (zoom > 1) drag.current = [e.clientX, e.clientY, ...pos];
          }}
          onPointerMove={(e) => {
            const a = drag.current;
            if (!a || !wrap.current) return;
            const rect = wrap.current.getBoundingClientRect();
            if (Math.hypot(e.clientX - a[0], e.clientY - a[1]) > 4) {
              moved.current = true;
              e.currentTarget.setPointerCapture(e.pointerId);
            }
            if (moved.current)
              setPosition(
                [
                  a[2] + (e.clientX - a[0]) / rect.width,
                  a[3] + (e.clientY - a[1]) / rect.height,
                ].map((v) =>
                  Math.max(-0.5 * (zoom - 1), Math.min(0.5 * (zoom - 1), v)),
                ),
              );
          }}
          onPointerUp={() => (drag.current = null)}
          onPointerCancel={() => (drag.current = null)}
          onPointerLeave={() => (drag.current = null)}
        >
          <svg
            aria-label="Mặt vải"
            role="img"
            viewBox={"0 0 " + L + " " + W}
            style={{
              transform:
                "translate(" +
                pos[0] * 100 +
                "%," +
                pos[1] * 100 +
                "%) scale(" +
                zoom +
                ")",
            }}
          >
            <defs>
              <pattern
                id={id}
                width={L / 60}
                height={W / 15}
                patternUnits="userSpaceOnUse"
              >
                <path
                  d={"M0 " + W / 15 + "V0 H" + L / 60}
                  stroke="currentColor"
                  fill="none"
                  strokeWidth={L / 4000}
                  opacity=".25"
                />
              </pattern>
            </defs>
            <rect
              x="0"
              y="0"
              width={L}
              height={W}
              fill={grid ? "url(#" + id + ")" : "transparent"}
            />
            <Drawing
              {...{
                plan,
                data,
                locks,
                focus:
                  reportTarget &&
                  !focus.length &&
                  selected === reportTarget.index
                    ? [selected]
                    : focus,
                qty,
                setId,
                selected,
                highlight,
                issue:
                  issue ||
                  (!!reportTarget &&
                    selected === reportTarget.index &&
                    !focus.length),
              }}
              onPick={(j) => {
                if (!moved.current) setSelected(selected === j ? -1 : j);
              }}
            />
          </svg>
          {plan.length === 0 && (
            <span className="empty-fabric">
              {data.pieces.some(
                (p) => 2 * (p.radius ?? 0) > Math.min(data.L, data.W),
              )
                ? "Hình tròn vượt khổ vải"
                : "Chưa có bộ hoàn chỉnh"}
            </span>
          )}
        </div>
      </div>
      {v && (
        <div className="selected">
          <b title={v.piece_id}>{pieceLabel(v.piece_id)}</b>
          <span>Bộ {v.set_id}</span>
          <button
            onClick={() => {
              setSetId(setId === v.set_id ? 0 : v.set_id);
              onHighlight?.("");
            }}
          >
            <Focus />
            {setId === v.set_id ? "Xem tất cả" : "Tô sáng bộ"}
          </button>
          {editable && onLocks && (
            <button onClick={() => toggle(selected)}>
              {locks.includes(selected) ? (
                <>
                  <LockKeyholeOpen />
                  Mở khóa
                </>
              ) : (
                <>
                  <LockKeyhole />
                  Khóa mảnh
                </>
              )}
            </button>
          )}
          <button className="push" onClick={() => setSelected(-1)}>
            Đóng
          </button>
        </div>
      )}
      <div className="timeline">
        <button
          className="icon"
          title={playing ? "Tạm dừng" : "Phát lại quá trình xếp"}
          onClick={() => {
            if (qty === plan.length) setQty(0);
            setSelected(-1);
            setPlaying(!playing);
          }}
          disabled={!plan.length}
        >
          {playing ? <Pause /> : <Play />}
        </button>
        <input
          aria-label="Số mảnh hiển thị"
          type="range"
          min="0"
          max={plan.length}
          value={qty}
          style={{
            backgroundSize: (100 * qty) / Math.max(1, plan.length) + "% 100%",
          }}
          onChange={(e) => {
            setQty(+e.target.value);
            setPlaying(false);
            setSelected(-1);
          }}
        />
        <span>
          {qty} / {plan.length} mảnh
        </span>
        <button
          title="Hiện toàn bộ"
          className="icon"
          onClick={() => {
            setQty(plan.length);
            setPlaying(false);
            setSetId(0);
            setSelected(-1);
            reset();
            onHighlight?.("");
          }}
        >
          <RotateCcw />
        </button>
      </div>
      <div className="legend">
        {data.pieces.map((p, i) => (
          <button
            key={p.id}
            title={p.id}
            aria-pressed={highlight === p.id}
            disabled={!onHighlight}
            onClick={() => onHighlight?.(highlight === p.id ? "" : p.id)}
          >
            <i style={{ background: hue(i) }} />
            {pieceLabel(p.id)}
          </button>
        ))}
      </div>
      {large && (
        <small>
          {zoom > 1 ? (
            <>
              <Move /> Kéo để di chuyển
            </>
          ) : (
            <>
              <Scan /> {L} × {W} mm
            </>
          )}{" "}
          · Esc để thoát
        </small>
      )}
      {locks.length > 0 && (
        <div className="selected">
          <LockKeyhole />
          {locks.length} mảnh đã khóa{" "}
          <button onClick={() => onLocks?.([])}>Mở khóa tất cả</button>
        </div>
      )}
    </div>
  );
}
