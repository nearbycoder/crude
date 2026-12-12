"""Exercise the persistent, virtual-time gallery on both JSON-RPC transports."""
import json
from pathlib import Path
import socket
import stat
import subprocess
import sys
import tempfile
import time

HOST = [sys.argv[1]]
TARGETS = [HOST] + ([sys.argv[2:]] if sys.argv[2:] else [])


def request(method, params=None, ident=1):
    obj = {"jsonrpc": "2.0", "method": method}
    if params is not None:
        obj["params"] = params
    if ident != "omit":
        obj["id"] = ident
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":")).encode() + b"\n"


def session(args, data):
    outputs = []
    for prefix in TARGETS:
        p = subprocess.run([*prefix, *args], input=data, capture_output=True, timeout=35)
        assert p.returncode == 0 and not p.stderr, (args, p.returncode, p.stderr, p.stdout[-200:])
        outputs.append(p.stdout)
    assert outputs[0] == outputs[-1], args
    replies = [json.loads(line) for line in outputs[0].splitlines()]
    assert all(row["jsonrpc"] == "2.0" and ("error" in row) != ("result" in row) for row in replies)
    return replies


def replay(scene, *lines, locked=False):
    args = ["--scene", scene, "--inspect-socket", "stdin"]
    if locked:
        args.append("--inspect-read-only")
    return session(args, b"".join(lines))


def tree(scene, *actions):
    return json.loads(subprocess.check_output([*HOST, "tree", scene, *actions], timeout=10))


def error(row, code):
    assert row.get("error", {}).get("code") == code, row


def key(name):
    return {"type": "key", "name": name}


def point(kind, x, y):
    return {"type": kind, "x": x, "y": y}


def input_events(*events):
    return request("input", {"events": events})


TREE = request("tree")
QUIT = request("quit", {"confirm": True})
HELLO = request("hello", ident=0)


def protocol():
    large = b" " * (1048576 - len(HELLO) + 1) + HELLO
    rows = session(["--inspect-socket", "stdin"], b"".join([
        b"[]\r\n", b'{"jsonrpc":\n', b'{"id":1,"\\u0069d":2}\n', b'"\xed\xa0\x80"\n',
        b'{"jsonrpc":"2.0","method":"tree","id":true}\n',
        request("hello", ident="omit"), request("bogus", ident="omit"), request("bogus", ident=None),
        request("windows", ident='hello\n🌒"'), request("tree", {"window": "other"}),
        request("tree", []), b" " + large, large, request("quit"), TREE.rstrip(),
    ]))
    assert len(rows) == 13, len(rows)
    for row, code in zip(rows, [-32600, -32700, -32700, -32700, -32600, -32601]):
        error(row, code)
    assert rows[5]["id"] is None and rows[6]["id"] == 'hello\n🌒"'
    assert rows[6]["result"]["windows"][0]["width"] == 800
    error(rows[7], -32001)
    error(rows[8], -32602)
    error(rows[9], -32000)
    info = rows[10]["result"]
    assert rows[10]["id"] == 0 and info["version"] == 2 and info["transport"] == "stdin"
    assert info["implementation"] == "crude" and "find" in info["methods"]
    error(rows[11], -32602)
    assert rows[12]["result"]["tree"] == tree("gallery")
    assert len(replay("motion", QUIT, TREE)) == 1


