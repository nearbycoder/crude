#!/usr/bin/env python3
"""Build a new static Pages directory from checked native and Wasm Oil programs."""
import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import struct
import subprocess
import sys
import tempfile
import zlib

ROOT = Path(__file__).resolve().parent.parent
os.chdir(ROOT)
OIL_HOME = Path(os.environ.get("OIL_HOME", "../oil")).resolve()
TARGET = {"x86_64": "linux-x64", "aarch64": "linux-arm64"}[platform.machine()]
OIL = os.environ.get("OIL", OIL_HOME / "bootstrap/seeds" / f"oil-{TARGET}")
COMMON = [Path("src", name + ".oil") for name in "surface text png ui widgets list slider".split()]
STANDALONE = {"list": "down enter up", "slider": "right right right tab pageup tab right tab left",
              "console": "tab press"}
EXTRA = {"grapheme": ["utf8", "grapheme_data"], "richtext": ["utf8", "grapheme_data", "grapheme"],
         "diffview": ["utf8"], "sidebar": ["editor"], "numberfield": ["editor"]}


def run(*cmd):
    return subprocess.check_output(cmd, timeout=60)


def build(out, *sources):
    run(OIL, "build", *sources, "-o", out)
    return out


def compress(png):
    # Oil emits unfiltered RGB scanlines in stored DEFLATE blocks. Keep the
    # exact scanlines and put them in one compressed IDAT for the network.
    w, h, depth, mode = struct.unpack(">IIBB", png[16:26])
    assert (depth, mode) == (8, 2)
    offset, data = 33, bytearray()
    while png[offset + 4:offset + 8] == b"IDAT":
        n = int.from_bytes(png[offset:offset + 4], "big")
        data += png[offset + 8:offset + 8 + n]
        offset += n + 12
    rows = zlib.decompress(data)
    stride = 3 * w + 1
    assert len(rows) == stride * h and not any(rows[::stride])
    rgb = b"".join(rows[i+1:i+stride] for i in range(0, len(rows), stride))
    block = b"IDAT" + zlib.compress(rows, 9)
    packed = png[:33] + struct.pack(">I", len(block) - 4) + block + struct.pack(">I", zlib.crc32(block)) + png[offset:]
    return packed, hashlib.sha256(rgb).hexdigest(), w, h


def bundle(name, work):
    example = Path("examples", name + ".oil")
    if name in STANDALONE:
        if name == "slider":
            core = Path("examples/playback.oil")
        else:
            # These files also define a native argv driver. Reuse just the
            # declarations before that entry point, in their original order.
            prefix, found, _ = example.read_text().partition("fn main(" if name == "list" else "fn input_event(")
            assert found
            core = work / f"{name}-core.oil"
            core.write_text(prefix)
        return [*COMMON, core, Path("site", name + ".oil")]
    files = COMMON.copy()
    if name in ("precision", "rangepair"):
        files.extend(OIL_HOME / "bootstrap/lib/fixed" / f"{part}.oil" for part in ("fixed", "decimal"))
    files.extend(Path("src", stem + ".oil") for stem in EXTRA.get(name, []))
    return [*files, Path("src", name + ".oil"), example]


def pages(out, work):
    out.mkdir(parents=True)
    (out / ".nojekyll").touch()
    for folder in ("frames", "modules"):
        (out / folder).mkdir()
    for ext in ("*.html", "*.css", "*.mjs", "*.svg"):
        for path in Path("site").glob(ext):
            shutil.copyfile(path, out / path.name)
    registry = build(work / "registry", "tools/registry.oil")
    compiler = build(work / "oil-wasm", *(OIL_HOME / "bootstrap/targets/wasm" / f"{stem}.oil"
                                           for stem in ("source", "binary", "compile")))
    gallery = work / "gallery"
    run("tools/build-gallery.sh", gallery)
    entries = [line.split("|") for line in Path("site/catalog.txt").read_text().splitlines()
               if line and not line.startswith("#")]
    expected = set(json.loads(run(gallery, "--list-scenes", "--json"))) | STANDALONE.keys()
    if len(entries) != len(expected) or set(row[0] for row in entries) != expected:
        raise ValueError(f"Update site/catalog.txt for {expected ^ set(row[0] for row in entries)}")
    items, reference = [], {}
    for name, category, title, hint in entries:
        files = bundle(name, work)
        hooks = "".join(k for k, f in zip("pthwm", ("pointer", "text", "hover", "wheel", "magnify"))
                        if f"fn {name}_scene_{f}(" in files[-1].read_text())
        dispatch = work / "dispatch.oil"
        code = run(registry, name, "--", hooks)
        if name == "material":
            # The web renderer chooses between resolved RGB and a material mask.
            code = code.replace(b"material_scene_paint()", b"material_render(cell(64) != 0)")
        dispatch.write_bytes(code)
        run(compiler, "--runtime", *files, dispatch, "site/host.oil", "-o", out / f"modules/{name}.wasm")
        if name in STANDALONE:
            extra = ["src/script.oil", "examples/playback.oil"] if name == "slider" else []
            driver = build(work / name, *COMMON, *extra, f"examples/{name}.oil")
            args = []
            replay = STANDALONE[name].split()
        else:
            driver, args = gallery, [name]
            replay = Path(f"tests/{name}.replay").read_text().split()
        checks = []
        for steps in ([], replay):
            packed, digest, w, h = compress(run(driver, "png", *args, *steps))
            if not steps:
                (out / f"frames/{name}.png").write_bytes(packed)
            mode = "a11y" if name == "slider" else "tree"
            checks.append([digest, json.loads(run(driver, mode, *args, *steps))])
        reference[name] = checks
        items.append(dict(name=name, category=category, title=title, hint=hint, hooks=hooks, replay=replay,
                          width=w, height=h))
    (out / "catalog.json").write_text(json.dumps(items, ensure_ascii=False, indent=1))
    (work / "reference.json").write_text(json.dumps(reference))
    subprocess.run(["node", "tests/pages.mjs", out, work / "reference.json"], check=True)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Usage: python3 tools/pages.py NEW_OUTPUT_DIRECTORY")
    with tempfile.TemporaryDirectory() as tmp:
        pages(Path(sys.argv[1]).resolve(), Path(tmp))
