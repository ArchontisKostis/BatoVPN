# Changelog

All notable changes to BatoVPN. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versions follow [Semantic Versioning](https://semver.org/).

## [Unreleased]

## [0.1.1] - 2026-12-05

### Added

- A dev container to test the real backend (OpenVPN, kill switch, DNS) on a PC without touching its network; `dev/cli.sh` lets the app drive it. See CONTRIBUTING.md.

### Changed

- Backend scripts are grouped by role into `lib/core/`, `lib/network/` and `lib/vpn/`. Updating replaces `lib/` whole, so no old files are left behind.
- CI is split into reusable build, CI and release workflows.

## [0.1.0] - 2026-12-05

First release.

### Added

- **BatoVPN app** in Ports, driven by a controller: home, provider, server and logs-and-troubleshooting screens.
- **One-button connect** with live status: server, public IP, uptime, ping and DNS.
- **Kill switch** that blocks the internet unless the VPN is up, and stays on until you turn it off.
- **Connect at boot** through the `batovpn` service, with the kill switch applied before any traffic leaves.
- **Providers:** Proton VPN and any OpenVPN `.ovpn` file (Generic OpenVPN).
- **DNS through the tunnel**, restored on disconnect.
- **Batocera popups** for connect, disconnect, dropped connections and rejected logins.
- **`batovpn` command** for SSH and scripts, with `status --json` and `doctor`.
- **Automatic migration** from the earlier manual setup in `system/openvpn`.
- **Install from a terminal** with one line: `curl -fsSL https://raw.githubusercontent.com/ArchontisKostis/batovpn/main/scripts/get.sh | bash`.

[Unreleased]: https://github.com/ArchontisKostis/batovpn/compare/v0.1.1...HEAD
[0.1.1]: https://github.com/ArchontisKostis/batovpn/compare/v0.1.0...v0.1.1
[0.1.0]: https://github.com/ArchontisKostis/batovpn/releases/tag/v0.1.0
