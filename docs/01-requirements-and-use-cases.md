# 01 · Requirements and use cases

## Context

Batocera runs on a TV-connected laptop (and later a Raspberry Pi 5). It's used with a controller, often from the couch. VPN control today means a terminal and typed commands. BatoVPN replaces that with an app that feels like part of Batocera.

## Actors

| Actor | Description |
|---|---|
| **Player** | Uses Batocera with a controller; wants the VPN on, off, or checked without leaving the couch |
| **Maintainer** | Installs BatoVPN, drops in `.ovpn` files and logins, adds providers, debugs from a PC or SSH |
| **Batocera** | Starts services at boot, launches Ports entries, shows popups |
| **VPN provider** | Proton VPN today; any OpenVPN service tomorrow |

## Functional requirements

| ID | Requirement |
|---|---|
| FR-01 | Connect and disconnect the VPN from the app |
| FR-02 | Show live status: connected or not, server, public IP, country, uptime, ping, DNS |
| FR-03 | Turn the kill switch on or off; the choice survives reboots. While on, internet is blocked whenever the VPN isn't up (disconnected, connecting, dropped, failed); **only turning it off lifts it** |
| FR-04 | Turn connect at boot on or off; when on, connect as soon as the network is up |
| FR-05 | Pick a server from the `.ovpn` files installed for the active provider |
| FR-06 | Pick a provider (Proton, generic OpenVPN, future ones) |
| FR-07 | Use the tunnel's DNS while connected so lookups don't leak |
| FR-08 | Show troubleshooting: step-by-step checks plus the end of `vpn.log`, with errors explained in plain words |
| FR-09 | Restart the VPN and save the log from the troubleshooting screen |
| FR-10 | Accept new `.ovpn` files from the provider as-is (the app cleans them up) |
| FR-11 | Everything works from the command line too (`batovpn …`) for SSH and scripts |
| FR-12 | Add a new provider by adding one file, with no changes to the app or core |
| FR-13 | Show Batocera popups for VPN events (connected, disconnected, dropped, login rejected, blocked at boot), whether they come from the app, the CLI or the tunnel itself |
| FR-14 | Home shows three states: **Connected**, **Not protected** (VPN off, kill switch off), **Internet blocked** (VPN off, kill switch on) |

## Non-functional requirements

| ID | Requirement |
|---|---|
| NFR-01 | **Controller only:** D-pad, A select, B back, Y refresh. No keyboard needed |
| NFR-02 | **Never freeze:** slow work (connecting, pings, IP lookup) runs off the UI thread |
| NFR-03 | **No leaks with kill switch on:** nothing reaches the internet outside the tunnel, including during boot |
| NFR-04 | **Safe to repeat:** every backend command can run twice without harm |
| NFR-05 | **Source of truth is the system:** the app asks the backend for status; it never assumes |
| NFR-06 | **Readable on a TV:** 720p layout that scales to 1080p, large type, high contrast |
| NFR-07 | **Maintainable:** one job per file, layers only call downward, settings/secrets/code/logs separated |
| NFR-08 | **Developable on Windows:** the UI runs on a PC against a fake backend |
| NFR-09 | **Portable:** works on x86 (laptop) and ARM (Pi 5) |
| NFR-10 | **Self-contained:** everything in one folder except two one-line shims |

## Out of scope (v1)

- WireGuard (a separate tunnel type; the design leaves room for it, see [Providers](03-providers.md))
- Downloading server files or logging in to provider accounts from the app
- Split tunnelling (VPN for some games only)
- A web or phone remote control
- A VPN icon in Batocera's top bar (not possible without patching EmulationStation; see decision D-15)

## Use cases

### UC-01 · Connect

**Actor:** Player. **Precondition:** at least one server file and login for the active provider.

1. Player opens **BatoVPN** from Ports.
2. Home shows **Not protected** with the last server.
3. Player presses **A** on **Connect**.
4. App shows **Connecting…** and stays responsive (B still works).
5. Backend prepares the server file, applies the kill switch if enabled, starts OpenVPN, waits for `tun0`, then sets DNS.
6. Home shows **Connected** with country, IP, uptime, ping and DNS.
7. Popup: **VPN connected · Greece gr-99**.

