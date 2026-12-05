# BatoVPN

A controller-driven VPN app for [Batocera](https://batocera.org). Open it from the Ports menu, connect or disconnect, pick a provider and server, toggle the kill switch and auto-connect, and see what's wrong when something breaks, all without a keyboard.

![Home screen](docs/images/Home.png)

## Features

- **One-button connect** with live status: server, public IP, uptime, ping, DNS
- **Kill switch** that blocks the internet unless the VPN is up, and stays on until you turn it off
- **Connect at boot**, with the kill switch applied before any traffic leaves
- **Providers as plugins:** Proton VPN and any OpenVPN `.ovpn` file out of the box; add more with one file
- **Leak-free DNS** through the tunnel
- **Batocera popups** for connect, disconnect, drops and rejected logins
- **Troubleshooting screen** with step-by-step checks and the VPN log in plain language
- **`batovpn` command** for SSH and scripts; everything the app does, the CLI does too

## Quick start

1. On Batocera, open a terminal over SSH (`ssh root@batocera.local`, default password `linux`) and run:
   ```
   curl -fsSL https://raw.githubusercontent.com/ArchontisKostis/batovpn/main/scripts/get.sh | bash
   ```
   Run it again any time to update. No terminal? Download `batovpn-<version>.zip` from [Releases](https://github.com/ArchontisKostis/batovpn/releases) and unzip it into the Batocera share (`\\BATOCERA\share`) on your PC, merging folders.
2. Drop your `.ovpn` files into `system/batovpn/servers/proton/` (or `generic/`) and your login into `system/batovpn/config/providers/proton/auth.txt`.
3. On Batocera: **Main menu → System settings → Services → batovpn: ON**, then **Game settings → Update gamelists**.
4. Open **Ports → BatoVPN**.

Full instructions: **[Usage guide](docs/USAGE.md)**.

## How it's built

```
Controller → app/ (Python, pygame) → bin/batovpn (CLI, JSON) → lib/{core,network,vpn}/ (core) → lib/providers/*.sh → Linux
```

Each layer only calls the one below it. Read [docs/02-architecture.md](docs/02-architecture.md) for the full picture and [docs/03-providers.md](docs/03-providers.md) for the provider contract.

| Folder | What's in it |
|---|---|
| `backend/` | The `batovpn` command, core scripts, provider plugins, OpenVPN hooks |
| `app/` | The fullscreen controller UI |
| `integration/` | The two one-line shims Batocera needs (Ports entry, boot service) |
| `scripts/` | `package.sh` (build the release zip), `install.sh` (install over SSH), `get.sh` (download a release and install it) |
| `tests/` | Shell and Python tests |
| `docs/` | Requirements, architecture, design, decisions, roadmap, usage |

## Development

```bash
pip install pygame pytest shellcheck-py
python3 app/main.py --fake --windowed      # run the UI on your PC with a fake backend
python3 -m pytest                          # all tests
shellcheck backend/bin/batovpn backend/lib/*.sh backend/lib/*/*.sh integration/*/* scripts/*.sh
```

See **[CONTRIBUTING.md](CONTRIBUTING.md)** for the workflow, conventions and how to add a provider.

## License

MIT, see [LICENSE](LICENSE). Bundled fonts (Barlow, Barlow Condensed, JetBrains Mono) are under the SIL Open Font License, see `app/assets/fonts/`.
