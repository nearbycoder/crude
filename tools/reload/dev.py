#!/usr/bin/env python3
"""Watch a keyed Crude app and present each complete Oil frame."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import select
import subprocess
import sys
import tempfile
from typing import NamedTuple


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
LIB = ROOT / "src"
CONTROLS = ("surface", "text", "png", "ui", "widgets", "list", "slider", "state")
WINDOW = [LIB / name for name in ("surface.oil", "ui.oil", "x11.oil")] + [HERE / "window.oil"]


def run(command, data=b"", timeout=10, cwd=None):
    result = subprocess.run(command, input=data, capture_output=True, timeout=timeout, cwd=cwd)
    if result.returncode:
        message = (result.stderr or result.stdout).decode(errors="replace").strip()
        raise ValueError(message or f"worker exited with status {result.returncode}")
    return result.stdout


def compiler(work, target):
    # tests/verify.sh can already be running from an extracted Oil revision.
    home = Path(os.environ.get("OIL_HOME", ROOT.parent / "oil")).resolve()
    if (home / "oil.lock").is_file() and not (home / ".git").exists():
        run(["sha256sum", "--quiet", "--check", "SHA256SUMS"], cwd=home / "bootstrap")
    else:
        home = work / "oil"
        run([ROOT / "tools/oil-snapshot.sh", home], timeout=60)
    pin = (home / "oil.lock").read_text().strip()
    print(f"Oil {pin} {target} --checked", file=sys.stderr)
    return home / "bootstrap/seeds" / f"oil-{target}"


def build(oil, target, sources, output):
    run([oil, "check", "--json", "--all", "--checked", *sources])
    run([oil, "build", "--checked", *sources, "-o", output, "--target", target])


def diagnostics(error, copies, sources):
    # Point compiler diagnostics at the files open in the editor.
    try:
        items = json.loads(str(error))["diagnostics"]
    except (ValueError, TypeError, KeyError):
        raise error
    names = dict(zip(map(str, copies), map(str, sources)))
    for item in items:
        if item.get("file") in names:
            item["file"] = names[item["file"]]
    return items


class Frame(NamedTuple):
    width: int
    height: int
    snapshot: bytes
    tree: dict
    pixels: bytes


def render(worker, previous=None, event=()):
    # Oil owns the schema, input handling, serialization and rendering.
    snapshot = previous.snapshot if previous else b""
    response = run([worker, "resume" if previous else "start", *event], snapshot, timeout=3)
    header, tree, body = response.split(b"\n", 2)
    width, height, size = map(int, header.split())
    if not (0 < width <= 1280 and 0 < height <= 960 and 0 < size <= 65536
            and len(body) == size + 3 * width * height):
        raise ValueError("invalid frame")
    if previous and (width, height) != (previous.width, previous.height):
        raise ValueError("restart to change the surface size")
    return Frame(width, height, body[:size], json.loads(tree), body[size:])


class Watch:
    def __init__(self, oil, target, work, app):
        self.oil, self.target, self.work = oil, target, work
        self.sources = [LIB / f"{name}.oil" for name in CONTROLS] + app + [HERE / "model.oil"]
        self.worker = work / "live"
        self.last = self.frame = None
        self.revision = 0

    def report(self, event, **fields):
        if self.frame:
            fields.update(tree=self.frame.tree, rgbSha256=hashlib.sha256(self.frame.pixels).hexdigest())
        print(json.dumps(dict(event=event, revision=self.revision, **fields)), flush=True)

    def poll(self):
        try:
            inputs = tuple(path.read_bytes() for path in self.sources)
        except OSError as error:
            if str(error) != self.last:
                self.last = str(error)
                self.report("rejected", error=self.last)
            return
        if inputs == self.last:
            return
        self.last = inputs
        try:
            with tempfile.TemporaryDirectory(dir=self.work) as directory:
                # Check and build exactly the same bytes, even during a second save.
                paths = []
                for i, (source, data) in enumerate(zip(self.sources, inputs)):
                    path = Path(directory) / f"{i}-{source.name}"
                    path.write_bytes(data)
                    paths.append(path)
                candidate = Path(directory) / "candidate"
                try:
                    build(self.oil, self.target, paths, candidate)
                except ValueError as error:
                    items = diagnostics(error, paths, self.sources)
                    self.report("rejected", error="check failed", diagnostics=items)
                    return
                frame = render(candidate, self.frame)
                if inputs != tuple(path.read_bytes() for path in self.sources):
                    return  # A newer save arrived during the build.
                # Never replace the current executable or snapshot on a failure.
                candidate.replace(self.worker)
                self.frame = frame
                self.revision += 1
                self.report("ready" if self.revision == 1 else "reloaded")
        except (ValueError, OSError, subprocess.TimeoutExpired) as error:
            self.report("rejected", error=str(error))

    def step(self, command):
        if command:
            try:
                self.frame = render(self.worker, self.frame, command.split())
                self.report("input")
            except (ValueError, OSError, subprocess.TimeoutExpired) as error:
                self.report("ignored", error=str(error))
        self.poll()


def headless(watch):
    pending = b""
    while True:
        if not select.select([sys.stdin], [], [], 0.06)[0]:
            watch.poll()
            continue
        chunk = os.read(sys.stdin.fileno(), 4096)
        *lines, pending = (pending + (chunk or b"\n")).split(b"\n")
        for line in lines:
            if line.strip() == b"quit":
                return
            watch.step(line.decode().strip())
        if not chunk:
            return


def window(watch, socket_path, cookie):
    host = watch.work / "window"
    build(watch.oil, watch.target, WINDOW, host)
    command = [host, socket_path, str(watch.frame.width), str(watch.frame.height)]
    auth = b""
    if cookie:
        command.append("--cookie")
        auth = sys.stdin.buffer.read(32)
        if len(auth) != 32:
            raise ValueError("expected 32 hexadecimal cookie digits")
    with subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE) as process:
        try:
            process.stdin.write(auth + watch.frame.pixels)
            process.stdin.flush()
            for line in process.stdout:
                before = watch.frame
                watch.step(line.decode().strip())
                process.stdin.write(b"\0" if watch.frame is before else b"\1" + watch.frame.pixels)
                process.stdin.flush()
            if process.wait():
                raise ValueError("window failed")
        finally:
            if process.poll() is None:
                process.terminate()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--headless", action="store_true", help="read one input per line from stdin")
    mode.add_argument("--window", metavar="SOCKET", help="use a local X11 display")
    parser.add_argument("--cookie", action="store_true", help="read a 32-digit X11 cookie from stdin")
    parser.add_argument("app", type=Path, nargs="+", help="ordered application sources")
    args = parser.parse_args()
    if args.cookie and args.headless:
        parser.error("--cookie requires --window")
    target = {"x86_64": "linux-x64", "aarch64": "linux-arm64"}.get(platform.machine())
    if not target or sys.platform != "linux":
        parser.error("requires Linux x64 or ARM64")
    with tempfile.TemporaryDirectory() as directory:
        work = Path(directory)
        oil = compiler(work, target)
        watch = Watch(oil, target, work, args.app)
        watch.poll()
        if not watch.frame:
            return 1
        if args.headless:
            headless(watch)
        else:
            window(watch, args.window, args.cookie)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        sys.exit(130)
    except (ValueError, OSError, subprocess.TimeoutExpired) as error:
        sys.exit(str(error))
