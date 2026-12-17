import { useEffect, useState, useRef } from "react";
import { createPortal } from "react-dom";
import { Copy, ExternalLink, QrCode, X } from "lucide-react";
import { QRCodeSVG } from "qrcode.react";
import { api, errorText } from "./domain";

type Status = {
  method?: string;
  completed: number[];
  issue: string;
  issueAt?: number | null;
  n: number;
  revision: number;
  expires: number;
};
type Ticket = Status & { token: string };
export function Dispatch({
  job,
  index,
  inspect,
  notify,
}: {
  job: string;
  index: number;
  inspect: (i: number) => void;
  notify: (s: string) => void;
}) {
  const key = "sn-dispatch:" + job + ":" + index;
  const [token, setToken] = useState(() => sessionStorage.getItem(key) || "");
  const [status, setStatus] = useState<Status>();
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(false);
  const [show, setShow] = useState(false);
  const ref = useRef<HTMLDialogElement>(null);
  const link = location.origin + "/mobile/#ticket=" + token;
  useEffect(() => {
    if (!show) return;
    const dialog = ref.current!;
    dialog.showModal();
    return () => dialog.close();
  }, [show]);
  useEffect(() => {
    if (!token || !show) return;
    let closed = false,
      timer: number;
    const poll = async () => {
      try {
        const r = await fetch("/api/ticket", {
          headers: { Authorization: "Bearer " + token },
          signal: AbortSignal.timeout(18000),
        });
        if (closed) return;
        if (r.status === 410) {
          sessionStorage.removeItem(key);
          setToken("");
          setStatus(undefined);
          setMessage("Phiếu đã hết hạn hoặc bị thu hồi.");
          return;
        }
        if (!r.ok) throw Error();
        const data: Status = await r.json();
        if (!closed) {
          setStatus(data);
          setMessage("");
        }
      } catch {
        if (!closed) setMessage("Đang kết nối lại với xưởng…");
      }
      if (!closed)
        timer = window.setTimeout(poll, document.hidden ? 15000 : 2500);
    };
    void poll();
    return () => {
      closed = true;
      clearTimeout(timer);
    };
  }, [token, show, key]);
  async function create() {
    setBusy(true);
    setMessage("");
    try {
      const data = await api<Ticket>(`jobs/${job}/ticket/${index}`, {});
      sessionStorage.setItem(key, data.token);
      setStatus(data);
      setToken(data.token);
    } catch (e) {
      setMessage(errorText(e));
    } finally {
      setBusy(false);
    }
  }
  async function revoke() {
    if (!confirm("Thu hồi phiếu và ngừng nhận cập nhật từ mã này?")) return;
    setBusy(true);
    try {
      const r = await fetch("/api/ticket", {
        method: "DELETE",
        headers: { Authorization: "Bearer " + token },
      });
      if (!r.ok && r.status !== 410) throw Error("Chưa thu hồi được phiếu.");
      sessionStorage.removeItem(key);
      setToken("");
      setStatus(undefined);
      setShow(false);
      notify("Đã thu hồi phiếu cắt.");
    } catch (e) {
      setMessage(errorText(e));
    } finally {
      setBusy(false);
    }
  }
  return (
    <>
      <button
        className="link dispatch-button"
        onClick={() => {
          setMessage("");
          setShow(true);
        }}
      >
        <QrCode />
        {token ? "Theo dõi phiếu" : "Giao việc"}
      </button>
      {show &&
        createPortal(
          <dialog
            className="dispatch"
            ref={ref}
            aria-label="Phiếu cắt"
            onCancel={(e) => {
              e.preventDefault();
              if (!busy) setShow(false);
            }}
          >
            <div className="title">
              <h2>
                <QrCode />
                Phiếu cắt
              </h2>
              <button
                className="icon"
                disabled={busy}
                aria-label="Đóng phiếu"
                onClick={() => setShow(false)}
              >
                <X />
              </button>
            </div>
            {token ? (
              <>
                <div className="qr">
                  <QRCodeSVG value={link} size={196} level="M" marginSize={4} />
                </div>
                {status && (
                  <div role="status">
                    {status.method && (
                      <p className="note" data-testid="ticket-method">
                        {status.method}
                      </p>
                    )}
                    <div className="title">
                      <b>Đã cắt</b>
                      <strong>
                        {status.completed.length} / {status.n} bộ
                      </strong>
                    </div>
                    <progress value={status.completed.length} max={status.n} />
                    {status.issue && (
                      <>
                        <p className="hint alert">{status.issue}</p>
                        {status.issueAt != null && (
                          <button
                            className="link"
                            onClick={() => {
                              setShow(false);
                              inspect(status.issueAt!);
                            }}
                          >
                            Xem mảnh báo lỗi
                          </button>
                        )}
                      </>
                    )}
                  </div>
                )}
                <p className="note">
                  Ai có mã cũng có thể xem và cập nhật phiếu trong 24 giờ.
                  {!location.hostname.includes(".") ||
                  location.hostname === "127.0.0.1"
                    ? " Dùng bản HTTPS để quét từ điện thoại."
                    : ""}
                </p>
                <div className="actions">
                  <button
                    className="btn"
                    onClick={async () => {
                      try {
                        await navigator.clipboard.writeText(link);
                        setMessage("Đã sao chép liên kết.");
                      } catch {
                        setMessage(link);
                      }
                    }}
                  >
                    <Copy />
                    Sao chép
                  </button>
                  <a
                    className="btn primary"
                    href={link}
                    rel="noopener noreferrer"
                    target="_blank"
                  >
                    Mở phiếu
                    <ExternalLink />
                  </a>
                </div>
                <button
                  className="link revoke"
                  disabled={busy}
                  onClick={revoke}
                >
                  Thu hồi phiếu
                </button>
              </>
            ) : (
              <>
                <p className="note">
                  Chia sẻ phương án đang xem với tổ cắt. Người có mã được xem sơ
                  đồ, đánh dấu bộ đã cắt và báo lỗi trong 24 giờ.
                </p>
                <button
                  className="btn primary"
                  disabled={busy}
                  onClick={create}
                >
                  {busy ? "Đang kiểm tra…" : "Tạo mã QR"}
                </button>
              </>
            )}
            {message && (
              <p className="note" role="status">
                {message}
              </p>
            )}
          </dialog>,
          document.body,
        )}
    </>
  );
}
