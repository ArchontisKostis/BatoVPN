"""The app's only door to the system.

`Backend` lists what the UI may ask for. `RealBackend` runs the `batovpn`
command and parses its JSON; `FakeBackend` returns believable data so the UI
can be developed on a PC (`python3 app/main.py --fake`) and tested.
Screens never run commands themselves.
"""

import json
import os
import subprocess
import threading
import time


class BackendError(Exception):
    """A command failed. `code` is the CLI exit code (see docs/04)."""

    NO_NETWORK, LOGIN_REJECTED, TIMEOUT, CONFIG = 3, 4, 5, 6

    def __init__(self, code, message):
        super().__init__(message)
        self.code = code
        self.message = message


class Backend:
    """What the UI can ask for. Every method may block: call it from a job."""

    def status(self, fast=False): raise NotImplementedError
    def connect(self, server=None): raise NotImplementedError
    def disconnect(self): raise NotImplementedError
    def set_killswitch(self, on): raise NotImplementedError
    def set_autoconnect(self, on): raise NotImplementedError
    def servers(self, ping=False): raise NotImplementedError
    def providers(self): raise NotImplementedError
    def set_provider(self, provider_id): raise NotImplementedError
    def checks(self): raise NotImplementedError
    def log(self, lines=12): raise NotImplementedError
    def save_log(self): raise NotImplementedError


DEFAULT_CLI = "/userdata/system/batovpn/bin/batovpn"


class RealBackend(Backend):
    def __init__(self, cli=None, timeout=60):
        self.cli = cli or os.environ.get("BATOVPN_CLI", DEFAULT_CLI)
        self.timeout = timeout

    def _run(self, *args):
        # Called through bash: the data partition (exFAT) has no exec bit.
        proc = subprocess.run(["bash", self.cli, *args], capture_output=True, text=True,
                              timeout=self.timeout)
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

    def servers(self, ping=False):
        return self._json("servers", "--json", *(["--ping"] if ping else []))

    def providers(self):
        return self._json("providers", "--json")

    def set_provider(self, provider_id):
        self._run("provider", provider_id)

    def checks(self):
        return self._json("checks", "--json")

    def log(self, lines=12):
        return self._run("log", "--lines", str(lines)).splitlines()

    def save_log(self):
        return self._run("save-log").strip()


