import { useEffect } from "react";
import { motion } from "motion/react";
import {
  LayoutDashboard,
  ChevronDown,
  X,
  Scissors,
  Layers3,
  ChartNoAxesColumn,
  BrainCircuit,
  History as HistoryIcon,
  FileCheck2,
  Sun,
  Moon,
} from "lucide-react";
import { useSidebarMotion } from "./useSidebarMotion";

export const pages = [
  ["Tổng quan", LayoutDashboard],
  ["Sơ đồ cắt", Scissors],
  ["Thư viện mẫu", Layers3],
  ["So sánh", ChartNoAxesColumn],
  ["Kiểm tra", FileCheck2],
  ["Mô hình AI", BrainCircuit],
  ["Lịch sử", HistoryIcon],
] as const;

export function Sidebar({
  page,
  go,
  dark,
  toggleTheme,
  menu,
  closeMenu,
}: {
  page: number;
  go: (index: number) => void;
  dark: boolean;
  toggleTheme: () => void;
  menu: boolean;
  closeMenu: () => void;
}) {
  const { ref, fold, toggle } = useSidebarMotion();
  useEffect(() => {
    if (menu)
      ref.current
        ?.querySelector<HTMLButtonElement>(".collapse")
        ?.focus({ preventScroll: true });
  }, [menu, ref]);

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
            layoutDependency={page}
            layout="position"
            layoutId="active"
            transition={{ type: "spring", duration: 0.36, bounce: 0 }}
          >
            <i className="nav-fill" />
          </motion.div>
        )}
        <Icon />
        <span>{text}</span>
      </button>
    );
  };
  return (
    <aside
      id="navigation"
      ref={ref}
      aria-label="Thanh bên"
      className={fold ? "side compact" : "side"}
      onPointerMove={(e) => {
        if (
          e.pointerType !== "mouse" ||
          menu ||
          e.currentTarget.hasAttribute("data-moving")
        )
          return;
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
      <div className="side-glass" aria-hidden="true" />
      <button
        className="icon collapse"
        title={menu ? "Đóng thanh bên" : fold ? "Mở rộng" : "Thu gọn"}
        aria-expanded={menu || !fold}
        aria-controls="sidebar-content"
        onClick={menu ? closeMenu : toggle}
      >
        {menu ? <X /> : <ChevronDown />}
      </button>
      <div className="side-content" id="sidebar-content">
        <button className="brand" aria-label="SeamNest" onClick={() => go(0)}>
          <img alt="ShipCODE" src="/shipcode.png" />
          <span>
            Seam<b>Nest</b>
          </span>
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
            onClick={toggleTheme}
            title="Đổi giao diện"
          >
            {dark ? <Moon /> : <Sun />}
            <span>Chế độ tối</span>
            <i className={dark ? "on" : ""} />
          </button>
        </div>
      </div>
    </aside>
  );
}
