"""Opt-in OpenSSH PTY test, one private loopback connection at a time.

Run as an ordinary user. All key material, host configuration and spool files
are temporary. No system daemon, user configuration or external host is used.
"""
from contextlib import contextmanager
import os
from pathlib import Path
import shlex
import shutil
import socket
import subprocess
import sys
import tempfile
import termios
import time

from tui import ENTER, MOUSE, interactive, measure_frames, terminal


@contextmanager
def remote(root, cmd):
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        port = listener.getsockname()[1]
        listener.listen(1)
        listener.settimeout(6)
        (root / "known").write_text(f"[127.0.0.1]:{port} " + (root / "host.pub").read_text())
        command = ["ssh", "-F", "/dev/null", "-o", "IdentitiesOnly=yes", "-o", "IdentityAgent=none",
                   "-o", "BatchMode=yes", "-o", "StrictHostKeyChecking=yes",
                   "-o", f"UserKnownHostsFile={root}/known", "-i", str(root / "client"),
                   "-p", str(port), "-t", "127.0.0.1", cmd]
        with terminal(command) as term:
            channel, _ = listener.accept()
            listener.close()
            with channel, open(root / "sshd.log", "ab") as log:
                service = subprocess.Popen([shutil.which("sshd"), "-ie", "-f", str(root / "config")],
                                           stdin=channel, stdout=channel, stderr=log)
                channel.close()
                try:
                    yield term
                    service.wait(timeout=6)
                finally:
                    if service.poll() is None:
                        service.terminate()
                        service.wait(timeout=6)
    deadline = time.monotonic() + 4
    while any((root / "spool").iterdir()) and time.monotonic() < deadline:
        time.sleep(0.05)
    assert not list((root / "spool").iterdir()), "remote launcher left temporary data"


def main(run):
    if os.geteuid() == 0:
        raise SystemExit("Run the loopback check as an unprivileged user")
    for tool in ("ssh", "sshd", "ssh-keygen"):
        if not shutil.which(tool):
            raise SystemExit(f"Missing OpenSSH tool {tool}")
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        (root / "spool").mkdir()
        for name in ("client", "host"):
            subprocess.run(["ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-f", str(root / name)],
                           check=True)
        (root / "config").write_text(f"""HostKey "{root}/host"
AuthorizedKeysFile "{root}/client.pub"
AuthenticationMethods publickey
PasswordAuthentication no
KbdInteractiveAuthentication no
DisableForwarding yes
UseDNS no
PrintMotd no
SetEnv "TMPDIR={root}/spool"
""")
        cmd = "exec " + shlex.quote(run) + " --utf8"
        try:
            with remote(root, cmd) as term:
                measure_frames(term, "OpenSSH loopback")
            with remote(root, cmd + " --paused") as term:
                interactive(term, run, remote=True)
            feed = "printf '# Remote notes\\n' | NO_COLOR=1 LC_ALL=C " + shlex.quote(run) + " --stream --no-mouse --paused"
            with remote(root, feed) as term:
                first = term.expect(b"Remote notes")
                assert MOUSE not in first and first.isascii() and b"[0;96m" not in first
                term.send(b"v63\r\x0c")
                term.expect(b"65%")
                term.finish()
            with remote(root, cmd) as term:
                term.expect(ENTER)
                term.expect(MOUSE)
                term.expect(b"Shortcuts")
                assert list((root / "spool").iterdir())
                term.send(b"\r~.")  # OpenSSH disconnect while the remote UI is running
                assert term.process.wait(timeout=6) == 255
                assert termios.tcgetattr(term.slave) == term.saved
        except Exception:
            print((root / "sshd.log").read_text(), file=sys.stderr)
            raise
    print("Verified OpenSSH PTY frames, split keys, drag, paste, resize, quit and disconnect cleanup")


if __name__ == "__main__":
    main(os.path.abspath(sys.argv[1]))
