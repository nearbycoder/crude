"""Exercise a temporary Cadence bundle in a logged-in macOS session."""
import ctypes
import json
import selectors
import statistics
import subprocess
import sys
import time

binary = sys.argv[1]
smoke = subprocess.run([binary, "--self-test"], stdout=subprocess.PIPE, text=True, timeout=30)
print(smoke.stdout, flush=True)
smoke.check_returncode()
assert "Cadence passed" in smoke.stdout

# rusage_info_v4 in the Darwin SDK's sys/resource.h. The leading UUID
# takes two words. Lifetime peak includes transient allocations between samples.
lib = ctypes.CDLL("/usr/lib/libproc.dylib", use_errno=True)
clock = (ctypes.c_uint32 * 2)()
assert ctypes.CDLL("/usr/lib/libSystem.B.dylib").mach_timebase_info(clock) == 0
seconds_per_tick = clock[0] / clock[1] / 1e9


def sample(pid):
    words = (ctypes.c_uint64 * 128)()
    if lib.proc_pid_rusage(pid, 4, ctypes.byref(words)):
        raise OSError(ctypes.get_errno(), "proc_pid_rusage")
    return (time.monotonic(), (words[2] + words[3]) * seconds_per_tick,
            words[9] / 2**20, words[8] / 2**20, words[30] / 2**20)


def report(phase, samples):
    elapsed = samples[-1][0] - samples[0][0]
    cpu = samples[-1][1] - samples[0][1]
    assert elapsed > 0 and all(row[2] > 0 and row[3] > 0 for row in samples)
    row = dict(phase=phase, seconds=round(elapsed, 2), cpu_percent=round(100 * cpu / elapsed, 2),
               physical_mib=round(statistics.median(s[2] for s in samples), 2),
               rss_mib=round(statistics.median(s[3] for s in samples), 2),
               sampled_peak_mib=round(max(s[2] for s in samples), 2))
    print(json.dumps(row), flush=True)


def profile(process):
    events = selectors.DefaultSelector()
    events.register(process.stdout, selectors.EVENT_READ)
    deadline = time.monotonic() + 90
    for marker in ("idle", "active", "cycle", "settled", "Cadence passed"):
        samples = []
        while not events.select(0.1):
            assert time.monotonic() < deadline, "Cadence profile timed out"
            samples.append(sample(process.pid))
        line = process.stdout.readline().decode().strip()
        assert line == marker, (marker, line, process.poll())
        if marker != "idle":
            report(phase, samples)
        if marker == "settled":
            baseline = samples[-1][2]
        if marker == "Cadence passed":
            print("180 scene changes, settled footprint delta (MiB)",
                  round(samples[-1][2] - baseline, 2))
            print("Lifetime peak physical footprint (MiB)", round(samples[-1][4], 2))
            assert samples[-1][4] >= max(row[2] for row in samples)
        phase = marker
    assert process.wait(timeout=10) == 0


with subprocess.Popen([binary, "--profile"], stdout=subprocess.PIPE, bufsize=0) as app:
    try:
        profile(app)
    finally:
        if app.poll() is None:
            app.kill()
