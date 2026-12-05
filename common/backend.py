"""The only door to the system, shared by the TV app and the Remote API.

`Backend` lists what a UI may ask for. `RealBackend` runs the `batovpn`
command and parses its JSON; `FakeBackend` (fake_backend.py) returns
believable data so the UI can be developed on a PC and tested.
Screens never run commands themselves.
"""

import json
import os
import subprocess


class BackendError(Exception):
    """A command failed. `code` is the CLI exit code (see docs/04)."""

    NO_NETWORK, LOGIN_REJECTED, TIMEOUT, CONFIG, BUSY = 3, 4, 5, 6, 7

    def __init__(self, code, message):
        super().__init__(message)
        self.code = code
        self.message = message


class Backend:
    """What a UI can ask for. Every method may block: call it from a job."""

    def status(self, fast=False): raise NotImplementedError
    def connect(self, server=None): raise NotImplementedError
    def disconnect(self): raise NotImplementedError
    def set_killswitch(self, on): raise NotImplementedError
    def set_autoconnect(self, on): raise NotImplementedError
    def set_popups(self, on): raise NotImplementedError
    def servers(self, ping=False): raise NotImplementedError
    def providers(self): raise NotImplementedError
    def set_provider(self, provider_id): raise NotImplementedError
    def set_login(self, provider_id, username, password): raise NotImplementedError
    def checks(self): raise NotImplementedError
    def log(self, lines=12): raise NotImplementedError
    def save_log(self): raise NotImplementedError


DEFAULT_CLI = "/userdata/system/batovpn/bin/batovpn"


class RealBackend(Backend):
    # Longer than the slowest command: a provider switch stops the tunnel
    # (10 s) and reconnects (15 s route wait + 30 s connect + 10 s stop).
    TIMEOUT = 90

    def __init__(self, cli=None, timeout=TIMEOUT):
        self.cli = cli or os.environ.get("BATOVPN_CLI", DEFAULT_CLI)
        self.timeout = timeout

    def _run(self, *args, stdin=None):
        # Called through bash: the data partition (exFAT) has no exec bit.
        try:
            proc = subprocess.run(["bash", self.cli, *args], capture_output=True, text=True,
                                  input=stdin, timeout=self.timeout)
        except subprocess.TimeoutExpired:
            raise BackendError(BackendError.TIMEOUT,
                               f"batovpn {args[0]} took longer than {self.timeout:g} s") from None
        if proc.returncode != 0:
            message = (proc.stderr or proc.stdout).strip().removeprefix("batovpn: ")
            raise BackendError(proc.returncode, message or f"batovpn {args[0]} failed")
        return proc.stdout

    def _json(self, *args):
        return json.loads(self._run(*args))

    def status(self, fast=False):
        return self._json("status", "--json", *(["--fast"] if fast else []))

    def connect(self, server=None):
        self._run("connect", *([server] if server else []))

    def disconnect(self):
        self._run("disconnect")

    def set_killswitch(self, on):
        self._run("killswitch", "on" if on else "off")

    def set_autoconnect(self, on):
        self._run("autoconnect", "on" if on else "off")

    def set_popups(self, on):
        self._run("popups", "on" if on else "off")

    def servers(self, ping=False):
        return self._json("servers", "--json", *(["--ping"] if ping else []))

    def providers(self):
        return self._json("providers", "--json")

    def set_provider(self, provider_id):
        self._run("provider", provider_id)

    def set_login(self, provider_id, username, password):
        # On stdin, never as arguments: arguments show up in `ps`.
        self._run("login", provider_id, stdin=f"{username}\n{password}\n")

    def checks(self):
        return self._json("checks", "--json")

    def log(self, lines=12):
        return self._run("log", "--lines", str(lines)).splitlines()

    def save_log(self):
        return self._run("save-log").strip()