def inspection():
    scenes = ["gallery", *Path("examples/scenes.txt").read_text().splitlines()]
    for scene in scenes:
        expected = tree(scene)
        current, query = replay(scene, TREE, request("find", {"role": expected["role"].upper()}))
        assert current["result"]["tree"] == expected, scene
        assert query["result"]["total"] >= 1, scene
    rows = replay("semantics",
                  request("find", {"role": "SLIDER", "limit": 1}),
                  request("find", {"role": "slider", "nth": 1, "limit": 1}),
                  request("find", {"key": "volume", "label": "olu"}),
                  request("find", {"label": "missing"}), request("find", {"limit": 0}),
                  request("action", {"key": "volume", "action": "increment", "revision": 1}),
                  request("action", {"key": "volume", "action": "increment", "revision": 1}),
                  request("action", {"nodeId": 33, "action": "focus", "revision": 2}), TREE,
                  request("action", {"nodeId": 41, "action": "click", "revision": 2}), TREE)
    sliders = rows[0]["result"]
    assert sliders["ambiguous"] and sliders["total"] == 2 and sliders["match"] is None
    assert len(sliders["candidates"]) == 1
    assert rows[1]["result"]["match"]["nodeId"] == 33
    assert rows[2]["result"]["match"]["rect"] == [24, 128, 448, 72]
    assert not rows[3]["result"]["matched"] and not rows[3]["result"]["ambiguous"]
    error(rows[4], -32602)
    assert rows[5]["result"]["nodeId"] == 75
    error(rows[6], -32007)
    error(rows[7], -32008)
    assert rows[8]["result"]["tree"]["children"][2]["range"][0] == 30
    assert rows[10]["result"]["tree"] == tree("semantics")
    locked = replay("semantics", HELLO, input_events(key("tab")), request("action"),
                    request("clock", {"advance": 0.1}), request("window.resize"), TREE, locked=True)
    assert locked[0]["result"]["readOnly"]
    for row in locked[1:5]:
        error(row, -32009)
    assert locked[5]["result"]["tree"] == tree("semantics")


def semantic_diffs():
    def diff(**params):
        return request("tree.diff", params)

    # Rune v2 returns a full first response, then field-specific updates.
    policy = {"allowKeys": ["volume"]}
    rows = replay("semantics", HELLO, diff(**policy), input_events(key("tab")),
                  diff(sinceRevision=1, **policy), diff(sinceRevision=1),
                  diff(sinceRevision=2), diff(sinceRevision=2, **policy),
                  request("action", {"nodeId": 75, "revision": 2, "action": "increment"}), TREE)
    assert "tree.diff" in rows[0]["result"]["methods"]
    first = rows[1]["result"]
    assert first["full"] and first["reason"] == "no_base_requested" and first["baseRevision"] is None
    assert first["privacyMode"] == "explicit_key_allowlist" and first["revision"] == 1
    assert [n["name"] for n in first["nodes"] if "name" in n] == ["volume"]
    volume = next(n for n in first["nodes"] if n.get("name") == "volume")
    assert volume["id"] == 75 and volume["r"] == [2400, 12800, 44800, 7200]
    delta = rows[3]["result"]
    assert not delta["full"] and delta["baseRevision"] == 1 and delta["revision"] == 2
    assert delta["added"] == delta["removed"] == []
    assert [u["node"]["id"] for u in delta["updated"]] == [12, 75]
    assert all(u["changedFields"] == ["flags"] for u in delta["updated"])
    assert delta["updated"][1]["node"]["f"]["b"] & 2
    strict = rows[4]["result"]
    assert strict["full"] and strict["reason"] == "base_evicted_or_unknown"
    assert strict["privacyMode"] == "strict_allowlist" and "volume" not in json.dumps(strict)
    for row in rows[5:7]:
        r = row["result"]
        assert not r["full"] and r["added"] == r["updated"] == r["removed"] == []
    assert rows[8]["result"]["tree"]["children"][2]["range"][0] == 30

    initial, _, change, current = replay("gallery", diff(), input_events(key("down")),
                                         diff(sinceRevision=1), diff())
    before = {n["id"]: n for n in initial["result"]["nodes"]}
    delta = change["result"]
    assert delta["added"] and delta["removed"] and delta["updated"]
    for i in delta["removed"]:
        del before[i]
    for n in delta["added"]:
        assert n["id"] not in before
        before[n["id"]] = n
    for update in delta["updated"]:
        n = update["node"]
        assert n["id"] in before
        before[n["id"]] = n
    assert before == {n["id"]: n for n in current["result"]["nodes"]}
    assert all(n.get("p") in before for n in list(before.values())[1:])

    rows = replay("editor", input_events(key("ctrl+a"), {"paste": "PRIVATE_TEXT"}),
                  diff(), diff(allowKeys=["ignored"]), diff(sinceRevision=0))
    assert "PRIVATE_TEXT" not in json.dumps(rows) and "LOCATION" not in json.dumps(rows)
    assert rows[-1]["result"]["full"]
    for bad in ({"sinceRevision": -1}, {"sinceRevision": 1.2}, {"allowKeys": "foo"},
                {"allowKeys": [{}]}, {"allowKeys": ["a"] * 33}, {"allowKeys": ["b" * 65]}):
        error(replay("editor", diff(**bad), locked=True)[0], -32602)
    assert replay("editor", diff(), locked=True)[0]["result"]["full"]

    # Read revision 1 when it is about to be evicted. Only the next read
    # should fall back. Repeated reads at a revision share the same slot.
    steps = [diff()]
    for _ in range(31):
        steps.extend([input_events(key("tab")), diff(), diff()])
    steps.extend([input_events(key("tab")), diff(sinceRevision=1), diff(sinceRevision=1),
                  diff(sinceRevision=2)])
    rows = replay("semantics", *steps)
    assert [r["result"]["full"] for r in rows[-3:]] == [False, True, False]


