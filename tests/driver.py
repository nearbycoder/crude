"""Run the Crude counter through a failed edit and a successful restart."""
import json
from pathlib import Path
import signal
import subprocess
import sys


def timeout(signum, frame):
    raise TimeoutError("waiting for the desktop development driver")


def replace_source(path, data):
    saved = path.with_suffix(".new")
    saved.write_bytes(data)
    saved.replace(path)


def exercise(work, compiler):
    app = work / "counter"
    image = (work / "installed.ppm").read_bytes()
    header = b"P6\n360 228\n255\n"
    assert image.startswith(header) and len(image) == len(header) + 360 * 228 * 3
    assert bytes([87, 226, 185]) in image and bytes([233, 246, 246]) in image

    source = app / "src/main.oil"
    original = source.read_bytes()
    lock = (app / "Oil.lock").read_bytes()
    alternate = original.replace(b"rgb(87, 226, 185)", b"rgb(247, 187, 88)")
    assert alternate != original
    changed = work / "changed.oil"
    changed.write_bytes(alternate)
    subprocess.run([compiler, "build", "--checked", "src/surface.oil", "src/text.oil",
                    "src/x11.oil", changed, "-o", work / "changed"], check=True)
    expected = subprocess.check_output([work / "changed", "--preview"])
    assert expected != image

    command = [work / "odriver", "dev", app, "--checked", "--", "--preview"]
    signal.signal(signal.SIGALRM, timeout)
    with subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE) as proc:
        try:
            signal.alarm(20)
            assert b"watching" in proc.stderr.readline()
            assert json.loads(proc.stdout.readline())["passed"] == 2
            assert b"tests passed" in proc.stderr.readline()
            assert proc.stdout.read(len(image)) == image

            replace_source(source, original + b"\nfn test_failure() -> bool { false }\n")
            assert json.loads(proc.stdout.readline())["failed"] == 1
            assert b"candidate rejected" in proc.stderr.readline()

            # The next output must be the passing suite, with no intervening frame.
            replace_source(source, alternate)
            assert json.loads(proc.stdout.readline())["passed"] == 2
            assert b"tests passed" in proc.stderr.readline()
            assert proc.stdout.read(len(expected)) == expected
            proc.send_signal(signal.SIGINT)
            assert proc.wait(timeout=5) == 130
            assert (app / "Oil.lock").read_bytes() == lock
        finally:
            signal.alarm(0)
            if proc.poll() is None:
                proc.kill()
                proc.wait()
            replace_source(source, original)
    print("Verified a rejected desktop edit and a checked restart with new pixels")


if __name__ == "__main__":
    exercise(Path(sys.argv[1]), sys.argv[2])
