# UTF-8 byte map

The [example](../examples/utf8.oil) inspects `Aé雪🌒`. Its four scalars
occupy 1, 2, 3 and 4 bytes. Use `left` and `right` to step, `home` and
`end` to jump, or tap any byte to move to the start of its scalar.
The highlighted bytes appear in binary below, with prefix bits in amber
and payload bits in ivory. The [replay](../tests/utf8.replay) taps the
second byte of `é` and steps twice to the moon at byte 6. The JSON tree
reports zero-based `caretByte` and `caretScalar`. The visual ordinal
starts at 1.

## API

[The module](../src/utf8.oil) takes a caller-owned span `(base, size)`
of Oil cells, one byte per cell including NUL. All offsets are zero-based
and relative to the span. The caller owns the storage and must keep it
separate from live UI data. No allocation or scratch space is required.

- `utf8_validate(base, size)` returns `ok(scalarCount)` or the start
  offset of the first malformed sequence in `err(offset)`. An invalid
  workspace span returns `err(4194305)`.
- `utf8_width(scalar)` returns 1–4 or zero for a non-scalar.
  `utf8_encode(base, capacity, scalar)` returns the number of bytes
  written and leaves the span unchanged on failure.
  `utf8_decode(base, size, offset)` checks just one scalar.
- `utf8_byte_offset(base, size, index)` and
  `utf8_scalar_index(base, size, offset)` validate the entire span
  and convert between scalar and byte positions, including the end.
- After validation, use `utf8_is_boundary(base, size, offset)` for a
  boolean test. With the same arguments, `utf8_floor` snaps to the
  preceding or current boundary. `utf8_previous` and `utf8_next`
  require a boundary and stop at the ends. These constant-time operations
  assume the validated cells have remained unchanged.

Except for validation, result errors are 1 for invalid spans, insufficient
capacity or out-of-range positions and 2 for malformed data, invalid
scalars or positions inside a scalar. The codec follows
[RFC 3629](https://www.rfc-editor.org/rfc/rfc3629.html#section-4).
It rejects overlong encodings, surrogate values, truncation, stray
continuations and values above U+10FFFF.

[Rune's editor tests](https://github.com/anomalyco/rune/blob/d14c95174d9eaa414724c7c3fc16035a522790fd/crates/rune-edit/src/tests.rs#L901-L918)
check caret byte boundaries. This module covers that invariant for scalar
movement. Combining marks and joined emoji can have several caret stops.
Grapheme and word segmentation, normalization, shaping and bidirectional
navigation are outside this example. The [tests](../tests/utf8.oil)
round-trip every scalar and check malformed input, permissions and geometry.
