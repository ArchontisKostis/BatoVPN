# BatoVPN documentation

**A controller-driven VPN app for Batocera.** Open it from the Ports menu, connect or disconnect, pick a provider and server, toggle the kill switch and auto-connect, and see what's wrong when something breaks, all without a keyboard or terminal.

![Home screen](images/Home.png)

## Status

| Area | State |
|---|---|
| VPN on Batocera (Proton, OpenVPN) | **Working** on the laptop: connects at boot, Proton DNS, kill switch |
| Interim controls (3 Ports entries + popups) | **Replaced** by BatoVPN; migrated automatically |
| App design (4 screens + blocked state + popups) | **Designed**, see [UI design](05-ui-design.md) |
| Architecture, providers, folders | **Designed**, see the docs below |
| App + CLI + provider plugins | **Built (v0.1.0)**, tested against a simulated system; on-device testing next, see [Roadmap](09-roadmap.md) |
| Usage guide | [USAGE.md](USAGE.md) |
| Mobile app (12 screens) | **Designed**, see the Mobile app page of the canvas |
| Remote API, pairing, mobile client | **Planned (v0.2)**, see 10 to 12 below |

## Documents

| # | Document | What it answers |
|---|---|---|
| 01 | [Requirements and use cases](01-requirements-and-use-cases.md) | What must BatoVPN do, and for whom? |
| 02 | [Architecture](02-architecture.md) | How do the parts fit, and why this way? |
| 03 | [Providers](03-providers.md) | How does it support Proton, any `.ovpn`, and future VPNs? |
| 04 | [Backend and CLI](04-backend-and-cli.md) | What exactly does each command and script do? |
| 05 | [UI design](05-ui-design.md) | What do the screens look like and how do they behave? |
| 06 | [Folder structure](06-folder-structure.md) | Where does every file live, on Batocera and in the repo? |
| 07 | [Decisions](07-decisions.md) | Which choices were made, and which were rejected? |
| 08 | [Setup history](08-setup-history.md) | What was done by hand so far, and what we learned |
| 09 | [Roadmap](09-roadmap.md) | Build order, open questions, risks |
| 10 | [Mobile app: architecture](10-mobile-app.md) | How does a phone control BatoVPN, and how is it kept safe? |
| 11 | [Remote API](11-remote-api.md) | Which requests does Batocera answer, and what does each one run? |
| 12 | [Mobile client](12-mobile-client.md) | How is the phone app built and organised? |
| — | [API contract](api/remote-v1.yaml) | The OpenAPI file the phone types come from |
| — | [Usage guide](USAGE.md) | How to install and use BatoVPN |

## In one picture

![Architecture](images/Architecture.png)

**Controller → Python app → `batovpn` CLI → core scripts → active provider → Linux (openvpn, iptables, DNS)**

Each layer only talks to the one below it. Anything that differs between VPN services lives in one provider file.

## Glossary

| Term | Meaning |
|---|---|
| **Batocera** | Linux distribution for retro gaming; its menu is called EmulationStation (ES) |
| **Ports** | Batocera menu section that runs `.sh` scripts like games, which is how BatoVPN is launched |
| **Service** | A script in `system/services/` that Batocera can start at boot |
| **OpenVPN / `.ovpn`** | The VPN program and its config file format |
| **`tun0`** | The virtual network card OpenVPN creates; traffic sent into it is encrypted |
| **Kill switch** | Firewall rules that block all internet traffic outside the tunnel |
| **DNS leak** | Site-name lookups going to your ISP even though traffic goes through the VPN |
| **Provider** | A VPN service (Proton, generic OpenVPN, …), implemented as one plugin file |
| **Shim** | A one-line file that only forwards to the real code |
| **Remote API** | The small web server on Batocera that the phone app talks to (port 8645) |
| **Pairing** | Typing the code shown on the TV into the phone once, so Batocera trusts that phone |
| **mDNS** | How devices on a home network announce themselves (`batocera.local`) |
