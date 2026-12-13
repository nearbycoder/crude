# Rendering and gallery performance

Crude checks output before comparing speed. Each timing below is a median
of 40 runs per version on one Linux x64 machine (Ryzen AI Max+ 395).
Both programs used [Oil v0.2.0](https://github.com/nearbycoder/oil/tree/v0.2.0) and ran on the same logical CPU,
alternating which ran first. The baseline was
[Crude 860a1c6](https://github.com/nearbycoder/crude/commit/860a1c642f2572e2612486e943a921f7d059d0f7).
Other workloads were running, so small differences can be noise.

| 992 × 736 demo | Native PNG before | Native PNG after | Wasm paint before | Wasm paint after |
|---|---:|---:|---:|---:|
| Button | 51.70 ms | 16.72 ms | 6.80 ms | 4.79 ms |
| Spreadsheet | 68.19 ms | 22.04 ms | 8.26 ms | 5.66 ms |
| Liquid metal | 86.51 ms | 34.06 ms | 11.52 ms | 10.46 ms |
| Inbox | 89.28 ms | 37.28 ms | 14.08 ms | 13.59 ms |

The native command is `png2x`. It includes process startup, rendering,
encoding and writing to a temporary file. The Wasm test runs an already
loaded demo under Node.js 26.11.1. It includes Oil drawing and RGBA
conversion. It excludes compilation, browser layout, texture upload and
screen presentation. Neither measurement predicts a device's frame rate.

## Reproduce a comparison

Keep the two executables and static directories on the same machine.
Use [the native build](../README.md#component-gallery) and
[Pages build](pages.md#build-and-check) at each revision. Pass the
paths printed by the Pages builds as the last two arguments below.

```sh
python3 tools/benchmark.py out/old-gallery out/new-gallery --rounds 40 --replays
node tools/benchmark.mjs out/old-public out/new-public
```

The [native benchmark](../tools/benchmark.py) warms each binary once per
command. It compares every output byte outside the timed region and exits
on any difference. The optional replay sweep compares 77 scenes at both
sizes before and after recorded input. The [Wasm benchmark](../tools/benchmark.mjs)
warms up ten frames and compares all four channels on every measured frame.
Run the [full checks](oil.md#check-a-candidate) for trees, GPU paths,
gesture handling, mobile controls and cross-architecture coverage.

## What changed in the 40 passes

### Output and drawing

1. Calculate the PNG source address once per scanline.
2. Keep the CRC in a local value across each RGB triple.
3. Reduce the Adler sums at row boundaries and at the end of the stream.
4. Reserve room for a whole pixel before buffering its three PNG bytes.
5. Batch raw output in groups of up to 1,365 pixels on both surfaces.
6. Clear the logical surface directly before setting up the packed grid.
7. Derive one symmetric inset per rounded panel row, then clip the span.
8. Skip invisible bitmap text rows, columns and letters.
9. Paint single-pixel bitmap marks without constructing a panel.
10. Mask the background once when clearing the 2× surface.
11. Reuse a masked color for the four stores in a logical pixel block.
12. Move circle centers and vertical squared distances out of inner loops.
13. Avoid division for samples outside the antialiasing band.
14. Clip strokes on the minor axis before projecting samples.
15. Reuse glyph row and coverage addresses during outline conversion.
16. Skip empty scans and clip glyph painting to visible rows and columns.

### Wasm and display

17. Reuse a bounded UTF-8 input buffer and reject partial encodings.
18. Pass pointer phases as numbers so dragging consumes no string snapshots.
19. Reuse a growable byte buffer for accessibility JSON.
20. Convert each pixel to RGBA with one word store.
21. Keep material-mask handling out of the normal pixel loop.
22. Allocate and upload the extra light-ramp row only for Liquid metal.
23. Omit material shader code and uniforms from ordinary GPU pipelines.
24. Reuse typed arrays for WebGL uploads and WebGPU material parameters.
25. Reuse Canvas ImageData until the model changes.
26. Release graphics resources when backend initialization fails.

### Gallery and delivery

27. Skip recurring frames for the 49 constant-false clock hooks.
28. Suspend frame requests and reset elapsed time when returning from a hidden tab.
29. Apply inputs in order and combine their paints at the next display frame.
30. Avoid measuring canvas bounds for unhandled pointer moves.
31. Refresh the inspector without repainting the canvas or replacing identical JSON.
32. Continue from a clean replay prefix when stepping forward.
33. Update only the old and new current-step markers.
34. Index search text and routes once, then change visibility only when needed.
35. Preload the runtime and renderer with the same content hashes as their imports.
36. Stream Wasm compilation on compatible servers and share pending loads.
37. Limit cached modules to eight and detach closed viewers and replay callbacks.
38. Exclude native image writers from Wasm and compact the catalog JSON.
39. Build independent scenes concurrently while retaining catalog order.
40. Reuse the RGB comparison buffer and check opacity on every verified frame.

[Output tests](../tests/output.py) construct the expected files independently,
including the widest supported PNG row and RGB flush boundaries. The
[browser tests](../tests/pages-browser.mjs) check that a three-key burst
changes focus and selection with one paint, then exercise forward stepping,
backward seeking and cleanup. These checks avoid machine-specific time limits
on individual frames.
