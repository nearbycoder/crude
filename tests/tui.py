"""Replay the same physical input in headless mode and a real controlling tty."""
import contextlib
import errno
import faulthandler
import fcntl
import json
import os
from pathlib import Path
import select
import signal
import statistics
import struct
import subprocess
import sys
import termios
import time

ESC = b"\x1b"
CTRL_L = b"\x0c"
ENTER = ESC + b"[?1049h"
LEAVE = ESC + b"[?1049l"
FRAME = ESC + b"[?2026l"
MOUSE = ESC + b"[?1002h" + ESC + b"[?1006h"
START = ESC + b"[200~"
END = ESC + b"[201~"
SELECT = b"\t\x1b[C"
DRAG = b"\x1b[<0;13;6M\x1b[<32;50;6M"
DROP = b"\x1b[<0;50;6m"


def replay(run, data=b"", mode="--tree", *args, status=0):
    result = subprocess.run([run, mode, *args], input=data, capture_output=True, timeout=10)
    assert result.returncode == status, (mode, args, result.stderr)
    return result.stdout


def replay_tests(run, counter, gallery):
    def tree(data=b"", *args):
        result = json.loads(replay(run, data, "--tree", *args))
        return {node["key"]: node for node in result["children"]}

    def level(data):
        return tree(data)["volume"]["range"][0]

    original = tree()
    assert level(SELECT) == 30 and "focused" in tree(SELECT)["volume"]["states"]
    assert "focused" in tree(b"\x1b[Z")["reset"]["states"]
    assert level(b"/VOL\r43\r") == 45
    assert level(b"\x10volume\r45\x1b[D0\x1b[3~\r") == 40
    assert level(b"v1000\r") == 25 and level(b"v101\r\x1560\r") == 60
    assert level(b"v" + START + b"75" + END + b"\r") == 75
    assert tree(START + b"mqv100\r" + END) == original
    assert tree(ESC + b"qm") == tree(b"m")  # Alt-Q is not Quit
    assert tree(b"\x1b[<0;3;4M\x1b[<0;3;4m") == tree(b" ")
    assert tree(b"\x1b[<0;3;4M\x1b[<0;3;8m") == original
    assert tree(DRAG + ESC) == tree(DRAG + ESC + b"[O" + DROP) == original
    assert level(DRAG + DROP) == 100 and level(b"\x1b[<65;20;6M") == 20
    assert tree(b"m" + DRAG + DROP + b"/vol\r99\r", "--deny") == original
    assert level(b"z" * 4094 + SELECT) == 30  # CSI split between 4096-byte reads
    assert tree(b"/vol\x1b[B\r") == original
    assert b"No matching commands" in replay(run, b"/zzz", "--text")
    assert b"Enter a number" in replay(run, b"v101\r", "--text")
    assert b"Shortcuts" in replay(run, b"?", "--text", "36", "13")
    assert b"fn level" in replay(run, b"\x1b[6~" * 2, "--text", "60", "22")
    assert b"\x1b[0;95mfn" in replay(run, b"", "--ansi")
    for w, h in [(1, 1), (35, 13), (36, 13), (42, 19), (79, 20), (80, 24), (400, 150)]:
        for data in (b"", b"/", b"v54"):
            plain = replay(run, data, "--text", str(w), str(h))
            rows = plain.decode().splitlines()
            assert len(rows) == h and all(len(line) == w for line in rows)
            assert ESC not in plain
    for bad in [("401", "30"), ("1", "0"), ("x", "1"), ("80",)]:
        assert not replay(run, b"", "--text", *bad, status=2)
    assert not replay(run, mode="--stream", status=2)
    assert not replay(run, mode="--fps=0", status=2)
    assert not replay(run, mode="--fps=241", status=2)
    before = replay(run, b"a", "--text", "--at", "0")
    after = replay(run, b"a", "--text", "--at", "357")
    scope = replay(run, b"fa", "--text", "--at", "357")
    assert b"SCOPE" in scope and scope != replay(run, b"fa", "--text", "--at", "75")
    assert b"SPECTRUM" in replay(run, b"f" + ESC, "--text")
    assert level(b"f\x1b[<0;13;21M\x1b[<0;72;21m") == 100
    assert before != after == replay(run, b"a", "--text", "--at", "357")
    assert replay(run, b"a") == replay(run, b"a", "--tree", "--at", "357")
    for w, h in [(80, 24), (120, 40), (400, 150)]:
        report = json.loads(replay(run, b"", "--bench", "240", str(w), str(h)))
        print("Renderer", report)
        assert report["changedFrames"] == report["frames"] == 240
        assert 0 < report["paintNs"] + report["encodeNs"] <= report["elapsedNs"]
        assert report["bytes"] > 240
    click = b"\x1b[<0;3;3M\x1b[<0;3;3m"
    assert json.loads(replay(counter, b" \r" + click))["count"] == 3
    assert json.loads(replay(counter, click, "--tree", "--deny"))["count"] == 0
    if gallery:
        for data, keys in [(b"", []), (SELECT, ["tab", "right"]),
                           (b" \t\x1b[F", ["press", "tab", "end"])]:
            native = subprocess.check_output([gallery, "tree", "semantics", *keys])
            assert json.loads(native) == json.loads(replay(run, data))
    print("Verified replay, access denial, Studio state, layout, prompts and keyboard/mouse actions")


