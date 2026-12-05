# 07 · Decisions

A short record of each choice: what was decided, why, and what was rejected.

### D-01 · OpenVPN with Proton's config files
**Decided:** use OpenVPN, which ships with Batocera, with Proton's `.ovpn` files (GNU/Linux, UDP, standard server).
**Why:** no install needed; works on x86 and ARM.
**Rejected for now:** WireGuard, which is faster with lower latency, but a different tunnel type. Room is left for it (D-09).

### D-02 · Remove Proton's `up`/`down` lines
**Decided:** strip `up /etc/openvpn/update-resolv-conf` and `down …` from config files.
**Why:** Batocera doesn't have that script, so OpenVPN refused to start (`Options error: --up script fails`). DNS is handled by our own `dns.sh` instead.

### D-03 · Proton DNS inside the tunnel
**Decided:** point `/etc/resolv.conf` at `10.2.0.1` while connected.
**Why:** prevents DNS leaks; reachable only through the tunnel, so it also acts as a partial safety net if the tunnel drops.

### D-04 · Kill switch with iptables, applied before the tunnel, lifted only on request
**Decided:** a dedicated `KILLSWITCH` chain (IPv4 and IPv6) allowing only loopback, the tunnel, the LAN, DHCP and the VPN server. It stays in place through disconnects, drops and failed connects; **only turning the kill switch off removes it**.
**Why:** no leaks at boot, on drops, or after a disconnect; the LAN stays usable for the share, controllers and Parsec.
**Trade-off:** with the kill switch on and the VPN off there's no internet at all (scraping, updates, RetroAchievements, netplay). Mitigated by the **Internet blocked** state on Home, popups, and the toggle (or `batovpn killswitch off` over SSH).
**Changed:** earlier, Disconnect also lifted the kill switch (the interim scripts still do).

### D-05 · Fullscreen app launched from Ports
**Decided:** a Python + pygame app started by a Ports `.sh` entry.
**Why:** Batocera has no app SDK; Ports hands over screen and controller like a game. pygame/SDL is what emulators use for controllers.
**Rejected:** modifying EmulationStation menus (needs a fork and rebuild); a web UI (no browser on Batocera by default).
**To verify:** pygame is present on Batocera 44 (fallback: plain SDL2 bindings).

### D-06 · One CLI as the only door into the system
**Decided:** `bin/batovpn` with JSON output; the app, the boot service and SSH all use it.
**Why:** debuggable without the UI; the UI is replaceable; one place to test.

### D-07 · One self-contained folder plus two shims
**Decided:** everything in `system/batovpn/`; only `roms/ports/BatoVPN.sh` and `system/services/batovpn` live outside, one line each.
**Why:** the earlier setup scattered files and flag files; this keeps code, settings, secrets, data and logs apart and easy to find.

### D-08 · Only patterns that solve a real problem
**Decided:** screen stack, background jobs, backend interface with a fake, provider plugins. Tables instead of logic for input mapping and error messages.
**Rejected:** observer or event bus, widget hierarchy, factories, singletons. The app is small, and they would add structure without solving anything.

### D-09 · Provider plugins (Strategy)
**Decided:** a five-function provider contract (`info`, `prepare`, `dns`, `server_meta`, `explain`); `generic.sh` implements defaults, providers override only differences; a loader picks the active one.
**Why:** support any `.ovpn` and future VPNs by adding one file, with no changes to core or app.
**Rejected:** `if provider == …` branches in core scripts. Tunnel type (WireGuard) is kept as a separate future axis.

### D-10 · Settings in one `key=value` file
**Decided:** `config/settings.conf` replaces flag files such as `killswitch.on`.
**Why:** readable, one place, easy to migrate.

### D-11 · State lives in the system, not the app
**Decided:** the app polls `batovpn status --json` and never caches assumptions.
**Why:** drops and SSH changes can't leave the UI out of sync.

### D-12 · Design first, then build
**Decided:** screens and architecture designed and reviewed on a design canvas before any app code.
**Why:** cheaper to change a board than code; agreement on scope before building.

### D-13 · Name: BatoVPN
**Decided:** the app is called BatoVPN.

### D-14 · Popups driven by tunnel events
**Decided:** use Batocera's `/notify` popups; send them from OpenVPN's `up`/`down` hooks and from the CLI, not from the app.
**Why:** drops and boot connects happen without the app open, and those are the events you most need to know about.
**Later, optional:** in-game messages for RetroArch games through its network commands.

