import { spawn, spawnSync } from "node:child_process";
import { existsSync, mkdirSync, renameSync, statSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { createServer } from "node:net";
process.chdir(fileURLToPath(new URL("../", import.meta.url)));
const args = process.argv.slice(2),
  action = args[0] || "--demo";
// The CLI takes this start-up time off the 120 s limit, including a first build.
if (action === "--solve")
  process.env.SEAMNEST_STARTED = String(Date.now() / 1000 - process.uptime());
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
async function portFree(port, allowFallback = false) {
  return new Promise((ok, fail) => {
    const server = createServer();
    server.once("error", (error) => {
      if (allowFallback && error.code === "EADDRINUSE") {
        ok(portFree(0));
        return;
      }
      fail(
        new Error(
          "Cổng " +
            port +
            " đang được sử dụng. Kiểm tra dịch vụ tại http://127.0.0.1:" +
            port,
        ),
      );
    });
    server.listen(port, "127.0.0.1", () => {
      const available = server.address().port;
      server.close(() => ok(available));
    });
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
  [
    "engine/nest.cpp",
    "engine/compact.hpp",
    "engine/separate.hpp",
    "engine/ranked.hpp",
    "engine/relocate.hpp",
    "engine/columns.hpp",
    "engine/alns.hpp",
    "engine/weave.hpp",
    "engine/place.hpp",
    "engine/laneplan.hpp",
    "engine/ties.hpp",
    "engine/tune.hpp",
    "engine/patch.hpp",
    "engine/polish.hpp",
    "engine/bands.hpp",
    "engine/lanes.hpp",
  ].some((source) => statSync(exe).mtimeMs < statSync(source).mtimeMs)
) {
  const tmp = exe + "-" + process.pid;
  const flags = ["-std=c++17", "-O3", "-ffast-math", "-Wall", "-Wextra"];
  const files = ["engine/nest.cpp", "-o", tmp];
  // The solver runs on the machine that compiles it, so use all of its instructions.
  // Compilers without this option get the plain build.
  const native = spawnSync("c++", [...flags, "-march=native", ...files], {
    stdio: "ignore",
  });
  if (native.status !== 0) run("c++", [...flags, ...files]);
  renameSync(tmp, exe);
}
if (
  ["--mobile", "--bundle", "--sample"].includes(action) ||
  (action === "--demo" && existsSync("data/iu/train/set_000000.json"))
) {
  if (action !== "--sample" && !existsSync("mobile/node_modules/.bin/expo"))
    run("npm", ["ci", "--prefix", "mobile", "--no-audit", "--no-fund"]);
  if (
    existsSync("data/iu/train/set_000000.json") &&
    (!existsSync("mobile/assets/practice.json") ||
      [
        exe,
        "scripts/mobile_sample.py",
        "engine/core.py",
        "engine/geometry.py",
        "engine/predict.py",
        "models/policy.json",
        "data/iu/train/set_000000.json",
      ].some(
        (source) =>
          statSync(source).mtimeMs >
          statSync("mobile/assets/practice.json").mtimeMs,
      ))
  )
    run(py, ["-m", "scripts.mobile_sample"]);
  if (action === "--sample") process.exit(0);
  if (action === "--mobile") {
    run("npm", ["--prefix", "mobile", "run", "metro", "--", ...args.slice(1)]);
    process.exit(0);
  }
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
  if (
    action === "--bundle" ||
    (action === "--demo" && existsSync("mobile/assets/practice.json"))
  ) {
    run("npm", ["--prefix", "mobile", "run", "typecheck"]);
    run("npm", ["--prefix", "mobile", "test"]);
    run("npm", ["--prefix", "mobile", "run", "bundle"]);
    if (action === "--bundle") process.exit(0);
  }
  if (action === "--test") {
    run(".venv/bin/ruff", ["check", "engine", "tests", "deploy"]);
    run(py, ["-m", "pytest", "-q"]);
  } else {
    // Explicit research settings must keep their original schedules.
    if (
      !["COLUMNS", "RELOCATE", "RANK", "BIAXIAL", "EXTRA_BEAM", "SETTLE"].some(
        (flag) => process.env["SEAMNEST_" + flag] !== undefined,
      )
    )
      process.env.SEAMNEST_MIXED ??= "1";
    if (process.env.SEAMNEST_MIXED === "1") {
      process.env.SEAMNEST_SPAN ??= "1";
      process.env.SEAMNEST_ALNS ??= "1";
      process.env.SEAMNEST_ADAPTIVE ??= "1";
      process.env.SEAMNEST_GRID_RETRY ??= "1";
      process.env.SEAMNEST_SPRINT ??= "1";
      process.env.SEAMNEST_LANES ??= "auto";
    }
    if (action === "--ui-test") {
      run(py, ["tests/browser.py"]);
      process.exit(0);
    }
    const preferred = Number(process.env.SEAMNEST_PORT || 8786);
    if (action === "--dev" && preferred !== 8786)
      throw Error("Chế độ dev dùng cổng 8786.");
    const port = await portFree(
      preferred,
      action === "--demo" && !process.env.SEAMNEST_PORT,
    );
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
