# 04 · Backend and CLI

## The command: `batovpn`

One entry point for the app, the boot service and you over SSH.

| Command | Does | Output |
|---|---|---|
| `batovpn status [--json]` | Gathers the full state | Text, or the JSON contract from [Architecture](02-architecture.md) |
| `batovpn connect [server]` | Connects to the given or last server of the active provider. One at a time: a second one exits 7 | Exit code + message |
| `batovpn disconnect` | Stops the tunnel and restores DNS, and cancels a connect that is still running. **Leaves the kill switch as it is** | Exit code |
| `batovpn killswitch on\|off` | Saves the setting and applies or removes the rules **immediately**, VPN running or not. The only command that lifts the kill switch | Exit code |
| `batovpn autoconnect on\|off` | Saves the setting used at boot | Exit code |
| `batovpn popups on\|off` | Turns the TV popups on or off (on by default) | Exit code |
| `batovpn name [NAME]` | Prints or sets the name phones show for this Batocera (default: the hostname) | Name |
| `batovpn servers [--json]` | Lists the active provider's servers with metadata | List or JSON |
| `batovpn providers [--json]` | Lists providers found on disk | List or JSON |
| `batovpn provider <id>` | Switches provider (disconnects first) | Exit code |
| `batovpn login [id]` | Saves a provider login: username and password as two lines on stdin, so they never show in `ps`. Written atomically, mode 600 | Exit code |
| `batovpn ping [server]` | Measures latency to one or all servers | ms |
| `batovpn checks [--json]` | Runs the troubleshooting checks in order | Pass or fail per check |
| `batovpn log [--lines N]` | Last lines of `vpn.log`, with provider explanations | Text |
| `batovpn doctor` | Validates every provider's contract and server file | Report |
| `batovpn server <id>` | Remembers a server without connecting | Exit code |
| `batovpn save-log` | Copies `vpn.log` to `logs/vpn-<date>.log` | Path |
| `batovpn migrate` | Moves the earlier manual setup in (also runs automatically) | Report |
| `batovpn start` / `stop` | Used only by the boot service | |

**Exit codes:** `0` ok · `2` bad usage · `3` no network · `4` login rejected · `5` timeout · `6` provider or config problem · `7` busy (a connect or provider switch is already running).

**Several callers at once.** The TV app, phones, SSH and the boot service can all run commands at the same time:

