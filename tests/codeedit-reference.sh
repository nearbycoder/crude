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
use rune::{Key, KeyEvent, KeyPlatform, Mods};
RS
cat >>"$work/src/main.rs" <<'RS'
fn main() {
    for s in ["", "one\ntwo\nthree", "  x:", "  fn() {}", "\t []", "  x\n\ty\n   ", "\n\n", "x( )", "abc\n", "  {  }", "foo.bar_baz qux", "can't 1,000.50", "a // b  \n\t c", "1;2 -- x"] {
        for a in 0..=s.len() {
            for c in 0..=s.len() {
                for op in 0..9 {
                    let mut t = rune::TextEdit::new(s);
                    t.set_selection(a, c);
                    let style = IndentStyle::Spaces(4);
                    match op {
                        0 => { indent_selection(&mut t, style); }
                        1 => { outdent_selection(&mut t, style); }
                        2 => auto_indent_enter(&mut t, style),
                        _ => {
                            let key = match op {
                                3 | 5 => Key::Left, 4 | 6 => Key::Right,
                                7 => Key::Backspace, _ => Key::Delete,
                            };
                            let mods = Mods { ctrl: true, shift: matches!(op, 5 | 6), ..Mods::default() };
                            t.key_in_on(&KeyEvent { key, mods }, None, KeyPlatform::Linux);
                        }
                    }
                    println!("{} {} {:?}", t.anchor, t.focus, t.text);
                }
            }
        }
    }
}
RS
cat >"$work/probe.oil" <<'OIL'
fn codeedit_probe_key(k: u64) -> bytes {
    if k < 3 { if k == 0 { "tab" } else { if k == 1 { "back" } else { "enter" } } } else {
        if k < 5 { if k == 3 { "ctrl+left" } else { "ctrl+right" } } else {
            if k < 7 { if k == 5 { "ctrl+shift+left" } else { "ctrl+shift+right" } } else {
                if k == 7 { "ctrl+backspace" } else { "ctrl+delete" }
            }
        }
    }
}
fn codeedit_probe(s: bytes) -> unit needs { native, stdout } {
    let b = 41000;
    for a in range(plus(len(s), 1)) {
        for c in range(plus(len(s), 1)) {
            for k in range(9) {
                let init = codeedit_init(b, 100, 1, 20, 3, 4, s);
                let place = codeedit_select(b, a, c, true);
                let key = codeedit_probe_key(k);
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
    codeedit_probe("\n\n"); codeedit_probe("x( )"); codeedit_probe("abc\n"); codeedit_probe("  {  }");
    codeedit_probe("foo.bar_baz qux"); codeedit_probe("can't 1,000.50");
    codeedit_probe("a // b  \n\t c"); codeedit_probe("1;2 -- x")
}
OIL
"${OIL:-../oil/bootstrap/seeds/oil-linux-x64}" build src/{surface,text,png,ui,widgets,list,slider,codeedit}.oil "$work/probe.oil" -o "$work/probe"
"$work/probe" >"$work/actual"
(cd "$work" && cargo run --quiet -j 2) >"$work/expected"
diff -u "$work/expected" "$work/actual"
echo "Matched $(wc -l <"$work/actual") Rune edits including anchor and caret"
