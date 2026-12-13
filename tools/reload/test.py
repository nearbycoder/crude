"""Exercise real compiler edits on a copy of Studio, never on the checkout."""
from contextlib import contextmanager
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import select
import shutil
import subprocess
import tempfile
import time

from dev import HERE, CONTROLS, LIB, WINDOW, build, compiler, render, run

STUDIO = (HERE / "studio.oil").read_text()
TARGET = {"x86_64": "linux-x64", "aarch64": "linux-arm64"}[platform.machine()]


def line(process):
    assert select.select([process.stdout], [], [], 15)[0], "no reply from process"
    data = process.stdout.readline()
    assert data, process.poll()
    return data


@contextmanager
def running(command, stderr=None):
    with subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                          stderr=stderr, bufsize=0) as proc:
        try:
            yield proc
        finally:
            if proc.poll() is None:
                proc.terminate()


def edit(file, source):
    temporary = file.with_suffix(".new")
    temporary.write_text(source)
    temporary.replace(file)


def reply(proc, event, revision, command=None):
    if command:
        proc.stdin.write(command.encode() + b"\n")
    row = json.loads(line(proc))
    assert (row["event"], row["revision"]) == (event, revision), row
    return row


def controls(row):
    return {node["key"]: node for node in row["tree"]["children"]}


def headless(source):
    edit(source, STUDIO)
    with running([HERE / "dev.py", "--headless", source]) as proc:
        initial = reply(proc, "ready", 1)
        assert controls(initial)["volume"]["value"] == 25
        reply(proc, "input", 1, "right")
        before = reply(proc, "input", 1, "tap 180 190")
        rows = controls(before)
        assert rows["monitor"]["checked"] and rows["monitor"]["focused"]
        assert rows["volume"]["value"] == 30

        # Move a focused switch, relabel its neighbor, and require the
        # app-owned counter to have survived alongside the Crude nodes.
        begin = STUDIO.index("    slider")
        middle = STUDIO.index("    toggle")
        end = STUDIO.index('    slider("BALANCE"')
        swapped = (STUDIO[:begin] + STUDIO[middle:end].replace("key(1", "key(0") +
                   STUDIO[begin:middle].replace("key(0", "key(1") + STUDIO[end:])
        changed = swapped.replace("VOLUME", "GAIN").replace(
            "    switches();", '    ensure(dev_get(0) >= 2, "counter lost");\n    switches();')
        edit(source, changed)
        after = reply(proc, "reloaded", 2)
        rows = controls(after)
        assert rows["monitor"]["id"] == 0 and rows["monitor"]["checked"] and rows["monitor"]["focused"]
        assert rows["volume"]["label"] == "GAIN" and rows["volume"]["value"] == 30
        assert before["rgbSha256"] != after["rgbSha256"]

        for bad, message in [
            (changed + "\nfn unfinished(", "check failed"),
            (changed.replace('"balance"', '"volume"'), "duplicate control key"),
            (changed.replace('control_key(0, "monitor")', 'control_key(0, "new")')
                    .replace('"balance"', '"pan"').replace('"volume"', '"level"'), "no compatible control keys"),
            (changed.replace("{ 1 }", "{ 2 }"), "incompatible snapshot"),
            (changed.replace("496, 368", "496, 400"), "surface size"),
        ]:
            edit(source, bad)
            rejected = reply(proc, "rejected", 2)
            assert message in rejected["error"], rejected
            if message == "check failed":
                assert any(item["file"] == str(source) for item in rejected["diagnostics"])
            assert rejected["rgbSha256"] == after["rgbSha256"] and rejected["tree"] == after["tree"]
        # Interact with the old code while the broken file is still on disk.
        reply(proc, "input", 2, "tab")
        last = reply(proc, "input", 2, "right")
        assert controls(last)["volume"]["value"] == 35
        # A new keyboard increment must take effect without replaying
        # the old actions under the new rules.
        accelerated = STUDIO.replace('control_key(0, "volume");',
                                    'control_key(0, "volume");\n    slider_keyboard_step(0, 10);')
        edit(source, accelerated)
        fixed = reply(proc, "reloaded", 3)
        assert controls(fixed)["volume"]["focused"] and controls(fixed)["volume"]["value"] == 35
        assert controls(fixed)["monitor"]["checked"]
        assert reply(proc, "ignored", 3, "tap 1 1")["rgbSha256"] == fixed["rgbSha256"]
        assert controls(reply(proc, "input", 3, "right"))["volume"]["value"] == 45
        proc.stdin.write(b"quit\n")
        assert proc.wait(timeout=5) == 0
    print("Verified checked edits, state, reordering, rejection and recovery")


