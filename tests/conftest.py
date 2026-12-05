"""Shared fixtures.

`sandbox` runs the real backend inside a temporary folder, with fake
`iptables`, `openvpn`, `ip`, `curl`… from tests/shell/fakes on PATH, so the
whole connect / kill switch / DNS flow can be tested without a VPN or root.
"""

import json
import os
import shutil
import subprocess
import time
from pathlib import Path

import pytest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

ROOT = Path(__file__).resolve().parent.parent
CLI = ROOT / "backend" / "bin" / "batovpn"
FAKES = ROOT / "tests" / "shell" / "fakes"
FIXTURES = ROOT / "tests" / "fixtures"


class Sandbox:
    def __init__(self, tmp):
        self.tmp = tmp
        self.state = tmp / "state"
        self.userdata = tmp / "userdata"
        self.home = self.userdata / "system" / "batovpn"
        self.run_dir = tmp / "run"
        self.resolv = self.state / "resolv.conf"
        for d in (self.state, self.home / "servers", self.home / "config" / "providers" / "proton"):
            d.mkdir(parents=True, exist_ok=True)
        self.resolv.write_text("nameserver 192.168.1.1\n")
        shutil.copytree(FIXTURES / "servers", self.home / "servers", dirs_exist_ok=True)
        self.auth.write_text("user\npass\n")
        self.env = dict(
            os.environ,
            PATH=f"{FAKES}:{os.environ['PATH']}",
            FAKE_STATE=str(self.state),
            BATOVPN_HOME=str(self.home),
            BATOVPN_RUN=str(self.run_dir),
            BATOVPN_USERDATA=str(self.userdata),
            BATOVPN_RESOLV_CONF=str(self.resolv),
            BATOVPN_ROUTE_TIMEOUT="1",
            BATOVPN_CONNECT_TIMEOUT="5",
        )

    @property
    def auth(self):
        return self.home / "config" / "providers" / "proton" / "auth.txt"

    def run(self, *args, check=False):
        proc = subprocess.run(["bash", str(CLI), *args], env=self.env, capture_output=True, text=True, timeout=60)
        if check and proc.returncode != 0:
            raise AssertionError(f"batovpn {' '.join(args)} failed ({proc.returncode}): {proc.stderr}")
        return proc

    def spawn(self, *args):
        """Start a command in the background (e.g. a connect to cancel)."""
        return subprocess.Popen(["bash", str(CLI), *args], env=self.env, stdout=subprocess.PIPE,
                                stderr=subprocess.PIPE, text=True)

    def wait_for(self, path, timeout=10):
        deadline = time.time() + timeout
        while not path.exists():
            assert time.time() < deadline, f"{path.name} never appeared"
            time.sleep(0.05)

    def json(self, *args):
        return json.loads(self.run(*args, check=True).stdout)

    def flag(self, name, on=True):
        path = self.state / name
        if on:
            path.touch()
        elif path.exists():
            path.unlink()

    def notifications(self):
        log = self.state / "notify.log"
        return log.read_text().splitlines() if log.exists() else []

    def ks_active(self):
        return (self.state / "iptables_BATOVPN_KS").exists()

    def dns(self):
        return self.resolv.read_text().split()[1]

    def bash(self, script):
        """Run a snippet with the backend libraries loaded."""
        code = f'BATOVPN_LIB="{ROOT}/backend/lib"; . "$BATOVPN_LIB/load.sh"; {script}'
        return subprocess.run(["bash", "-c", code], env=self.env, capture_output=True, text=True, timeout=30)


@pytest.fixture
def sandbox(tmp_path):
    box = Sandbox(tmp_path)
    yield box
    box.run("disconnect")  # never leave a fake tunnel process behind
