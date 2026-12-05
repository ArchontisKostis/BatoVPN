# 05 · UI design

A fullscreen, controller-only app in a Batocera-native look: dark, TV-friendly, big tiles, one orange focus highlight. Screens are designed at 1280×720 and scale to 1080p.

## Visual language

| Token | Value | Use |
|---|---|---|
| Background | `#101215` | Screen |
| Surface | `#1A1D22` | Cards and tiles |
| Raised | `#2A2F37` | Chips, button glyphs |
| Text | `#F2F3F5` | Primary text |
| Muted | `#A9AEB7` / `#8E94A0` | Secondary text, labels |
| Focus / accent | `#F5A524` | Focus ring, primary button |
| Success | `#3DDCA0` | Connected, passed checks, toggles on (`#2E9E74`) |
| Error | `#FF8A5B` | Failed checks |
| Type | Barlow (UI), Barlow Condensed (titles, buttons), JetBrains Mono (IPs, files, logs) | |

Rules: touch and focus targets at least 72 px tall; body text 16 px or more at 720p; every screen has the button hint bar at the bottom.

## Controls

| Button | Action |
|---|---|
| D-pad | Move focus |
| **A** | Select, toggle, connect |
| **B** | Back (on Home: exit to Batocera) |
| **Y** | Refresh (status, lists, checks) |

## Screens

### Home

![Home](images/Home.png)

- **Status card:** shield, *Connected*, *Not protected* or *Internet blocked*, server and protocol; when connected, Public IP, Uptime, Ping, DNS.
- **Main button:** Connect or Disconnect, focused by default.
- **Tiles:** Provider → picker · Server → picker · Kill switch (toggle) · Connect at boot (toggle) · Logs and troubleshooting.
- **Three states:**

| State | When | Status card |
|---|---|---|
| **Connected** (green) | VPN up | Server, IP, uptime, ping, DNS |
| **Not protected** (white) | VPN off, kill switch off | "Your traffic goes out through your normal internet. Press A to connect to …" |
| **Internet blocked** (orange) | VPN off, kill switch on | "Only your local network works. Connect, or turn off the kill switch to use your normal internet." |

- **Kill switch tile:** "Block internet unless the VPN is on". Turning it off is the only way to lift the block.

![Home, internet blocked](images/Home_internet_blocked.png)

### Provider picker

![Provider picker](images/Choose_provider.png)

- One row per provider found on disk: name, one-line description, server count; the active one is ticked.
- A switches provider (disconnects first, then connects to that provider's last server).
- Side panel explains how to add a provider.

### Server picker

![Server picker](images/Choose_server.png)

- One row per server file of the active provider: country code, name, file, measured ping; the current one is ticked.
- A connects to it. Y re-scans the folder.
- Side panel shows where to drop new `.ovpn` files.

### Logs and troubleshooting

![Logs](images/Logs_and_troubleshooting.png)

- **Checks in order:** Network → Provider server → Login → Tunnel → DNS → Kill switch, each with a pass or fail mark and a short detail.
- **vpn.log:** the last 12 lines in monospace; *Initialization Sequence Completed* in green.
- **Explanation box:** known errors in plain language, from the active provider.
- **Buttons:** Restart VPN, Save log.

## States to design for (build phase)

| State | Where | Treatment |
|---|---|---|
| Connecting | Home | Spinner on the status icon, *Connecting…*, button becomes *Cancel*; with kill switch on the internet stays blocked meanwhile |
| Error | Home | Status card shows the plain message and a shortcut to Logs |
| No servers for provider | Server picker | Empty state pointing to the folder |
| No providers besides generic | Provider picker | Generic only, with the add-a-provider panel |
| Check running | Logs | Each check shows a small spinner until it resolves |

## Interim UI (already delivered)

Until the app exists, three Ports entries give the same core controls with Batocera popups: **VPN - On Off**, **VPN - Kill Switch**, **VPN - Status**.

## Notifications

Batocera popups for VPN events, sent from the tunnel and the CLI, so they appear even when the app isn't open.

![Notifications](images/Notifications.png)

The wording follows one pattern: **what happened · what it means for your internet**. During a game, Batocera shows them when you exit.
