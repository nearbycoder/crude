# PNG assets

Load a PNG alongside scripted input or in the desktop gallery. The source
remains available when you switch away from the bitmap scene and back.
The input file is separate from stdin, so a script or X11 cookie can
still arrive over a pipe.

```sh
mkdir -p out
tools/build-gallery.sh out/gallery
out/gallery --scene bitmap --image examples/slider.png --script - --tree - <<'JSON'
[{"type":"tap","x":200,"y":155}]
JSON
out/gallery --scene bitmap --image examples/console.png --snap out/import.png
```

The tap zooms into a 248 × 184 crop at (71, 78). Use the same controls
as the [built-in landscape](bitmap.md). For X11, append `--image FILE`
after the socket and optional `--cookie`. The gallery begins on the
bitmap page. The detached bitmap scene and the browser are the only
scenes that accept `--image`.

## API

Compile [surface](../src/surface.oil), [PNG output](../src/png.oil),
[inflate](../src/inflate.oil), [image](../src/image.oil) and
[bitmap](../src/bitmap.oil) before the caller. An active framebuffer and
the image buffer must occupy disjoint regions.

```oil
fn show(path: bytes) -> unit needs { native, fs } {
    let start = 1000000;
    let matte = rgb(27, 28, 30);
    surface(496, 368, matte);
    match image_load(path, start, 3194304, matte) {
        ok(count) {
            ensure(bitmap_draw(image_pixels(start), count, image_width(start),
                0, 0, width(), height(), "fit"), "invalid placement")
        }
        err(code) { let stopped = fault("PNG import failed", code); }
    }
}
```

`image_load` reads a complete regular file using Oil's `file_read`.
The base must be past the active framebuffer. The supplied capacity
includes 2,048 metadata and scratch cells, then enough room for the
larger of the following two sizes in bytes, one byte per cell.

- The complete file.
- The combined IDAT payloads plus the uncompressed scanlines, including
  one filter byte per row.

On success, `image_width` and `image_height` give pixel dimensions.
`image_pixels` gives the first of the returned number of packed RGB cells.
Keep the storage reserved while drawing the image. The loader reuses
the PNG encoder's CRC table. On failure discard the entire scratch
region. Error 22 covers a bad span, unsupported format, invalid data
or insufficient space for decompression. File errors retain their errno,
including 2 for a missing file and 27 for an oversized input.

## Format limits

The reader supports non-interlaced, 8-bit grayscale, RGB, indexed color,
grayscale with alpha and RGBA. It handles palette transparency, transparent
sample keys, all five [PNG filters](https://www.w3.org/TR/png-3/#9Filters)
and consecutive IDAT chunks. It checks chunk CRCs, the zlib header,
the Adler checksum and the expected decompressed length. The
[DEFLATE decoder](../src/inflate.oil) implements stored, fixed-code and
dynamic-code blocks from [RFC 1951](https://www.rfc-editor.org/rfc/rfc1951).
It has no runtime dependency on zlib.

Each side is limited to 8,192 pixels and the total must fit the caller's
allocation. Alpha is composited onto the supplied matte in encoded RGB.
Color profiles, animation, interlacing and other sample depths are outside
this implementation. The loader skips unrecognized ancillary metadata.
It validates the fields needed to decode pixels.

[Format tests](../tests/image.py) generate independent binary fixtures with
Python's standard library and compare the Oil output with expected pixels.
[Gallery tests](../tests/gallery.sh) also decode the checked-in gallery PNG,
check a full RGB round trip, exercise a zoom with stdin, and use
[Pixeldiff](pixeldiff.md) to check the resulting frames across targets.
