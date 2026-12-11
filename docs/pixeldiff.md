# Compare two Crude snapshots

[Pixeldiff](../examples/pixeldiff.oil) compares two raw RGB24 files without a
display, child processes or external libraries. Use a freestanding Linux x64
or ARM64 [Oil seed from 2c1d73d or later](https://github.com/nearbycoder/oil/commit/2c1d73d4d8e08190734cdee8c941f2c8c1c35a35).
The example below runs from the Crude root on x64. Set `OIL` to the ARM64
seed on an ARM64 host.

## Replay a known change

```sh
oil=${OIL:-../oil/bootstrap/seeds/oil-linux-x64}
d=$(mktemp -d)
"$oil" build src/surface.oil src/pixeldiff.oil examples/pixeldiff.oil -o "$d/pixeldiff"
"$oil" build src/surface.oil src/text.oil src/png.oil src/ui.oil src/widgets.oil \
    src/slider.oil src/script.oil examples/playback.oil examples/slider.oil -o "$d/slider"
"$d/slider" --rgb "$d/before.rgb"
"$d/slider" --script examples/playback.json --at 0.2 --rgb "$d/mid.rgb"
"$d/slider" rgb grab 148 126 move 178 126 > "$d/manual.rgb"

"$d/pixeldiff" --size 496x368 "$d/manual.rgb" "$d/mid.rgb"
status=0
"$d/pixeldiff" --size 496x368 --tolerance 2 "$d/before.rgb" "$d/mid.rgb" || status=$?
test "$status" = 1
```

The manual drag matches the timed frame exactly. Comparing the initial frame
to the timed frame finds 765 outliers. The second command prints this JSON on
one line.

```json
{"status":"different","width":496,"height":368,"tolerance":2,"different_pixels":765,"outlier_pixels":765,"max_channel":213,"sum_abs":298818,"bounds":[137,99,436,139],"first":{"x":428,"y":99,"expected":[255,189,76],"actual":[42,36,27]}}
```

## Input and results

```text
pixeldiff --size WIDTHxHEIGHT [--tolerance N] EXPECTED.rgb ACTUAL.rgb
```

Use the same physical dimensions for both captures. Each file must contain
exactly `width * height * 3` bytes, starting at the top left, row by row, in
red, green, blue order. Width is 1–2048 and height is 1–2016. Use at most
four decimal digits per dimension and three for the tolerance (0–255,
default 0). Prefix filenames starting with `--` with `./`.

| Exit | Result |
| --- | --- |
| 0 | JSON with `"status":"match"`. All channels are within tolerance. |
| 1 | JSON with `"status":"different"`. At least one pixel exceeds tolerance. |
| 2 | Invalid arguments or input. A diagnostic goes to stderr and no comparison is printed. |

Both files are checked through EOF before any report is written. On a length
error the diagnostic identifies the file by role and the zero-based offset
of the first missing or extra byte. Open and read errors include the role
and Linux errno. Argument positions start at 1.

- `different_pixels` counts pixels with any change. `max_channel` is the
  largest absolute byte difference and `sum_abs` sums all channel differences.
  These three values include changes within tolerance.
- `outlier_pixels` counts a pixel once if **any** channel's absolute difference
  is greater than N. A difference of exactly N passes.
- `bounds` covers the outliers in zero-based pixel coordinates
  `[left, top, right, bottom]` with exclusive right and bottom edges.
  `first` identifies the first outlier in scan order and both RGB triples.
  Both fields are `null` when there are no outliers.

## Reference and limits

At Crude's pinned Rune revision, [rune-ref](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-ref/src/compare.rs)
checks the maximum channel difference and records the first pixel over
tolerance. [Rune's renderer diagnostic](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-render/src/pixel_check.rs)
counts every changed pixel and separately tracks bounds for changes over
2. Use `--tolerance 2` to get those two counts for RGB. The renderer fails
on any difference, while this CLI uses the chosen tolerance for its exit status.

For the two RGB metrics in [Rune's gallery comparison](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/scripts/kit-diff.py),
use `--tolerance 24` on equal-sized captures. With `p = width * height`,
the percentage of visibly different pixels is `100 * outlier_pixels / p`
and the similarity percentage is `100 * (1 - sum_abs / (765 * p))`.

[Rune's headless frames](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune/src/tooling/headless/rgba.rs)
include alpha. This tool only reads Crude's `rgb` or `--rgb` bytes. It has
no PNG decoder, alpha comparison, color conversion, resizing or node/source
attribution. Headerless files cannot reveal a wrong shape with the same
pixel count. The tests establish Crude behavior on two targets without
claiming pixel equality with Rune.

## Embedding and verification

Compile [the library](../src/pixeldiff.oil) after `src/surface.oil`.
`pixeldiff(base, width, height, tolerance, expected_path, actual_path)`
returns the outlier count. Call `pixeldiff_json(base)` to write the report.
The reader replaces stdin and leaves it at EOF on the second file. Invalid
arguments and input terminate the process with status 2.

Reserve `4096 + width * height` consecutive cells from `base` for the
statistics, a 4,080-byte input block and one packed reference pixel per cell.
The standalone CLI uses cells 61,440–65,535 followed by pixels at 65,536
through at most 4,194,303. This overlaps the renderer and host buffers.
Run the CLI separately or supply a disjoint range when embedding.

Run `python3 tests/pixeldiff.py` with Python 3.9+ and the optional `OIL`
override. Set `QEMU_AARCH64` on x64 for ARM64 coverage. The test uses the
adjacent ARM64 seed under QEMU when present and otherwise cross-compiles.
It checks a separate RGB calculation, boundary sizes up to 2048 × 2016,
file errors, workspace reuse and the Playback comparison above.