**Alternatives:** no network → "No network, connect Wi-Fi first". Login rejected → "Wrong username or password" with a provider-specific hint, a link to Logs and a **Login rejected** popup. Timeout → "Still connecting", and status keeps updating. In every failure the kill switch, if on, **stays on**.

### UC-02 · Disconnect

1. Player presses **A** on **Disconnect**.
2. Backend stops OpenVPN and restores normal DNS. **The kill switch is not touched.**
3. Kill switch on → Home shows **Internet blocked**; only the local network works; popup **VPN disconnected · internet blocked**.
4. Kill switch off → Home shows **Not protected**; normal internet works; popup **VPN disconnected**.

![Home with internet blocked](images/Home_internet_blocked.png)

### UC-03 · Toggle kill switch

1. Player selects **Kill switch** and presses A.
2. **On:** the setting is saved and the rules apply **immediately**, whether or not the VPN is running. If it isn't, Home switches to **Internet blocked**.
3. **Off:** the setting is saved and the rules are removed. This is the only way the kill switch is lifted.
4. The toggle reflects the new state, read back from the backend.

### UC-04 · Toggle connect at boot

1. Player toggles **Connect at boot**.
2. The setting is saved. On the next boot the service reads it and connects, or doesn't.

### UC-05 · Change server

1. Player opens **Server** from Home.
2. The list shows the active provider's servers with country and measured ping; the current one is ticked.
3. Player picks one with A.
4. Backend disconnects, saves the choice and connects to the new server.

### UC-06 · Change provider

1. Player opens **Provider** from Home.
2. The list shows every provider found on disk, with server counts.
3. Player picks one with A.
4. Backend disconnects, switches provider, and connects to that provider's last-used server.

### UC-07 · Troubleshoot

1. Player opens **Logs and troubleshooting**.
2. Checks run in order: Network → Provider server reachable → Login → Tunnel → DNS → Kill switch, each with a pass or fail mark.
3. The end of `vpn.log` is shown, with known errors translated by the active provider.
4. Player can **Restart VPN** or **Save log** (copies it to the share for viewing on a PC).

### UC-08 · Boot with VPN

**Actor:** Batocera. **Precondition:** connect at boot is on.

1. Batocera starts the `batovpn` service.
2. If the kill switch is on, rules apply **before** any traffic.
3. Service waits for a network route, then connects as in UC-01 steps 5 to 7, in the background.

**Alternative:** connect at boot is off but the kill switch is on → Batocera starts with the internet blocked, and a popup says **Internet blocked · kill switch on**.

### UC-09 · VPN drops mid-session

1. The tunnel goes down.
2. OpenVPN's `down` hook fires a popup: **VPN dropped · internet blocked** (or **VPN dropped** if the kill switch is off). If a game is running, the popup shows when you exit it.
3. With kill switch on: internet stays blocked; local network still works. OpenVPN keeps trying to reconnect.
4. App status shows **Connecting** or **Internet blocked** on the next poll; Logs shows why.

### UC-10 · Add servers (maintainer)

1. Maintainer downloads `.ovpn` files from the provider.
2. Copies them to `system/batovpn/servers/<provider>/` over the network share.
3. Presses **Y** in the server list. The files appear, cleaned automatically.

### UC-11 · Add a provider (maintainer)

1. Maintainer writes `lib/providers/<name>.sh`, overriding only what differs from `generic.sh`.
2. Adds `servers/<name>/` and, if needed, `config/providers/<name>/auth.txt`.
3. Runs `batovpn doctor`, which checks the contract and test-prepares every file.
4. The provider shows up in the app's provider list.

### UC-12 · Develop the UI on Windows (maintainer)

1. Maintainer runs `python app/main.py --fake` on the PC.
2. The fake backend returns realistic data and can simulate failures (auth failed, VPN dropped).
3. UI changes are tested in seconds, without Batocera.