def controlling_tty():
    os.setsid()
    fcntl.ioctl(1, termios.TIOCSCTTY, 0)
    os.tcsetpgrp(1, os.getpgrp())


class Terminal:
    def __init__(self, master, slave):
        self.master, self.slave = master, slave
        self.pending = b""

    def resize(self, cols, rows):
        fcntl.ioctl(self.master, termios.TIOCSWINSZ, struct.pack("HHHH", rows, cols, 0, 0))

    def send(self, data):
        assert os.write(self.master, data) == len(data)

    def expect(self, marker, seconds=6):
        deadline = time.monotonic() + seconds
        while marker not in self.pending:
            remaining = deadline - time.monotonic()
            if remaining <= 0 or not select.select([self.master], [], [], remaining)[0]:
                raise AssertionError((marker[:90], self.pending[:160], self.pending[-140:], self.process.poll()))
            chunk = os.read(self.master, 65536)
            assert chunk, self.process.poll()
            self.pending += chunk
        before, self.pending = self.pending.split(marker, 1)
        return before

    def finish(self, key=b"q", status=0):
        if key:
            self.send(key)
        data = self.expect(LEAVE)
        tail = data[-380:]
        assert ESC + b"[?25h" in data and ESC + b"[?2004l" in data
        # Darwin drains pending output when revoking a session's tty.
        # Continue reading through EOF, including supervisor diagnostics.
        end = time.monotonic() + 6
        while time.monotonic() < end:
            if not select.select([self.master], [], [], 0.1)[0]:
                if self.process.poll() is not None:
                    break
                continue
            try:
                data = os.read(self.master, 65536)
            except OSError as error:
                if error.errno != errno.EIO:
                    raise
                break
            if not data:
                break
            self.pending += data
        actual = self.process.wait(timeout=2)
        assert actual == status, (actual, status, tail, self.pending[-800:])


@contextlib.contextmanager
def terminal(command, *, stream=False, env=None):
    print("Testing tty", Path(str(command[0])).name, [x for x in command if x.startswith("--")], flush=True)
    term = Terminal(*os.openpty())
    term.resize(80, 24)
    variables = dict(os.environ, TERM="xterm-256color", LANG="en_US.UTF-8")
    for key in ("LC_CTYPE", "LC_ALL", "SSH_CONNECTION", "SSH_TTY", "NO_COLOR"):
        variables.pop(key, None)
    variables.update(env or {})
    try:
        # Keep a session leader alive through the restoration check. On
        # Darwin closing the controlling process revokes the slave device.
        session = [sys.executable, __file__, "--session", *command]
        term.process = subprocess.Popen(session, stdin=subprocess.PIPE if stream else term.slave,
                                        stdout=term.slave, stderr=term.slave, env=variables)
        os.close(term.slave)
        term.slave = None
        try:
            yield term
        finally:
            if term.process.poll() is None:
                # A failed assertion can leave an app blocked on a full PTY.
                # Never wait indefinitely for the session leader to drain it.
                with contextlib.suppress(ProcessLookupError, PermissionError):
                    os.killpg(term.process.pid, signal.SIGKILL)
                with contextlib.suppress(subprocess.TimeoutExpired):
                    term.process.wait(timeout=2)
    finally:
        if term.slave is not None:
            os.close(term.slave)
        os.close(term.master)


def interactive(term, run, remote=False):
    term.expect(ENTER)
    initial = replay(run, mode="--ansi")
    assert MOUSE in term.expect(initial + FRAME)
    assert not term.pending and not select.select([term.master], [], [], 0.2)[0], "idle traffic"
    term.send(b"\t" + ESC)
    if remote:
        time.sleep(0.16)  # longer than the normal local Escape timeout
    term.send(b"[C")
    change = term.expect(b"\x1b[0;93m30")
    assert len(change) < len(initial) and ESC + b"[2J" not in change
    term.send(DRAG + DROP + CTRL_L)
    term.expect(replay(run, DRAG + DROP, "--ansi"))
    term.send(b"/vol\r" + START + b"43" + END + b"\r" + CTRL_L)
    term.expect(replay(run, b"v43\r", "--ansi"))
    term.send(DRAG)
    term.expect(b"100")
    term.resize(65, 22)
    term.expect(replay(run, b"v43\r", "--ansi", "65", "22"))
    term.send(DROP + b"/zz")
    term.expect(b"No matching commands")
    term.send(ESC)
    term.expect(b"Volume")
    term.resize(20, 6)
    term.expect(b"Resize to")
    term.resize(80, 24)
    term.expect(replay(run, b"v43\r", "--ansi"))
    term.send(b"s")
    term.expect(b"STREAMING")
    time.sleep(0.2)
    term.send(CTRL_L)
    term.expect(b"Sound check")
    term.finish()


