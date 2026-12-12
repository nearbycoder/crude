# Keeping Crude in sync with Oil

[oil.lock](../oil.lock) contains one full Oil commit ID. The native gallery,
the main tests and the Pages builder use its Linux seeds, fixed-point
library and Wasm compiler. Git supplies the files directly from that
commit. Pulling Oil or editing its sources does not change these builds.
The [live gallery](https://nearbycoder.github.io/crude/oil.lock) publishes
its own copy of the lock.

The maintainer's scheduled check looks at Oil's published `main` branch
every six hours. It defers updates while Crude has local edits. The
schedule runs separately from the repository.

## Check a candidate

Use a trusted Oil clone with both revisions available. The following
commands fetch the published branch into the sibling clone without
switching branches or touching its working files.

```sh
git -C ../oil fetch origin main
tools/check-oil.sh FETCH_HEAD
```

Omit the revision to test the sibling's committed HEAD. Set `OIL_HOME`
to another Git clone if needed. The checker resolves the requested
revision once, ignores compiler overrides and works in temporary
directories. It needs the [Pages build tools](pages.md#build-and-check)
and `sha256sum`.

1. Verify the seed checksums and rebuild both Linux compilers from the
   candidate's own source. Require identical binaries.
2. Build Crude with each revision. Compare native and Wasm pixel hashes and
   accessibility trees at setup, after replay and after each walkthrough.
   Run the candidate Wasm again against the locked native results. This
   catches changes shared by both new backends. The same Crude sources
   supply both sides of the comparison.
3. Run [the native suite](../tests/verify.sh) and the optional comparisons
   selected below. Any failure stops the update.

| Environment | Additional coverage |
|---|---|
| `QEMU_AARCH64` | Execute ARM64 tests on x64 and compare output from both seeds. Set `LD_LIBRARY_PATH` if the emulator needs local libraries. |
| `XVFB` | Exercise window input, readback and inspection on an isolated X server. |
| `PLAYWRIGHT_MODULE` or `CHROMIUM` | Run the browser suite with Playwright and Chromium, including WebGPU and WebGL 2 readback. |
| `RUNE` | Run [the reference comparisons](rune.md#reference-checks) using a clean Rune checkout at d14c951 and the Rust test tools. |

The checker reports skipped suites. Review Oil changes before using its
seeds. Checksums and self-builds establish consistency. See [Oil's
provenance notes](https://github.com/nearbycoder/oil/tree/main/bootstrap#verification-and-provenance)
for independent verification.

## Advance the lock

```sh
tools/check-oil.sh --update FETCH_HEAD
git diff -- oil.lock
```

This runs the checks before writing the lock. It requires a descendant
of the current pin and skips revisions that leave the compiler, seeds,
fixed library and Wasm target unchanged. It leaves commits and
[publication](pages.md#publish) to the maintainer. When a comparison
fails, keep the last tested revision and investigate the first failing
scene or generated test. The [offline tests](../tests/oil.sh) simulate
local edits, a damaged seed, unchanged inputs and a rollback attempt in
temporary Git repositories.

For local experiments, setting `OIL_HOME` selects that working tree for
`tools/build-gallery.sh`, `tests/verify.sh` and `tests/rune.sh`. Setting
`OIL` overrides the host compiler. Unset both variables to return to the
lock. To extract the lock from a different clone for native development,
use `OIL_HOME=/path/to/oil tools/oil-snapshot.sh out/toolchain` with a
fresh destination, then set `OIL_HOME` to the extracted directory.
`tools/pages.sh` always reads the lock from Crude.

## Shared language limits

Linux and Wasm preserve all 64 bits of a numeric `result` payload between
Oil functions. A local `result` uses two slots, one for the tag and one for
the payload. Both compilers allow 64 slots per function. Wasm counts the
peak number of slots of each type separately, including temporaries.
Split large fixtures into functions to release slots between phases, as
in the [keyed view tests](../tests/keyed_reference.py).

The [gallery host](../site/host.oil) handles results inside Oil and
writes a status code to cell 69 for JavaScript. If you export a function
that passes a `result` directly to JavaScript, the default Wasm interface
packs the tag and a 63-bit payload into one word. Use
[`--wide-results`](https://github.com/nearbycoder/oil/blob/07b14d6ead15143dac2b9739de4f89408eaf2653/bootstrap/targets/wasm/README.md#result-abi)
to pass the tag and full payload separately.
