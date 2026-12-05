# Changelog

All notable changes to BatoVPN. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versions follow [Semantic Versioning](https://semver.org/).

## [Unreleased]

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

[Unreleased]: https://github.com/ArchontisKostis/batovpn/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/ArchontisKostis/batovpn/releases/tag/v0.1.0
