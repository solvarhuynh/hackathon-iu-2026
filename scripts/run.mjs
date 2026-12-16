import { spawn, spawnSync } from "node:child_process";
import { existsSync, mkdirSync, renameSync, statSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { createServer } from "node:net";
process.chdir(fileURLToPath(new URL("../", import.meta.url)));
const args = process.argv.slice(2),
  action = args[0] || "--demo";
const py = ".venv/bin/python",
  exe = ".cache/nest";
const children = new Set();
function run(command, options) {
  const status = spawnSync(command, options, {
    stdio: "inherit",
  });
  if (status.error) throw status.error;
  if (status.status !== 0) process.exit(status.status || 1);
}
function serve(command, options) {
  // Forward one signal to each service even when the terminal signals the group.
  const child = spawn(command, options, { stdio: "inherit", detached: true });
  children.add(child);
  child.on("error", (e) => {
    console.error(e.message);
    stop(1);
  });
  child.on("exit", (code) => {
    children.delete(child);
    stop(code || 0);
  });
}
let exiting = false;
function stop(code) {
  if (exiting) return;
  exiting = true;
  process.exitCode = code;
  for (const child of children) child.kill("SIGINT");
  setTimeout(() => {
    for (const child of children) child.kill("SIGKILL");
  }, 4500).unref();
}
process.on("SIGTERM", () => stop(0));
process.on("SIGHUP", () => stop(0));
process.on("SIGINT", () => stop(0));
async function portFree(port) {
  await new Promise((ok, fail) => {
    const server = createServer();
    server.once("error", () =>
      fail(
        new Error(
          "Cổng " +
            port +
            " đang được sử dụng. Kiểm tra dịch vụ tại http://127.0.0.1:" +
            port,
        ),
      ),
    );
    server.listen(port, "127.0.0.1", () => server.close(ok));
  });
}
mkdirSync(".cache", { recursive: true });
// Data is needed by the library and the benchmarks, never by the offline CLI.
if (
  action !== "--solve" &&
  !existsSync("data/iu/train") &&
  process.env.SEAMNEST_SKIP_DATA !== "1"
) {
  run(process.execPath, ["scripts/data.mjs"]);
}
const setup = ["sync", "--inexact", "--frozen"];
if (action === "--train" || action === "--portfolio")
  setup.push("--group", "train");
if (action === "--test" || action === "--ui-test") setup.push("--group", "qa");
if (!existsSync(py) || action !== "--solve") run("uv", setup);
if (
  !existsSync(exe) ||
  ["engine/nest.cpp", "engine/compact.hpp"].some(
    (source) => statSync(exe).mtimeMs < statSync(source).mtimeMs,
  )
) {
  const tmp = exe + "-" + process.pid;
  run("c++", [
    "-std=c++17",
    "-O3",
    "-ffast-math",
    "-Wall",
    "-Wextra",
    "engine/nest.cpp",
    "-o",
    tmp,
  ]);
  renameSync(tmp, exe);
}
if (["--solve", "--train", "--evaluate", "--portfolio"].includes(action)) {
  run(py, [
    "-m",
    "engine." +
      {
        "--solve": "cli",
        "--train": "train",
        "--evaluate": "evaluate",
        "--portfolio": "portfolio",
      }[action],
    ...args.slice(1),
  ]);
} else {
  if (!existsSync("node_modules/.bin/vite"))
    run("npm", ["ci", "--no-audit", "--no-fund"]);
  if (action !== "--dev") run("npm", ["run", "build"]);
  if (action === "--test") {
    run(".venv/bin/ruff", ["check", "engine", "tests"]);
    run(py, ["-m", "pytest", "-q"]);
  } else if (action === "--ui-test") run(py, ["tests/browser.py"]);
  else {
    const port = Number(process.env.SEAMNEST_PORT || 8786);
    if (action === "--dev" && port !== 8786)
      throw Error("Chế độ dev dùng cổng 8786.");
    await portFree(port);
    if (action === "--dev") await portFree(5186);
    serve(py, [
      "-m",
      "uvicorn",
      "engine.api:app",
      "--host",
      "127.0.0.1",
      "--port",
      String(port),
      "--no-access-log",
    ]);
    if (action === "--dev") serve("node_modules/.bin/vite", ["web"]);
    const url = "http://127.0.0.1:" + (action === "--dev" ? 5186 : port);
    for (let i = 0; i < 150 && !exiting; i++) {
      try {
        const r = await fetch(url + "/api/info", {
          signal: AbortSignal.timeout(1000),
        });
        if (r.ok && (await r.json()).name === "SeamNest") {
          console.log(
            "\nSeamNest · ShipCODE    " + url + "    Ctrl+C để dừng\n",
          );
          break;
        }
      } catch {}
      await new Promise((r) => setTimeout(r, 200));
      if (i === 149) {
        console.error("SeamNest chưa sẵn sàng");
        stop(1);
      }
    }
  }
}
