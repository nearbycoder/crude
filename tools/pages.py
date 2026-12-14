#!/usr/bin/env python3
"""Build a new static Pages directory from checked native and Wasm Oil programs."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
from html import escape, unescape
import json
import os
from pathlib import Path
import platform
import re
import shlex
import shutil
import struct
import subprocess
import tempfile
import zlib

ROOT = Path(__file__).resolve().parent.parent
os.chdir(ROOT)
SITE = "https://nearbycoder.github.io/crude/"
OIL_HOME = Path(os.environ.get("OIL_HOME", "../oil")).resolve()
TARGET = {"x86_64": "linux-x64", "aarch64": "linux-arm64"}[platform.machine()]
OIL = os.environ.get("OIL", OIL_HOME / "bootstrap/seeds" / f"oil-{TARGET}")
SURFACE = [Path("src/surface.oil"), Path("src/text.oil")]
CONTROLS = [Path("src", name + ".oil") for name in "ui widgets list slider".split()]
STANDALONE = {"list": "down enter up", "slider": "right right right tab pageup tab right tab left",
              "console": "tab press"}
EXTRA = {"grapheme": ["utf8", "grapheme_data"], "richtext": ["utf8", "grapheme_data", "grapheme"],
         "diffview": ["utf8"], "sidebar": ["editor"], "numberfield": ["editor"]}
HIGHRES = set(Path("examples/highres.txt").read_text().splitlines())
HD = [Path("src/hd_font.oil"), Path("src/hd.oil")]


def drawing(name, work):
    if name in HIGHRES:
        return [*SURFACE, *CONTROLS, *HD]
    return [work / "web-grid.oil", *HD, *CONTROLS]


def walkthroughs():
    groups = {}
    for line in Path("tests/interactions.txt").read_text().splitlines():
        if not line or line.startswith("#"):
            continue
        if line.startswith("[") and line.endswith("]"):
            name = line[1:-1]
            assert name not in groups
            groups[name] = []
        else:
            title, command = line.split(" | ", 1)
            groups[name].append(dict(title=title, tokens=shlex.split(command)))
    return groups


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
    return packed, rgb, w, h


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
        return [*drawing(name, work), core, Path("site", name + ".oil")]
    files = drawing(name, work)
    if name in ("precision", "rangepair"):
        files.extend(OIL_HOME / "bootstrap/lib/fixed" / f"{part}.oil" for part in ("fixed", "decimal"))
    files.extend(Path("src", stem + ".oil") for stem in EXTRA.get(name, []))
    return [*files, Path("src", name + ".oil"), example]


def version_assets(out, page, assets):
    # A changed surface size or mask format needs a matching catalog,
    # runtime and shader even on a warm browser cache.
    source = (out / page).read_text()
    for asset in assets:
        url = f"./{asset}"
        revision = hashlib.sha256((out / asset).read_bytes()).hexdigest()[:12]
        assert url in source
        source = source.replace(url, f"{url}?v={revision}")
    (out / page).write_text(source)


def write_preview(out, route, name, html, png, alt):
    # Crawlers need absolute URLs and metadata in the original response.
    # Reuse the page's own copy and version the artwork independently.
    title = escape(unescape(re.search(r"<title>([^<]+)</title>", html)[1]))
    description = re.search(r'<meta name="description" content="([^"]+)">', html)[1]
    packed, _, w, h = compress(png)
    assert (w, h) == (1200, 630)
    (out / "social" / f"{name}.png").write_bytes(packed)
    revision = hashlib.sha256(packed).hexdigest()[:12]
    image = f"{SITE}social/{name}.png?v={revision}"
    fields = {"title": title, "description": description, "image": image, "image:alt": escape(alt)}
    og = {"type": "website", "site_name": "Crude", "url": SITE + route, **fields,
          "image:type": "image/png", "image:width": w, "image:height": h}
    twitter = {"card": "summary_large_image", **fields}
    tags = [f'<link rel="canonical" href="{SITE}{route}">']
    tags += [f'<meta property="og:{key}" content="{value}">' for key, value in og.items()]
    tags += [f'<meta name="twitter:{key}" content="{value}">' for key, value in twitter.items()]
    page = out / route / "index.html"
    page.parent.mkdir(parents=True, exist_ok=True)
    page.write_text(html.replace("</title>", "</title>\n" + "\n".join(tags), 1))


def stamp_toolchain(out, html, guide):
    # Only a snapshot built with its own seed can identify the compiler.
    # A source checkout or an override may contain unpublished changes.
    lock = OIL_HOME / "oil.lock"
    seed = OIL_HOME / "bootstrap/seeds" / f"oil-{TARGET}"
    if not lock.is_file() or Path(OIL).resolve() != seed.resolve():
        return html, guide
    revision = lock.read_text().strip()
    if not re.fullmatch("[0-9a-f]{40}", revision):
        raise ValueError("Invalid Oil snapshot revision")
    shutil.copyfile(lock, out / "oil.lock")
    label = f'<a id="oil-build" href="./oil.lock?v={revision}">Oil {revision[:8]}</a>'
    html, count = re.subn("<!-- oil-build -->.*?<!-- /oil-build -->", label, html)
    if count != 1:
        raise ValueError("Expected one Oil build label")
    # Use the same Git snapshot as the binaries, even during a candidate check.
    readme = OIL_HOME / "bootstrap/README.md"
    title = readme.read_text().partition("\n")[0] if readme.is_file() else ""
    version = re.fullmatch(r"# Freestanding Oil ([0-9][0-9A-Za-z.+-]*)", title)
    oil = f"Oil {version[1]}" if version else f"Oil {revision[:8]}"
    html = html.replace('<span id="setup-oil">Oil</span>', f'<span id="setup-oil">{oil}</span>')
    note = f"This gallery used {oil} at {revision}.\nUse the oil.lock in your Crude checkout if it differs.\n"
    guide = guide.replace("\n## First run", f"\n{note}\n## First run", 1)
    for platform in ("Mac", "Windows"):
        heading = f"## Propose a {platform} app\n\n"
        guide = guide.replace(heading, heading + note + "\n", 1)
    base = "https://github.com/nearbycoder/oil/blob/"
    return tuple(text.replace(base + "main/", base + revision + "/") for text in (html, guide))


def write_onboarding(out):
    index = out / "index.html"
    html, guide = stamp_toolchain(out, index.read_text(), Path("llms.txt").read_text())
    blocks = re.findall(r"^```bash\n(.+?)^```$", guide, re.M | re.S)
    if len(blocks) != 1:
        raise ValueError("Expected one Bash setup block in llms.txt")
    # Embed the clipboard payloads to keep the click synchronous on mobile.
    payloads = {"setup-commands": blocks[0], "agent-context": guide}
    for prefix, platform, shell in (("mac", "Mac", "sh"), ("win", "Windows", "powershell")):
        brief = guide.partition(f"## Propose a {platform} app\n\n")[2].partition("\n## ")[0].strip()
        commands = re.findall(rf"^```{shell}\n(.+?)^```$", brief, re.M | re.S)
        if len(commands) != 1:
            raise ValueError(f"Expected one native {platform} build block in llms.txt")
        payloads[prefix + "-commands"] = commands[0]
        payloads[prefix + "-brief"] = brief
    for name, text in payloads.items():
        marker = f"<!-- {name} -->"
        if html.count(marker) != 1:
            raise ValueError(f"Expected one {marker} in the homepage")
        html = html.replace(marker, escape(text, quote=False))
    (out / "llms.txt").write_text(guide)
    index.write_text(html)


def pages(out, work):
    out.mkdir(parents=True)
    (out / ".nojekyll").touch()
    for folder in ("frames", "modules", "social"):
        (out / folder).mkdir()
    for ext in ("*.html", "*.css", "*.mjs", "*.svg"):
        for path in Path("site").glob(ext):
            shutil.copyfile(path, out / path.name)
    shutil.copyfile("docs/hd-LICENSE.txt", out / "hd-LICENSE.txt")
    write_onboarding(out)
    daybook = work / "daybook"
    subprocess.run(["tools/build-daybook.sh", daybook], check=True, timeout=60,
                   env={**os.environ, "OIL_HOME": str(OIL_HOME), "OIL": str(OIL)})
    artwork = build(work / "artwork", *SURFACE, "src/png.oil", *CONTROLS, *HD, "src/material.oil",
                    "src/bitmap.oil", "src/pixeldiff.oil", "site/cover.oil", "site/social.oil")
    (out / "frames/cover.png").write_bytes(compress(run(artwork))[0])
    write_preview(out, "", "gallery", (out / "index.html").read_text(), run(artwork, "gallery"),
                  "Crude component gallery. Three amber strokes form the Crude logo beside the title.")
    write_preview(out, "daybook/", "daybook", (daybook / "index.html").read_text(), run(artwork, "daybook"),
                  "Daybook, a project notebook. An open book with an orange ribbon beneath a setting sun.")
    demo_page = Path("site/demo.html.in").read_text()
    tours = walkthroughs()
    registry = build(work / "registry", "tools/registry.oil")
    compiler = build(work / "oil-wasm", *(OIL_HOME / "bootstrap/targets/wasm" / f"{stem}.oil"
                                           for stem in ("source", "binary", "compile")))
    gallery = work / "gallery"
    # Make a direct (unpinned) invocation use this same checkout for
    # native comparisons, even when the caller omitted OIL_HOME.
    subprocess.run(["tools/build-gallery.sh", gallery], check=True, timeout=60,
                   env={**os.environ, "OIL_HOME": str(OIL_HOME), "OIL": str(OIL)})
    entries = [line.split("|") for line in Path("site/catalog.txt").read_text().splitlines()
               if line and not line.startswith("#")]
    expected = set(json.loads(run(gallery, "--list-scenes", "--json"))) | STANDALONE.keys()
    if len(entries) != len(expected) or set(row[0] for row in entries) != expected:
        raise ValueError(f"Update site/catalog.txt for {expected ^ set(row[0] for row in entries)}")
    # Full-size designs use native coordinates. Compact models render at 2x.
    hd_cards = {row[0] for row in entries if row[1] == "Showcases"}
    if not hd_cards <= HIGHRES <= expected:
        raise ValueError("Check full-size designs in the catalog and examples/highres.txt")
    if tours.keys() - expected:
        raise ValueError(f"Unknown walkthroughs {tours.keys() - expected}")
    (work / "web-grid.oil").write_bytes(run("tools/density.sh", "--web"))
    (work / "grid.oil").write_bytes(run("tools/density.sh"))
    native = [work / "grid.oil", "src/density.oil", *HD, *CONTROLS]

    def build_scene(entry):
        name, category, title, hint = entry
        if not re.fullmatch(r"[a-z0-9-]+", name) or name in ("gallery", "daybook"):
            raise ValueError(f"Invalid demo slug: {name}")
        files = bundle(name, work)
        source = files[-1].read_text()
        hooks = "".join(k for k, f in zip("pthwm", ("pointer", "text", "hover", "wheel", "magnify"))
                        if f"fn {name}_scene_{f}(" in source)
        # Only skip scheduling if the hook is literally a constant false.
        idle = rf"^fn {name}_scene_tick\([^)]*\) -> bool(?: needs {{ native }})? {{\s*false\s*}}"
        animated = not re.search(idle, source, re.M)
        dispatch = work / f"{name}-dispatch.oil"
        code = run(registry, name, "--", hooks)
        if name == "material":
            # The web renderer chooses between resolved RGB and a material mask.
            code = code.replace(b"material_scene_paint()", b"material_render(cell(64) != 0)")
        dispatch.write_bytes(code)
        module = out / f"modules/{name}.wasm"
        run(compiler, "--runtime", *files, dispatch, "site/host.oil", "-o", module)
        if name in STANDALONE:
            extra = ["src/script.oil", "examples/playback.oil"] if name == "slider" else []
            driver = build(work / name, *native, *extra, f"examples/{name}.oil")
            args = []
            replay = STANDALONE[name].split()
        else:
            driver, args = gallery, [name]
            replay = Path(f"tests/{name}.replay").read_text().split()
        for tour in tours.get(name, []):
            # A refused action must leave the same tree as clock ticks alone.
            tokens = tour["tokens"]
            clock = [part for i, tok in enumerate(tokens) if tok == "at" for part in tokens[i:i+2]]
            if run(driver, "denied", name, *tokens) != run(driver, "tree", name, *clock):
                raise ValueError(f"Denied walkthrough changed {name}: {tour['title']}")
        checks = []
        ratio = 1 if name in HIGHRES else 2
        png_mode, rgb_mode = ("png", "rgb") if name in STANDALONE else ("png2x", "rgb2x")
        for steps in [[], replay, *(tour["tokens"] for tour in tours.get(name, []))]:
            if not steps or name in STANDALONE:
                packed, pixels, w, h = compress(run(driver, png_mode, *args, *steps))
                expected_size = {"console": (1488, 960), "list": (960, 768)}.get(name, (992, 736))
                assert (w, h) == expected_size, (name, w, h)
            else:
                pixels = run(driver, rgb_mode, *args, *steps)
                assert len(pixels) == w*h*3
            digest = hashlib.sha256(pixels).hexdigest()
            if not steps:
                revision = hashlib.sha256(module.read_bytes() + packed).hexdigest()[:12]
                (out / f"frames/{name}.png").write_bytes(packed)
                frame = work / f"{name}.rgb"
                frame.write_bytes(pixels)
                first, _, second = title.partition(" ")
                card = run(artwork, "demo", category, first, second, str(w), str(h), frame)
                frame.unlink()
                demo = demo_page.format(name=name, title=escape(title), hint=escape(hint))
                write_preview(out, f"demo/{name}/", name, demo, card,
                              f"Crude {category} beside the opening screen of the {title} demo.")
            mode = "a11y" if name == "slider" else "tree"
            checks.append([digest, json.loads(run(driver, mode, *args, *steps))])
        item = dict(name=name, category=category, title=title, hint=hint, hooks=hooks, replay=replay,
                    width=w, height=h, hidpi=True, pixelRatio=ratio, revision=revision, tours=tours.get(name, []),
                    animated=animated)
        return item, checks

    # Each worker owns its dispatch, module and preview. map preserves catalog order.
    items, reference = [], {}
    jobs = int(os.environ.get("CRUDE_BUILD_JOBS", min(4, os.cpu_count() or 1)))
    with ThreadPoolExecutor(max_workers=jobs) as pool:
        for item, checks in pool.map(build_scene, entries):
            items.append(item)
            reference[item["name"]] = checks
    (out / "catalog.json").write_text(json.dumps(items, ensure_ascii=False, separators=(",", ":")))
    version_assets(out, "gallery.mjs", ("catalog.json", "runtime.mjs", "renderer.mjs"))
    version_assets(out, "index.html", ("gallery.mjs", "style.css", "runtime.mjs", "renderer.mjs", "frames/cover.png"))
    (work / "reference.json").write_text(json.dumps(reference))
    subprocess.run(["node", "tests/pages.mjs", out, work / "reference.json"], check=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--reference-out", type=Path, help="save the native RGB hashes and trees for an Oil comparison")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        pages(args.output.resolve(), Path(tmp))
        if args.reference_out:
            with args.reference_out.open("xb") as dest:
                dest.write((Path(tmp) / "reference.json").read_bytes())
