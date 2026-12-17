import React, {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useRef,
  useState,
} from "react";
import { AppState, AccessibilityInfo, Platform } from "react-native";
import * as Haptics from "expo-haptics";
import { readTheme, saveTheme } from "./theme";
import { persist, restore } from "./storage";
import { receive, TicketError, update } from "./client";
import {
  idsOf,
  keepSnapshot,
  nextProgress,
  tokenOf,
  type Progress,
  type Sheet,
  type Snapshot,
} from "./model";

const sample: Sheet = require("../../assets/practice.json");
const demo = (): Snapshot => ({ ticket: "", sheet: sample, pending: false });
const palettes = {
  dark: {
    bg: "#000000",
    panel: "#1c1c1e",
    raised: "#2c2c2e",
    ink: "#fbfaf8",
    muted: "#b4b3b8",
    line: "#ffffff19",
    accent: "#ff952f",
    action: "#ff921f",
    green: "#5adeac",
    red: "#ff786f",
    glass: "#252528ce",
    dock: "#1c1c1eeb",
    indicator: "#38383a",
    mat: "#0e0e10",
  },
  light: {
    bg: "#f2f2f7",
    panel: "#ffffff",
    raised: "#ebebef",
    ink: "#151518",
    muted: "#606069",
    line: "#17172219",
    accent: "#b64900",
    action: "#ff8a22",
    green: "#00784d",
    red: "#c03934",
    glass: "#ffffffce",
    dock: "#fffffff0",
    indicator: "#eaeaef",
    mat: "#18181a",
  },
};
export function feedback(ok = true) {
  if (Platform.OS !== "web")
    void Haptics.notificationAsync(
      ok
        ? Haptics.NotificationFeedbackType.Success
        : Haptics.NotificationFeedbackType.Error,
    ).catch(() => {});
}
const useController = () => {
  const [entry, setEntry] = useState(demo);
  const current = useRef(entry);
  const [ready, setReady] = useState(false),
    [busy, setBusy] = useState(false),
    active = useRef(false);
  const [error, setError] = useState(""),
    [dark, setDark] = useState(true),
    [reduced, setReduced] = useState(false);
  const [expired, setExpired] = useState(false),
    [conflict, setConflict] = useState(false);
  const [selected, setSelected] = useState<number | null>(null);
  const [picked, setPicked] = useState<number | null>(null);
  const [centerAt, setCenterAt] = useState<number | null>(null);
  const [draftAt, setDraftAt] = useState<number | null>(null);
  const select = useCallback(
    (id: number | null, position: number | null = null) => {
      setCenterAt(null);
      setSelected(id);
      setPicked(position);
    },
    [],
  );
  const { ticket, sheet, pending } = entry;
  const ids = useMemo(() => idsOf(sheet), [sheet.placements]);
  const save = useCallback(async (next: Snapshot) => {
    current.current = next;
    setEntry(next);
    try {
      await persist(next);
    } catch {
      setError("Máy không lưu được phiếu. Giữ ứng dụng mở và thử lại.");
    }
  }, []);
  const transact = useCallback(async (fn: () => Promise<void>) => {
    if (active.current) return false;
    active.current = true;
    setBusy(true);
    setError("");
    try {
      await fn();
      return true;
    } catch (e) {
      if (e instanceof TicketError) {
        setConflict(e.status === 409);
        if (e.status === 410) setExpired(true);
        setError(e.message);
      } else setError("Chưa kết nối được. Hãy thử lại khi có mạng.");
      feedback(false);
      return false;
    } finally {
      active.current = false;
      setBusy(false);
    }
  }, []);
  const open = useCallback(
    (input: string, replace = false) =>
      transact(async () => {
        if (current.current.pending && !replace)
          throw new TicketError(
            "Còn tiến độ chưa gửi. Hãy đồng bộ trước khi đổi phiếu.",
            400,
          );
        const token = tokenOf(input);
        if (!token)
          throw new TicketError(
            "Mã không hợp lệ. Hãy quét QR hoặc dán liên kết phiếu cắt.",
            400,
          );
        const data = await receive(token);
        if (!data.placements?.length || idsOf(data).length !== data.n)
          throw new TicketError("Sơ đồ thiếu bộ. Hãy xin phiếu mới.", 422);
        await save({ ticket: token, sheet: data, pending: false });
        setExpired(false);
        setConflict(false);
        select(null);
        setDraftAt(null);
        feedback();
      }),
    [save, select, transact],
  );
  const sync = useCallback(
    (change?: Progress) =>
      transact(async () => {
        let next = current.current;
        if (change) {
          next = {
            ...next,
            sheet: { ...next.sheet, ...change },
            pending: !!next.ticket,
          };
          await save(next);
        }
        if (!next.ticket) return;
        if (next.sheet.expires * 1000 < Date.now())
          throw new TicketError("Phiếu đã hết hạn. Hãy quét mã mới.", 410);
        if (next.pending) {
          const result = await update(next.ticket, next.sheet);
          await save({
            ...next,
            pending: false,
            sheet: { ...next.sheet, ...result },
          });
          setConflict(false);
          feedback();
        } else await save({ ...next, sheet: await receive(next.ticket) });
      }),
    [save, transact],
  );
  const reset = () =>
    transact(async () => {
      await save(demo());
      setConflict(false);
      setExpired(false);
      select(null);
      setDraftAt(null);
    });
  useEffect(() => {
    let alive = true;
    void (async () => {
      const [cached, theme] = await Promise.all([
        restore().catch(() => null),
        readTheme().catch(() => null),
      ]);
      if (!alive) return;
      if (theme) setDark(theme === "dark");
      if (cached && keepSnapshot(cached)) {
        current.current = cached;
        setEntry(cached);
        if (cached.ticket && cached.sheet.expires * 1000 <= Date.now())
          setExpired(true);
      }
      const incoming =
        Platform.OS === "web" ? window.location.hash.slice(1) : "";
      if (incoming.startsWith("ticket=")) {
        const code = incoming.substring(7);
        if (cached?.pending && cached.ticket === code) await sync();
        else if (await open(code))
          window.history.replaceState(
            window.history.state,
            "",
            location.pathname,
          );
      } else if (cached?.ticket) void sync();
      if (alive) setReady(true);
    })();
    const sub = AppState.addEventListener("change", (s) => {
      if (s === "active" && current.current.pending) void sync();
    });
    const reduce =
      Platform.OS === "ios"
        ? AccessibilityInfo.addEventListener(
            "reduceTransparencyChanged",
            setReduced,
          )
        : null;
    if (Platform.OS === "ios")
      void AccessibilityInfo.isReduceTransparencyEnabled().then(setReduced);
    return () => {
      alive = false;
      sub.remove();
      reduce?.remove();
    };
  }, [open, sync]);
  useEffect(() => {
    if (!pending || conflict || expired) return;
    const timer = setInterval(() => {
      if (AppState.currentState === "active") void sync();
    }, 15000);
    return () => clearInterval(timer);
  }, [pending, conflict, expired, sync]);
  useEffect(() => {
    if (!ticket || expired) return;
    const timer = setTimeout(
      () => setExpired(true),
      Math.max(0, sheet.expires * 1000 - Date.now()),
    );
    return () => clearTimeout(timer);
  }, [ticket, sheet.expires, expired]);
  const blocked = busy || expired || conflict;
  return {
    sheet,
    ids,
    ready,
    selected,
    select,
    picked,
    centerAt,
    setCenterAt,
    draftAt,
    setDraftAt,
    busy,
    error,
    dark,
    toggle: () => {
      setDark(!dark);
      void saveTheme(!dark).catch(() => {});
    },
    c: dark ? palettes.dark : palettes.light,
    reduced,
    practice: !ticket,
    open,
    sync: () => sync(),
    pending,
    expired,
    conflict,
    reset,
    blocked,
    reload: () => open(ticket, true),
    mark: (id: number) => sync(nextProgress(sheet, id)),
    report: (issue: string, at: number | null) =>
      sync({
        completed: sheet.completed,
        revision: sheet.revision,
        issue: issue.trim(),
        issueAt: issue.trim() ? at : null,
      }),
  };
};
const Store = createContext<ReturnType<typeof useController> | null>(null);
export const useField = () => useContext(Store)!;
export function Provider({ children }: React.PropsWithChildren) {
  const state = useController();
  return <Store.Provider value={state}>{children}</Store.Provider>;
}
