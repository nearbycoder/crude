#!/usr/bin/env python3
"""Compare two native gallery binaries, rejecting any changed output."""
import argparse
from pathlib import Path
from statistics import median
import subprocess
import tempfile
import time


def measure(program, args, output):
    output.seek(0)
    output.truncate()
    start = time.perf_counter_ns()
    subprocess.run([program, *args], stdout=output, check=True)
    elapsed = (time.perf_counter_ns() - start) / 1e6
    output.seek(0)
    return elapsed, output.read()


def compare(programs, args, rounds, output):
    samples = [[], []]
    reference = None
    # Warm up once, then alternate order to reduce bias from CPU load.
    for run in range(rounds + 1):
        for i in (0, 1) if run % 2 == 0 else (1, 0):
            ms, data = measure(programs[i], args, output)
            if reference is None:
                reference = data
            if not data or data != reference:
                raise SystemExit("Empty or changed output for " + " ".join(args))
            if run:
                samples[i].append(ms)
    if rounds:
        before, after = map(median, samples)
        print(f"{' '.join(args):24} {before:9.2f} {after:9.2f} {before/after:7.2f}x", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before", type=Path)
    parser.add_argument("after", type=Path)
    parser.add_argument("--rounds", type=int, default=9)
    parser.add_argument("--replays", action="store_true", help="also compare all gallery RGB replays at both sizes")
    options = parser.parse_args()
    if options.rounds < 1:
        parser.error("rounds must be positive")
    programs = options.before.resolve(), options.after.resolve()
    with tempfile.TemporaryFile() as output:
        print(f"{'Command':24} {'Old ms':>9} {'New ms':>9} {'Speedup':>8}")
        for name in ("button", "spreadsheet", "material", "inbox"):
            for mode in ("rgb", "png", "rgb2x", "png2x"):
                compare(programs, [mode, name], options.rounds, output)
        if options.replays:
            root = Path(__file__).resolve().parents[1]
            names = (root / "examples/scenes.txt").read_text().splitlines()
            for name in names:
                steps = (root / f"tests/{name}.replay").read_text().split()
                for mode in ("rgb", "rgb2x"):
                    for events in ([], steps):
                        compare(programs, [mode, name, *events], 0, output)
            print(f"Matched {len(names)} scenes at both sizes before and after replay")


if __name__ == "__main__":
    main()
