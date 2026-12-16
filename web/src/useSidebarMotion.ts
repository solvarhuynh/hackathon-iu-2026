import { useCallback, useEffect, useRef, useState } from "react";
import { flushSync } from "react-dom";

// The same FLIP sequence as AWS TTS. Each row of the dashboard has its own
// rectangle because changing the available width also changes the SVG height.
const targets = [
  ".side-glass",
  ".brand",
  ".collapse",
  ".side nav",
  ".nav-fill",
  ".side-end",
  "main > :not(.content)",
  "main > .content > *",
  ".mainboard :is(.board-frame, .timeline, .board-tools, .title, .legend, .board-foot, .selected)",
].join(", ");

function measure(node: HTMLElement) {
  const rect = node.getBoundingClientRect();
  const [rx, ry = rx] = getComputedStyle(node)
    .borderTopLeftRadius.split(" ")
    .map(parseFloat);
  return {
    node,
    rect,
    rx: (rx * rect.width) / node.offsetWidth,
    ry: (ry * rect.height) / node.offsetHeight,
  };
}

export function useSidebarMotion() {
  // Local state keeps the SVG and its thousands of vertices out of this render.
  const [fold, setFold] = useState(false);
  const ref = useRef<HTMLElement>(null);
  const running = useRef<Animation[]>([]);
  const stop = useCallback(() => {
    for (const animation of running.current) animation.cancel();
    running.current = [];
    ref.current?.removeAttribute("data-moving");
  }, []);

  useEffect(() => {
    const preference = matchMedia("(prefers-reduced-motion: reduce)");
    preference.addEventListener("change", stop);
    window.addEventListener("resize", stop);
    return () => {
      preference.removeEventListener("change", stop);
      window.removeEventListener("resize", stop);
      stop();
    };
  }, [stop]);

  function toggle() {
    const side = ref.current;
    const shell = side?.parentElement;
    const flip = () => setFold((value) => !value);
    if (
      !side ||
      !shell ||
      !side.animate ||
      matchMedia("(prefers-reduced-motion: reduce)").matches
    ) {
      stop();
      flip();
      return;
    }

    // Read the presentation state before cancelling an interrupted transition.
    const before = Array.from(
      shell.querySelectorAll<HTMLElement>(targets),
      measure,
    );
    stop();
    side.setAttribute("data-moving", "");
    side
      .querySelectorAll<HTMLElement>(".navitem")
      .forEach((item) => item.style.removeProperty("--dock"));
    flushSync(flip);
    const style = getComputedStyle(shell);
    const options = {
      duration: parseFloat(style.getPropertyValue("--sidebar-ms")),
      easing: style.getPropertyValue("--ease").trim(),
      fill: "both",
    } as const;
    // Batch measurements before applying any transforms, especially to the
    // selection inside the moving nav. It inherits the nav's translation.
    const after = before.map(({ node }) => node.getBoundingClientRect());
    const board = before.findIndex(({ node }) =>
      node.classList.contains("mainboard"),
    );
    const animations: Animation[] = [];
    for (const [i, { node, rect, rx, ry }] of before.entries()) {
      const end = after[i];
      if (!end.width || !end.height || !rect.width || !rect.height) continue;
      const pill = node.classList.contains("nav-fill");
      const surface = node.classList.contains("side-glass");
      const resize = surface || pill || !side.contains(node);
      let sx = resize ? rect.width / end.width : 1;
      let sy = resize ? rect.height / end.height : 1;
      let dx = pill ? 0 : rect.left - end.left;
      let dy = pill ? 0 : rect.top - end.top;
      // The fabric scales in both axes, but its controls have fixed heights.
      // Compensate for the card transform in its children's local space.
      if (board >= 0 && i > board && before[board].node.contains(node)) {
        const from = before[board].rect,
          to = after[board];
        const x = to.width / from.width,
          y = to.height / from.height;
        dx = (rect.left - from.left) * x - (end.left - to.left);
        dy = (rect.top - from.top) * y - (end.top - to.top);
        sx *= x;
        sy *= y;
      }
      if (!dx && !dy && sx === 1 && sy === 1) continue;
      const first: Keyframe = {
        transform: `translate(${dx}px, ${dy}px) scale(${sx}, ${sy})`,
      };
      const last: Keyframe = { transform: "none" };
      if (surface || pill) {
        first.borderRadius = `${rx / sx}px / ${ry / sy}px`;
        last.borderRadius = getComputedStyle(node).borderRadius;
      }
      animations.push(node.animate([first, last], options));
    }
    running.current = animations;
    void Promise.allSettled(animations.map((a) => a.finished)).then(() => {
      if (running.current === animations) stop();
    });
  }
  return { ref, fold, toggle };
}
