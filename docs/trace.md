# Motion traces

Capture the position of a moving control and the exact extent of the pixels
that changed since the last sample. The clock, input handlers and renderer
are shared with [frame strips](strip.md) and single snapshots.

```sh
tools/build-gallery.sh out/gallery
out/gallery --scene motion --trace out/ride.jsonl --frames 16 --fps 8
out/gallery --scene precision --script - --trace - --frames 6 --fps 10 <<'JSON'
[{"type":"drag","x":248,"y":144,"dx":100,"dur":0.4}]
JSON
```

Use a new file or `-` for stdout. Set `--frames` to 1 through 9999.
The default sampling rate is 60 Hz. Choose `--fps` from 1 through 1000.
`--start` accepts seconds and rounds to the nearest frame. Input at the
sample time takes effect before painting. A trace always covers the full
view. It excludes `--at`, `--crop`, `--every`, `--cols` and other outputs.

The first line is a JSON header with the dimensions, frequency and clock.
Each subsequent line is one frame. Crude uses a subset of the
[Rune motion trace fields](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune/src/tooling/trace/frame.rs)
and adds RGB measurements.

| Field | Meaning |
|---|---|
| `t`, `n`, `scene` | Milliseconds, sample count (one) and active scene |
| `k` | Set to 1 on the initial frame |
| `m` | Metadata for newly visible elements, keyed by numeric ID |
| `g` | IDs to remove when changing scenes |
| `e` | Changed elements as `[id,x,y,width,height,opacity,radius,flags]`. Retain previous values for other elements. |
| `changedPixels` | Number of pixels with at least one changed RGB channel |
| `dirtyPx` | Smallest enclosing pixel rectangle as `[left,top,right,bottom]` with exclusive right and bottom edges, or `null` for no changes |

The first sample counts the entire surface. All scenes report a root
rectangle. Motion, Spring, Pitch Lab and Scroll also identify the cable car,
spring mass, three handles and scroll thumb respectively. North Head
tracks the station log with a zero-width rectangle when hidden. The host translates
rectangles to window coordinates in the browser. Pixel changes include
the entire browser, including its sidebar. An empty element array with
nonzero pixel changes is possible when an element changes color or text.

This is a sampled view of selected model geometry. There is no general
retained tree or replay of Rune traces. The tracer uses Oil's pixel storage
for one previous frame and 40 words per sample. It validates the script
before opening the destination. [The regression test](../tests/trace.py)
checks the reported bounds against independently rendered RGB frames.
