"""Run several lane searches (mode 40) beside the sequential schedule.

Every worker solves the same input for the next complete kit with another seed. The
first layout that passes the exact check in core.accept wins. No files, no network."""

import os
import subprocess
import tempfile
import time

LANES = 40
# Strip width of the drafts. The exact repair absorbs the rounding, and coarse strips
# give about twice as many drafts per second as 2 mm.
STEP = 4.0


def workers():
    """0 keeps the old schedule. 'auto' leaves half of the logical cores free."""
    value = os.getenv("SEAMNEST_LANES", "0")
    if value == "auto":
        try:
            cores = len(os.sched_getaffinity(0))
        except AttributeError:
            cores = os.cpu_count() or 1
        return max(1, min(8, cores // 2))
    return max(0, min(16, int(value)))


class LaneRace:
    def __init__(self, problem, gap, count, encode, decode, binary):
        self.p, self.gap, self.count = problem, gap, count
        self.encode, self.decode, self.binary = encode, decode, binary
        self.procs = []
        self.target = 0
        self.round = 0
        self.closed = 0
        self.until = 0

    def start(self, target, seconds):
        self.stop()
        self.target = target
        if (
            seconds < 3
            or target == self.closed
            or target * self.p.area > 0.955 * self.p.sheet
            or len(self.p.ps) < 2
            or any(self.p.r)
        ):
            return
        self.until = time.monotonic() + seconds
        for _ in range(self.count):
            if not self.launch():
                return

    def launch(self):
        """Add one worker for the current target. The round selects its planner, and a
        search that did not succeed in half of a long wait rarely does later on."""
        seconds = self.until - time.monotonic()
        if seconds < 3:
            return False
        if seconds > 60:
            seconds /= 2
        self.round += 1
        data, cap = self.encode(
            self.p, LANES, self.gap, STEP, (), self.round, seconds, (), self.target
        )
        if cap < self.target:
            return False
        # Files instead of pipes, a waiting child can never block on its output.
        source, sink = tempfile.TemporaryFile("w+"), tempfile.TemporaryFile("w+")
        source.write(data)
        source.seek(0)
        proc = subprocess.Popen(
            [str(self.binary)], stdin=source, stdout=sink, stderr=subprocess.DEVNULL
        )
        source.close()
        self.procs.append((proc, sink, time.monotonic()))
        return True

    def widen(self, seconds):
        """The sequential schedule is over. Give its core to one more worker."""
        self.count += 1
        if self.procs:
            self.until = time.monotonic() + seconds
            self.launch()

    def ready(self):
        return any(proc.poll() is not None for proc, _, _ in self.procs)

    def won(self):
        """A worker has a layout. Only then may the current pass be interrupted."""
        for proc, sink, _ in self.procs:
            if proc.poll() == 0:
                sink.seek(0)
                head = sink.read(24).split(None, 1)
                if head and int(head[0]):
                    return True
        return False

    def take(self):
        """Return (plan, meta) of a finished worker, or None. Drops failed workers."""
        for entry in list(self.procs):
            proc, sink, begin = entry
            if proc.poll() is None:
                continue
            self.procs.remove(entry)
            sink.seek(0)
            text = sink.read()
            sink.close()
            if proc.returncode or not text or not int(text.split(None, 1)[0]):
                # An immediate failure means the input has no lane plan at all.
                if time.monotonic() - begin < 1.5:
                    self.closed = self.target
                elif not proc.returncode:
                    self.launch()
                continue
            plan, meta = self.decode(self.p, text)
            meta["seconds"] = round(time.monotonic() - begin, 4)
            return plan, meta
        return None

    def active(self):
        return bool(self.procs)

    def stop(self):
        for proc, sink, _ in self.procs:
            if proc.poll() is None:
                proc.kill()
            proc.wait()
            sink.close()
        self.procs = []