def worker_tests(oil, work):
    files = [LIB / f"{name}.oil" for name in CONTROLS] + [HERE / "studio.oil", HERE / "model.oil"]
    worker = work / "worker"
    build(oil, TARGET, files, worker)
    build(oil, TARGET, WINDOW, work / "window")
    initial = render(worker)
    changed = render(worker, initial, ["right"])
    assert changed == render(worker, changed)
    snapshot = changed.snapshot
    for invalid in (b"", snapshot[:-1], snapshot + b"!", b"\xff" * 65536,
                    b"\0" * 8 + snapshot[8:], snapshot[:264] + b"\0" * 8 + snapshot[272:]):
        failure = subprocess.run([worker, "resume"], input=invalid, capture_output=True, timeout=5)
        assert failure.returncode == 2 and not failure.stdout and b"snapshot" in failure.stderr
    if TARGET == "linux-x64" and os.environ.get("QEMU_AARCH64"):
        arm = work / "arm"
        build(oil, "linux-arm64", files, arm)
        actual = run([os.environ["QEMU_AARCH64"], arm, "resume", "right"], initial.snapshot)
        expected = run([worker, "resume", "right"], initial.snapshot)
        assert actual == expected
        print("Verified Linux ARM64 worker state, tree and pixels under QEMU")
    print(f"Verified {TARGET} --checked window build and snapshot validation")


def desktop(oil, work, source):
    server = os.environ.get("XVFB") or shutil.which("Xvfb")
    if not server:
        print("Set XVFB to run private X11 window readback checks")
        return
    peer = work / "peer"
    build(oil, TARGET, ["src/surface.oil", "src/png.oil", "src/x11.oil",
                        "tests/display.oil", "tests/live.oil"], peer)
    auth, cookie = work / "auth", os.urandom(16)
    auth.write_bytes(b"\xff\xff\0\0\0\0\0\x12MIT-MAGIC-COOKIE-1\0\x10" + cookie)
    data = cookie.hex().encode()
    edit(source, STUDIO)
    command = [server, "-displayfd", "1", "-screen", "0", "640x480x24",
               "-noreset", "-nolisten", "tcp", "-auth", auth]
    with (work / "xvfb.log").open("w+") as log, running(command, stderr=log) as xvfb:
        try:
            display = f"/tmp/.X11-unix/X{int(line(xvfb))}"
        except (AssertionError, ValueError):
            log.seek(0)
            print(log.read())
            raise

        def visible(row):
            deadline = time.monotonic() + 10
            while time.monotonic() < deadline:
                rgb = subprocess.run([peer, display, "rgb"], input=data, capture_output=True, timeout=5)
                if not rgb.returncode and sha256(rgb.stdout).hexdigest() == row["rgbSha256"]:
                    return
                time.sleep(0.025)
            raise AssertionError("window pixels did not match the reported frame")

        with running([HERE / "dev.py", "--window", display, "--cookie", source]) as proc:
            proc.stdin.write(data)
            visible(reply(proc, "ready", 1))
            run([peer, display, "tab"], data)
            focused = reply(proc, "input", 1)
            visible(focused)
            edit(source, STUDIO.replace("STUDIO", "LIVE"))
            changed = reply(proc, "reloaded", 2)
            assert controls(changed)["monitor"]["focused"]
            assert changed["rgbSha256"] != focused["rgbSha256"]
            visible(changed)
            edit(source, STUDIO + "\nfn incomplete(")
            visible(reply(proc, "rejected", 2))
            run([peer, display, "tab"], data)
            visible(reply(proc, "input", 2))
            run([peer, display, "quit"], data)
            assert proc.wait(timeout=5) == 0
    print("Verified native X11 input and readback before and after accepted and rejected edits")


with tempfile.TemporaryDirectory() as directory:
    work = Path(directory)
    oil = compiler(work, TARGET)
    worker_tests(oil, work)
    headless(work / "studio.oil")
    desktop(oil, work, work / "studio.oil")