- `connect` and `provider` take a lock (`/tmp/batovpn/connect.lock`, holding the pid). A second one exits **7** instead of restarting the tunnel. A lock left by a crashed process is taken over.
- `disconnect` cancels a running connect: it leaves `/tmp/batovpn/connect.cancel`, which `connect` checks before starting OpenVPN and right after waiting for it. A cancelled connect exits 0 with `connect cancelled`.
- Settings writes take a short lock too, so two remotes changing different settings at once both keep their change.
- If OpenVPN exits before the tunnel is up (and it wasn't a cancel), `connect` fails at once with **6** instead of waiting for the timeout.

## Core scripts (`lib/`)

| File | One job | Key details |
|---|---|---|
| `core/config.sh` | Paths and settings | Reads and writes `config/settings.conf` (`key=value`); all paths defined once |
| `network/tunnel.sh` | Start and stop OpenVPN | Creates `/dev/net/tun` on ARM if missing; `openvpn --config <prepared> --daemon --log logs/vpn.log`; waits for `tun0` with a timeout |
| `network/killswitch.sh` | Firewall rules on/off | Own `KILLSWITCH` chain on `OUTPUT` (IPv4 and IPv6); safe to apply twice |
| `network/dns.sh` | Tunnel DNS on/off | Backs up `/etc/resolv.conf` to `/tmp/batovpn/`, writes the provider's DNS, restores on stop (falls back to the router if no backup) |
| `vpn/servers.sh` | List, pick, prepare | Lists `servers/<provider>/*.ovpn`; `provider_prepare` into `/tmp/batovpn/active.ovpn` |
| `vpn/status.sh` | State → JSON | `pgrep openvpn`, `ip link show tun0`, public IP lookup, uptime, settings |
| `core/notify.sh` | Batocera popups | `POST http://127.0.0.1:1234/notify`; called by the OpenVPN hooks, `disconnect` and `start` (see Notifications) |
| `vpn/provider.sh` | Load the active provider | See [Providers](03-providers.md) |
| `vpn/migrate.sh` | Move the earlier manual setup in | Runs automatically before the first command; see [Folder structure](06-folder-structure.md) |
| `core/json.sh`, `load.sh` | Helpers | JSON printing without external tools; loads the core in order |
| `hooks/up.sh`, `hooks/down.sh` | React to tunnel events | Passed to OpenVPN as `--route-up` / `--down`; set pushed DNS (generic providers) and send popups |

## Settings: `config/settings.conf`

```ini
provider=proton
server.proton=gr-99
server.generic=office
killswitch=on
autoconnect=on
popups=on
name=Living room
```

One readable file replaces the earlier flag files (`killswitch.on`).

## Kill switch rules

A dedicated chain is inserted first in `OUTPUT`. In order:

| Allow | Why |
|---|---|
| `lo` | Local processes talking to each other (ES popups on :1234) |
| `tun+` | Everything inside the tunnel |
| `192.168.0.0/16`, `172.16.0.0/12`, `10.0.0.0/8`, `169.254.0.0/16` | Local network: file share, controllers, Parsec on LAN, phones |
| `224.0.0.0/4` | Multicast, so mDNS keeps working and phones can find Batocera while the internet is blocked. Routers don't forward it to the internet |
| UDP 67–68 | DHCP, so Wi-Fi can still get an address |
| The provider server IPs (`remote` lines) | So the tunnel itself can be built |
| **everything else → DROP** | No leaks |

IPv6 gets the same treatment (`lo`, `tun+`, link-local `fe80::/10`, unique-local `fc00::/7`, link-local multicast `ff02::/16`, then DROP). These ranges are `KS_LAN_RANGES` and `KS_LAN_RANGES6` in `killswitch.sh`; the Remote API's LAN check uses the same list.

**Order on connect:** kill switch (if enabled) → OpenVPN → wait for `tun0` → DNS → popup.
**Order on disconnect:** OpenVPN off → DNS restored → popup. **The kill switch is not touched.**
**Lifting the kill switch:** only `batovpn killswitch off` (the Home toggle) removes the rules.

With the kill switch on and the VPN off, only the local network works. Scraping, updates, RetroAchievements and netplay need the VPN connected or the kill switch off. Home shows this as **Internet blocked**.

## DNS

- While connected, `/etc/resolv.conf` points to the provider's DNS (`10.2.0.1` for Proton), reachable only through the tunnel. This prevents DNS leaks.
- For `pushed` providers, a small `up` hook of ours reads the DNS the server sends and writes it. It replaces the `update-resolv-conf` script that Proton's files expect and Batocera doesn't have.
- If the VPN drops with DNS still pointing into the tunnel, lookups fail. That's a partial safety net even with the kill switch off.

## Boot service: `system/services/batovpn`

```bash
#!/bin/bash
case "$1" in
  start) /userdata/system/batovpn/bin/batovpn start >/dev/null 2>&1 & ;;
  stop)  /userdata/system/batovpn/bin/batovpn stop ;;
esac
```

`batovpn start` applies the kill switch immediately if enabled, then (if autoconnect is on) waits for a default route and connects in the background. If autoconnect is off but the kill switch is on, it sends the popup **Internet blocked · kill switch on**.

## Error handling

| Situation | Behaviour |
|---|---|
| No network | Exit 3; app says "No network, connect Wi-Fi first"; the kill switch stays as it is |
| Login rejected | Exit 4; `provider_explain` gives the hint; Logs shows the failed Login check |
| Tunnel timeout | Exit 5; OpenVPN keeps trying; app shows Connecting and keeps polling |
| Bad provider file | Loader falls back to `generic`; `doctor` names the missing function |
| Windows line endings in `auth.txt` | `config.sh` strips `\r` on read (this broke the first manual setup) |

## Notifications

Popups use Batocera's built-in endpoint: `POST http://127.0.0.1:1234/notify` with the message as the body. It's the same mechanism as Batocera's own controller popups.

| Event | Popup | Sent by |
|---|---|---|
| Tunnel up | VPN connected · Greece gr-99 | `hooks/up.sh` (OpenVPN `--route-up`) |
| User disconnect, kill switch on | VPN disconnected · internet blocked | `batovpn disconnect` |
| User disconnect, kill switch off | VPN disconnected | `batovpn disconnect` |
| Tunnel down, not requested | VPN dropped · internet blocked (or · normal internet) | `hooks/down.sh` (OpenVPN `--down`) |
| Login rejected | Login rejected · check your login | log watch + `provider_explain` |
| Boot, kill switch on, autoconnect off | Internet blocked · kill switch on | `batovpn start` |

`down.sh` tells a requested disconnect from a drop with a marker file that `batovpn disconnect` writes to `/tmp/batovpn/` before stopping OpenVPN.

**During a game** Batocera holds popups until you exit. In-game messages for RetroArch games (through RetroArch's network commands, enabled from `batocera.conf`) are a possible later step; standalone emulators can't show them.

![Notifications](images/Notifications.png)