def measure_frames(term, transport, count=288):
    term.expect(ENTER)
    term.expect(FRAME)
    # Discard startup and a few warm-up frames. Time complete encoded
    # updates received locally, including any transport and buffering.
    for _ in range(6):
        term.expect(FRAME)
    last = time.monotonic_ns()
    samples, received = [], 0
    stop = time.monotonic() + 15
    for _ in range(count):
        assert time.monotonic() < stop, "animation stalled"
        data = term.expect(FRAME, seconds=2)
        now = time.monotonic_ns()
        samples.append((now - last) / 1e6)
        last = now
        received += len(data) + len(FRAME)
        assert data.startswith(ESC + b"[?2026h") and ESC + b"[2J" not in data
    fps = 1000 / statistics.mean(samples)
    print(f"{transport}: {fps:.2f} frames/s over {count} updates, "
          f"{received / count:.1f} bytes/frame, "
          f"p95 gap {sorted(samples)[int(count * 0.95)]:.2f} ms, worst {max(samples):.2f} ms", flush=True)
    term.send(b"f")
    term.expect(b"SCOPE")
    term.expect(FRAME)
    for _ in range(8):
        assert ESC + b"[2J" not in term.expect(FRAME)
    term.send(b"v")
    term.expect(b"Set volume")
    term.send(b"48\r")
    term.expect(b"50%")
    term.finish()
    assert fps >= float(os.environ.get("TUI_MIN_FPS", "0")), fps


def live_tests(run):
    with terminal([run]) as term:
        measure_frames(term, "local PTY")
    with terminal([run, "--fps=60"]) as term:
        term.expect(ENTER)
        term.expect(FRAME)
        term.send(b"a")
        term.expect(b"lay")
        term.expect(FRAME)
        assert not term.pending and not select.select([term.master], [], [], 0.2)[0]
        term.finish()
    with terminal([run, "--paused"]) as term:
        interactive(term, run)
    with terminal([run, "--no-mouse", "--reduced-motion"], env={"LC_ALL": "C", "NO_COLOR": "1"}) as term:
        data = term.expect(b"Shortcuts")
        assert data.isascii() and MOUSE not in data and b"[0;96m" not in data and b"=====" in data
        term.finish(b"\x03")
    with terminal([run]) as term:
        term.expect(b"Shortcuts")
        term.process.send_signal(signal.SIGTERM)
        term.finish(None, 143)
    with terminal([run, "--stream", "--paused"], stream=True) as term:
        term.expect(b"LIVE")
        pipe = term.process.stdin
        pipe.write(b"# Entry\n\nFirst chunk\n")
        pipe.flush()
        term.expect(b"First chunk")
        term.send(SELECT)
        term.expect(b"30%")
        pipe.write(b"second\x1b]0;untrusted\x07\x00\ncaf\xc3")
        pipe.flush()
        data = term.expect(b"untrusted")
        assert ESC + b"]0;" not in data
        pipe.write(b"\xa9\n")
        pipe.close()
        term.expect(b"COMPLETE")
        term.send(CTRL_L)
        term.expect("café".encode())
        term.finish()
    with terminal([run, "--stream", "--paused"], stream=True) as term:
        term.expect(b"LIVE")
        term.process.stdin.write(b"x" * 65537)
        term.process.stdin.close()
        term.expect(b"64 KiB LIMIT")
        term.finish()
    print("Verified raw PTY input, incremental painting, resize, streamed UTF-8 and terminal restoration")


if __name__ == "__main__":
    if sys.argv[1] == "--session":
        controlling_tty()
        saved = termios.tcgetattr(1)
        with subprocess.Popen(sys.argv[2:]) as child:
            if not os.isatty(0):
                os.close(0)
            signal.signal(signal.SIGTERM, lambda *_: os.kill(child.pid, signal.SIGTERM))
            code = child.wait()
            if sys.platform == "darwin":
                # XNU sets the transient PENDIN bit on return to canonical
                # mode. Query readable bytes so it processes pending input
                # before comparing every termios field with the saved state.
                fcntl.ioctl(1, termios.FIONREAD, bytes(4))
            restored = termios.tcgetattr(1)
            assert restored == saved, [(i, x, y) for i, (x, y) in enumerate(zip(saved, restored)) if x != y]
        sys.exit(code)
    faulthandler.dump_traceback_later(60, exit=True)
    run, counter, *gallery = sys.argv[1:]
    replay_tests(run, counter, gallery[0] if gallery else None)
    live_tests(run)