### D-15 · No VPN icon in Batocera's top bar
**Considered:** a VPN on/off icon next to battery and Wi-Fi.
**Rejected:** EmulationStation draws that bar itself; themes can't add indicators or react to VPN state. The options were a fragile theme image-swap trick, a patched EmulationStation that each Batocera update overwrites, or an upstream feature request. Popups and the Home screen cover the need.

## Mobile app (v0.2)

### D-16 · The phone talks to Batocera directly, on the home network
**Decided:** same Wi-Fi only; no cloud, no relay, no account.
**Rejected:** a cloud relay (a server to run and pay for, accounts, and it needs internet exactly when the kill switch blocks it); Bluetooth (short range, and Batocera's Bluetooth is busy with controllers); control from outside the house (not needed for a console in the living room, and it would open Batocera to the internet).

### D-17 · A small HTTP API that only translates to the CLI
**Decided:** `remote/` answers HTTP and calls the same `Backend` the TV app uses; the CLI stays the only door into the system (D-06).
**Rejected:** the phone running commands over SSH (root password on the phone, a root shell for a remote control); talking to EmulationStation's web API (it can't control the VPN).
**Why:** one place for VPN logic; the API can be tested against `FakeBackend` and the fake system like everything else.

### D-18 · Python standard library only
**Decided:** `http.server`, `secrets`, `hashlib` and friends; no Flask or FastAPI.
**Why:** Batocera has Python 3 but no persistent `pip`; installed packages vanish on update. About 20 routes don't need a framework.

### D-19 · Pair with a code on the TV, one token per phone
**Decided:** the phone asks, the TV shows a 6-digit code for 2 minutes, the phone sends it back and receives a long random token. Batocera keeps only its SHA-256.
**Rejected:** no pairing (anyone on the Wi-Fi could lift the kill switch); the Batocera root password (default `linux`, shared, and it is the root password); a QR code on the TV (needs the camera permission and still needs a fallback for people without a working camera).
**Why:** seeing the TV proves you are in the room; each phone can be unpaired on its own.

### D-20 · Plain HTTP in v0.2, LAN only
**Decided:** HTTP with a bearer token; requests from outside LAN ranges are refused.
**Trade-off:** someone already on your Wi-Fi with a packet sniffer can read a token.
**Later:** HTTPS with a self-signed certificate created on Batocera and pinned by the phone at pairing. Not now: it needs `openssl` on Batocera (to confirm) and a native pinning module on the phone.
**Rejected:** signing each request with a timestamp; the Pi 5 has no clock battery, and with the kill switch on it may not reach a time server, so timestamps can't be trusted.

### D-21 · Phone control is off until you turn it on
**Decided:** `remote=off` by default; turned on from the TV app (Phones) or `batovpn remote on`.
**Why:** nothing should listen on the network unless you asked for it.

### D-22 · Polling, not push
**Decided:** the phone reads status every 3 s while open (1 s while connecting), like the TV app.
**Rejected:** WebSockets or server-sent events (more code on both sides, reconnect logic, for a screen that is open for a minute at a time); push notifications (need a cloud service, contradicts D-16).

### D-23 · React Native with Expo and TypeScript, Android first
**Decided:** one codebase for Android and iOS, in `mobile/` of this repo; Expo dev build for the native mDNS module.
**Rejected:** native Kotlin + Swift (two apps); Flutter (a second stack to maintain); a web page served by Batocera (no mDNS, no secure token storage, and iOS blocks a lot of LAN behaviour for web pages).
**Why:** it's the stack already used for other mobile work; Android first because that is the phone at hand, iOS once there is an Apple developer account.

### D-24 · One API contract file
**Decided:** `docs/api/remote-v1.yaml` (OpenAPI) is the source for the phone's TypeScript types, and the server tests validate every response against it.
**Why:** three things must agree (CLI JSON, API, phone). One file and two automatic checks catch drift before a phone does.

### D-25 · Found by mDNS, with fallbacks, and known by id
**Decided:** `_batovpn._tcp` via avahi; a /24 sweep of `/v1/hello` when mDNS finds nothing; a typed address last. Each Batocera has a stable id, so a new DHCP address is found again without re-pairing.

### D-26 · `Backend` moves to `common/`
**Decided:** `app/backend.py` becomes `common/backend.py` (with `FakeBackend` in `common/fake_backend.py`), used by the TV app and the Remote API. **Done** on the way to v0.2.
**Why:** both need exactly the same CLI wrapper and the same `FakeBackend`; a copy would drift.
