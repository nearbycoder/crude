#!/usr/bin/env bash
# Optional comparison against the pinned Rune sources. Build entirely in a
# temporary Cargo project, leaving both source trees unchanged.
set -euo pipefail
cd "$(dirname "$0")/.."
ref=$(cd "${1:?pass the Rune checkout at d14c951}" && pwd)
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
mkdir "$work/src"
cp "$ref/Cargo.lock" "$work/"
cat >"$work/Cargo.toml" <<TOML
[package]
name = "codeedit-compare"
version = "0.1.0"
edition = "2024"
[dependencies]
rune-edit = { path = "$ref/crates/rune-edit" }
[patch.crates-io]
parley_engine = { path = "$ref/vendor/parley_engine" }
TOML
cat >"$work/src/main.rs" <<RS
#![allow(dead_code)]
extern crate rune_edit as rune;
#[path="$ref/crates/rune-kit-core/src/code_editor/edit.rs"] mod edit;
#[path="$ref/crates/rune-kit-core/src/code_editor/brackets.rs"] mod brackets;
use edit::*;
RS
cat >>"$work/src/main.rs" <<'RS'
fn main() {
    for s in ["", "one\ntwo\nthree", "  x:", "  fn() {}", "\t []", "  x\n\ty\n   ", "\n\n", "x( )", "abc\n", "  {  }"] {
        for a in 0..=s.len() {
            for c in 0..=s.len() {
                for op in 0..3 {
                    let mut t = rune::TextEdit::new(s);
                    t.set_selection(a, c);
                    let style = IndentStyle::Spaces(4);
                    match op {
                        0 => { indent_selection(&mut t, style); }
                        1 => { outdent_selection(&mut t, style); }
                        _ => auto_indent_enter(&mut t, style),
                    }
                    println!("{} {} {:?}", t.anchor, t.focus, t.text);
                }
            }
        }
    }
}
RS
cat >"$work/probe.oil" <<'OIL'
fn codeedit_probe(s: bytes) -> unit needs { native, stdout } {
    let b = 41000;
    for a in range(plus(len(s), 1)) {
        for c in range(plus(len(s), 1)) {
            for k in range(3) {
                let init = codeedit_init(b, 100, 1, 20, 3, 4, s);
                let place = codeedit_select(b, a, c, true);
                let key = if k == 0 { "tab" } else { if k == 1 { "back" } else { "enter" } };
                match codeedit_key(b, key, true) {
                    ok(pos) { ensure(pos == codeedit_caret(b), "caret mismatch") }
                    err(code) { let stopped = fault("edit failed", code); }
                };
                write(codeedit_anchor(b)); write(" "); write(codeedit_caret(b)); write(" ");
                codeedit_write(b); print("")
            }
        }
    }
}
fn main() -> unit needs { native, stdout } {
    codeedit_probe(""); codeedit_probe("one\ntwo\nthree"); codeedit_probe("  x:");
    codeedit_probe("  fn() {}"); codeedit_probe("\t []"); codeedit_probe("  x\n\ty\n   ");
    codeedit_probe("\n\n"); codeedit_probe("x( )"); codeedit_probe("abc\n"); codeedit_probe("  {  }")
}
OIL
"${OIL:-../oil/bootstrap/seeds/oil-linux-x64}" build src/{surface,text,png,ui,widgets,list,slider,codeedit}.oil "$work/probe.oil" -o "$work/probe"
"$work/probe" >"$work/actual"
(cd "$work" && cargo run --quiet -j 2) >"$work/expected"
diff -u "$work/expected" "$work/actual"
echo "Matched $(wc -l <"$work/actual") Rune edits including anchor and caret"