def gestures():
    wheel = dict(point("wheel", 168, 133), dy=32, cmd=True, notch=True, phase="moved")
    pinch = {"type": "magnify", "delta": 0.25}
    rows = replay("zoompan", input_events(key("1"), wheel, pinch), TREE,
                  input_events(dict(wheel, x=320), key("invalid")), TREE, input_events(pinch), TREE)
    steps = ["1", "ctrl+wheel", "168", "133", "0", "32", "magnify", "168", "133", "0.25"]
    assert rows[1]["result"]["tree"] == tree("zoompan", *steps)
    error(rows[2], -32002)
    assert rows[1] == rows[3]   # failed batch restores the pointer, too
    assert rows[5]["result"]["tree"] == tree("zoompan", *steps, *steps[-4:])
    for bad in (pinch, dict(wheel, ctrl="true"), dict(wheel, dx=0.1234567), dict(wheel, phase="end"),
                dict(wheel, delta=0), dict(pinch, x=160), dict(key("a"), momentum=False)):
        error(replay("zoompan", input_events(bad))[0], -32602)
    error(replay("zoompan", input_events(wheel), locked=True)[0], -32009)
    rows = replay("codeedit", input_events(dict(key("Left"), ctrl=True, shift=True)), TREE)
    assert rows[1]["result"]["tree"] == tree("codeedit", "ctrl+shift+left")