class FakeBackend(Backend):
    """In-memory backend for development, screenshots and tests.

    Scenarios: "connected" (default), "off", "blocked", "auth_failed",
    "offline". `delay` makes slow calls feel real; tests use 0.
    """

    PROVIDERS = [
        {"id": "proton", "label": "Proton VPN", "description": "Proton DNS, login from your Proton account",
         "needs_login": True},
        {"id": "generic", "label": "Generic OpenVPN", "description": "Any .ovpn file, DNS from the server",
         "needs_login": False},
    ]
    SERVERS = {
        "proton": [
            ("gr-99.protonvpn.udp", "GR", "Greece · gr-99", 18),
            ("gr-12.protonvpn.udp", "GR", "Greece · gr-12", 21),
            ("bg-04.protonvpn.udp", "BG", "Bulgaria · bg-04", 29),
            ("it-17.protonvpn.udp", "IT", "Italy · it-17", 41),
            ("de-41.protonvpn.udp", "DE", "Germany · de-41", 47),
        ],
        "generic": [("office", "--", "office", 12)],
    }

    def __init__(self, scenario="connected", delay=0.6):
        self.delay = delay
        self.scenario = scenario
        self._lock = threading.Lock()
        self.provider = "proton"
        self.server = {"proton": "gr-99.protonvpn.udp", "generic": "office"}
        self.vpn = "on" if scenario == "connected" else "off"
        self.killswitch = scenario != "off"
        self.autoconnect = scenario == "connected"
        self.network = scenario != "offline"
        self.connected_at = time.time() - 2530 if self.vpn == "on" else None
        self.last_error = None
        if scenario == "auth_failed":
            self.last_error = {"code": "AUTH_FAILED", "message": "Wrong OpenVPN username or password. "
                               "Use the OpenVPN / IKEv2 login from your Proton account."}

    def _wait(self, factor=1.0):
        if self.delay:
            time.sleep(self.delay * factor)

    def _server_entry(self, server_id):
        for sid, cc, label, ping in self.SERVERS[self.provider]:
            if sid == server_id:
                return {"id": sid, "cc": cc, "city": "", "label": label, "host": "185.159.157.4", "ping_ms": ping}
        return None

    def status(self, fast=False):
        self._wait(0.2)
        with self._lock:
            on = self.vpn == "on"
            meta = self._server_entry(self.server[self.provider])
            return {
                "vpn": self.vpn,
                "network": self.network,
                "provider": self.provider,
                "provider_label": next(p["label"] for p in self.PROVIDERS if p["id"] == self.provider),
                "server": self.server[self.provider],
                "server_meta": meta,
                "public_ip": "185.159.157.12" if on and not fast else None,
                "uptime_s": int(time.time() - self.connected_at) if on and self.connected_at else None,
                "ping_ms": meta["ping_ms"] if on and meta else None,
                "dns": ("10.2.0.1" if self.provider == "proton" else "10.8.0.1") if on else "192.168.1.1",
                "killswitch": {"enabled": self.killswitch, "active": self.killswitch},
                "autoconnect": self.autoconnect,
                "last_error": None if on else self.last_error,
            }

    def connect(self, server=None):
        self._wait(3)
        with self._lock:
            if not self.network:
                raise BackendError(BackendError.NO_NETWORK, "no network, connect Wi-Fi or Ethernet first")
            if self.scenario == "auth_failed":
                raise BackendError(BackendError.LOGIN_REJECTED, self.last_error["message"])
            if server:
                self.server[self.provider] = server
            self.vpn = "on"
            self.connected_at = time.time()
            self.last_error = None

    def disconnect(self):
        self._wait()
        with self._lock:
            self.vpn = "off"
            self.connected_at = None

    def set_killswitch(self, on):
        self._wait(0.3)
        with self._lock:
            self.killswitch = on

    def set_autoconnect(self, on):
        self._wait(0.3)
        with self._lock:
            self.autoconnect = on

    def servers(self, ping=False):
        self._wait(1.5 if ping else 0.3)
        with self._lock:
            current = self.server[self.provider]
            return [{"id": sid, "cc": cc, "city": "", "label": label, "host": "185.159.157.4",
                     "ping_ms": p if ping else None, "current": sid == current}
                    for sid, cc, label, p in self.SERVERS[self.provider]]

    def providers(self):
        self._wait(0.3)
        with self._lock:
            return [dict(p, servers=len(self.SERVERS[p["id"]]), active=p["id"] == self.provider)
                    for p in self.PROVIDERS]

    def set_provider(self, provider_id):
        was_on = self.vpn == "on"
        if was_on:
            self.disconnect()
        with self._lock:
            self.provider = provider_id
        if was_on:
            self.connect()

    def checks(self):
        self._wait(1.2)
        with self._lock:
            on = self.vpn == "on"
            auth = None
            if self.scenario == "auth_failed":
                auth = False
            elif on or self.scenario == "connected":
                auth = True
            return [
                {"name": "Network", "ok": self.network, "detail": "Wi-Fi online" if self.network else "No default route"},
                {"name": "Provider server", "ok": True if self.network else None,
                 "detail": f"{self.server[self.provider].split('.')[0]} reachable" if self.network else "Not tried"},
                {"name": "Login", "ok": auth, "detail": {True: "Accepted", False: "Rejected", None: "Not tried yet"}[auth]},
                {"name": "Tunnel", "ok": on, "detail": "tun0 up" if on else "Not connected"},
                {"name": "DNS", "ok": True if on else None, "detail": "Proton 10.2.0.1" if on else "192.168.1.1"},
                {"name": "Kill switch", "ok": True if self.killswitch else None,
                 "detail": "Active" if self.killswitch else "Off"},
            ]

    def log(self, lines=12):
        self._wait(0.3)
        if self.scenario == "auth_failed":
            text = [
                "20:44:04 OpenVPN 2.6 x86_64-buildroot-linux-gnu",
                "20:44:04 UDP link remote: [AF_INET]185.159.157.4:1194",
                "20:44:05 TLS: Initial packet from 185.159.157.4:1194",
                "20:44:05 AUTH: Received control message: AUTH_FAILED",
                "  → Wrong OpenVPN username or password. Use the OpenVPN / IKEv2 login from your Proton account.",
                "20:44:05 SIGTERM[soft,auth-failure] received, process exiting",
            ]
        else:
            text = [
                "20:44:04 OpenVPN 2.6 x86_64-buildroot-linux-gnu",
                "20:44:04 TCP/UDP: Preserving recently used remote address",
                "20:44:04 UDP link local: (not bound)",
                "20:44:04 UDP link remote: [AF_INET]185.159.157.4:1194",
                "20:44:05 TLS: Initial packet from 185.159.157.4:1194",
                "20:44:05 VERIFY OK: depth=0, CN=node-gr-99.protonvpn.net",
                "20:44:05 Peer Connection Initiated with 185.159.157.4:1194",
                "20:44:06 PUSH: Received control message",
                "20:44:06 TUN/TAP device tun0 opened",
                "20:44:06 net_addr_v4_add: 10.98.0.7/16 dev tun0",
                "20:44:06 Initialization Sequence Completed",
            ]
        return text[-lines:]

    def save_log(self):
        self._wait(0.3)
        return "/userdata/system/batovpn/logs/vpn-20261205-0244.log"
