"""Compare with a local Rune d14c951 checkout, without a Cargo build."""

import json
import math
import os
from pathlib import Path
import subprocess
import sys
import tempfile


def project(node):
    """Only the shared fields of the kit and Crude accessibility trees."""
    result = {k: node[k] for k in ("role", "key", "controls") if k in node}
    if "label" in node:
        result["name"] = node["label"]
    if node.get("actions"):
        result["actions"] = node["actions"]
    if node["role"] == "button":
        result["states"] = (["disabled"] if node["disabled"] else []) + [
            "expanded" if node["expanded"] else "collapsed"
        ]
    if "children" in node:
        result["children"] = [project(child) for child in node["children"]]
    return result


def compare(ref, tmp):
    # Compile the actual pure step implementation and Effects type. The
    # builder below that implementation depends on the rest of Rune.
    crates = ref / "crates"
    state = (crates / "rune-headless/src/disclosure.rs").read_text()
    machine = crates / "rune-core/src/machine.rs"
    rust = tmp / "reference.rs"
    rust.write_text(
        f'#[path = r"{machine}"] mod machine;\nuse machine::Effects;\n'
        + state[state.index("/// Phase of"):state.index("/// Headless disclosure builder")]
        + """
fn main() {
    use DisclosureEvent::*;
    for open in [false, true] {
        for event in [Open, Close, Toggle, Escape, OutsidePress] {
            let mut state = DisclosureState::new(open);
            let effects = state.step(event);
            let effect = match effects {
                Effects::None => 0,
                Effects::One(DisclosureEffect::FocusContent) => 1,
                Effects::One(DisclosureEffect::FocusTrigger) => 2,
                _ => panic!("unexpected effects"),
            };
            println!("{} {}", state.is_open() as u8, effect);
        }
    }
}
"""
    )
    subprocess.run(["rustc", "--edition=2024", "-Adead_code", rust, "-o", tmp / "rust"], check=True)
    expected = subprocess.check_output([tmp / "rust"], text=True).splitlines()
    oil = tmp / "check.oil"
    oil.write_text(r"""
fn disclosure_check(open: bool, event: bytes) -> unit needs { native, stdout } {
    disclosure_init(41000, 1, false, true, 0);
    disclosure_add(41000, 1, open, false);
    match disclosure_step(41000, 0, event, true) {
        ok(effect) {
            write(if disclosure_open(41000, 0) { "1 " } else { "0 " });
            print(effect)
        }
        err(code) { let failed = fault("transition", code); }
    }
}

fn main() -> unit needs { native, stdout } {
    for i in range(2) {
        disclosure_check(i == 1, "open");
        disclosure_check(i == 1, "close");
        disclosure_check(i == 1, "toggle");
        disclosure_check(i == 1, "escape");
        disclosure_check(i == 1, "outside")
    };
    disclosure_init(41000, 1, false, true, 300);
    disclosure_add(41000, 34, false, false);
    for ms in range(2001) {
        let changed = disclosure_tick(41000, ms);
        if ms == 0 || ms == 1000 || ms == 1074 || ms == 1211 {
            let event = disclosure_key(41000, "enter", true);
        };
        print(disclosure_progress(41000, 0))
    };
    disclosure_init(41000, 2, false, true, 0);
    disclosure_add(41000, 20, false, false);
    disclosure_add(41000, 20, false, true);
    for j in range(2) {
        disclosure_item_begin(41000, 0, "General", "", true);
        if disclosure_open(41000, 0) { write("{\"role\":\"label\",\"label\":\"Name and icon\"}") };
        disclosure_item_end(41000, 0, true);
        print("");
        disclosure_item_begin(41000, 1, "Advanced", "", true);
        disclosure_item_end(41000, 1, true);
        print("");
        let event = disclosure_action(41000, 0, "expand", true);
    };
    disclosure_item_begin(41000, 0, "Details", "", false);
    disclosure_item_end(41000, 0, false);
    print("")
}
""")
    files = ["src/surface.oil", "src/text.oil", "src/disclosure.oil", oil]
    compiler = os.environ.get("OIL", "../oil/bootstrap/seeds/oil-linux-x64")
    subprocess.run([compiler, "build", *files, "-o", tmp / "oil"], check=True)
    actual = subprocess.check_output([tmp / "oil"], text=True).splitlines()
    assert len(expected) == 10 and actual[:10] == expected, (actual[:10], expected)
    print("All 10 phase/event pairs match Rune DisclosureState::step")

    # Independent double-precision critical spring with velocity carried
    # across target changes. Compare every millisecond, including reversals.
    assert len(actual) == 2016
    omega = math.tau / 300
    position = velocity = target = worst = 0
    for ms, result in enumerate(actual[10:2011]):
        worst = max(worst, abs(int(result) - position * 1_000_000))
        if ms in (0, 1000, 1074, 1211):
            target = 1 - target
        offset = position - target
        slope = velocity + omega * offset
        position = target + (offset + slope) * math.exp(-omega)
        velocity = (velocity - omega * slope) * math.exp(-omega)
    print(f"Maximum absolute progress error across 2001 samples: {worst:.4f} ppm")
    assert worst < 4

    golden = crates / "rune-kit/tests/a11y/golden"
    for i, filename in enumerate(("disclosures.json", "disclosures-open.json")):
        items = json.loads((golden / filename).read_text())["children"][0]["children"]
        assert [project(json.loads(line)) for line in actual[2011+2*i:2013+2*i]] == items
    standalone = json.loads(actual[-1])["children"]
    assert standalone[0]["controls"] == [standalone[1]["key"]]
    assert standalone[1]["labelledBy"] == [standalone[0]["key"]]
    print("Shared accordion fields match both Rune fixtures. Standalone links verified.")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as directory:
        compare(Path(sys.argv[1]).resolve(), Path(directory))
