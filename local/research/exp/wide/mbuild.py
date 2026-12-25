"""Compile engine copies on Modal, side by side, and fetch the static binaries into .cache/bin.
  modal-repo run local/research/exp/wide/mbuild.py --jobs "n3=engine;pb-f4=.cache/pbench/f4+.cache/pbench/bench.cpp"
NAME=DIR compiles DIR/nest.cpp. NAME=DIR+FILE compiles FILE with ENGINE set to the nest.cpp of DIR."""
import time
from pathlib import Path
import modal
app = modal.App("seamnest-build")
image = modal.Image.debian_slim(python_version="3.12").apt_install("g++")

@app.function(image=image, cpu=(1, 2), memory=2048, timeout=600, max_containers=20, scaledown_window=2)
def build(job):
    import subprocess
    name, files, main, flags = job
    d = Path(f"/tmp/{name}"); d.mkdir()
    for f, text in files.items(): (d / f).write_text(text)
    cmd = ["g++", "-std=c++17", "-O3", "-ffast-math", "-static", "-march=x86-64-v3", *flags, str(d / main), "-o", str(d / "out")]
    if main != "nest.cpp": cmd[1:1] = [f'-DENGINE="{d}/nest.cpp"', "-include", "cstring"]
    r = subprocess.run(cmd, capture_output=True, text=True)
    return name, r.returncode, r.stderr[-3000:], (d / "out").read_bytes() if not r.returncode else b""

@app.local_entrypoint()
def main(jobs: str, flags: str = ""):
    root = Path(__file__).resolve().parents[4]; todo = []
    for j in jobs.split(";"):
        name, src = j.split("=", 1); d, _, extra = src.partition("+")
        files = {p.name: p.read_text(encoding="utf-8") for p in (root / d).iterdir() if p.suffix in (".hpp", ".cpp")}; entry = "nest.cpp"
        if extra: entry = Path(extra).name; files[entry] = (root / extra).read_text(encoding="utf-8")
        todo.append((name, files, entry, flags.split()))
    t = time.time()
    for name, code, err, data in build.map(todo, order_outputs=False):
        if code: print("FAILED", name, err); continue
        (root / ".cache/bin" / name).write_bytes(data); print("built", name, len(data) >> 10, "KB", round(time.time() - t), "s", "warnings" if "warning" in err else "")