def inputs():
    rows = replay("gallery", input_events(key("down"), key("invalid")), TREE,
                  request("input", key("down"), ident="omit"), TREE)
    error(rows[0], -32002)
    assert rows[1]["result"]["revision"] == 1 and rows[1]["result"]["tree"] == tree("gallery")
    assert rows[2]["result"]["tree"] == tree("gallery", "down")
    rows = replay("grapheme", input_events(key("Ctrl+A"), {"type": "type", "text": "👩🏽‍💻🇯🇵é"}),
                  TREE, request("input", {"event": key("Shift+Left")}),
                  request("input", {"paste": "雪"}), request("find", {"text": "🇯🇵雪"}), TREE,
                  request("input", {"type": "type", "text": "\x00"}), TREE)
    assert rows[0]["result"]["events"] == 9
    assert rows[1]["result"]["tree"]["children"][0]["boundaries"] == [0, 15, 23, 26]
    assert rows[4]["result"]["match"]["text"] == "👩🏽‍💻🇯🇵雪"
    assert rows[5]["result"]["tree"] == tree("grapheme", "ctrl+a", "paste", "👩🏽‍💻🇯🇵雪")
    error(rows[6], -32602)
    assert rows[5] == rows[7]
    rows = replay("transition", input_events(key("Enter")), request("clock", {"mode": "virtual", "advance": 0.3}),
                  input_events(point("down", 300, 180), point("move", 358, 180)), TREE,
                  input_events(point("up", 416, 180)), request("clock", {"advance": 0.12}), TREE,
                  request("clock", {"advance": 61}), request("clock", {"advance": -1}),
                  request("clock", {"advance": 0.0001}), request("clock", {"mode": "wall"}))
    assert rows[3]["result"]["tree"]["log"]["presenceMillionths"] == 750000
    assert not rows[6]["result"]["tree"]["log"]["mounted"]
    for row in rows[7:]:
        error(row, -32602)
    rows = replay("adaptive", request("window.resize", {"width": 296, "height": 368}), TREE,
                  request("window.resize", {"width": 9999, "height": 368}), TREE)
    assert rows[1]["result"]["tree"]["viewport"] == [296, 368] and rows[1] == rows[3]
    error(rows[2], -32602)
    for bad in ({"type": "type", "text": "x", "every": 0.1},
                {"paste": "x", "x": 1}, {"type": "key", "name": "Down", "t": 1},
                {"type": "tap", "x": 1, "y": 5, "key": "other"}):
        failed, after = replay("gallery", input_events(key("Down"), bad), TREE)
        error(failed, -32602)
        assert after["result"]["tree"] == tree("gallery")
    rows = replay("button", input_events(*([key("press")] * 4097)), TREE)
    error(rows[0], -32602)
    assert rows[1]["result"]["tree"] == tree("button")


def gallery_replays():
    """Compare the same checked-in actions with and without a live session."""
    for scene in Path("examples/scenes.txt").read_text().splitlines():
        steps = Path(f"tests/{scene}.replay").read_text().split()
        pending = iter(steps)
        ms = 0
        commands = [request("tree.diff")]
        for action in pending:
            if action == "at":
                until = int(next(pending))
                commands.append(request("clock", {"advance": (until - ms) / 1000}))
                ms = until
            elif action == "tap":
                commands.append(request("input", point("tap", int(next(pending)), int(next(pending)))))
            elif len(action) == 1:
                commands.append(request("input", {"type": "type", "text": action}))
            else:
                commands.append(request("input", key(action)))
        commands += [request("tree.diff", {"sinceRevision": 1}), request("tree.diff"),
                     TREE, request("snap", {"path": "scene.png"}), TREE]
        expected = tree(scene, *steps)
        pixels = subprocess.check_output([*HOST, "png", scene, *steps], timeout=10)
        for prefix in TARGETS:
            with tempfile.TemporaryDirectory() as tmp:
                output = subprocess.check_output([*prefix, "--scene", scene, "--inspect-socket", "stdin",
                                                  "--inspect-dir", tmp], input=b"".join(commands), timeout=30)
                rows = [json.loads(line) for line in output.splitlines()]
                assert len(rows) == len(commands) and all("result" in row for row in rows), (scene, rows[:5])
                delta, current = rows[-5]["result"], rows[-4]["result"]
                assert not delta["full"] and delta["baseRevision"] == 1, scene
                nodes = {n["id"]: n for n in rows[0]["result"]["nodes"]}
                for i in delta["removed"]:
                    del nodes[i]
                for n in delta["added"]:
                    assert n["id"] not in nodes, scene
                    nodes[n["id"]] = n
                for update in delta["updated"]:
                    n = update["node"]
                    assert n["id"] in nodes and update["changedFields"], scene
                    nodes[n["id"]] = n
                assert len(nodes) == len(current["nodes"]), scene
                assert nodes == {n["id"]: n for n in current["nodes"]}, scene
                assert rows[-3] == rows[-1] and rows[-1]["result"]["tree"] == expected, scene
                assert (Path(tmp) / "scene.png").read_bytes() == pixels, scene


