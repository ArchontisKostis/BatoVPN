# 09 · Roadmap

## Build order

Status after v0.1.0: phases 0 to 5 are built and covered by tests against a simulated system (fake `iptables`, `openvpn`, `ip`, `curl`). Phase 6 (on the device) is next.

| Phase | Deliverable | Done when |
|---|---|---|
| **0 · Repo** ✓ | `batovpn` repo in `C:\Users\User\Documents\Work\repos`, git, folder skeleton, README | Structure matches [Folder structure](06-folder-structure.md) |
| **1 · Core + CLI** ✓ | `config`, `tunnel`, `killswitch`, `dns`, `status`, `notify`, OpenVPN hooks, `bin/batovpn` with `status --json`, `connect`, `disconnect`, `killswitch`, `autoconnect` | Works from the CLI; kill switch survives disconnects; popups for connect, disconnect and drops |
| **2 · Providers** ✓ | `provider.sh`, `generic.sh`, `proton.sh`, `servers`, `providers`, `doctor` | Proton files work as downloaded; a plain `.ovpn` works with `generic` |
| **3 · Installer** ✓ | `install.sh`, `package.sh`, migration from `system/openvpn` | One zip, one command, old setup migrated |
| **4 · App skeleton** ✓ | `main.py`, screen stack, `input.py`, `jobs.py`, `FakeBackend`, `theme.py` | Runs on Windows with `--fake`; navigation works |
| **5 · Screens** ✓ | Home, Provider, Server, Logs as designed | Matches the boards; never freezes |
| **6 · On device** | `RealBackend`, Ports shim, boot service | Full flow on the laptop, then on the Pi 5 |
| **7 · Polish** | Connecting and error states, empty states, save log | All use cases in [01](01-requirements-and-use-cases.md) pass |

### Mobile app (v0.2)

Design: the **Mobile app** page of the canvas. Architecture: [10](10-mobile-app.md), [11](11-remote-api.md), [12](12-mobile-client.md). Each phase is one or a few conventional commits and ends green in CI.

| Phase | Deliverable | Done when |
|---|---|---|
| **8 · Contract** ✓ | `docs/api/remote-v1.yaml`; CLI: `popups`, `login`, `name`, exit 7 busy, cancel on disconnect, new `status` fields, `providers --json` `has_login`; kill switch keeps mDNS; `Backend` moved to `common/`; `home_state()` with shared cases | Existing tests pass; new CLI commands tested against the fake system; `FakeBackend` keys checked against the CLI |
| **9 · Remote API** | `remote/` with routes, jobs, LAN check, `--fake` mode | Every route tested against `FakeBackend`; responses validate against the contract; end-to-end connect against the fake system |
| **10 · Pairing** | `pairing.py`, `batovpn remote …`, avahi file, `remote=on` started by `batovpn start` | Pair, unpair, expiry and five-tries tests; `curl` walk-through in the docs |
| **11 · TV Phones screen** | `app/screens/phones.py`, Home tile, `Backend` pairing methods | Matches its board; pytest like the other screens |
| **12 · Mobile skeleton** | Expo project, theme from `design/tokens.json`, navigation, `FakeClient`, `home-view.ts` | All 12 screens reachable on the fake client; `home-view` table test mirrors the TV tests |
| **13 · Mobile screens** | Screens as designed, on the fake client | Matches the boards; Jest screen tests |
| **14 · Real connection** | `HttpClient`, discovery (mDNS + sweep), pairing, secure storage | Full flow from a phone against `python3 -m remote --fake` on the PC |
| **15 · On device** | Laptop, then Pi 5; Android APK | On-device checklist below passes from the phone |

On-device checklist for the phone: find, pair, connect, disconnect with kill switch on (Internet blocked shown on both screens), lift the kill switch from the phone, switch server, change the Proton login, unpair from the TV, address change after a router restart, phone with its own VPN on.

## Tests

- **shellcheck** on every script.
- **Provider contract test:** every file in `providers/` defines all five functions; `prepare` output contains no `up`/`down` lines and a valid `auth-user-pass` when needed.
- **pytest** for the app with `FakeBackend`: navigation, toggles, connect flow, error display.
- **On-device checklist:** connect, disconnect, kill switch leak test, reboot with autoconnect, server switch, provider switch.

## Open questions

| Question | How to settle |
|---|---|
| Is pygame available on Batocera 44? | Check on the laptop first; fallback is SDL2 bindings |
| How does the app exit cleanly back to ES? | Test the Ports launch and exit on the laptop |
| Which controller mappings exist (Xbox Wireless is connected)? | Read SDL's GameController names; keep the mapping table small |
| Should generic DNS come from the server's pushed options? | Implement the `up` hook; test with a non-Proton file |
| Public IP lookup service | `ipinfo.io` now; make it a setting if it rate-limits |
| Does Batocera run avahi, and is `/etc/avahi/services` writable at runtime? | `ls /etc/avahi/services` and `avahi-browse -a` on the laptop; if not, the sweep is the main path |
| Is port 8645 free on Batocera? | `netstat -tln` on the laptop |
| Is `openssl` on Batocera (for HTTPS later, D-20)? | `which openssl` |
| Does a long popup show the pairing code legibly? | `curl -d "Pair code 482 915" http://127.0.0.1:1234/notify` |
| iOS too, or Android only for now? | Decide before phase 15; iOS needs an Apple developer account |
| Does `/notify` show on Batocera 44 as expected? | 10-second test on the laptop with `curl -d test http://127.0.0.1:1234/notify` |

## Risks

| Risk | Mitigation |
|---|---|
| Kill switch blocks the internet and you don't notice why | **Internet blocked** state on Home, popups on disconnect, drop and boot; toggle or `batovpn killswitch off` over SSH |
| Batocera update changes paths or services | Only two shims depend on Batocera paths |
| Provider changes file format | Only that provider's `prepare` changes; `doctor` catches it |
| Latency for netplay or Parsec | Pick the nearest server; ping shown in the picker; easy off switch |
| A token is sniffed on the home Wi-Fi (plain HTTP) | LAN only, unpair from the TV; HTTPS with pinning next (D-20) |
| Router blocks mDNS or isolates Wi-Fi clients | Sweep, then typed address; "client isolation" mentioned on the Can't reach screen |
| A VPN on the phone hides the LAN | Can't reach screen tells you to allow LAN connections in that VPN |
| TV app and phone act at once | CLI refuses a second connect (exit 7); settings writes are atomic |

## Later (not v1)

- HTTPS for the Remote API with a pinned self-signed certificate (D-20)
- iOS build and store releases of the mobile app
- WireGuard as a second tunnel type
- In-game VPN messages for RetroArch games
- Per-game VPN rules (split tunnelling)
