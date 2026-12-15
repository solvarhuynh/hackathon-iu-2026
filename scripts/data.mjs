import { execFileSync } from "node:child_process";
import { createHash } from "node:crypto";
import {
  existsSync,
  mkdirSync,
  mkdtempSync,
  readdirSync,
  readFileSync,
  renameSync,
  rmSync,
} from "node:fs";
import { join } from "node:path";
import { fileURLToPath } from "node:url";

const source = "https://github.com/miqua2308/ITHackathon.git";
const version = "74dc598ba24ae50e4b483cc6d452a932927db66c";
const checksum =
  "0c81046777815aed9b60a37417221b0f772cf3b7685ce716ca29915153e64752";
const data = fileURLToPath(new URL("../data/", import.meta.url));
const destination = join(data, "iu");

function verify(folder) {
  const train = join(folder, "train");
  const names = existsSync(train)
    ? readdirSync(train)
        .filter((f) => f.endsWith(".json"))
        .sort()
    : [];
  const hash = createHash("sha256");
  for (const f of names) hash.update(readFileSync(join(train, f)));
  if (
    names.length !== 1000 ||
    names.some((f, i) => f !== "set_" + String(i).padStart(6, "0") + ".json") ||
    hash.digest("hex") !== checksum
  ) {
    throw Error(
      "Dữ liệu IU khác phiên bản chuẩn. Hãy sao lưu và di chuyển thư mục data/iu trước khi tải lại.",
    );
  }
  console.log("Đã xác minh 1.000 mẫu IU · " + version.slice(0, 7));
}

function install() {
  mkdirSync(data, { recursive: true });
  if (existsSync(destination)) return verify(destination);
  const tmp = mkdtempSync(join(data, ".download-"));
  try {
    const git = (...args) =>
      execFileSync("git", ["-c", "core.autocrlf=false", ...args], {
        cwd: tmp,
        stdio: "inherit",
      });
    git("init", "-q");
    git("fetch", "-q", "--depth=1", source, version);
    git("checkout", "-q", "FETCH_HEAD", "--", "train", "README.md");
    verify(tmp);
    const ready = join(tmp, "iu");
    mkdirSync(ready);
    for (const name of ["train", "README.md"])
      renameSync(join(tmp, name), join(ready, name));
    renameSync(ready, destination);
  } finally {
    rmSync(tmp, { recursive: true, force: true });
  }
}

try {
  install();
} catch (error) {
  console.error(error.message);
  console.error(
    "Chạy npm run data để thử lại. Dùng SEAMNEST_SKIP_DATA=1 npm run demo để mở tệp riêng.",
  );
  process.exitCode = 1;
}
