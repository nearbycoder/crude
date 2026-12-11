"""Independent format fixtures for the Oil PNG reader. No imaging packages."""
import os
from pathlib import Path
import platform
import struct
import subprocess
import tempfile
import zlib


ROOT = Path(__file__).resolve().parents[1]
LIB = ["src/surface.oil", "src/png.oil", "src/bitmap.oil", "src/inflate.oil", "src/image.oil"]
SIGNATURE = b"\x89PNG\r\n\x1a\n"


def chunk(key, payload):
    return (struct.pack(">I", len(payload)) + key + payload
            + struct.pack(">I", zlib.crc32(key + payload)))


def packed(w, h, color, body, bits=8, interlace=0):
    header = struct.pack(">IIBBBBB", w, h, bits, color, 0, 0, interlace)
    return SIGNATURE + chunk(b"IHDR", header) + body + chunk(b"IEND", b"")


def predictor(f, left, above, corner):
    target = left + above - corner
    paeth = min((left, above, corner), key=lambda v: abs(v - target))
    return (0, left, above, (left + above) // 2, paeth)[f]


def fixture(color, channels, style):
    w, h = 35, 13
    palette = bytes(range(123))
    extra = b""
    if color == 3:
        extra = chunk(b"PLTE", palette) + chunk(b"tRNS", bytes(range(0, 240, 6)))
    encoded, expected = bytearray(), bytearray()
    last = bytes(channels * w)
    for y in range(h):
        row = bytes(((x * 13 + y) ** 2 // 7 + 27) % (41 if color == 3 else 256)
                    for x in range(w * channels))
        f = y % 5
        encoded.append(f)
        for x, value in enumerate(row):
            left = row[x - channels] if x >= channels else 0
            corner = last[x - channels] if x >= channels else 0
            encoded.append((value - predictor(f, left, last[x], corner)) % 256)
        last = row
        for i in range(w):
            a = row[i * channels:(i + 1) * channels]
            px = a[:1] * 3 if color in (0, 4) else a[:3]
            alpha = a[-1] if color in (4, 6) else 255
            if color == 3:
                px = palette[3 * a[0]:3 * a[0] + 3]
                alpha = a[0] * 6 if a[0] < 40 else 255
            expected.extend((c * alpha + (255 - alpha) * (j + 1) + 127) // 255
                            for j, c in enumerate(px))
    strategy = zlib.Z_FIXED if style == 1 else zlib.Z_DEFAULT_STRATEGY
    compressor = zlib.compressobj(0 if style == 0 else 9, zlib.DEFLATED, 15, 8, strategy)
    data = compressor.compress(encoded) + compressor.flush()
    body = extra + chunk(b"IDAT", data[:15]) + chunk(b"IDAT", data[15:])
    return packed(w, h, color, body), expected, (data[2] >> 1) & 3


def invalid_images():
    valid, _, _ = fixture(6, 4, 2)
    yield b""
    yield valid[:32]
    yield valid[:-1]
    yield valid + b"x"
    yield valid[:22] + b"!" + valid[23:]
    yield valid[:40] + b"!" + valid[41:]
    yield valid[:33] + b"\xff" * 4 + valid[37:]
    data = zlib.compress(b"\x00abc")
    body = chunk(b"IDAT", data)
    for w, h in [(0, 1), (1, 8193), (8192, 8192), (1, 1 << 31)]:
        yield packed(w, h, 2, body)
    yield packed(1, 1, 2, body, bits=16)
    yield packed(1, 1, 2, body, interlace=1)
    yield packed(1, 1, 2, chunk(b"ABCD", b"") + body)
    yield packed(1, 1, 2, body + chunk(b"tEXt", b"note\0test") + body)
    yield packed(1, 1, 3, body)
    yield packed(1, 1, 3, chunk(b"PLTE", b"abc") + chunk(b"IDAT", zlib.compress(b"\0\1")))
    for bad in [data[:-1], data + b"x", data[:-1] + bytes([data[-1] ^ 1]),
                zlib.compress(b"\x05abc"), zlib.compress(b"\0ab"), zlib.compress(bytes(65537)),
                b"\x78\x01\x07\x00\x00\x00\x00\x00",
                b"\x78\x01\x05\xff\xff\xff\xff\xff\x00\x00\x00\x00"]:
        yield packed(1, 1, 2, chunk(b"IDAT", bad))


def invoke(cmd, expected_status=0):
    run = subprocess.run(cmd, cwd=ROOT, capture_output=True, timeout=10)
    assert run.returncode == expected_status, (cmd, run.returncode, run.stderr)
    if expected_status:
        assert not run.stdout
        return run.stderr
    return run.stdout


def check(folder, target, runner, compiler):
    exe = folder / target
    invoke([compiler, "build", *LIB, "tests/image.oil", "-o", exe, "--target", target])
    path = folder / "test.png"
    cmd = [*runner, exe, path]
    path.unlink(missing_ok=True)
    assert invoke(cmd, 2) == b"image error 2\n"
    blocks = set()
    for color, channels in [(0, 1), (2, 3), (3, 1), (4, 2), (6, 4)]:
        for style in range(3):
            image, expected, kind = fixture(color, channels, style)
            blocks.add(kind)
            path.write_bytes(image)
            assert invoke(cmd) == expected, (target, color, style)
    assert blocks == {0, 1, 2}
    assert invoke([*cmd, "small"], 2) == b"image error 27\n"
    for color, sample in [(0, b"b"), (2, b"abc")]:
        key = b"".join(struct.pack(">H", c) for c in sample)
        body = chunk(b"tRNS", key) + chunk(b"IDAT", zlib.compress(b"\0" + sample))
        path.write_bytes(packed(1, 1, color, body))
        assert invoke(cmd) == bytes([1, 2, 3])
    for image in invalid_images():
        path.write_bytes(image)
        assert invoke(cmd, 2) == b"image error 22\n"
    print(f"Verified {target} PNG filters, color types, transparency, DEFLATE and input errors")


if __name__ == "__main__":
    host = {"x86_64": "linux-x64", "aarch64": "linux-arm64"}[platform.machine()]
    oil = os.environ.get("OIL", f"../oil/bootstrap/seeds/oil-{host}")
    with tempfile.TemporaryDirectory() as temp:
        check(Path(temp), host, [], oil)
        if host == "linux-x64" and os.environ.get("QEMU_AARCH64"):
            check(Path(temp), "linux-arm64", [os.environ["QEMU_AARCH64"]], oil)