def snapshots():
    denied = request("snap", {"path": "a.png"})
    error(replay("button", denied)[0], -32009)
    error(replay("button", denied, locked=True)[0], -32009)
    bad_names = ["", "x", ".png", "../x.png", "/other.png", "only.jpg", "sub/x.png", "a\\b.png", "a\x00.png"]
    bad_rects = [[0, 0, 1], [0, 0, 0, 5], [200, 0, 610, 4], [1, 2, 3.1, 4], [-1, 0, 1, 2], "1,2,3,4"]
    expected = subprocess.check_output([*HOST, "png", "gallery", "down"])
    crop = subprocess.check_output([*HOST, "--frames", "1", "--strip", "-", "--crop", "30,50,200,130",
                                    "--script", "-"], input=b'[{"type":"key","name":"Down"}]')
    for prefix in TARGETS:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = root / "frame.png"
            (root / "link.png").symlink_to(root / "absent")
            snap = request("snap", {"path": path.name})
            invalid = [request("snap", {"path": name}) for name in bad_names]
            invalid.extend(request("snap", {"path": "bad.png", "rect": rect}) for rect in bad_rects)
            commands = [HELLO, input_events(key("Down")), TREE, snap, snap,
                        request("snap", {"path": "link.png"}),
                        request("snap", {"path": "crop.png", "rect": [30, 50, 200, 130]}), *invalid, TREE]
            stdout = subprocess.check_output([*prefix, "--inspect-socket", "stdin", "--inspect-dir", tmp],
                                             input=b"".join(commands), timeout=30)
            rows = [json.loads(line) for line in stdout.splitlines()]
            assert len(rows) == len(commands) and rows[0]["result"]["snapEnabled"]
            assert rows[3]["result"]["bytes"] == len(expected) and path.read_bytes() == expected
            assert stat.S_IMODE(path.stat().st_mode) == 0o600
            error(rows[4], -32003)
            error(rows[5], -32003)
            assert (root / "crop.png").read_bytes() == crop
            for row in rows[7:-1]:
                error(row, -32602)
            assert rows[2] == rows[-1]
            assert sorted(f.name for f in root.iterdir()) == ["crop.png", "frame.png", "link.png"]


def local(prefix):
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "crude.sock"
        args = [*prefix, "--inspect-socket", str(path), "--scene", "precision"]
        path.write_bytes(b"untouched")
        failed = subprocess.run(args, timeout=10, capture_output=True)
        assert failed.returncode == 2 and path.read_bytes() == b"untouched"
        path.unlink()
        proc = subprocess.Popen(args, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        try:
            deadline = time.monotonic() + 12
            with socket.socket(socket.AF_UNIX) as client:
                client.settimeout(15)
                while True:
                    try:
                        client.connect(str(path))
                        break
                    except (FileNotFoundError, ConnectionRefusedError):
                        assert proc.poll() is None and time.monotonic() < deadline
                        time.sleep(0.01)
                assert stat.S_ISSOCK(path.stat().st_mode) and stat.S_IMODE(path.stat().st_mode) == 0o600
                with client.makefile("rb") as f:
                    for octet in HELLO:
                        client.sendall(bytes([octet]))
                    assert json.loads(f.readline())["result"]["transport"] == "unix"
                    client.sendall(input_events(point("down", 248, 144), point("move", 370, 144)) + TREE)
                    assert json.loads(f.readline())["result"]["events"] == 2
                    assert json.loads(f.readline())["result"]["tree"] != tree("precision")
            with socket.socket(socket.AF_UNIX) as client:
                client.settimeout(15)
                client.connect(str(path))
                with client.makefile("rb") as f:
                    client.sendall(TREE + QUIT)
                    assert json.loads(f.readline())["result"]["tree"] == tree("precision")
                    assert json.loads(f.readline())["result"]["quitting"]
            result = proc.communicate(timeout=10)
            assert proc.returncode == 0 and result == (b"", b"") and not path.exists(), result
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.communicate()


protocol()
inspection()
semantic_diffs()
inputs()
gestures()
gallery_replays()
snapshots()
for target in TARGETS:
    local(target)
print(f"Verified inspector requests, trees, input, rollback, actions, PNGs and Unix reconnects on {len(TARGETS)} target(s)")
