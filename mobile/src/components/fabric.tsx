import React, { useMemo } from "react";
import Svg, { Path } from "react-native-svg";
import type { Sheet, XY } from "@/lib/model";

const colors = [
  "#ff8b38",
  "#e66a42",
  "#f8bd77",
  "#f6debd",
  "#90babb",
  "#c5b4e5",
  "#e59c96",
  "#91abca",
  "#fbd695",
  "#a5c393",
];
export const shade = (k: number) => colors[k % colors.length];

export function Fabric({
  sheet,
  vertical = false,
  selected = null,
  picked = null,
  all = false,
}: {
  sheet: Sheet;
  vertical?: boolean;
  selected?: number | null;
  picked?: number | null;
  all?: boolean;
}) {
  const { L, W, placements, radii } = sheet;
  const paths = useMemo(() => {
    const groups = new Map<
      string,
      { color: string; path: string; focus: boolean }
    >();
    const ids = Array.from(new Set(placements.map((p) => p.piece_id))).sort();
    const map = ([x, y]: XY) => (vertical ? [y, x] : [x, W - y]);
    const pt = (point: XY) =>
      map(point)
        .map((v) => +v.toFixed(3))
        .join(" ");
    const complete = new Set(sheet.completed);
    for (const [index, p] of placements.entries()) {
      const focus = selected === null || p.set_id === selected;
      const color =
        index === picked
          ? "#ff5260"
          : !all && complete.has(p.set_id)
            ? "#64d6ad"
            : shade(ids.indexOf(p.piece_id));
      const key = color + focus;
      let group = groups.get(key);
      if (!group) {
        group = { color, focus, path: "" };
        groups.set(key, group);
      }
      if (p.center) {
        const [x, y] = map(p.center),
          r = radii[p.piece_id];
        group.path +=
          "M" +
          (x - r) +
          " " +
          y +
          "a" +
          r +
          " " +
          r +
          " 0 1 0 " +
          2 * r +
          " 0a" +
          r +
          " " +
          r +
          " 0 1 0 " +
          -2 * r +
          " 0Z";
      } else group.path += "M" + p.vertices!.map(pt).join("L") + "Z";
    }
    return Array.from(groups.values());
  }, [placements, vertical, W, radii, sheet.completed, selected, picked, all]);
  return (
    <Svg
      width="100%"
      height="100%"
      viewBox={`0 0 ${vertical ? W : L} ${vertical ? L : W}`}
    >
      {paths.map((v, i) => (
        <Path
          d={v.path}
          key={i}
          fill={v.color}
          opacity={v.focus ? 1 : 0.16}
          stroke="#101012"
          strokeWidth={Math.min(W, L) * (all ? 0.006 : 0.002)}
          strokeLinejoin="round"
        />
      ))}
    </Svg>
  );
}
