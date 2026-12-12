"""Drive the desktop inspector and X11 concurrently on window.sh's private Xvfb."""
from contextlib import contextmanager
import json
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import time

display, cookie_path, host, app, peer, *runner = sys.argv[1:]
cookie = Path(cookie_path).read_bytes()


def desktop(action):
    return subprocess.check_output([*runner, peer, display, action], input=cookie, timeout=10)


def reference(mode, scene, *keys):
    return subprocess.check_output([host, mode, scene, *keys], timeout=10)


def tree(scene, *keys):
    return json.loads(reference("tree", scene, *keys))


def until(check):
    deadline = time.monotonic() + 10
    while not check():
        assert time.monotonic() < deadline, "desktop did not reach expected state"
        time.sleep(0.02)


def packet(method, params=None, i=1):
    return json.dumps({"jsonrpc": "2.0", "id": i, "method": method, "params": params}).encode() + b"\n"


@contextmanager
def window(scene, locked=False):
    with tempfile.TemporaryDirectory() as work:
        path = Path(work) / "inspect.sock"
        options = ["--inspect-read-only"] if locked else ["--inspect-dir", work]
        cmd = [*runner, app, "window", display, "--cookie", "--scene", scene, "--inspect-socket", path, *options]
        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        try:
            proc.stdin.write(cookie)
            proc.stdin.close()
            proc.stdin = None
            until(lambda: path.exists() or proc.poll() is not None)
            assert proc.poll() is None, proc.communicate()
            assert path.stat().st_mode & 0o777 == 0o600
            yield path
            output, errors = proc.communicate(timeout=10)
            assert proc.returncode == 0 and not errors and not path.exists(), (proc.returncode, errors)
            assert json.loads(output)["role"]
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.communicate()


@contextmanager
def client(path):
    with socket.socket(socket.AF_UNIX) as sock:
        sock.settimeout(10)
        sock.connect(str(path))
        with sock.makefile("rb") as lines:
            def call(method, params=None, error=None):
                sock.sendall(packet(method, params))
                row = json.loads(lines.readline())
                assert row["id"] == 1 and row["jsonrpc"] == "2.0"
                if error is not None:
                    assert row["error"]["code"] == error, row
                else:
                    assert "result" in row, row
                    return row["result"]
            yield call, sock, lines


def visible():
    with window("semantics") as path:
        with client(path) as (rpc, sock, lines):
            info = rpc("hello")
            assert info["transport"] == "unix" and "window.resize" not in info["methods"]
            assert rpc("clock")["mode"] == "wall"
            rpc("clock", {"advance": 1}, -32602)
            rpc("window.resize", {"width": 300, "height": 250}, -32008)
            initial = rpc("tree.diff")
            assert initial["revision"] == 1 and initial["full"]
            # Block halfway through a request. X11 must still process Tab
            # and present the new frame before the request can finish.
            line = packet("tree")
            sock.sendall(line[:18])
            time.sleep(0.04)
            desktop("tab")
            expected = reference("rgb", "semantics", "tab")
            until(lambda: desktop("rgb") == expected)
            sock.sendall(line[18:] + packet("tree.diff", {"sinceRevision": 1}, 2))
            row = json.loads(lines.readline())["result"]
            assert row["revision"] == 2 and row["tree"] == tree("semantics", "tab")
            change = json.loads(lines.readline())["result"]
            assert [n["node"]["id"] for n in change["updated"]] == [12, 75]
            rpc("action", {"revision": 1, "nodeId": 75, "action": "increment"}, -32007)
            rpc("action", {"revision": 2, "nodeId": 75, "action": "increment"})
            expected = reference("rgb", "semantics", "tab", "right")
            until(lambda: desktop("rgb") == expected)
            assert rpc("find", {"key": "volume"})["match"]["nodeId"] == 75
            rpc("snap", {"path": "now.png"})
            assert (path.parent / "now.png").read_bytes() == reference("png", "semantics", "tab", "right")
            # More response bytes than the socket queue. The window must
            # keep accepting real input while the client stops reading.
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 4096)
            sock.sendall(packet("tree") * 1000)
            time.sleep(0.15)
            desktop("tab")
            expected = reference("rgb", "semantics", "tab", "right", "tab")
            until(lambda: desktop("rgb") == expected)
        with client(path) as (rpc, sock, lines):
            assert rpc("tree")["tree"] == tree("semantics", "tab", "right", "tab")
            sock.sendall(b"x" * 1048577 + b"\n" + packet("hello"))
            assert json.loads(lines.readline())["error"]["code"] == -32000
            assert json.loads(lines.readline())["result"]["scene"] == "semantics"
            assert rpc("quit", {"confirm": True})["quitting"]


def ownership():
    with window("rangepair") as path:
        with client(path) as (rpc, sock, _):
            desktop("grab")
            until(lambda: rpc("tree")["tree"]["children"][0]["dragging"])
            rpc("input", {"type": "cancel"}, -32002)
            desktop("cancel")
            until(lambda: not rpc("tree")["tree"]["children"][0]["dragging"])
            rpc("input", {"events": [{"type": "down", "x": 123, "y": 218},
                                     {"type": "move", "x": 198, "y": 100}]})
            desktop("release")
            assert rpc("tree")["tree"] == tree("rangepair", "grab", "123", "218", "move", "198", "100")
        with client(path) as (rpc, sock, _):
            assert rpc("tree")["tree"] == tree("rangepair", "grab", "123", "218", "move", "198", "100", "escape")
            # Closing the window does not depend on a client finishing a line.
            sock.sendall(b'{"jsonrpc":')
            desktop("quit")


def resize():
    with window("adaptive", locked=True) as path:
        with client(path) as (rpc, _, _):
            assert rpc("hello")["readOnly"]
            rpc("input", {"type": "key", "name": "tab"}, -32009)
            rpc("snap", {"path": "denied.png"}, -32009)
            desktop("resize")
            until(lambda: rpc("tree")["tree"]["viewport"] == [296, 368])
            desktop("quit")


def invalid():
    cmd = [*runner, app, "window", display, "--cookie"]
    for options in (["--inspect-socket", "stdin"], ["--inspect-socket", "x" * 108],
                    ["--inspect-socket"], ["--inspect-socket", "a", "--inspect-dir", ""],
                    ["--image", "no.png", "--inspect-socket", "a"],
                    ["--inspect-socket", "a", "--inspect-read-only", "--inspect-dir", "out"]):
        proc = subprocess.run([*cmd, *options], input=b"", capture_output=True, timeout=5)
        assert proc.returncode == 2 and not proc.stdout and b"cookie" not in proc.stderr, options
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / "taken"
        path.write_bytes(b"untouched")
        proc = subprocess.run([*cmd, "--inspect-socket", path], input=cookie, capture_output=True, timeout=10)
        assert proc.returncode == 2 and b"inspect listen errno" in proc.stderr
        assert path.read_bytes() == b"untouched"


invalid()
visible()
ownership()
resize()
print("Verified live X11 inspection, backpressure, revisions, gesture ownership, resize and close")
