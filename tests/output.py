"""Independently construct Crude's RGB stream and stored-block PNGs."""
import struct
import subprocess
import sys
import zlib


def chunk(kind, body):
    return struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body))


def png(w, h, pixels):
    stride = w * 3
    checksum = 1
    stream = bytearray(b"\x78\x01")
    for y in range(h):
        row = b"\0" + pixels[y * stride:(y + 1) * stride]
        stream.extend(struct.pack("<BHH", y == h-1, len(row), 65535 - len(row)))
        stream.extend(row)
        checksum = zlib.adler32(row, checksum)
    stream.extend(struct.pack(">I", checksum))
    header = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header) +
            chunk(b"IDAT", stream) + chunk(b"IEND", b""))


expected = bytearray()
for width, height in [(1, 1), *((n, 3) for n in range(1363, 1368)), (2048, 7)]:
    rgb = bytes((i + channel) & 255 for i in range(width * height) for channel in (0, 85, 170))
    expected.extend(rgb)
    expected.extend(png(width, height, rgb))
expected.extend(png(21844, 2, b"\xff" * (21844 * 2 * 3)))
assert subprocess.check_output(sys.argv[1:], timeout=30) == expected
print("Verified RGB batches, stored PNG bytes, maximum rows and clipped panels")
