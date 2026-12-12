"""Compare Oil output with two isolated Rune helpers at d14c951, without Cargo."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile


ROOT = Path(__file__).resolve().parents[1]
if len(sys.argv) != 2:
    raise SystemExit("Usage: python3 tests/keyed_reference.py PATH_TO_RUNE_D14C951")
RUNE = Path(sys.argv[1]).resolve() / "crates/rune/src/runtime"
KEYS = ["", "a", "a/b", "a%2Fb", "a%/b", "#", "#!", "#!!", "#!%/", "#0",
        "#02", "#p", "#p9", "#p9x", "#X", "##0", "123", "a/#0", "x y", None]
# Remove b. The surviving nodes can each be tab stops, independently.
NODES = [(0, "root"), (1, "group"), (2, "a"), (2, "b"), (2, "c"),
         (1, "other"), (2, "d")]


def rust_source():
    # Keep the reference functions verbatim. Omit the portal machinery
    # after node_path, which depends on the rest of the Rune crate.
    path = (RUNE / "commit/path.rs").read_text().split("fn push_portal_slot(")[0]
    path = path.rstrip().removesuffix("#[inline]")
    focus = (RUNE / "input/focus/mod.rs").read_text()
    rescue = "fn rescue(" + focus.split("fn rescue(", 1)[1].split("\n}", 1)[0] + "\n}"
    keys = ", ".join("None" if k is None else f"Some({json.dumps(k)})" for k in KEYS)
    return ("mod runtime { mod path {\n" + path + "\n}\n" + rescue +
            "\npub fn compare() { let keys = [" + keys + "];" + """
        for (j, key) in keys.into_iter().enumerate() {
            println!("{}", path::node_path("#0", key, j));
        }
        for mask in 0..64 {
            let stop = |i: usize| {
                let index = if i > 3 { i - 1 } else { i };
                (mask & (1 << index) != 0).then_some(index + 1)
            };
            println!("{}", rescue(true, 3, &[(1,5), (0,7)], &|_| None,
                                  &stop, &stop).unwrap_or(0));
        }
    }}
    fn main() { runtime::compare(); }
    """)


def oil_source():
    paths = []
    for j, key in enumerate(KEYS):
        call = ("keyed_plain(41000, 1, 0, 0, false)" if key is None else
                f"keyed_add(41000, 1, {json.dumps(key)}, 0, 0, false)")
        paths.append(f"let child{j} = {call};")
    add = []
    for version in range(2):
        add.append("keyed_begin(41000);")
        for i, (depth, key) in enumerate(NODES):
            if version and i == 3:
                continue
            bit = 1 << (i - int(i > 3))
            stop = f"(mask & {bit}) != 0" if version else "true"
            add.append(f'let item{version}_{i} = keyed_add(41000, {depth}, "{key}", 0, 0, {stop});')
        add.append(f"let commit{version} = keyed_commit(41000, true, true);")
        if not version:
            add.append("let focus = keyed_focus(41000, 4, true);")
    # Full-width results take two live slots. Release the path fixtures
    # before generating the focus cases in the same workspace.
    return """
    fn compare_paths() -> unit needs { native, stdout } {
        let init = keyed_init(41000, 32);
        keyed_begin(41000);
        let root = keyed_plain(41000, 0, 0, 0, false);
    """ + "\n".join(paths) + """
        let commit = keyed_commit(41000, true, true);
        let t = keyed_live(41000);
        for i in range(minus(cell(t), 1)) { keyed_path(t, plus(i, 2)); print("") };
    }
    fn main() -> unit needs { native, stdout } {
        compare_paths();
        for mask in range(64) {
    """ + "\n".join(add) + """
            print(keyed_focused(41000))
        }
    }
    """


with tempfile.TemporaryDirectory() as tmp:
    scratch = Path(tmp)
    rust = scratch / "reference.rs"
    oil = scratch / "compare.oil"
    rust.write_text(rust_source())
    oil.write_text(oil_source())
    subprocess.run(["rustc", "--edition=2021", "-Adead_code", "-Aunused_imports",
                    rust, "-o", scratch / "ref"], check=True)
    subprocess.run([os.environ.get("OIL", "../oil/bootstrap/seeds/oil-linux-x64"), "build",
                    "src/surface.oil", "src/keyed.oil", oil, "-o", scratch / "test"],
                   cwd=ROOT, check=True)
    expected = subprocess.check_output([scratch / "ref"])
    actual = subprocess.check_output([scratch / "test"])
    if actual != expected:
        raise SystemExit(f"Rune {expected!r}\nCrude {actual!r}")
    print(f"Matched {len(KEYS)} paths and 64 focus rescue cases")
