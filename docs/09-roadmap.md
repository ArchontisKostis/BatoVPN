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
| Does `/notify` show on Batocera 44 as expected? | 10-second test on the laptop with `curl -d test http://127.0.0.1:1234/notify` |

## Risks

| Risk | Mitigation |
|---|---|
| Kill switch blocks the internet and you don't notice why | **Internet blocked** state on Home, popups on disconnect, drop and boot; toggle or `batovpn killswitch off` over SSH |
| Batocera update changes paths or services | Only two shims depend on Batocera paths |
| Provider changes file format | Only that provider's `prepare` changes; `doctor` catches it |
| Latency for netplay or Parsec | Pick the nearest server; ping shown in the picker; easy off switch |

## Later (not v1)

- WireGuard as a second tunnel type
- In-game VPN messages for RetroArch games
- Per-game VPN rules (split tunnelling)
